from discord.ext import commands

from common import Cog, page


def usage(cmd, prefix):
    slash = getattr(cmd, "app_command", None)
    literal = f"{prefix}{cmd.qualified_name} {cmd.signature}".strip()
    if not slash and cmd.cog:
        for peer in cmd.cog.walk_commands():
            if peer.callback is cmd.callback and getattr(peer, "app_command", None):
                slash = peer.app_command
                break
    if isinstance(cmd, commands.Group):
        fallback = getattr(cmd, "fallback", None)
        return literal + (
            f" · /{cmd.qualified_name} {fallback}"
            if fallback
            else " · choose a slash subcommand"
        )
    return literal + (f" · /{slash.qualified_name}" if slash else "")


def permissions(cmd):
    labels = set()
    if cmd.cog_name == "Backup":
        labels.add("server owner")
    for check in cmd.checks:
        for cell in getattr(check, "__closure__", []) or []:
            val = cell.cell_contents
            if isinstance(val, dict):
                labels.update(k.replace("_", " ") for k, v in val.items() if v is True)
    return ", ".join(sorted(labels)) or "server member"


EXAMPLES = {
    "giveaways": "/gstart",
    "voice": "!vcmute @Member",
    "games": "!gtn start 1 50 2",
    "fun": "!8ball Will it rain?",
    "community": "/setbirthday month:5 day:14 public:False",
    "events": "!autoresponder add welcome hello Welcome!",
    "activity": "!leaderboard weeklyvoice",
    "backup": "!backup preview 1",
    "utility": "!todo add Water the plants",
    "confessions": "/confess",
    "guide": "!help counting 1",
}


class Guide(Cog):
    @commands.hybrid_command(name="help")
    async def guide(self, ctx, query: str = "", number: int = 1):
        """Search visible commands by name or category and page through usage."""
        if ctx.interaction:
            await ctx.defer(ephemeral=True)
        found = []
        for cmd in sorted(self.bot.walk_commands(), key=lambda c: c.qualified_name):
            category = cmd.cog_name or "Aurora"
            if (
                cmd.hidden
                or query.casefold()
                not in (
                    category + " " + cmd.qualified_name + " " + (cmd.short_doc or "")
                ).casefold()
            ):
                continue
            try:
                if not await cmd.can_run(ctx):
                    continue
            except commands.CommandError:
                continue
            found.append(
                f"**{category}** · {usage(cmd, self.bot.command_prefix)}\n{cmd.short_doc or cmd.description} · {permissions(cmd)}"
            )
        example = EXAMPLES.get(query.casefold())
        if not example and found:
            category = found[0].split("**")[1]
            example = EXAMPLES.get(category.casefold())
        title = "Aurora help" + (
            " · Example: " + example.replace("!", self.bot.command_prefix, 1)
            if example
            else ""
        )
        await page(ctx, title, found, number, True)


async def setup(bot):
    await bot.add_cog(Guide(bot))
