import asyncio
import time
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import discord
from discord.ext import commands, tasks

from common import Cog, Gate, card, cog_method, confirmed, log, need, page, say


def boundary(period, zone, now=None):
    local = (now or datetime.now(UTC)).astimezone(ZoneInfo(zone))
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "weekly":
        start -= timedelta(days=start.weekday())
    elif period == "monthly":
        start = start.replace(day=1)
    elif period == "alltime":
        return ""
    return start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M")


def ranking(group, name, metric, period, by_channel=False):
    async def invoke(self, ctx, number: int = 1):
        rows = await self.ranks(ctx.guild, metric, period, by_channel)
        await page(ctx, name, rows, number)

    cog_method("Activity.rank_" + name)(invoke)
    return group.command(
        name=name,
        description=f"Rank {'channels' if by_channel else 'members'} by {period} {metric}.",
    )(invoke)


class Activity(Cog):
    def __init__(self, bot):
        super().__init__(bot)
        self.spam = Gate()
        self.active = {}
        self.lock = asyncio.Lock()
        self.tick.start()

    def cog_unload(self):
        self.tick.cancel()

    async def excluded(self, g, m, ch):
        blocked = set(await self.db.get(g.id, "score_ignore", []))
        return bool({m.id, ch.id, *[r.id for r in m.roles]} & blocked)

    async def add_score(self, g, u, ch, msg, seconds, stamp=None):
        stamp = (stamp or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M")
        await self.db.run(
            "INSERT INTO activity VALUES(?,?,?,?,?,?) ON CONFLICT(g,day,ch,u) DO UPDATE SET msg=msg+excluded.msg,voice=voice+excluded.voice",
            g,
            stamp,
            ch,
            u,
            msg,
            seconds,
        )

    @commands.Cog.listener()
    async def on_message(self, m):
        if (
            m.guild
            and not m.author.bot
            and self.spam.allow((m.guild.id, m.author.id), 30)
            and not await self.excluded(m.guild, m.author, m.channel)
        ):
            await self.add_score(m.guild.id, m.author.id, m.channel.id, 1, 0)

    async def sample(self, m, state, settings, now):
        key = (m.guild.id, m.id)
        prev = self.active.pop(key, None)
        if prev:
            old_ch, last = prev
            seconds = int(now - last)
            if 0 < seconds <= 120:
                await self.add_score(m.guild.id, m.id, old_ch, 0, seconds)
        if (
            state
            and state.channel
            and not m.bot
            and not (settings.get("afk", True) and state.channel == m.guild.afk_channel)
            and not (settings.get("deaf", True) and (state.self_deaf or state.deaf))
            and not await self.excluded(m.guild, m, state.channel)
        ):
            self.active[key] = (state.channel.id, now)

    @commands.Cog.listener()
    async def on_voice_state_update(self, m, b, a):
        if not m.bot:
            async with self.lock:
                await self.sample(
                    m,
                    a,
                    await self.db.get(m.guild.id, "score_cfg", {}),
                    time.monotonic(),
                )

    @commands.Cog.listener()
    async def on_disconnect(self):
        async with self.lock:
            self.active.clear()

    @tasks.loop(seconds=60)
    async def tick(self):
        await self.bot.wait_until_ready()
        for g in self.bot.guilds:
            if g.unavailable:
                continue
            cfg = await self.db.get(g.id, "score_cfg", {})
            async with self.lock:
                now = time.monotonic()
                for ch in (*g.voice_channels, *g.stage_channels):
                    for m in ch.members:
                        if not m.bot:
                            await self.sample(m, m.voice, cfg, now)
            try:
                await self.publish(g, cfg)
            except discord.HTTPException as e:
                log.warning(
                    "score_publish_failed guild=%s error=%s", g.id, type(e).__name__
                )

    async def ranks(self, g, metric, period, by_channel=False):
        need(metric in ("msg", "voice"), "Unknown metric.")
        cfg = await self.db.get(g.id, "score_cfg", {})
        since = boundary(period, cfg.get("zone", self.bot.timezone.key))
        field = "ch" if by_channel else "u"
        rows = await self.db.rows(
            f"SELECT {field},SUM({metric}) AS total FROM activity WHERE g=? AND day>=? GROUP BY {field} HAVING total>0 ORDER BY total DESC,{field}",
            g.id,
            since,
        )
        return [
            f"{idx}. <{'#' if by_channel else '@'}{ident}> · {total}{' s' if metric == 'voice' else ' messages'}"
            for idx, (ident, total) in enumerate(rows, 1)
        ]

    async def publish(self, g, cfg):
        now = int(time.time())
        live = await self.db.get(g.id, "live_cfg")
        if (
            live
            and (ch := g.get_channel(live["channel"]))
            and now - live.get("updated", 0) >= 60 * live["minutes"]
        ):
            embed = card(
                "Live message leaderboard",
                "\n".join((await self.ranks(g, "msg", "alltime"))[:10])
                or "No activity yet.",
            )
            try:
                if not live.get("message"):
                    raise LookupError
                await ch.get_partial_message(live["message"]).edit(embed=embed)
            except (LookupError, discord.NotFound):
                live["message"] = (await ch.send(embed=embed)).id
            live["updated"] = now
            await self.db.set(g.id, "live_cfg", live)
        today = boundary("daily", cfg.get("zone", self.bot.timezone.key))
        if (
            cfg.get("announce")
            and (ch := g.get_channel(cfg["announce"]))
            and await self.db.get(g.id, "last_board") != today
        ):
            await ch.send(
                embed=card(
                    "Weekly message leaderboard",
                    "\n".join((await self.ranks(g, "msg", "weekly"))[:10])
                    or "No activity yet.",
                )
            )
            await self.db.set(g.id, "last_board", today)

    @commands.hybrid_group(invoke_without_command=True)
    async def leaderboard(self, ctx):
        """Show the all-time message ranking."""
        await page(ctx, "Messages", await self.ranks(ctx.guild, "msg", "alltime"))

    for period in ("daily", "weekly", "monthly", "alltime"):
        for suffix, metric in (("voice", "voice"), ("messages", "msg")):
            name = period + suffix
            locals()[name] = ranking(leaderboard, name, metric, period)
    for name, metric, period, channels in [
        ("vc", "voice", "alltime", False),
        ("channel", "msg", "alltime", True),
        ("cdm", "msg", "daily", True),
        ("cwm", "msg", "weekly", True),
        ("cm", "msg", "monthly", True),
    ]:
        locals()[name] = ranking(leaderboard, name, metric, period, channels)

    @leaderboard.command()
    async def stats(self, ctx, member: discord.Member = None):
        """Show all-time messages and eligible voice seconds."""
        member = member or ctx.author
        m, v = await self.db.one(
            "SELECT COALESCE(SUM(msg),0),COALESCE(SUM(voice),0) FROM activity WHERE g=? AND u=?",
            ctx.guild.id,
            member.id,
        )
        await say(ctx, f"{m} messages · {v} voice seconds", member.display_name)

    @leaderboard.command()
    @commands.cooldown(1, 30, commands.BucketType.guild)
    async def invites(self, ctx, number: int = 1):
        """Rank uses of currently visible invitations by creator."""
        totals = {}
        for invite in await ctx.guild.invites():
            if invite.inviter:
                totals[invite.inviter.id] = totals.get(invite.inviter.id, 0) + (
                    invite.uses or 0
                )
        await page(
            ctx,
            "Active invite uses",
            [f"<@{u}> · {n}" for u, n in sorted(totals.items(), key=lambda p: -p[1])],
            number,
        )

    @leaderboard.command()
    async def invited(self, ctx, member: discord.Member = None, number: int = 1):
        """List manually verified invite relationships."""
        rows = await self.db.rows(
            "SELECT u FROM invitations WHERE g=? AND inviter=? ORDER BY u",
            ctx.guild.id,
            (member or ctx.author).id,
        )
        await page(ctx, "Verified invitees", [f"<@{u}>" for (u,) in rows], number)

    @leaderboard.command()
    async def inviter(self, ctx, member: discord.Member = None):
        """Look up a verified inviter."""
        row = await self.db.one(
            "SELECT inviter FROM invitations WHERE g=? AND u=?",
            ctx.guild.id,
            (member or ctx.author).id,
        )
        await say(
            ctx,
            f"<@{row[0]}>"
            if row
            else "No verified attribution. Discord omits the invite code on member joins.",
        )

    @commands.hybrid_group(invoke_without_command=True)
    @commands.has_guild_permissions(manage_guild=True)
    async def scores(self, ctx):
        """Configure activity scoring and announcements."""
        await say(ctx, "Use help scores for administration.")

    @scores.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def attribute(self, ctx, member: discord.Member, inviter: discord.Member):
        """Record a moderator-verified invite attribution."""
        need(
            member != inviter and not member.bot and not inviter.bot,
            "Choose two different human members.",
        )
        await self.db.run(
            "INSERT OR REPLACE INTO invitations VALUES(?,?,?)",
            ctx.guild.id,
            member.id,
            inviter.id,
        )
        await say(ctx, "Attribution recorded.")

    @scores.command(name="setup")
    @commands.has_guild_permissions(manage_guild=True)
    async def score_setup(
        self,
        ctx,
        channel: discord.TextChannel,
        timezone: str = "Asia/Kolkata",
        exclude_afk: bool = True,
        exclude_deaf: bool = True,
    ):
        """Set daily report channel, reporting timezone and voice filters."""
        try:
            ZoneInfo(timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise commands.BadArgument("Use an IANA timezone.")
        await self.db.set(
            ctx.guild.id,
            "score_cfg",
            {
                "announce": channel.id,
                "zone": timezone,
                "afk": exclude_afk,
                "deaf": exclude_deaf,
            },
        )
        await say(ctx, "Score settings saved.")

    @scores.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def testannouncement(self, ctx):
        """Send a ranking to the configured announcement channel."""
        cfg = await self.db.get(ctx.guild.id, "score_cfg", {})
        ch = ctx.guild.get_channel(cfg.get("announce", 0))
        need(ch, "Configure an announcement channel first.")
        await ch.send(
            embed=card(
                "Weekly message leaderboard",
                "\n".join((await self.ranks(ctx.guild, "msg", "weekly"))[:10])
                or "No entries.",
            )
        )
        await say(ctx, "Announcement sent.")

    async def ignore_change(self, ctx, ident, add):
        need(
            ident.isdecimal() and len(ident) <= 20,
            "Enter a member, role or channel ID.",
        )
        ids = set(await self.db.get(ctx.guild.id, "score_ignore", []))
        (ids.add if add else ids.discard)(int(ident))
        await self.db.set(ctx.guild.id, "score_ignore", sorted(ids))
        await say(ctx, "Activity exclusions updated.")

    @scores.command(name="ignore")
    @commands.has_guild_permissions(manage_guild=True)
    async def score_ignore(self, ctx, target_id: str):
        """Exclude a member, role or channel from future scoring."""
        await self.ignore_change(ctx, target_id, True)

    @scores.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def unignore(self, ctx, target_id: str):
        """Resume scoring for a member, role or channel."""
        await self.ignore_change(ctx, target_id, False)

    @scores.command()
    @commands.has_guild_permissions(manage_guild=True)
    async def ignored(self, ctx, number: int = 1):
        """List activity exclusions."""
        await page(
            ctx,
            "Ignored IDs",
            await self.db.get(ctx.guild.id, "score_ignore", []),
            number,
        )

    @scores.command(name="add")
    @commands.has_guild_permissions(manage_guild=True)
    async def score_add(
        self,
        ctx,
        member: discord.Member,
        messages: commands.Range[int, 0, 100000],
        voice_seconds: commands.Range[int, 0, 100000],
    ):
        """Credit manual activity to a member in this channel."""
        await self.add_score(
            ctx.guild.id, member.id, ctx.channel.id, messages, voice_seconds
        )
        await say(ctx, "Adjustment recorded.")

    @scores.command(name="remove")
    @commands.has_guild_permissions(manage_guild=True)
    async def score_remove(
        self,
        ctx,
        member: discord.Member,
        messages: commands.Range[int, 0, 100000],
        voice_seconds: commands.Range[int, 0, 100000],
    ):
        """Debit manual activity in the current reporting period."""
        await self.add_score(
            ctx.guild.id, member.id, ctx.channel.id, -messages, -voice_seconds
        )
        await say(ctx, "Adjustment recorded.")

    @scores.command(name="reset")
    @commands.has_guild_permissions(manage_guild=True)
    async def reset_scores(self, ctx):
        """Clear this server's message and voice scores after confirmation."""
        if await confirmed(ctx, "Clear this server's message and voice scores?"):
            await self.db.run("DELETE FROM activity WHERE g=?", ctx.guild.id)
            await say(ctx, "Scores cleared.")

    @scores.command()
    async def info(self, ctx):
        """Show scoring rules and reporting timezone."""
        cfg = await self.db.get(ctx.guild.id, "score_cfg", {})
        await say(
            ctx,
            f"Messages score once per member per 30 seconds. Timezone: {cfg.get('zone', self.bot.timezone.key)}. Exclude AFK: {cfg.get('afk', True)}. Exclude deafened: {cfg.get('deaf', True)}.",
        )

    @commands.hybrid_group(invoke_without_command=True, fallback="show")
    async def liveleaderboard(self, ctx):
        """Show live leaderboard configuration."""
        await self.live_info(ctx)

    async def live_info(self, ctx):
        cfg = await self.db.get(ctx.guild.id, "live_cfg")
        await say(
            ctx,
            f"<#{cfg['channel']}> every {cfg['minutes']} minutes."
            if cfg
            else "Live updates are disabled.",
        )

    @liveleaderboard.command(name="config")
    async def live_config(self, ctx):
        """Inspect the live board destination and refresh interval."""
        await self.live_info(ctx)

    @liveleaderboard.command(name="setup")
    @commands.has_guild_permissions(manage_guild=True)
    async def live_setup(
        self,
        ctx,
        channel: discord.TextChannel,
        minutes: commands.Range[int, 1, 1440] = 5,
    ):
        """Publish a periodically refreshed leaderboard."""
        await self.db.set(
            ctx.guild.id, "live_cfg", {"channel": channel.id, "minutes": minutes}
        )
        await say(ctx, "Live board scheduled.")

    @liveleaderboard.command(name="channel")
    @commands.has_guild_permissions(manage_guild=True)
    async def live_channel(self, ctx, channel: discord.TextChannel):
        """Move future live updates to another channel."""
        cfg = await self.db.get(ctx.guild.id, "live_cfg", {})
        await self.db.set(
            ctx.guild.id,
            "live_cfg",
            {"channel": channel.id, "minutes": cfg.get("minutes", 5)},
        )
        await say(ctx, "Live board destination updated.")

    @liveleaderboard.command(name="reset")
    @commands.has_guild_permissions(manage_guild=True)
    async def live_reset(self, ctx):
        """Disable scheduled live updates."""
        await self.db.set(ctx.guild.id, "live_cfg", None)
        await say(ctx, "Live updates disabled.")


async def setup(bot):
    cog = Activity(bot)
    await bot.add_cog(cog)
    # Discord limits each slash group to 25 options. Prefix administration retains the requested names.
    for sub in cog.scores.commands:
        if sub.name != "attribute":
            alias = commands.HybridCommand(
                sub.callback,
                with_app_command=False,
                name=sub.name,
                help=sub.help,
                checks=list(sub.checks),
            )
            alias.cog = cog
            cog.leaderboard.add_command(alias)
