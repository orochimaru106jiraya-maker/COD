import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = asyncio.Lock()

    async def open(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = await aiosqlite.connect(self.path, isolation_level=None)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.execute("PRAGMA foreign_keys=ON")
        await self.conn.execute("PRAGMA journal_mode=WAL")
        version = (await self.one("PRAGMA user_version"))[0]
        scripts = sorted(Path(__file__).with_name("migrations").glob("*.sql"))
        if version > len(scripts):
            raise RuntimeError("Database schema is newer than this Aurora release")
        for number, script in enumerate(scripts, 1):
            if version < number:
                await self.conn.executescript(
                    "BEGIN IMMEDIATE;\n"
                    + script.read_text()
                    + f"\nPRAGMA user_version={number}; COMMIT;"
                )

    @asynccontextmanager
    async def transaction(self):
        async with self.lock:
            await self.conn.execute("BEGIN IMMEDIATE")
            try:
                yield self.conn
                await self.conn.commit()
            except BaseException:
                await self.conn.rollback()
                raise

    async def run(self, sql, *args):
        async with self.lock, self.conn.execute(sql, args) as cur:
            return cur.lastrowid

    async def rows(self, sql, *args):
        async with self.lock:
            return await self.conn.execute_fetchall(sql, args)

    async def one(self, sql, *args):
        rows = await self.rows(sql, *args)
        return rows[0] if rows else None

    async def get(self, guild, key, default=None):
        row = await self.one("SELECT v FROM settings WHERE g=? AND k=?", guild, key)
        return json.loads(row[0]) if row else default

    async def set(self, guild, key, value):
        await self.run(
            "INSERT OR REPLACE INTO settings VALUES(?,?,?)",
            guild,
            key,
            json.dumps(value),
        )

    async def close(self):
        await self.conn.close()
