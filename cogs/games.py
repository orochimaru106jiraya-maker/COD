import asyncio
import json
import random
import secrets
import time

import discord
from discord.ext import commands, tasks

from common import Cog, Gate, card, log, need, page, say


def draw(entries, count, previous=()):
    pool = sorted(set(entries) - set(previous))
    return random.SystemRandom().sample(pool, min(count, len(pool)))


class Entry(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Enter giveaway",
        custom_id="aurora:giveaway:enter",
        style=discord.ButtonStyle.primary,
    )
    async def enter(self, i, button):
        db = i.client.db
        row = await db.one("SELECT * FROM giveaways WHERE id=?", i.message.id)
        if not row or row["state"] != "open" or row["ends"] <= time.time():
            msg = "This giveaway has ended."
        elif row["role"] and not i.user.get_role(row["role"]):
            msg = "The required role is missing."
        else:
            async with db.transaction() as c:
                cur = await c.execute(
                    "INSERT OR IGNORE INTO entries SELECT id,? FROM giveaways WHERE id=? AND state='open' AND ends>?",
                    (i.user.id, i.message.id, int(time.time())),
                )
                msg = (
                    "Entry saved."
                    if cur.rowcount
                    else "Already entered or giveaway closed."
                )
        await i.response.send_message(msg, ephemeral=True)


class GiveawayForm(discord.ui.Modal, title="Create a giveaway"):
    prize = discord.ui.TextInput(label="Prize", max_length=400)
    minutes = discord.ui.TextInput(
        label="Duration in minutes (1–43200)", default="60", max_length=5
    )
    winners = discord.ui.TextInput(
        label="Winner count (1–20)", default="1", max_length=2
    )

    def __init__(self, cog, channel, role, title):
        super().__init__()
        self.cog = cog
        self.channel = channel
        self.role = role
        self.heading = title

    async def on_submit(self, i):
        if not i.user.guild_permissions.manage_guild:
            return await i.response.send_message(
                "Manage Server is required.", ephemeral=True
            )
        try:
            minutes = int(self.minutes.value)
            winners = int(self.winners.value)
            need(
                1 <= minutes <= 43200 and 1 <= winners <= 20,
                "Use valid duration and winner limits.",
            )
        except (ValueError, commands.BadArgument):
            return await i.response.send_message(
                "Enter 1–43200 minutes and 1–20 winners.", ephemeral=True
            )
        await i.response.defer(ephemeral=True)
        msg = await self.cog.open_draw(
            i.guild.id,
            i.user.id,
            self.channel,
            self.prize.value,
            self.role,
            self.heading,
            minutes,
            winners,
        )
        await i.followup.send(f"Giveaway opened: {msg.jump_url}", ephemeral=True)


class Games(Cog):
    def __init__(self, bot):
        super().__init__(bot)
        self.lock = asyncio.Lock()
        self.guesses = Gate()
        self.view = Entry()
        bot.add_view(self.view)
        self.endings.start()

    def cog_unload(self):
        self.view.stop()
        self.endings.cancel()

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def gstart(
        self,
        ctx,
        minutes: commands.Range[int, 1, 43200] = 60,
        winners: commands.Range[int, 1, 20] = 1,
        channel: discord.TextChannel = None,
        prize: str = "",
        role: discord.Role = None,
        title: str = "Giveaway",
    ):
        """Start a timed prize draw with an optional eligibility role."""
        channel = channel or ctx.channel
        need(
            channel.permissions_for(ctx.author).send_messages,
            "You need permission to post in the giveaway channel.",
        )
        if not prize and ctx.interaction:
            return await ctx.interaction.response.send_modal(
                GiveawayForm(self, channel, role, title)
            )
        need(
            prize,
            "Use /gstart for the creation form or supply minutes, winners, channel and prize.",
        )
        await ctx.defer()
        msg = await self.open_draw(
            ctx.guild.id, ctx.author.id, channel, prize, role, title, minutes, winners
        )
        await say(ctx, f"Giveaway opened: {msg.jump_url}")

    async def open_draw(
        self, guild_id, host_id, channel, prize, role, title, minutes, winners
    ):
        need(
            0 < len(prize) <= 400 and 0 < len(title) <= 120,
            "Use a short title and prize.",
        )
        ends = int(time.time()) + 60 * minutes
        msg = await channel.send(
            embed=card(
                title,
                f"{prize}\nHost: <@{host_id}> · Winners: {winners}\nEnds <t:{ends}:R> · Eligibility: {role.mention if role else 'Everyone'}",
            )
        )
        await self.db.run(
            "INSERT INTO giveaways(id,g,ch,host,prize,ends,n,role) VALUES(?,?,?,?,?,?,?,?)",
            msg.id,
            guild_id,
            channel.id,
            host_id,
            prize,
            ends,
            winners,
            role.id if role else None,
        )
        await msg.edit(view=self.view)
        return msg

    async def finish(self, guild, ident, reroll=False):
        async with self.lock:
            row = await self.db.one(
                "SELECT * FROM giveaways WHERE id=? AND g=?", ident, guild.id
            )
            need(row, "Unknown giveaway in this server.")
            state = row["state"]
            if reroll:
                need(state == "closed", "End the giveaway before rerolling.")
            else:
                need(state != "closed", "This giveaway has ended.")
            winners = json.loads(row["winners"])
            if state != "publishing":
                if not reroll:
                    await self.db.run(
                        "UPDATE giveaways SET state='drawing' WHERE id=?", ident
                    )
                entries = await self.db.rows("SELECT u FROM entries WHERE id=?", ident)
                eligible = []
                for (uid,) in entries:
                    member = guild.get_member(uid)
                    if (
                        member
                        and not member.bot
                        and (not row["role"] or member.get_role(row["role"]))
                    ):
                        eligible.append(uid)
                winners = draw(eligible, row["n"], winners if reroll else ())
                if reroll:
                    need(winners, "No other eligible entrants.")
                await self.db.run(
                    "UPDATE giveaways SET state='publishing',winners=? WHERE id=?",
                    json.dumps(winners),
                    ident,
                )
            channel = guild.get_channel(row["ch"])
            if channel is None:
                raise commands.BadArgument("Giveaway channel is unavailable.")
            await channel.get_partial_message(ident).edit(
                embed=card(
                    "Giveaway ended",
                    row["prize"]
                    + "\nWinners: "
                    + (", ".join(f"<@{u}>" for u in winners) or "No eligible entrants"),
                ),
                view=None,
            )
            await self.db.run("UPDATE giveaways SET state='closed' WHERE id=?", ident)
            log.info(
                "giveaway_closed guild=%s id=%s winners=%s",
                guild.id,
                ident,
                len(winners),
            )

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def gend(self, ctx, message_id: str):
        """End a giveaway by its message ID."""
        need(message_id.isdecimal(), "Enter a message ID.")
        await ctx.defer()
        await self.finish(ctx.guild, int(message_id))
        await say(ctx, "Giveaway ended.")

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def greroll(self, ctx, message_id: str):
        """Draw new winners from remaining eligible entrants."""
        need(message_id.isdecimal(), "Enter a message ID.")
        await ctx.defer()
        await self.finish(ctx.guild, int(message_id), True)
        await say(ctx, "New draw published.")

    @tasks.loop(seconds=30)
    async def endings(self):
        await self.bot.wait_until_ready()
        for row in await self.db.rows(
            "SELECT id,g FROM giveaways WHERE (ends<=? AND state='open') OR state IN ('drawing','publishing')",
            int(time.time()),
        ):
            guild = self.bot.get_guild(row["g"])
            if guild and not guild.unavailable:
                try:
                    await self.finish(guild, row["id"])
                except (discord.HTTPException, commands.CommandError) as e:
                    log.warning(
                        "giveaway_pending id=%s error=%s", row["id"], type(e).__name__
                    )

    @commands.hybrid_group(fallback="about", invoke_without_command=True)
    async def gtn(self, ctx):
        """Guess the number by posting an integer in the game channel."""
        await say(
            ctx,
            "Use gtn start, status, hint, stop or leaderboard. Post an integer to guess.",
        )

    @gtn.command()
    @commands.has_guild_permissions(manage_messages=True)
    async def start(
        self, ctx, low: int = 1, high: int = 100, hints: commands.Range[int, 0, 10] = 3
    ):
        """Start a number game in this channel."""
        need(
            -1000000 <= low < high <= 1000000,
            "Choose an increasing range within ±1,000,000.",
        )
        async with self.db.transaction() as c:
            cur = await c.execute(
                "INSERT OR IGNORE INTO games VALUES(?,?,?,?,?,?)",
                (
                    ctx.guild.id,
                    ctx.channel.id,
                    low,
                    high,
                    low + secrets.randbelow(high - low + 1),
                    hints,
                ),
            )
        need(cur.rowcount, "A game is already running.")
        await say(ctx, f"Guess an integer from {low} to {high}.")

    @gtn.command()
    @commands.has_guild_permissions(manage_messages=True)
    async def stop(self, ctx):
        """Stop this channel's game."""
        await self.db.run(
            "DELETE FROM games WHERE g=? AND ch=?", ctx.guild.id, ctx.channel.id
        )
        await say(ctx, "Game closed.")

    @gtn.command()
    async def status(self, ctx):
        """Show the current range and hints remaining."""
        row = await self.db.one(
            "SELECT * FROM games WHERE g=? AND ch=?", ctx.guild.id, ctx.channel.id
        )
        await say(
            ctx,
            f"Range {row['low']}–{row['high']}, {row['hints']} hints left."
            if row
            else "No active game.",
        )

    @gtn.command()
    async def hint(self, ctx):
        """Consume one hint and narrow the range."""
        async with self.db.transaction() as c:
            row = await (
                await c.execute(
                    "SELECT * FROM games WHERE g=? AND ch=?",
                    (ctx.guild.id, ctx.channel.id),
                )
            ).fetchone()
            need(row and row["hints"] > 0, "No hints available.")
            mid = (row["low"] + row["high"]) // 2
            low, high = (
                (row["low"], mid) if row["answer"] <= mid else (mid + 1, row["high"])
            )
            await c.execute(
                "UPDATE games SET low=?,high=?,hints=hints-1 WHERE ch=?",
                (low, high, ctx.channel.id),
            )
        await say(ctx, f"Remaining range: {low}–{high}.")

    @gtn.command(name="leaderboard")
    async def leaders(self, ctx, number: int = 1):
        """List number-game wins."""
        rows = await self.db.rows(
            "SELECT u,n FROM wins WHERE g=? ORDER BY n DESC,u", ctx.guild.id
        )
        await page(ctx, "Guess the number", [f"<@{u}> · {n}" for u, n in rows], number)

    @commands.Cog.listener()
    async def on_message(self, m):
        if (
            not m.guild
            or m.author.bot
            or len(m.content) > 9
            or not m.content.lstrip("-").isascii()
            or not m.content.removeprefix("-").isdigit()
        ):
            return
        if not self.guesses.allow((m.channel.id, m.author.id), 2):
            return
        guess = int(m.content)
        async with self.db.transaction() as c:
            row = await (
                await c.execute("SELECT * FROM games WHERE ch=?", (m.channel.id,))
            ).fetchone()
            if not row or not row["low"] <= guess <= row["high"]:
                return
            if guess == row["answer"]:
                await c.execute("DELETE FROM games WHERE ch=?", (m.channel.id,))
                await c.execute(
                    "INSERT INTO wins VALUES(?,?,1) ON CONFLICT(g,u) DO UPDATE SET n=n+1",
                    (m.guild.id, m.author.id),
                )
                msg = f"{m.author.display_name} guessed the number!"
            else:
                msg = "Try higher." if guess < row["answer"] else "Try lower."
        await m.channel.send(embed=card("Guess the number", msg))


async def setup(bot):
    await bot.add_cog(Games(bot))
