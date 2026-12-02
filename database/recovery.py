"""Offline restore and consistent online snapshots for Aurora's SQLite database."""

import argparse
import fcntl
import os
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path


@contextmanager
def exclusive(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path) + ".lock", "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Another Aurora process is using this database.")
        yield


def check(conn):
    if conn.execute("PRAGMA integrity_check").fetchone() != ("ok",):
        raise ValueError("SQLite integrity check failed.")
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    latest = len(list(Path(__file__).with_name("migrations").glob("*.sql")))
    if (
        not 1 <= version <= latest
        or not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='giveaways'"
        ).fetchone()
    ):
        raise ValueError("Unsupported Aurora database.")


def snapshot(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent) as stage:
        with (
            closing(
                sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
            ) as src,
            closing(sqlite3.connect(stage.name)) as dst,
        ):
            src.backup(dst)
            check(dst)
        # Hard-link publication fails if a file already exists, including on concurrent exports.
        os.link(stage.name, destination)


def restore(source, database):
    if source.resolve() == database.resolve():
        raise ValueError("Choose a different source and destination.")
    with (
        exclusive(database),
        closing(
            sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
        ) as src,
    ):
        check(src)
        if database.exists():
            snapshot(database, Path(str(database) + ".pre-restore"))
        with closing(sqlite3.connect(database)) as dst:
            src.backup(dst)
            check(dst)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["snapshot", "restore"])
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    (snapshot if args.action == "snapshot" else restore)(args.source, args.destination)
