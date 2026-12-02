import asyncio
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock, patch

from discord.ext import commands

from cogs.activity import Activity
from cogs.backup import Backup
from cogs.community import Community
from cogs.confession import Confessions
from cogs.games import Entry, Games
from database.manager import Database
from main import Aurora


class WorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "aurora.db")
        await self.db.open()
        self.bot = MagicMock()
        self.bot.db = self.db
        self.bot.timezone = NS(key="UTC")
        self.bot.wait_until_ready = AsyncMock()
        self.guild = MagicMock(id=100, unavailable=False)
        self.channel = MagicMock(id=200)
        self.guild.get_channel.return_value = self.channel
        self.bot.get_guild.return_value = self.guild
        self.cogs = []

    async def asyncTearDown(self):
        for cog in self.cogs:
            cog.cog_unload()
        await asyncio.sleep(0)
        await self.db.close()
        self.tmp.cleanup()

    def cog(self, cls, loop):
        from discord.ext.tasks import Loop

        with patch.object(Loop, "start"):
            cog = cls(self.bot)
        self.cogs.append(cog)
        return cog

    async def test_giveaway_restart_entries_and_publish_retry(self):
        cog = self.cog(Games, "endings")
        now = int(time.time())
        await self.db.run(
            "INSERT INTO giveaways(id,g,ch,host,prize,ends,n,role) VALUES(1,100,200,3,'Book',?,1,42)",
            now + 60,
        )
        member = MagicMock(id=7, bot=False)
        member.get_role.return_value = True
        i = NS(
            client=self.bot,
            message=NS(id=1),
            user=member,
            response=NS(send_message=AsyncMock()),
        )
        button = Entry().children[0]
        await button.callback(i)
        await button.callback(i)
        self.assertEqual(len(await self.db.rows("SELECT * FROM entries")), 1)
        member.get_role.return_value = None
        i.user = MagicMock(id=8, bot=False)
        i.user.get_role.return_value = None
        await button.callback(i)
        self.assertEqual(len(await self.db.rows("SELECT * FROM entries")), 1)
        member.get_role.return_value = True
        self.guild.get_member.return_value = member
        await self.db.close()
        await self.db.open()
        edit = AsyncMock(side_effect=RuntimeError("interrupted"))
        self.channel.get_partial_message.return_value.edit = edit
        with self.assertRaises(RuntimeError):
            await cog.finish(self.guild, 1)
        self.assertEqual(
            (await self.db.one("SELECT state FROM giveaways"))[0], "publishing"
        )
        edit.side_effect = None
        await cog.finish(self.guild, 1)
        state, ids = await self.db.one("SELECT state,winners FROM giveaways")
        self.assertEqual((state, json.loads(ids)), ("closed", [7]))
        with self.assertRaises(commands.BadArgument):
            await cog.finish(self.guild, 1, True)

    async def test_birthday_only_public_once(self):
        cog = self.cog(Community, "celebrate")
        self.bot.guilds = [self.guild]
        self.guild.get_member.side_effect = lambda u: NS(id=u, mention=f"<@{u}>")
        self.channel.send = AsyncMock()
        await self.db.set(
            100,
            "birthday_setup",
            {"channel": 200, "zone": "UTC", "color": 42, "role": None},
        )
        await self.db.run(
            "INSERT INTO birthdays VALUES(100,1,'01-01',0,NULL),(100,2,'01-01',1,NULL)"
        )
        from datetime import date

        with patch.dict(
            Community.celebrate.coro.__globals__,
            {"local_day": lambda zone: date(2027, 1, 1)},
        ):
            await cog.celebrate()
            await cog.celebrate()
        self.channel.send.assert_awaited_once()
        self.assertIn("<@2>", self.channel.send.await_args.kwargs["embed"].description)
        self.assertIsNone(
            (await self.db.one("SELECT sent FROM birthdays WHERE u=1"))[0]
        )

    async def test_rank_order_and_guild_isolation(self):
        cog = self.cog(Activity, "tick")
        await cog.add_score(100, 5, 3, 1, 0)
        await cog.add_score(100, 6, 3, 2, 0)
        await cog.add_score(101, 7, 3, 50, 0)
        rows = await cog.ranks(self.guild, "msg", "alltime")
        self.assertEqual(rows, ["1. <@6> · 2 messages", "2. <@5> · 1 messages"])

    async def test_submission_queue_privacy_and_cooldown(self):
        cog = self.cog(Confessions, "expire")
        self.channel.permissions_for.return_value.view_channel = False
        self.channel.send = AsyncMock(return_value=NS(id=45))
        await self.db.set(
            100,
            "confession",
            {"channel": 201, "review": 200, "approval": True, "color": 42},
        )
        await cog.submit(self.guild, 998, "Hello community")
        self.assertNotIn(
            "998", str(self.channel.send.await_args.kwargs["embed"].to_dict())
        )
        row = dict(await self.db.one("SELECT * FROM confessions"))
        self.assertEqual((row["state"], row["message"]), ("pending", 45))
        self.assertNotIn("u", row)
        with self.assertRaises(commands.BadArgument):
            await cog.submit(self.guild, 998, "Second submission")

    async def test_backup_verification_and_guild_scope(self):
        cog = Backup(self.bot)
        data = {
            "version": 1,
            "guild": 100,
            "roles": [],
            "channels": [],
            "settings": {"birthday_ping": False},
        }
        ident = await cog.save(100, data)
        self.assertEqual(await cog.read(100, ident), data)
        with self.assertRaises(commands.BadArgument):
            await cog.read(101, ident)
        await self.db.run("UPDATE backups SET hash='invalid' WHERE id=?", ident)
        with self.assertRaises(commands.BadArgument):
            await cog.read(100, ident)

    async def test_full_startup_and_restart(self):
        with patch.dict(
            os.environ, {"DATABASE_PATH": str(Path(self.tmp.name) / "actual.db")}
        ):
            for _ in range(2):
                async with Aurora() as bot:
                    with patch.object(bot.tree, "sync", new=AsyncMock()) as sync:
                        await bot.setup_hook()
                        sync.assert_awaited_once()
                    self.assertEqual(len(bot.cogs), 10)
                    self.assertIn(
                        "fun 8ball",
                        bot.command_aliases[bot.get_command("8ball").callback],
                    )
