import tempfile
import unittest
from pathlib import Path

from common import ignored
from database.manager import Database


class StoreTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.temp.name) / "db")
        await self.db.open()

    async def asyncTearDown(self):
        await self.db.close()
        self.temp.cleanup()

    async def test_restart_migration(self):
        await self.db.set(1, "x", 42)
        await self.db.close()
        await self.db.open()
        self.assertEqual(await self.db.get(1, "x"), 42)
        self.assertGreater((await self.db.one("pragma user_version"))[0], 0)

    async def test_rollback(self):
        with self.assertRaises(ValueError):
            async with self.db.transaction() as c:
                await c.execute("INSERT INTO ignores VALUES(1,'channel','2')")
                raise ValueError()
        self.assertFalse(await ignored(self.db, 1, 3, [], 2, "hello"))

    async def test_ignore_bypass(self):
        await self.db.run("INSERT INTO ignores VALUES(1,'command','backup')")
        self.assertTrue(await ignored(self.db, 1, 3, [], 2, "backup create"))
        await self.db.run("INSERT INTO ignores VALUES(1,'bypass','4')")
        self.assertFalse(await ignored(self.db, 1, 3, [4], 2, "backup create"))

    async def test_upgrade_preserves_existing_records(self):
        import sqlite3
        from contextlib import closing

        old_path = Path(self.temp.name) / "version-one.db"
        schema = (
            Path(__file__).resolve().parents[1] / "database/migrations/001_core.sql"
        )
        with closing(sqlite3.connect(old_path)) as old:
            old.executescript(schema.read_text())
            old.execute("PRAGMA user_version=1")
            old.execute("INSERT INTO tasks(u,task) VALUES(7,'Existing task')")
            old.commit()
        upgraded = Database(old_path)
        await upgraded.open()
        try:
            self.assertEqual(
                (await upgraded.one("SELECT task FROM tasks WHERE u=7"))[0],
                "Existing task",
            )
            self.assertEqual((await upgraded.one("PRAGMA user_version"))[0], 3)
            self.assertIn(
                "source",
                {
                    row["name"]
                    for row in await upgraded.rows("PRAGMA table_info(archive)")
                },
            )
        finally:
            await upgraded.close()
