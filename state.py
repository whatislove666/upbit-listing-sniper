import asyncio
import sqlite3
import time
from contextlib import contextmanager

from config import DB_PATH

_SCHEMA = """
CREATE TABLE IF NOT EXISTS markets (
    symbol TEXT PRIMARY KEY,
    first_seen REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS notices (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    seen_at REAL NOT NULL
);
"""


@contextmanager
def _conn():
    c = sqlite3.connect(DB_PATH)
    try:
        yield c
        c.commit()
    finally:
        c.close()


def _init() -> None:
    with _conn() as c:
        c.executescript(_SCHEMA)


def _known_markets() -> set[str]:
    with _conn() as c:
        return {r[0] for r in c.execute("SELECT symbol FROM markets")}


def _known_notices() -> set[int]:
    with _conn() as c:
        return {r[0] for r in c.execute("SELECT id FROM notices")}


def _insert_markets(symbols: list[str]) -> None:
    now = time.time()
    with _conn() as c:
        c.executemany(
            "INSERT OR IGNORE INTO markets(symbol, first_seen) VALUES (?, ?)",
            [(s, now) for s in symbols],
        )


def _insert_notice(nid: int, title: str) -> None:
    with _conn() as c:
        c.execute(
            "INSERT OR IGNORE INTO notices(id, title, seen_at) VALUES (?, ?, ?)",
            (nid, title, time.time()),
        )


async def init() -> None:
    await asyncio.to_thread(_init)


async def known_markets() -> set[str]:
    return await asyncio.to_thread(_known_markets)


async def known_notices() -> set[int]:
    return await asyncio.to_thread(_known_notices)


async def add_markets(symbols: list[str]) -> None:
    await asyncio.to_thread(_insert_markets, symbols)


async def add_notice(nid: int, title: str) -> None:
    await asyncio.to_thread(_insert_notice, nid, title)
