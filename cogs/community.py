import asyncio
import time
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import discord
from discord.ext import commands, tasks

from common import Cog, Gate, card, cog_method, confirmed, log, need, page, say

KINDS = ("staff", "girl", "vip", "guest", "friend")


def local_day(zone, instant=None):
    return (instant or datetime.now(ZoneInfo("UTC"))).astimezone(ZoneInfo(zone)).date()


def safe_role(guild, role):
    if (
        not role
        or role.managed
        or role.is_default()
        or role >= guild.me.top_role
        or role.permissions.value
    ):
        return False
    elevated = discord.Permissions(
        manage_channels=True,
        manage_messages=True,
        manage_roles=True,
        manage_threads=True,
        manage_webhooks=True,
        move_members=True,
        mute_members=True,
        deafen_members=True,
    )
    return not any(
        ch.overwrites_for(role).pair()[0].value & elevated.value
        for ch in guild.channels
    )


def restrict_actor(ctx, role):
    need(
        safe_role(ctx.guild, role)
        and (ctx.author.id == ctx.guild.owner_id or role < ctx.author.top_role),
        "Choose a lower, unmanaged role with no server permissions.",
    )


def birthday_text(template, member):
    return template.replace("{user}", member.mention)


class RolePanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.select(
        custom_id="aurora:role:request",
        placeholder="Request a community role",
        options=[discord.SelectOption(label=k.title(), value=k) for k in KINDS],
    )
    async def choose(self, i, select):
        cog = i.client.get_cog("Community")
        try:
            msg = await cog.request(i.user, select.values[0])
        except (commands.BadArgument, discord.HTTPException) as exc:
            msg = str(exc)
        await i.response.send_message(msg, ephemeral=True)


def configure_kind(k):
    @cog_method("Community.map_" + k)
    async def cb(self, ctx, role: discord.Role, automatic: bool = False):
        restrict_actor(ctx, role)
        await self.db.set(ctx.guild.id, "role:" + k, [role.id, automatic])
        await say(
            ctx,
            f"{k.title()} requests now use {role.mention}. Automatic approval: {automatic}.",
        )

    return cb


def request_kind(k):
    @cog_method("Community.request_" + k)
    async def cb(self, ctx):
        await say(ctx, await self.request(ctx.author, k), private=True)

    return cb


class Community(Cog):
    def __init__(self, bot):
        super().__init__(bot)
        self.gate = Gate()
        self.role_lock = asyncio.Lock()
        self.panel = RolePanel()
        bot.add_view(self.panel)
        self.celebrate.start()

    def cog_unload(self):
        self.panel.stop()
        self.celebrate.cancel()

    @commands.hybrid_command()
    async def setbirthday(
        self,
        ctx,
        month: commands.Range[int, 1, 12],
        day: commands.Range[int, 1, 31],
        public: bool = False,
    ):
        """Save your month and day. Only public birthdays are announced."""
        try:
            datetime(2000, month, day)
        except ValueError:
            raise commands.BadArgument("That month and day do not form a date.")
        await self.db.run(
            "INSERT INTO birthdays(g,u,md,public) VALUES(?,?,?,?) ON CONFLICT(g,u) DO UPDATE SET md=excluded.md,public=excluded.public",
            ctx.guild.id,
            ctx.author.id,
            f"{month:02}-{day:02}",
            int(public),
        )
        await say(ctx, "Your birthday and visibility were saved.", private=True)

    @commands.hybrid_command()
    async def birthday(self, ctx, member: discord.Member = None):
        """Look up your birthday or a member's public birthday."""
        member = member or ctx.author
        row = await self.db.one(
            "SELECT md FROM birthdays WHERE g=? AND u=? AND (public=1 OR u=?)",
            ctx.guild.id,
            member.id,
            ctx.author.id,
        )
        await say(ctx, row[0] if row else "No visible birthday.", private=True)

    @commands.hybrid_command()
    async def birthdayinfo(self, ctx):
        """Show your saved month/day and visibility privately."""
        row = await self.db.one(
            "SELECT md,public FROM birthdays WHERE g=? AND u=?",
            ctx.guild.id,
            ctx.author.id,
        )
        await say(
            ctx,
            f"{row[0]} · {'public' if row[1] else 'private'}"
            if row
            else "No birthday saved.",
            private=True,
        )

    @commands.hybrid_command()
    async def listbirthdays(
        self, ctx, month: commands.Range[int, 1, 12], number: int = 1
    ):
        """List public birthdays in a month."""
        await self.list_dates(ctx, f"{month:02}-%", number)

    @commands.hybrid_command()
    async def allbirthdays(self, ctx, number: int = 1):
        """List public birthdays throughout the year."""
        await self.list_dates(ctx, "%", number)

    async def list_dates(self, ctx, pattern, number):
        rows = await self.db.rows(
            "SELECT md,u FROM birthdays WHERE g=? AND public=1 AND md LIKE ? ORDER BY md,u",
            ctx.guild.id,
            pattern,
        )
        await page(ctx, "Public birthdays", [f"{d} · <@{u}>" for d, u in rows], number)

    @commands.hybrid_command()
    async def removebirthday(self, ctx):
        """Remove your birthday from this server."""
        await self.db.run(
            "DELETE FROM birthdays WHERE g=? AND u=?", ctx.guild.id, ctx.author.id
        )
        await say(ctx, "Birthday removed.", private=True)

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def resetbirthday(self, ctx, member: discord.Member):
        """Remove one member's birthday after confirmation."""
        if await confirmed(ctx, f"Remove the birthday entry for {member.mention}?"):
            await self.db.run(
                "DELETE FROM birthdays WHERE g=? AND u=?", ctx.guild.id, member.id
            )
            await say(ctx, "Entry removed.")

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def birthdaysetup(
        self,
        ctx,
        channel: discord.TextChannel,
        timezone: str = "Asia/Kolkata",
        color: str = "7295EC",
        role: discord.Role = None,
    ):
        """Set the announcement destination, timezone, hex color and optional role."""
        try:
            ZoneInfo(timezone)
            color_num = int(color.removeprefix("#"), 16)
            need(0 <= color_num <= 0xFFFFFF, "Use a six-digit color.")
        except (ZoneInfoNotFoundError, ValueError):
            raise commands.BadArgument("Use an IANA timezone and hexadecimal color.")
        if role:
            restrict_actor(ctx, role)
        await self.db.set(
            ctx.guild.id,
            "birthday_setup",
            {
                "channel": channel.id,
                "zone": timezone,
                "color": color_num,
                "role": role.id if role else None,
            },
        )
        await say(ctx, "Birthday announcements configured.")

    @commands.hybrid_command()
    async def birthdayconfig(self, ctx):
        """Show birthday announcement settings."""
        cfg = await self.db.get(ctx.guild.id, "birthday_setup")
        await say(
            ctx,
            f"<#{cfg['channel']}> · {cfg['zone']} · #{cfg['color']:06x}"
            if cfg
            else "Run birthdaysetup first.",
        )

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def birthdayping(self, ctx, enabled: bool):
        """Toggle mentioning the birthday member."""
        await self.db.set(ctx.guild.id, "birthday_ping", enabled)
        await say(ctx, "Mention preference saved.")

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def birthdayimage(self, ctx, url: str = ""):
        """Set an HTTPS birthday image, or omit it to clear."""
        need(
            not url or (url.startswith("https://") and len(url) <= 1000),
            "Use an HTTPS image URL.",
        )
        await self.db.set(ctx.guild.id, "birthday_image", url)
        await say(ctx, "Image saved.")

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def birthdaytitle(self, ctx, *, title: str):
        """Set the announcement title."""
        need(0 < len(title) <= 200, "Use up to 200 characters.")
        await self.db.set(ctx.guild.id, "birthday_title", title)
        await say(ctx, "Title saved.")

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def birthdaymsg(self, ctx, *, message: str):
        """Set birthday text with an optional {user} placeholder."""
        need(0 < len(message) <= 1500, "Use up to 1500 characters.")
        await self.db.set(ctx.guild.id, "birthday_msg", message)
        await say(ctx, "Message saved.")

    async def announce(self, g, member, cfg, channel):
        title = await self.db.get(g.id, "birthday_title", "Happy birthday!")
        msg = await self.db.get(g.id, "birthday_msg", "Happy birthday, {user}!")
        embed = card(title, birthday_text(msg, member))
        embed.color = cfg["color"]
        image = await self.db.get(g.id, "birthday_image")
        if image:
            embed.set_image(url=image)
        ping = await self.db.get(g.id, "birthday_ping", False)
        await channel.send(
            content=member.mention if ping else None,
            embed=embed,
            allowed_mentions=discord.AllowedMentions(
                users=[member], roles=False, everyone=False
            ),
        )

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def testbirthday(self, ctx):
        """Preview the configured birthday announcement here."""
        cfg = await self.db.get(ctx.guild.id, "birthday_setup")
        need(cfg, "Run birthdaysetup first.")
        await self.announce(ctx.guild, ctx.author, cfg, ctx.channel)
        await say(ctx, "Preview sent.", private=True)

    @tasks.loop(minutes=5)
    async def celebrate(self):
        await self.bot.wait_until_ready()
        for g in self.bot.guilds:
            cfg = await self.db.get(g.id, "birthday_setup")
            if not cfg or g.unavailable:
                continue
            day = local_day(cfg["zone"]).isoformat()
            for uid, rid in await self.db.rows(
                "SELECT u,role FROM birthday_roles WHERE g=? AND day<>?", g.id, day
            ):
                m, r = g.get_member(uid), g.get_role(rid)
                try:
                    if m and safe_role(g, r) and r in m.roles:
                        await m.remove_roles(r, reason="Birthday ended")
                    await self.db.run(
                        "DELETE FROM birthday_roles WHERE g=? AND u=? AND role=?",
                        g.id,
                        uid,
                        rid,
                    )
                except discord.HTTPException:
                    log.warning("birthday_role_cleanup guild=%s user=%s", g.id, uid)
            channel = g.get_channel(cfg["channel"])
            if not channel:
                continue
            for (uid,) in await self.db.rows(
                "SELECT u FROM birthdays WHERE g=? AND public=1 AND md=? AND sent IS NOT ?",
                g.id,
                day[5:],
                day,
            ):
                m = g.get_member(uid)
                if not m:
                    continue
                # Claim before sending so a crash cannot publish the same birthday twice.
                await self.db.run(
                    "UPDATE birthdays SET sent=? WHERE g=? AND u=?", day, g.id, uid
                )
                try:
                    await self.announce(g, m, cfg, channel)
                except discord.Forbidden:
                    await self.db.run(
                        "UPDATE birthdays SET sent=NULL WHERE g=? AND u=?", g.id, uid
                    )
                    continue
                except discord.HTTPException:
                    log.warning("birthday_delivery_uncertain guild=%s", g.id)
                    continue
                role = g.get_role(cfg["role"]) if cfg["role"] else None
                if safe_role(g, role) and role not in m.roles:
                    try:
                        await m.add_roles(role, reason="Birthday")
                        await self.db.run(
                            "INSERT OR REPLACE INTO birthday_roles VALUES(?,?,?,?)",
                            g.id,
                            uid,
                            role.id,
                            day,
                        )
                    except discord.HTTPException:
                        log.warning("birthday_role_failed guild=%s", g.id)

    @commands.hybrid_group(name="setup", invoke_without_command=True)
    @commands.has_guild_permissions(manage_roles=True)
    async def setup_group(self, ctx):
        """Configure community role requests and their panel."""
        await say(ctx, "Use setup config to inspect role mappings.")

    for kind in KINDS:
        locals()["map_" + kind] = setup_group.command(
            name=kind, description=f"Configure the {kind} role and approval policy."
        )(commands.has_guild_permissions(manage_roles=True)(configure_kind(kind)))
        locals()["request_" + kind] = commands.hybrid_command(
            name=kind, description=f"Request the configured {kind} role."
        )(request_kind(kind))

    @setup_group.command()
    @commands.has_guild_permissions(manage_roles=True)
    async def reqrole(self, ctx, role: discord.Role = None):
        """Set or clear the prerequisite role for all requests."""
        await self.db.set(ctx.guild.id, "role_required", role.id if role else None)
        await say(ctx, "Prerequisite updated.")

    @setup_group.command(name="config")
    @commands.has_guild_permissions(manage_roles=True)
    async def role_config(self, ctx):
        """Show configured role mappings and approval modes."""
        rows = []
        for k in KINDS:
            cfg = await self.db.get(ctx.guild.id, "role:" + k)
            if cfg:
                rows.append(
                    f"{k}: <@&{cfg[0]}> · {'automatic' if cfg[1] else 'review'}"
                )
        await page(ctx, "Role mappings", rows)

    @setup_group.command(name="design")
    @commands.has_guild_permissions(manage_roles=True)
    async def design(self, ctx, kind: str, name: str, color: str):
        """Create a named, colored community role with manual approval."""
        need(
            kind in KINDS and 0 < len(name.strip()) <= 100,
            "Choose a role category and a name of 1–100 characters.",
        )
        try:
            value = int(color.removeprefix("#"), 16)
            need(0 <= value <= 0xFFFFFF, "Choose a six-digit hex color.")
        except ValueError:
            raise commands.BadArgument("Use a hexadecimal role color.")
        role = await ctx.guild.create_role(
            name=name.strip(),
            colour=discord.Colour(value),
            permissions=discord.Permissions.none(),
            reason=f"Community role by {ctx.author.id}",
        )
        await self.db.set(ctx.guild.id, "role:" + kind, [role.id, False])
        await say(ctx, f"Created {role.mention}. Requests require manual approval.")

    @setup_group.command(name="create")
    @commands.has_guild_permissions(manage_roles=True)
    async def create_panel(self, ctx, channel: discord.TextChannel):
        """Publish a persistent role request panel."""
        await channel.send(
            embed=card("Community roles", "Select the role you want to request."),
            view=self.panel,
        )
        await say(ctx, "Panel published.")

    @setup_group.command(name="delete")
    @commands.has_guild_permissions(manage_roles=True)
    async def delete_mapping(self, ctx, kind: str):
        """Disable one role request category."""
        need(kind in KINDS, "Unknown role category.")
        await self.db.set(ctx.guild.id, "role:" + kind, None)
        await say(ctx, "Category disabled.")

    @setup_group.command(name="reset")
    @commands.has_guild_permissions(manage_roles=True)
    async def reset_roles(self, ctx):
        """Clear role mappings and cancel pending requests."""
        if await confirmed(
            ctx, "Reset all role request settings and cancel pending requests?"
        ):
            async with self.db.transaction() as c:
                await c.execute(
                    "DELETE FROM settings WHERE g=? AND (k LIKE 'role:%' OR k='role_required')",
                    (ctx.guild.id,),
                )
                await c.execute(
                    "UPDATE role_requests SET state='cancelled' WHERE g=? AND state='pending'",
                    (ctx.guild.id,),
                )
            await say(ctx, "Role request settings reset.")

    @setup_group.command(name="list")
    @commands.has_guild_permissions(manage_roles=True)
    async def list_requests(self, ctx, number: int = 1):
        """List pending requests for review."""
        rows = await self.db.rows(
            "SELECT id,u,role FROM role_requests WHERE g=? AND state='pending' ORDER BY id",
            ctx.guild.id,
        )
        await page(
            ctx,
            "Pending role requests",
            [f"#{i} · <@{u}> → <@&{r}>" for i, u, r in rows],
            number,
            True,
        )

    async def request(self, member, kind):
        g = member.guild
        need(
            self.gate.allow((g.id, member.id), 15),
            "Please wait before requesting another role.",
        )
        async with self.role_lock:
            cfg = await self.db.get(g.id, "role:" + kind)
            need(cfg, "This category is unavailable.")
            role = g.get_role(cfg[0])
            required = await self.db.get(g.id, "role_required")
            need(
                not required or member.get_role(required),
                "You need the prerequisite role.",
            )
            need(
                safe_role(g, role) and role not in member.roles,
                "Role unavailable or already assigned.",
            )
            pending = await self.db.one(
                "SELECT id FROM role_requests WHERE g=? AND u=? AND role=? AND state='pending'",
                g.id,
                member.id,
                role.id,
            )
            need(not pending, "A request is already pending.")
            ident = await self.db.run(
                "INSERT INTO role_requests(g,u,role,state,created) VALUES(?,?,?,'pending',?)",
                g.id,
                member.id,
                role.id,
                int(time.time()),
            )
            if cfg[1]:
                await member.add_roles(
                    role, reason="Configured automatic community role"
                )
                await self.db.run(
                    "UPDATE role_requests SET state='approved' WHERE id=?", ident
                )
            log.info(
                "role_request guild=%s request=%s automatic=%s", g.id, ident, cfg[1]
            )
            return "Role assigned." if cfg[1] else f"Request #{ident} awaits review."

    @setup_group.command(name="review")
    @commands.has_guild_permissions(manage_roles=True)
    async def review(self, ctx, request_id: int, approve: bool):
        """Approve or reject a pending role request."""
        async with self.role_lock:
            r = await self.db.one(
                "SELECT * FROM role_requests WHERE g=? AND id=? AND state='pending'",
                ctx.guild.id,
                request_id,
            )
            need(r, "No pending request with that ID.")
            if approve:
                role = ctx.guild.get_role(r["role"])
                restrict_actor(ctx, role)
                member = ctx.guild.get_member(r["u"])
                cfgs = [await self.db.get(ctx.guild.id, "role:" + k) for k in KINDS]
                required = await self.db.get(ctx.guild.id, "role_required")
                need(
                    member
                    and any(v and v[0] == role.id for v in cfgs)
                    and (not required or member.get_role(required)),
                    "Role or requester no longer eligible.",
                )
                await member.add_roles(
                    role, reason=f"Request approved by {ctx.author.id}"
                )
            await self.db.run(
                "UPDATE role_requests SET state=? WHERE id=?",
                "approved" if approve else "rejected",
                request_id,
            )
        await say(ctx, "Review saved.")


async def setup(bot):
    await bot.add_cog(Community(bot))
