import asyncio

import discord
from discord.ext import commands

from cogs.community import restrict_actor, safe_role
from common import Cog, Gate, card, cog_method, confirmed, need, page, say


async def record_count(db, g, user, value, reset):
    async with db.transaction() as c:
        await c.execute("INSERT OR IGNORE INTO counts(g) VALUES(?)", (g,))
        n, last, best = await (
            await c.execute("SELECT n,last,best FROM counts WHERE g=?", (g,))
        ).fetchone()
        if user == last or value != n + 1:
            if reset:
                await c.execute("UPDATE counts SET n=0,last=0 WHERE g=?", (g,))
            return False, 1 if reset else n + 1
        await c.execute(
            "UPDATE counts SET n=?,last=?,best=? WHERE g=?",
            (value, user, max(value, best), g),
        )
        await c.execute(
            "INSERT INTO counters VALUES(?,?,1) ON CONFLICT(g,u) DO UPDATE SET n=n+1",
            (g, user),
        )
        return True, value + 1


def ignore_group(parent, kind):
    @cog_method("Utility.ignore_" + kind)
    async def root(self, ctx):
        await say(ctx, "Use add, remove or show.")

    group = parent.group(
        name=kind, invoke_without_command=True, description=f"Manage {kind} rules."
    )(root)

    def change(adding):
        @cog_method("Utility.ignore_" + kind + ("_add" if adding else "_remove"))
        async def invoke(self, ctx, *, target: str):
            target = target.strip().lower()
            if kind == "command":
                cmd = self.bot.get_command(target)
                need(cmd, "Use a registered prefix command name.")
                target = cmd.qualified_name
            else:
                need(
                    target.isdecimal() and 0 < int(target) < 2**64,
                    "Enter a Discord ID.",
                )
            if adding:
                await self.db.run(
                    "INSERT OR IGNORE INTO ignores VALUES(?,?,?)",
                    ctx.guild.id,
                    kind,
                    target,
                )
            else:
                await self.db.run(
                    "DELETE FROM ignores WHERE g=? AND kind=? AND target=?",
                    ctx.guild.id,
                    kind,
                    target,
                )
            await say(ctx, "Ignore settings updated.")

        return invoke

    for op in ("add", "remove"):
        group.command(name=op, description=f"{op.title()} a {kind} rule.")(
            commands.has_guild_permissions(administrator=True)(change(op == "add"))
        )

    @group.command(name="show")
    @commands.has_guild_permissions(administrator=True)
    @cog_method("Utility.ignore_" + kind + "_show")
    async def show(self, ctx, number: int = 1):
        """Show stored ignore rules for this category."""
        rows = await self.db.rows(
            "SELECT target FROM ignores WHERE g=? AND kind=? ORDER BY target",
            ctx.guild.id,
            kind,
        )
        await page(ctx, "Ignore · " + kind, [r[0] for r in rows], number, True)

    return group


class Utility(Cog):
    def __init__(self, bot):
        super().__init__(bot)
        self.gate = Gate()
        self.archive_lock = asyncio.Lock()

    @commands.hybrid_group(invoke_without_command=True)
    async def counting(self, ctx):
        """Play sequential counting in a configured channel."""
        await self.count_info(ctx)

    async def count_info(self, ctx):
        ch = await self.db.get(ctx.guild.id, "count_ch")
        enabled = await self.db.get(ctx.guild.id, "count_on", False)
        reset = await self.db.get(ctx.guild.id, "count_reset", False)
        await say(
            ctx,
            f"Channel: {('<#' + str(ch) + '>') if ch else 'unset'} · enabled: {enabled} · reset on error: {reset}",
        )

    @counting.command(name="config")
    @commands.has_guild_permissions(manage_guild=True)
    async def count_config(
        self,
        ctx,
        reset_on_error: bool = False,
        milestone: commands.Range[int, 1, 1000000] = 100,
        reward: discord.Role = None,
    ):
        """Set wrong-number handling and milestone celebrations."""
        if reward:
            need(
                ctx.author.guild_permissions.manage_roles,
                "Manage Roles is required for milestone role rewards.",
            )
            restrict_actor(ctx, reward)
        await self.db.set(ctx.guild.id, "count_reward", reward.id if reward else None)
        await self.db.set(ctx.guild.id, "count_reset", reset_on_error)
        await self.db.set(ctx.guild.id, "count_step", milestone)
        await say(ctx, "Counting rules saved.")

    @counting.command(name="channel")
    @commands.has_guild_permissions(manage_guild=True)
    async def count_channel(self, ctx, channel: discord.TextChannel):
        """Choose the counting channel."""
        await self.db.set(ctx.guild.id, "count_ch", channel.id)
        await say(ctx, "Counting channel set.")

    @counting.command(name="enable")
    @commands.has_guild_permissions(manage_guild=True)
    async def count_enable(self, ctx):
        """Enable counting in the selected channel."""
        need(
            await self.db.get(ctx.guild.id, "count_ch"), "Set a counting channel first."
        )
        await self.db.set(ctx.guild.id, "count_on", True)
        await say(ctx, "Counting enabled.")

    @counting.command(name="disable")
    @commands.has_guild_permissions(manage_guild=True)
    async def count_disable(self, ctx):
        """Pause counting without losing progress."""
        await self.db.set(ctx.guild.id, "count_on", False)
        await say(ctx, "Counting paused.")

    @counting.command(name="reset")
    @commands.has_guild_permissions(manage_guild=True)
    async def count_restart(self, ctx):
        """Reset the current streak and retain lifetime scores."""
        if await confirmed(ctx, "Reset the current count to zero?"):
            await self.db.run("UPDATE counts SET n=0,last=0 WHERE g=?", ctx.guild.id)
            await say(ctx, "Current streak reset.")

    @counting.command(name="leaderboard")
    async def count_ranks(self, ctx, number: int = 1):
        """Show this server's top counters."""
        rows = await self.db.rows(
            "SELECT u,n FROM counters WHERE g=? ORDER BY n DESC,u", ctx.guild.id
        )
        await page(ctx, "Counters", [f"<@{u}> · {n}" for u, n in rows], number)

    @counting.command(name="global")
    async def global_counts(self, ctx, number: int = 1):
        """Rank global contributions without publishing member identities."""
        rows = await self.db.rows(
            "SELECT SUM(n) FROM counters GROUP BY u ORDER BY SUM(n) DESC"
        )
        await page(
            ctx,
            "Global counting scores",
            [f"#{i} · {r[0]} contributions" for i, r in enumerate(rows, 1)],
            number,
        )

    @counting.command(name="stats")
    async def count_stats(self, ctx):
        """Show the current and best streak."""
        row = await self.db.one("SELECT n,best FROM counts WHERE g=?", ctx.guild.id)
        n, b = row or (0, 0)
        await say(ctx, f"Current: {n} · Best: {b}")

    @counting.command()
    async def achievements(self, ctx):
        """Show earned contribution milestones."""
        r = await self.db.one(
            "SELECT n FROM counters WHERE g=? AND u=?", ctx.guild.id, ctx.author.id
        )
        n = r[0] if r else 0
        await say(
            ctx,
            f"{n} correct counts · earned milestones: "
            + (
                ", ".join(str(i) for i in (1, 10, 50, 100, 500, 1000) if n >= i)
                or "none"
            ),
        )

    @counting.command(name="info")
    async def counting_info(self, ctx):
        """Show active counting settings."""
        await self.count_info(ctx)

    @commands.Cog.listener()
    async def on_message(self, m):
        if (
            not m.guild
            or m.author.bot
            or not m.content.isascii()
            or not m.content.isdecimal()
            or len(m.content) > 12
        ):
            return
        if (
            m.channel.id != await self.db.get(m.guild.id, "count_ch")
            or not await self.db.get(m.guild.id, "count_on")
            or not self.gate.allow((m.channel.id, m.author.id), 2)
        ):
            return
        n = int(m.content)
        ok, next_number = await record_count(
            self.db,
            m.guild.id,
            m.author.id,
            n,
            await self.db.get(m.guild.id, "count_reset", False),
        )
        if not ok:
            await m.channel.send(
                embed=card(
                    "Counting", f"Take turns and count in order. Next: {next_number}."
                )
            )
        elif n % await self.db.get(m.guild.id, "count_step", 100) == 0:
            await m.channel.send(
                embed=card("Counting milestone", f"The server reached {n}!")
            )
            rid = await self.db.get(m.guild.id, "count_reward")
            reward = m.guild.get_role(rid) if rid else None
            if safe_role(m.guild, reward) and reward not in m.author.roles:
                await m.author.add_roles(reward, reason=f"Counting milestone {n}")

    @commands.hybrid_group(invoke_without_command=True)
    @commands.has_guild_permissions(administrator=True)
    async def ignore(self, ctx):
        """Manage command, channel, user and bypass rules."""
        await say(
            ctx,
            "Choose command, channel, user or bypass. Bypass accepts user and role IDs.",
        )

    for kind in ("command", "channel", "user", "bypass"):
        group = ignore_group(ignore, kind)
        locals()["ignore_" + kind] = group
        for sub in group.commands:
            locals()["ignore_" + kind + "_" + sub.name] = sub
    del group, sub

    @commands.hybrid_group(invoke_without_command=True)
    async def todo(self, ctx):
        """Manage your personal task list privately."""
        await self.list_tasks(ctx, 1)

    async def list_tasks(self, ctx, number):
        rows = await self.db.rows(
            "SELECT id,task FROM tasks WHERE u=? ORDER BY id", ctx.author.id
        )
        await page(
            ctx, "Your tasks", [f"#{i} · {task}" for i, task in rows], number, True
        )

    @todo.command(name="list")
    async def todo_list(self, ctx, number: int = 1):
        """List your tasks by page."""
        await self.list_tasks(ctx, number)

    @todo.command(name="add")
    async def todo_add(self, ctx, *, task: str):
        """Add a personal task. Use slash input for privacy."""
        need(0 < len(task.strip()) <= 300, "Enter 1–300 characters.")
        i = await self.db.run(
            "INSERT INTO tasks(u,task) VALUES(?,?)", ctx.author.id, task.strip()
        )
        await say(ctx, f"Task #{i} saved.", private=True)

    @todo.command(name="remove")
    async def todo_remove(self, ctx, ident: int):
        """Finish and remove one of your tasks."""
        async with self.db.transaction() as c:
            cur = await c.execute(
                "DELETE FROM tasks WHERE id=? AND u=?", (ident, ctx.author.id)
            )
        need(cur.rowcount, "Task not found.")
        await say(ctx, "Task removed.", private=True)

    @todo.command(name="clear")
    async def todo_clear(self, ctx):
        """Clear your personal task list after confirmation."""
        if await confirmed(ctx, "Clear your personal task list?"):
            await self.db.run("DELETE FROM tasks WHERE u=?", ctx.author.id)
            await say(ctx, "Tasks cleared.", private=True)

    @commands.hybrid_command()
    @commands.has_guild_permissions(manage_guild=True)
    async def voidsetup(self, ctx, channel: discord.TextChannel):
        """Choose a private staff archive channel."""
        need(
            not channel.permissions_for(ctx.guild.default_role).view_channel,
            "Choose a private channel.",
        )
        p = channel.permissions_for(ctx.guild.me)
        need(
            p.view_channel and p.send_messages and p.embed_links,
            "Bot needs archive read/send/embed access.",
        )
        await self.db.set(ctx.guild.id, "archive_ch", channel.id)
        await say(ctx, "Archive configured.")

    def staff_access(self, ctx, ch):
        need(ch, "Channel missing.")
        p = ch.permissions_for(ctx.author)
        need(
            p.view_channel and p.read_message_history and p.manage_messages,
            "You need history and Manage Messages access in both channels.",
        )

    @commands.hybrid_command(name="void")
    @commands.has_permissions(manage_messages=True)
    async def void_message(self, ctx, message_id: str):
        """Archive a text copy and confirm deletion of the original."""
        need(
            message_id.isdecimal() and len(message_id) <= 20,
            "Enter a message ID in this channel.",
        )
        archive = ctx.guild.get_channel(
            await self.db.get(ctx.guild.id, "archive_ch", 0)
        )
        self.staff_access(ctx, archive)
        self.staff_access(ctx, ctx.channel)
        need(
            archive != ctx.channel
            and not archive.permissions_for(ctx.guild.default_role).view_channel,
            "Choose a separate private archive.",
        )
        m = await ctx.channel.fetch_message(int(message_id))
        need(
            m.content
            and not m.attachments
            and not m.embeds
            and not m.stickers
            and not m.poll,
            "Only plain text messages can be archived.",
        )
        if not await confirmed(
            ctx, f"Copy message {m.id} to the staff archive and delete the original?"
        ):
            return
        async with self.archive_lock:
            self.staff_access(ctx, archive)
            self.staff_access(ctx, ctx.channel)
            need(
                not archive.permissions_for(ctx.guild.default_role).view_channel,
                "Archive access changed. Choose a private destination.",
            )
            current = await ctx.channel.fetch_message(m.id)
            need(
                current.edited_at == m.edited_at
                and current.content == m.content
                and not current.attachments
                and not current.embeds,
                "The source message changed. Review it before archiving.",
            )
            existing = await self.db.one("SELECT id FROM archive WHERE source=?", m.id)
            if existing:
                await say(
                    ctx,
                    f"An archive record already exists as #{existing[0]}. Review the source before deleting any remaining copy.",
                    private=True,
                )
                return
            copy = await archive.send(embed=card("Archived text copy", m.content))
            ident = await self.db.run(
                "INSERT INTO archive(g,ch,archive_ch,copy,body,source) VALUES(?,?,?,?,?,?)",
                ctx.guild.id,
                ctx.channel.id,
                archive.id,
                copy.id,
                m.content,
                m.id,
            )
            try:
                await current.delete()
            except discord.HTTPException:
                await say(
                    ctx,
                    f"Archive #{ident} was saved. Discord did not confirm deletion of the original.",
                    private=True,
                )
                return
        await say(ctx, f"Archived as #{ident}.", private=True)

    @commands.hybrid_command()
    @commands.has_permissions(manage_messages=True)
    async def unvoid(self, ctx, ident: int):
        """Post a bot-authored text copy in its original channel."""
        async with self.archive_lock:
            r = await self.db.one(
                "SELECT * FROM archive WHERE id=? AND g=? AND restored=0",
                ident,
                ctx.guild.id,
            )
            need(r, "No unrestored item with that ID.")
            original = ctx.guild.get_channel(r["ch"])
            self.staff_access(ctx, original)
            self.staff_access(ctx, ctx.guild.get_channel(r["archive_ch"]))
            await original.send(embed=card("Restored text copy", r["body"]))
            await self.db.run("UPDATE archive SET restored=1 WHERE id=?", ident)
        await say(ctx, "Posted a bot-authored copy.", private=True)

    @commands.hybrid_command()
    @commands.has_permissions(manage_messages=True)
    async def voidhistory(self, ctx, number: int = 1):
        """List archive item IDs for the current source channel."""
        self.staff_access(ctx, ctx.channel)
        rows = await self.db.rows(
            "SELECT id,restored FROM archive WHERE g=? AND ch=? ORDER BY id DESC",
            ctx.guild.id,
            ctx.channel.id,
        )
        await page(
            ctx,
            "Archive history",
            [f"#{i} · {'restored' if r else 'archived'}" for i, r in rows],
            number,
            True,
        )


async def setup(bot):
    await bot.add_cog(Utility(bot))
