import tempfile
import unittest
from pathlib import Path

from database.manager import Database
from database.recovery import exclusive, restore, snapshot


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_recover_and_lock(self):
        with tempfile.TemporaryDirectory() as t:
            db = Database(Path(t) / "db")
            await db.open()
            await db.set(1, "hello", 1)
            image = Path(t) / "saved"
            snapshot(db.path, image)
            with self.assertRaises(FileExistsError):
                snapshot(db.path, image)
            await db.set(1, "hello", 2)
            await db.close()
            with exclusive(db.path), self.assertRaises(RuntimeError):
                restore(image, db.path)
            restore(image, db.path)
            await db.open()
            self.assertEqual(await db.get(1, "hello"), 1)
            await db.close()
