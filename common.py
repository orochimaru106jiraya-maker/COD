import logging
import time

import discord
from discord.ext import commands

log = logging.getLogger("aurora")
NO_PINGS = discord.AllowedMentions.none()


def card(title, text=""):
    return discord.Embed(
        title=title[:256], description=str(text)[:4096], color=0x7295EC
    )


async def say(ctx, text, title="Aurora", private=False):
    if private and not ctx.interaction:
        return await ctx.author.send(embed=card(title, text), allowed_mentions=NO_PINGS)
    return await ctx.send(
        embed=card(title, text), ephemeral=private, allowed_mentions=NO_PINGS
    )


def need(condition, message):
    if not condition:
        raise commands.BadArgument(message)


def manageable(actor, member):
    guild = actor.guild
    return (
        member.id not in {guild.owner_id, actor.id, guild.me.id}
        and (actor.id == guild.owner_id or actor.top_role > member.top_role)
        and guild.me.top_role > member.top_role
    )


def target_ok(actor, target, bot):
    return (
        manageable(actor, target)
        and target.id not in (bot.owner_ids or set())
        and target.id != bot.owner_id
        and target.id not in bot.protected_ids
    )


class Confirm(discord.ui.View):
    def __init__(self, user):
        super().__init__(timeout=45)
        self.user = user
        self.yes = False

    async def interaction_check(self, i):
        if i.user.id == self.user:
            return True
        await i.response.send_message("Only the requester can confirm.", ephemeral=True)
        return False

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.danger)
    async def confirm(self, i, button):
        self.yes = True
        await i.response.edit_message(view=None)
        self.stop()

    @discord.ui.button(label="Cancel")
    async def cancel(self, i, button):
        await i.response.edit_message(view=None)
        self.stop()


async def confirmed(ctx, action):
    view = Confirm(ctx.author.id)
    msg = await ctx.send(embed=card("Confirm action", action), view=view)
    await view.wait()
    if not view.yes:
        await msg.edit(embed=card("Cancelled", "No action taken."), view=None)
    return view.yes


async def page(ctx, title, lines, number=1, private=False):
    lines = list(lines)
    pages = max(1, (len(lines) + 9) // 10)
    need(1 <= number <= pages, f"Choose a page from 1 to {pages}.")
    await say(
        ctx,
        "\n".join(str(s)[:390] for s in lines[(number - 1) * 10 : number * 10])
        or "No entries.",
        f"{title} · {number}/{pages}",
        private,
    )


class Gate:
    """Bounded, monotonic per-key cooldowns."""

    def __init__(self):
        self.until = {}

    def allow(self, key, seconds):
        now = time.monotonic()
        if self.until.get(key, 0) > now:
            return False
        if len(self.until) >= 10000:
            self.until = {k: v for k, v in self.until.items() if v > now}
            if len(self.until) >= 10000:
                return False
        self.until[key] = now + seconds
        return True


async def ignored(db, guild, user, roles, channel, command, aliases=()):
    rows = await db.rows("SELECT kind,target FROM ignores WHERE g=?", guild)
    rules = {(r[0], r[1]) for r in rows}
    if ("bypass", str(user)) in rules or any(
        ("bypass", str(r)) in rules for r in roles
    ):
        return False
    return (
        ("user", str(user)) in rules
        or ("channel", str(channel)) in rules
        or any(
            ("command", " ".join(path.split()[:i])) in rules
            for path in (command, *aliases)
            for i in range(1, len(path.split()) + 1)
        )
    )


def cog_method(qualified_name):
    """Give factory-built callbacks method signatures for discord.py's parameter parser."""

    def bind(fn):
        fn.__qualname__ = qualified_name
        fn.__name__ = qualified_name.rsplit(".", 1)[1]
        return fn

    return bind


class Cog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db


async def register(bot, cls):
    await bot.add_cog(cls(bot))
