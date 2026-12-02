import logging
import os
from zoneinfo import ZoneInfo

import aiohttp
import discord
from discord.ext import commands
from dotenv import load_dotenv

from common import NO_PINGS, card, ignored, log
from database.manager import Database
from database.recovery import exclusive

EXTENSIONS = [
    "voice",
    "games",
    "fun",
    "community",
    "events",
    "activity",
    "backup",
    "utility",
    "confession",
    "help",
]


class Aurora(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = intents.message_content = True
        super().__init__(
            command_prefix=os.getenv("COMMAND_PREFIX", "!"),
            intents=intents,
            help_command=None,
            allowed_mentions=NO_PINGS,
            case_insensitive=True,
            allowed_contexts=discord.app_commands.AppCommandContext(
                guild=True, dm_channel=False, private_channel=False
            ),
        )
        self.db = Database(os.getenv("DATABASE_PATH", "./data/aurora.db"))
        self.timezone = ZoneInfo(os.getenv("DEFAULT_TIMEZONE", "Asia/Kolkata"))
        self.protected_ids = {
            int(value)
            for value in os.getenv("PROTECTED_MEMBER_IDS", "").split(",")
            if value.strip()
        }
        self.hosting_platform = os.getenv("HOSTING_PLATFORM", "auto")
        self.command_aliases = {}
        self.add_check(self.access)

    async def access(self, ctx):
        if not ctx.guild:
            raise commands.NoPrivateMessage()
        if await self.is_owner(ctx.author) or (
            ctx.author.guild_permissions.administrator
            and ctx.command.qualified_name.split()[0] == "ignore"
        ):
            return True
        if await ignored(
            self.db,
            ctx.guild.id,
            ctx.author.id,
            [r.id for r in ctx.author.roles],
            ctx.channel.id,
            ctx.command.qualified_name,
            self.command_aliases.get(ctx.command.callback, ()),
        ):
            raise commands.CheckFailure("This command is disabled here.")
        return True

    async def setup_hook(self):
        await self.db.open()
        self.http_client = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8))
        for name in EXTENSIONS:
            await self.load_extension(f"cogs.{name}")
        for command in self.walk_commands():
            self.command_aliases.setdefault(command.callback, []).append(
                command.qualified_name
            )
        await self.tree.sync()

    async def on_ready(self):
        log.info(
            "gateway_ready user=%s guilds=%s host=%s",
            self.user.id,
            len(self.guilds),
            self.hosting_platform,
        )

    async def on_command_completion(self, ctx):
        if ctx.command.qualified_name == "confess":
            return
        log.info(
            "command=%s guild=%s actor=%s",
            ctx.command.qualified_name,
            ctx.guild.id,
            ctx.author.id,
        )

    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        err = getattr(error, "original", error)
        if isinstance(
            err,
            (
                commands.UserInputError,
                commands.CheckFailure,
                commands.CommandOnCooldown,
            ),
        ):
            message = str(err)
        elif isinstance(err, discord.Forbidden):
            message = "Discord denied this action. Check channel permissions and role positions."
        else:
            log.error(
                "command_failed name=%s error=%s", ctx.command, type(err).__name__
            )
            message = "The operation failed. Check permissions and retry."
        await ctx.send(embed=card("Aurora", message), ephemeral=True)

    async def close(self):
        for name in list(self.extensions):
            await self.unload_extension(name)
        if hasattr(self, "http_client"):
            await self.http_client.close()
        if hasattr(self.db, "conn"):
            await self.db.close()
        await super().close()


if __name__ == "__main__":
    load_dotenv()
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s level=%(levelname)s logger=%(name)s %(message)s",
    )
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        raise SystemExit(
            "Set DISCORD_TOKEN in the host's private environment settings."
        )
    bot = Aurora()
    with exclusive(bot.db.path):
        bot.run(token, log_handler=None)
