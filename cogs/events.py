import json

import discord
from discord.ext import commands

from common import Cog, Gate, card, log, need, page, say

CATEGORIES = (
    "member",
    "message",
    "channel",
    "role",
    "voice",
    "server",
    "assets",
    "invite",
)


def matches(cfg, message):
    a, b = message.content, cfg["trigger"]
    if not cfg["case"]:
        a, b = a.casefold(), b.casefold()
    return (
        (b in a if cfg["partial"] else a == b)
        and (not cfg["channel"] or cfg["channel"] == message.channel.id)
        and (not cfg["role"] or message.author.get_role(cfg["role"]))
    )


class Events(Cog):
    def __init__(self, bot):
        super().__init__(bot)
        self.cooldowns = Gate()

    @commands.hybrid_group(invoke_without_command=True, fallback="info")
    @commands.has_guild_permissions(manage_guild=True)
    async def autoresponder(self, ctx):
        """Configure trigger phrases and responses."""
        await say(ctx, "Use add, edit, show, toggle or remove.")

    async def save_trigger(
        self,
        ctx,
        editing,
        name,
        trigger,
        response,
        partial,
        case,
        channel,
        role,
        embed,
        cooldown,
    ):
        need(
            0 < len(name) <= 48
            and 0 < len(trigger) <= 120
            and 0 < len(response) <= 1500,
            "Limit the name to 48, trigger to 120 and reply to 1500 characters.",
        )
        cfg = {
            "trigger": trigger,
            "response": response,
            "partial": partial,
            "case": case,
            "channel": channel.id if channel else None,
            "role": role.id if role else None,
            "embed": embed,
            "cooldown": cooldown,
            "enabled": True,
        }
        async with self.db.transaction() as c:
            old = await (
                await c.execute(
                    "SELECT config FROM triggers WHERE g=? AND name=?",
                    (ctx.guild.id, name),
                )
            ).fetchone()
            need(
                bool(old) == editing,
                "Choose an existing trigger to edit or a new name to add.",
            )
            if old:
                cfg["enabled"] = json.loads(old[0])["enabled"]
            await c.execute(
                "INSERT OR REPLACE INTO triggers VALUES(?,?,?)",
                (ctx.guild.id, name, json.dumps(cfg)),
            )
        await say(ctx, "Trigger saved.")

    @autoresponder.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def add(
        self,
        ctx,
        name: str,
        trigger: str,
        response: str,
        partial: bool = False,
        case: bool = False,
        channel: discord.TextChannel = None,
        role: discord.Role = None,
        embed: bool = True,
        cooldown: commands.Range[int, 2, 86400] = 15,
    ):
        """Create a trigger and configure its matching and output."""
        await self.save_trigger(
            ctx,
            False,
            name,
            trigger,
            response,
            partial,
            case,
            channel,
            role,
            embed,
            cooldown,
        )

    @autoresponder.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def edit(
        self,
        ctx,
        name: str,
        trigger: str,
        response: str,
        partial: bool = False,
        case: bool = False,
        channel: discord.TextChannel = None,
        role: discord.Role = None,
        embed: bool = True,
        cooldown: commands.Range[int, 2, 86400] = 15,
    ):
        """Replace a trigger's matching and output settings."""
        await self.save_trigger(
            ctx,
            True,
            name,
            trigger,
            response,
            partial,
            case,
            channel,
            role,
            embed,
            cooldown,
        )

    @autoresponder.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def remove(self, ctx, name: str):
        """Remove an autoresponder."""
        async with self.db.transaction() as c:
            cur = await c.execute(
                "DELETE FROM triggers WHERE g=? AND name=?", (ctx.guild.id, name)
            )
        need(cur.rowcount, "Unknown trigger.")
        await say(ctx, "Trigger removed.")

    @autoresponder.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def show(self, ctx, number: int = 1):
        """List trigger phrases and their enabled state."""
        rows = await self.db.rows(
            "SELECT name,config FROM triggers WHERE g=? ORDER BY name", ctx.guild.id
        )
        await page(
            ctx,
            "Autoresponders",
            [
                f"{n}: {json.loads(c)['trigger']} · enabled={json.loads(c)['enabled']}"
                for n, c in rows
            ],
            number,
        )

    @autoresponder.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def toggle(self, ctx, name: str, enabled: bool):
        """Enable or pause one trigger."""
        async with self.db.transaction() as c:
            row = await (
                await c.execute(
                    "SELECT config FROM triggers WHERE g=? AND name=?",
                    (ctx.guild.id, name),
                )
            ).fetchone()
            need(row, "Unknown trigger.")
            cfg = json.loads(row[0])
            cfg["enabled"] = enabled
            await c.execute(
                "UPDATE triggers SET config=? WHERE g=? AND name=?",
                (json.dumps(cfg), ctx.guild.id, name),
            )
        await say(ctx, "Trigger updated.")

    @commands.Cog.listener()
    async def on_message(self, m):
        if not m.guild or m.author.bot or m.webhook_id:
            return
        for name, raw in await self.db.rows(
            "SELECT name,config FROM triggers WHERE g=? ORDER BY name", m.guild.id
        ):
            cfg = json.loads(raw)
            if (
                cfg["enabled"]
                and matches(cfg, m)
                and self.cooldowns.allow(
                    (m.guild.id, name, m.channel.id), cfg["cooldown"]
                )
            ):
                if cfg["embed"]:
                    await m.channel.send(embed=card("Aurora", cfg["response"]))
                else:
                    await m.channel.send(cfg["response"])
                break

    @commands.hybrid_group(invoke_without_command=True, fallback="info")
    @commands.has_guild_permissions(manage_guild=True)
    async def logger(self, ctx):
        """Show configured event log destinations."""
        await page(
            ctx,
            "Event logging",
            [
                f"{k}: <#{v}>"
                for k in CATEGORIES
                if (v := await self.db.get(ctx.guild.id, "log:" + k))
            ],
        )

    @logger.command(name="setup")
    @commands.has_guild_permissions(manage_guild=True)
    async def log_setup(self, ctx, category: str, channel: discord.TextChannel):
        """Route one event category or all categories to a channel."""
        need(category in (*CATEGORIES, "all"), "Choose all or " + ", ".join(CATEGORIES))
        perms = channel.permissions_for(ctx.guild.me)
        need(
            perms.view_channel and perms.send_messages and perms.embed_links,
            "Bot needs View Channel, Send Messages and Embed Links.",
        )
        for k in CATEGORIES if category == "all" else [category]:
            await self.db.set(ctx.guild.id, "log:" + k, channel.id)
        await say(ctx, "Log routing saved.")

    @logger.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def disable(self, ctx, category: str):
        """Disable a category or all event logging."""
        need(category in (*CATEGORIES, "all"), "Unknown category.")
        for k in CATEGORIES if category == "all" else [category]:
            await self.db.set(ctx.guild.id, "log:" + k, None)
        await say(ctx, "Logging updated.")

    @logger.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def repair(self, ctx, replacement: discord.TextChannel = None):
        """Diagnose broken log destinations and optionally reroute them."""
        issues = []
        if replacement:
            p = replacement.permissions_for(ctx.guild.me)
            need(
                p.view_channel and p.send_messages and p.embed_links,
                "Replacement channel needs view, send and embed permissions.",
            )
        for k in CATEGORIES:
            ident = await self.db.get(ctx.guild.id, "log:" + k)
            if ident:
                ch = ctx.guild.get_channel(ident)
                p = ch and ch.permissions_for(ctx.guild.me)
                if not p or not (p.view_channel and p.send_messages and p.embed_links):
                    issues.append(k)
                    if replacement:
                        await self.db.set(ctx.guild.id, "log:" + k, replacement.id)
        await say(
            ctx,
            ("Affected categories: " + ", ".join(issues))
            if issues
            else "All configured routes are usable.",
        )

    async def emit(self, g, category, title, body):
        ident = await self.db.get(g.id, "log:" + category)
        ch = g.get_channel(ident) if ident else None
        if ch:
            try:
                await ch.send(embed=card(title, body))
            except discord.HTTPException:
                log.warning("logger_route_failed guild=%s category=%s", g.id, category)

    @commands.Cog.listener()
    async def on_raw_message_delete(self, payload):
        g = self.bot.get_guild(payload.guild_id)
        if g:
            await self.emit(
                g,
                "message",
                "Message deleted",
                f"Message {payload.message_id} in <#{payload.channel_id}>.",
            )

    @commands.Cog.listener()
    async def on_raw_message_edit(self, payload):
        if "content" in payload.data and (g := self.bot.get_guild(payload.guild_id)):
            await self.emit(
                g,
                "message",
                "Message edited",
                f"Message {payload.message_id} in <#{payload.channel_id}>.",
            )

    @commands.Cog.listener()
    async def on_member_update(self, b, a):
        if a.nick != b.nick or a.roles != b.roles:
            await self.emit(
                a.guild,
                "member",
                "Member profile updated",
                f"<@{a.id}> · nickname changed: {a.nick != b.nick} · roles changed: {a.roles != b.roles}",
            )

    @commands.Cog.listener()
    async def on_voice_state_update(self, m, b, a):
        if b.channel != a.channel:
            await self.emit(
                m.guild,
                "voice",
                "Voice channel changed",
                f"<@{m.id}> · {b.channel or 'disconnected'} → {a.channel or 'disconnected'}",
            )

    @commands.Cog.listener()
    async def on_audit_log_entry_create(self, entry):
        # Discord attached this actor to this audit entry. Never correlate by nearest timestamp.
        name = entry.action.name
        category = next(
            (
                kind
                for prefix, kind in [
                    ("channel", "channel"),
                    ("role", "role"),
                    ("member", "member"),
                    ("guild", "server"),
                    ("emoji", "assets"),
                    ("sticker", "assets"),
                    ("invite", "invite"),
                ]
                if name.startswith(prefix)
            ),
            None,
        )
        if category and entry.user_id:
            await self.emit(
                entry.guild,
                category,
                "Audit · " + name,
                f"Actor <@{entry.user_id}> · target ID {getattr(entry.target, 'id', 'unavailable')}",
            )


def event_listener(event, category):
    async def listener(self, *args):
        obj = args[-1]
        if event in ("guild_emojis_update", "guild_stickers_update"):
            guild = args[0]
            detail = f"{len(args[1])} → {len(obj)} items"
        else:
            guild = obj if event == "guild_update" else getattr(obj, "guild", None)
            detail = f"Object ID: {getattr(obj, 'id', 'unavailable')}"
        if isinstance(guild, discord.Guild):
            await self.emit(guild, category, event.replace("_", " ").title(), detail)

    return listener


async def setup(bot):
    cog = Events(bot)
    await bot.add_cog(cog)
    for event, category in [
        ("member_join", "member"),
        ("member_remove", "member"),
        ("guild_channel_create", "channel"),
        ("guild_channel_delete", "channel"),
        ("guild_channel_update", "channel"),
        ("guild_role_create", "role"),
        ("guild_role_delete", "role"),
        ("guild_role_update", "role"),
        ("guild_update", "server"),
        ("guild_emojis_update", "assets"),
        ("guild_stickers_update", "assets"),
        ("invite_create", "invite"),
        ("invite_delete", "invite"),
    ]:
        bot.add_listener(event_listener(event, category).__get__(cog), "on_" + event)
