import asyncio
import time

import discord
from discord.ext import commands, tasks

from common import Cog, Gate, card, confirmed, ignored, log, need, say


def public_card(ident, body, color):
    embed = card(f"Community confession #{ident}", body)
    embed.color = color
    return embed


async def access(i):
    return (
        i.guild
        and not i.user.bot
        and not await ignored(
            i.client.db,
            i.guild.id,
            i.user.id,
            [r.id for r in i.user.roles],
            i.channel_id,
            "confess",
        )
    )


class Submission(discord.ui.Modal, title="Send a community confession"):
    body = discord.ui.TextInput(
        label="Message (avoid names and personal details)",
        style=discord.TextStyle.paragraph,
        min_length=3,
        max_length=1200,
    )

    async def on_submit(self, i):
        if not await access(i):
            return await i.response.send_message(
                "Submission unavailable here.", ephemeral=True
            )
        await i.response.defer(ephemeral=True)
        try:
            result = await i.client.get_cog("Confessions").submit(
                i.guild, i.user.id, self.body.value.strip()
            )
        except commands.BadArgument as e:
            result = str(e)
        except discord.HTTPException:
            result = (
                "Delivery failed. Ask a moderator to check the configured channels."
            )
        await i.followup.send(result, ephemeral=True)


class SubmitPanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Write privately",
        style=discord.ButtonStyle.primary,
        custom_id="aurora:confess:write",
    )
    async def write(self, i, button):
        if await access(i):
            await i.response.send_modal(Submission())
        else:
            await i.response.send_message(
                "Submission unavailable here.", ephemeral=True
            )


class Published(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Report to moderators", custom_id="aurora:confess:report")
    async def report(self, i, button):
        cog = i.client.get_cog("Confessions")
        if not cog.gate.allow((i.guild_id, i.user.id), 60):
            return await i.response.send_message(
                "Please wait before reporting again.", ephemeral=True
            )
        cfg = await cog.db.get(i.guild_id, "confession")
        room = cfg and i.guild.get_channel(cfg["review"])
        if not room or room.permissions_for(i.guild.default_role).view_channel:
            return await i.response.send_message(
                "Review channel unavailable. Contact a moderator.", ephemeral=True
            )
        async with cog.lock:
            existing = await cog.db.one(
                "SELECT review FROM reports WHERE g=? AND message=?",
                i.guild_id,
                i.message.id,
            )
            if not existing:
                notice = await room.send(
                    embed=card(
                        "Reported confession",
                        f"Review this public post: {i.message.jump_url}",
                    )
                )
                await cog.db.run(
                    "INSERT INTO reports VALUES(?,?,?)",
                    i.guild_id,
                    i.message.id,
                    notice.id,
                )
        await i.response.send_message("Flagged for staff review.", ephemeral=True)


class Review(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def decide(self, i, approve):
        if not i.user.guild_permissions.manage_messages:
            return await i.response.send_message(
                "Manage Messages is required.", ephemeral=True
            )
        cog = i.client.get_cog("Confessions")
        await i.response.defer(ephemeral=True)
        async with cog.lock:
            row = await cog.db.one(
                "SELECT * FROM confessions WHERE g=? AND message=? AND state='pending'",
                i.guild_id,
                i.message.id,
            )
            cfg = await cog.db.get(i.guild_id, "confession")
            if (
                not row
                or not cfg
                or i.channel_id != cfg["review"]
                or i.channel.permissions_for(i.guild.default_role).view_channel
            ):
                return await i.followup.send(
                    "This review is unavailable.", ephemeral=True
                )
            if approve:
                await cog.publish(i.guild, cfg, row["id"], row["body"])
            else:
                await cog.db.run(
                    "UPDATE confessions SET state='rejected',body='' WHERE id=?",
                    row["id"],
                )
            await i.message.edit(
                embed=card("Review closed", "Approved." if approve else "Rejected."),
                view=None,
            )
            log.info(
                "confession_review guild=%s id=%s actor=%s approve=%s",
                i.guild_id,
                row["id"],
                i.user.id,
                approve,
            )
        await i.followup.send("Review saved.", ephemeral=True)

    @discord.ui.button(
        label="Approve",
        custom_id="aurora:confess:approve",
        style=discord.ButtonStyle.success,
    )
    async def approve(self, i, button):
        await self.decide(i, True)

    @discord.ui.button(
        label="Reject",
        custom_id="aurora:confess:reject",
        style=discord.ButtonStyle.danger,
    )
    async def reject(self, i, button):
        await self.decide(i, False)


class Confessions(Cog):
    def __init__(self, bot):
        super().__init__(bot)
        self.lock = asyncio.Lock()
        self.gate = Gate()
        self.panel, self.review, self.published = SubmitPanel(), Review(), Published()
        for v in (self.panel, self.review, self.published):
            bot.add_view(v)
        self.expire.start()

    def cog_unload(self):
        self.expire.cancel()
        for v in (self.panel, self.review, self.published):
            v.stop()

    @tasks.loop(hours=1)
    async def expire(self):
        await self.bot.wait_until_ready()
        now = int(time.time())
        await self.db.run("DELETE FROM confession_limits WHERE expires<=?", now)
        await self.db.run("DELETE FROM confessions WHERE created<?", now - 30 * 86400)

    async def publish(self, g, cfg, ident, body):
        ch = g.get_channel(cfg["channel"])
        need(ch, "Confession destination unavailable.")
        # Reserve delivery before posting. Ambiguous HTTP outcomes need staff inspection.
        await self.db.run("UPDATE confessions SET state='publishing' WHERE id=?", ident)
        try:
            msg = await ch.send(
                embed=public_card(ident, body, cfg["color"]), view=self.published
            )
        except discord.Forbidden:
            await self.db.run(
                "UPDATE confessions SET state='pending' WHERE id=?", ident
            )
            raise
        await self.db.run(
            "UPDATE confessions SET state='published',body='',message=? WHERE id=?",
            msg.id,
            ident,
        )

    async def submit(self, g, uid, body):
        need(3 <= len(body) <= 1200, "Use 3–1200 characters.")
        cfg = await self.db.get(g.id, "confession")
        need(cfg, "Confessions are disabled.")
        review = g.get_channel(cfg["review"])
        need(
            review and not review.permissions_for(g.default_role).view_channel,
            "Private moderation channel unavailable.",
        )
        now = int(time.time())
        async with self.db.transaction() as c:
            old = await (
                await c.execute(
                    "SELECT expires FROM confession_limits WHERE g=? AND u=?",
                    (g.id, uid),
                )
            ).fetchone()
            need(not old or old[0] <= now, "One submission per five minutes.")
            await c.execute(
                "INSERT OR REPLACE INTO confession_limits VALUES(?,?,?)",
                (g.id, uid, now + 300),
            )
            ident = (
                await c.execute(
                    "INSERT INTO confessions(g,body,state,created) VALUES(?,?,'pending',?)",
                    (g.id, body, now),
                )
            ).lastrowid
        if cfg["approval"]:
            notice = await review.send(
                embed=card(f"Review confession #{ident}", body), view=self.review
            )
            await self.db.run(
                "UPDATE confessions SET message=? WHERE id=?", notice.id, ident
            )
            return "Submitted for private moderation."
        await self.publish(g, cfg, ident, body)
        return "Published without your name."

    @commands.hybrid_command()
    async def confess(self, ctx):
        """Open a private form. Never type the confession into a prefix message."""
        need(await self.db.get(ctx.guild.id, "confession"), "Confessions are disabled.")
        if ctx.interaction:
            await ctx.interaction.response.send_modal(Submission())
        else:
            await ctx.send(
                embed=card(
                    "Confessions",
                    "Use the button to submit privately. Your name is omitted from public posts. Discord processes the interaction.",
                ),
                view=self.panel,
            )

    @commands.hybrid_group(invoke_without_command=True)
    async def confession(self, ctx):
        """Configure public-facing anonymous submissions and private review."""
        await say(ctx, "Use confess to open a private form.")

    @confession.command(name="setup")
    @commands.has_guild_permissions(manage_guild=True)
    async def configure(
        self,
        ctx,
        channel: discord.TextChannel,
        review: discord.TextChannel,
        approval: bool = True,
        color: str = "7295EC",
    ):
        """Set publishing and private moderation channels, approval mode and color."""
        need(
            channel != review
            and not review.permissions_for(ctx.guild.default_role).view_channel,
            "Use a separate private staff review channel.",
        )
        for ch in [channel, review]:
            p = ch.permissions_for(ctx.guild.me)
            need(
                p.view_channel and p.send_messages and p.embed_links,
                "Bot needs view, send and embed access in both channels.",
            )
        try:
            tint = int(color.removeprefix("#"), 16)
        except ValueError:
            raise commands.BadArgument("Use a hex color.")
        need(0 <= tint <= 0xFFFFFF, "Invalid color.")
        await self.db.set(
            ctx.guild.id,
            "confession",
            {
                "channel": channel.id,
                "review": review.id,
                "approval": approval,
                "color": tint,
            },
        )
        await say(
            ctx,
            "Confessions configured. Public posts omit names. Discord and host access can affect privacy.",
        )

    @confession.command(name="panel")
    @commands.has_guild_permissions(manage_guild=True)
    async def panel_post(self, ctx, channel: discord.TextChannel):
        """Post a persistent private-submission button."""
        need(
            await self.db.get(ctx.guild.id, "confession"),
            "Configure confessions first.",
        )
        await channel.send(
            embed=card(
                "Community confessions",
                "Your name is omitted from public posts. Staff may review the text. Avoid identifying details.",
            ),
            view=self.panel,
        )
        await say(ctx, "Panel posted.")

    @confession.command(name="reset")
    @commands.has_guild_permissions(manage_guild=True)
    async def reset_confession(self, ctx):
        """Disable confessions and discard pending submission records."""
        if await confirmed(
            ctx, "Disable confessions and remove pending review records?"
        ):
            async with self.db.transaction() as c:
                await c.execute(
                    "DELETE FROM settings WHERE g=? AND k='confession'", (ctx.guild.id,)
                )
                await c.execute("DELETE FROM confessions WHERE g=?", (ctx.guild.id,))
            await say(ctx, "Submissions disabled.")


async def setup(bot):
    await bot.add_cog(Confessions(bot))
