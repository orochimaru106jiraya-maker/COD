import asyncio
import hashlib
import io
import json
import time

import discord
from discord.ext import commands

from common import Cog, confirmed, need, page, say

LIMIT = 1_500_000
OPTIONS = {
    "birthday_title": str,
    "birthday_msg": str,
    "birthday_image": str,
    "birthday_ping": bool,
    "vc_mode": str,
    "count_on": bool,
    "count_reset": bool,
    "count_step": int,
    "count_ch": int,
    **{
        "log:" + category: int
        for category in (
            "member",
            "message",
            "channel",
            "role",
            "voice",
            "server",
            "assets",
            "invite",
        )
    },
}


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def validate(data):
    need(
        isinstance(data, dict)
        and set(data) == {"version", "guild", "roles", "channels", "settings"}
        and data.get("version") == 1
        and type(data.get("guild")) is int,
        "Unsupported backup format.",
    )
    roles, channels = data.get("roles"), data.get("channels")
    need(
        isinstance(roles, list)
        and len(roles) <= 250
        and isinstance(channels, list)
        and len(channels) <= 500,
        "Invalid roles or channels.",
    )
    ids = set()
    for obj in roles + channels:
        need(
            isinstance(obj, dict)
            and type(obj.get("id")) is int
            and obj["id"] > 0
            and obj["id"] not in ids
            and isinstance(obj.get("name"), str)
            and 0 < len(obj["name"]) <= 100,
            "Invalid object identity.",
        )
        ids.add(obj["id"])

    def bits(n):
        return type(n) is int and n >= 0 and n & ~discord.Permissions.all().value == 0

    for r in roles:
        need(
            set(r) == {"id", "name", "color", "permissions", "hoist", "mentionable"}
            and bits(r.get("permissions"))
            and type(r.get("color")) is int
            and 0 <= r["color"] <= 0xFFFFFF
            and all(type(r.get(k)) is bool for k in ("hoist", "mentionable")),
            "Invalid role properties.",
        )
    cats = {c["id"] for c in channels if c.get("kind") == "category"}
    for c in channels:
        need(
            set(c) == {"id", "name", "kind", "parent", "overwrites"}
            and c.get("kind") in ("text", "voice", "category")
            and (c.get("parent") is None or c["parent"] in cats)
            and isinstance(c.get("overwrites"), list)
            and len(c["overwrites"]) <= 100,
            "Invalid channel or parent.",
        )
        for o in c["overwrites"]:
            need(
                isinstance(o, list)
                and len(o) == 4
                and type(o[0]) is int
                and o[1] in ("role", "member", "everyone")
                and bits(o[2])
                and bits(o[3]),
                "Invalid channel overwrite.",
            )
    cfg = data.get("settings")
    need(
        isinstance(cfg, dict)
        and all(
            k in OPTIONS
            and type(v) is OPTIONS[k]
            and (not isinstance(v, str) or len(v) <= 1500)
            for k, v in cfg.items()
        ),
        "Unsupported Aurora settings.",
    )
    for key, value in cfg.items():
        if key == "count_step":
            need(1 <= value <= 1000000, "Invalid counting milestone.")
        elif key == "count_ch" or key.startswith("log:"):
            need(0 < value < 2**64, "Invalid channel ID.")
        elif key == "vc_mode":
            need(value in ("connect", "view_connect"), "Invalid voice role mode.")
    return data


class Backup(Cog):
    def __init__(self, bot):
        super().__init__(bot)
        self.lock = asyncio.Lock()

    async def cog_check(self, ctx):
        need(
            ctx.guild and ctx.author.id == ctx.guild.owner_id,
            "Only the server owner can manage backups.",
        )
        return True

    @commands.hybrid_group(invoke_without_command=True, fallback="about")
    async def backup(self, ctx):
        """Capture or recover supported server configuration."""
        await say(
            ctx,
            "Use create, preview, verify and load. Recovery creates missing supported objects.",
        )

    async def snapshot(self, g):
        roles = [
            {
                "id": r.id,
                "name": r.name,
                "color": r.color.value,
                "permissions": r.permissions.value,
                "hoist": r.hoist,
                "mentionable": r.mentionable,
            }
            for r in g.roles
            if not r.managed and not r.is_default() and r < g.me.top_role
        ]
        channels = []
        for ch in g.channels:
            kind = {
                discord.CategoryChannel: "category",
                discord.TextChannel: "text",
                discord.VoiceChannel: "voice",
            }.get(type(ch))
            if not kind or not ch.permissions_for(g.me).view_channel:
                continue
            ow = []
            for t, p in ch.overwrites.items():
                a, d = p.pair()
                typ = (
                    "everyone"
                    if t.id == g.id
                    else "role"
                    if isinstance(t, discord.Role)
                    or getattr(t, "type", None) == discord.Role
                    else "member"
                )
                ow.append([t.id, typ, a.value, d.value])
            channels.append(
                {
                    "id": ch.id,
                    "name": ch.name,
                    "kind": kind,
                    "parent": ch.category_id,
                    "overwrites": ow,
                }
            )
        cfg = {k: v for k in OPTIONS if (v := await self.db.get(g.id, k)) is not None}
        return validate(
            {
                "version": 1,
                "guild": g.id,
                "roles": roles,
                "channels": channels,
                "settings": cfg,
            }
        )

    async def save(self, g, data):
        body = json.dumps(data)
        need(len(body.encode()) <= LIMIT, "Snapshot exceeds size limit.")
        return await self.db.run(
            "INSERT INTO backups(g,created,body,hash) VALUES(?,?,?,?)",
            g,
            int(time.time()),
            body,
            digest(data),
        )

    async def read(self, g, ident):
        r = await self.db.one(
            "SELECT body,hash FROM backups WHERE g=? AND id=?", g, ident
        )
        need(r, "Unknown backup for this server.")
        data = json.loads(r[0])
        need(digest(data) == r[1], "Checksum mismatch.")
        return validate(data)

    @backup.command()
    async def create(self, ctx):
        """Snapshot supported roles, channels, overwrites and settings."""
        i = await self.save(ctx.guild.id, await self.snapshot(ctx.guild))
        await say(ctx, f"Created backup #{i}.", private=True)

    @backup.command(name="list")
    async def listing(self, ctx, number: int = 1):
        """List stored backups."""
        rows = await self.db.rows(
            "SELECT id,created FROM backups WHERE g=? ORDER BY id DESC", ctx.guild.id
        )
        await page(ctx, "Backups", [f"#{i} · <t:{t}>" for i, t in rows], number, True)

    @backup.command()
    async def delete(self, ctx, ident: int):
        """Delete a stored backup after confirmation."""
        await self.read(ctx.guild.id, ident)
        if await confirmed(ctx, f"Delete backup #{ident}?"):
            await self.db.run(
                "DELETE FROM backups WHERE id=? AND g=?", ident, ctx.guild.id
            )
            await say(ctx, "Deleted.", private=True)

    @backup.command()
    async def info(self, ctx, ident: int):
        """Show origin, object counts and digest."""
        d = await self.read(ctx.guild.id, ident)
        await say(
            ctx,
            f"Origin {d['guild']} · {len(d['roles'])} roles · {len(d['channels'])} channels\nSHA-256 {digest(d)}",
            private=True,
        )

    @backup.command()
    async def verify(self, ctx, ident: int):
        """Verify the stored schema and checksum."""
        await self.read(ctx.guild.id, ident)
        await say(ctx, "Schema and checksum verified.", private=True)

    @backup.command()
    async def stats(self, ctx):
        """Show stored snapshot count and size."""
        n, size = await self.db.one(
            "SELECT COUNT(*),COALESCE(SUM(length(body)),0) FROM backups WHERE g=?",
            ctx.guild.id,
        )
        await say(ctx, f"{n} backups · {size} bytes", private=True)

    @backup.command()
    async def export(self, ctx, ident: int):
        """Download a private JSON configuration backup."""
        d = await self.read(ctx.guild.id, ident)
        file = discord.File(
            io.BytesIO(json.dumps({"data": d, "sha256": digest(d)}).encode()),
            filename=f"aurora-{ident}.json",
        )
        if ctx.interaction:
            await ctx.send(file=file, ephemeral=True)
        else:
            await ctx.author.send(file=file)

    @backup.command(name="import")
    async def import_backup(self, ctx, file: discord.Attachment):
        """Validate and store an uploaded backup."""
        need(file.size <= LIMIT + 1024, "File is too large.")
        try:
            obj = json.loads(await file.read())
            d = validate(obj["data"])
            need(digest(d) == obj.get("sha256"), "Checksum mismatch.")
        except (ValueError, KeyError, TypeError, RecursionError):
            raise commands.BadArgument("Invalid backup document.")
        i = await self.save(ctx.guild.id, d)
        await say(ctx, f"Imported #{i}.", private=True)

    @backup.command()
    async def transfer(self, ctx, ident: int, destination_id: str):
        """Copy a backup to another server you own."""
        need(
            destination_id.isdecimal() and len(destination_id) <= 20,
            "Enter a server ID.",
        )
        other = self.bot.get_guild(int(destination_id))
        need(other and other.owner_id == ctx.author.id, "You must own both servers.")
        i = await self.save(other.id, await self.read(ctx.guild.id, ident))
        await say(ctx, f"Transferred to {other.name} as #{i}.", private=True)

    async def plan(self, g, d):
        mapping = await self.db.get(g.id, f"restore:{d['guild']}", {})

        def missing(objs, lookup):
            return sum(not lookup(mapping.get(str(o["id"]), o["id"])) for o in objs)

        return f"Create up to {missing(d['roles'], g.get_role)} missing roles and {missing(d['channels'], g.get_channel)} channels. Reapply: {', '.join(d['settings']) or 'no settings'}. Channels with unresolved overwrites are skipped."

    @backup.command()
    async def preview(self, ctx, ident: int):
        """Preview recovery without applying it."""
        await say(
            ctx,
            await self.plan(ctx.guild, await self.read(ctx.guild.id, ident)),
            private=True,
        )

    @backup.command()
    async def load(self, ctx, ident: int):
        """Confirm and recover missing supported objects."""
        g = ctx.guild
        d = await self.read(g.id, ident)
        need(
            g.me.guild_permissions.manage_channels
            and g.me.guild_permissions.manage_roles,
            "Bot needs Manage Channels and Manage Roles.",
        )
        if not await confirmed(ctx, await self.plan(g, d)):
            return
        async with self.lock:
            checkpoint = await self.save(g.id, await self.snapshot(g))
            key = f"restore:{d['guild']}"
            mapping = await self.db.get(g.id, key, {})
            created = {}

            def resolve(i, lookup):
                return created.get(i) or lookup(mapping.get(str(i), i))

            async def remember(i, obj):
                created[i] = obj
                mapping[str(i)] = obj.id
                await self.db.set(g.id, key, mapping)

            reason = f"Aurora backup {ident} by {ctx.author.id}"
            made = skipped = 0
            for r in d["roles"]:
                if resolve(r["id"], g.get_role):
                    continue
                perms = discord.Permissions(r["permissions"])
                if not perms <= g.me.guild_permissions:
                    skipped += 1
                    continue
                new = await g.create_role(
                    name=r["name"],
                    permissions=perms,
                    colour=discord.Colour(r["color"]),
                    hoist=r["hoist"],
                    mentionable=r["mentionable"],
                    reason=reason,
                )
                await remember(r["id"], new)
                made += 1
            for c in sorted(d["channels"], key=lambda c: c["kind"] != "category"):
                if resolve(c["id"], g.get_channel):
                    continue
                parent = resolve(c["parent"], g.get_channel) if c["parent"] else None
                if c["parent"] and not isinstance(parent, discord.CategoryChannel):
                    skipped += 1
                    continue
                ow = {}
                for uid, kind, allow, deny in c["overwrites"]:
                    target = (
                        g.default_role
                        if kind == "everyone"
                        else resolve(uid, g.get_role)
                        if kind == "role"
                        else g.get_member(uid)
                    )
                    if target is None:
                        break
                    ow[target] = discord.PermissionOverwrite.from_pair(
                        discord.Permissions(allow), discord.Permissions(deny)
                    )
                else:
                    args = {"name": c["name"], "overwrites": ow, "reason": reason}
                    if c["kind"] == "category":
                        obj = await g.create_category(**args)
                    else:
                        create = (
                            g.create_text_channel
                            if c["kind"] == "text"
                            else g.create_voice_channel
                        )
                        obj = await create(category=parent, **args)
                    await remember(c["id"], obj)
                    made += 1
                    continue
                skipped += 1
            for k, v in d["settings"].items():
                if k == "count_ch" or k.startswith("log:"):
                    ch = resolve(v, g.get_channel)
                    if not isinstance(ch, discord.TextChannel):
                        skipped += 1
                        continue
                    v = ch.id
                await self.db.set(g.id, k, v)
        await say(
            ctx,
            f"Created {made} objects. Skipped {skipped}. Pre-restore snapshot #{checkpoint}.",
            private=True,
        )


async def setup(bot):
    await bot.add_cog(Backup(bot))
