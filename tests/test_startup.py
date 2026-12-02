import tempfile
import unittest
from pathlib import Path

from discord import app_commands

from database.manager import Database
from main import EXTENSIONS, Aurora


class StartupTests(unittest.IsolatedAsyncioTestCase):
    async def test_full_registration(self):
        with tempfile.TemporaryDirectory() as td:
            async with Aurora() as bot:
                bot.db = Database(Path(td) / "bot")
                await bot.db.open()
                for name in EXTENSIONS:
                    await bot.load_extension("cogs." + name)
                for cmd in bot.walk_commands():
                    self.assertNotIn("ctx", cmd.clean_params, cmd.qualified_name)
                roots = bot.tree.get_commands()
                self.assertLessEqual(len(roots), 100)
                for cmd in bot.tree.walk_commands():
                    if isinstance(cmd, app_commands.Group):
                        self.assertLessEqual(len(cmd.commands), 25, cmd.name)
                for name in (
                    "gtn start",
                    "ignore bypass add",
                    "todo clear",
                    "confess",
                    "hug",
                    "vcundeafall",
                    "backup load",
                    "leaderboard setup",
                ):
                    self.assertIsNotNone(bot.get_command(name), name)
                for root in roots:
                    self.assertTrue(root.to_dict(bot.tree))
                self.assertGreaterEqual(len(bot.persistent_views), 5)

    async def test_prefix_dispatch_checks_and_aliases(self):
        from types import SimpleNamespace as NS
        from unittest.mock import AsyncMock, MagicMock, patch

        import discord
        from discord.ext import commands

        with tempfile.TemporaryDirectory() as td:
            async with Aurora() as bot:
                bot.db = Database(Path(td) / "db")
                bot.owner_id = 999
                bot._connection.user = NS(id=999)
                with patch.object(bot.tree, "sync", new=AsyncMock()):
                    await bot.setup_hook()
                message = MagicMock()
                message.edited_at = None
                message.created_at = discord.utils.utcnow()
                message.guild.id = 8
                message.channel.id = 9
                message.author.id = 12
                message.author.bot = False
                message.author.guild_permissions = discord.Permissions.none()
                message.author.roles = []
                with patch.object(commands.Context, "send", new=AsyncMock()) as send:
                    message.content = "!8ball Will it rain?"
                    ctx = await bot.get_context(message)
                    await bot.invoke(ctx)
                    self.assertFalse(ctx.command_failed)
                    self.assertEqual(send.await_args.kwargs["embed"].title, "8ball")
                    await bot.db.run(
                        "INSERT INTO ignores VALUES(8,'command','fun 8ball')"
                    )
                    ctx = await bot.get_context(message)
                    await bot.invoke(ctx)
                    self.assertTrue(ctx.command_failed)
                    message.content = "!vcmute"
                    ctx = await bot.get_context(message)
                    await bot.invoke(ctx)
                    self.assertTrue(ctx.command_failed)
                    message.content = "!leaderboard dailyvoice"
                    ctx = await bot.get_context(message)
                    await bot.invoke(ctx)
                    self.assertFalse(ctx.command_failed)
                    self.assertIn("dailyvoice", send.await_args.kwargs["embed"].title)
