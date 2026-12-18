"""The action journal: one SQLite row per agent action, plus an in-process event bus for the UI."""

import asyncio
import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    agent TEXT, service TEXT, tool TEXT, title TEXT,
    args TEXT, result TEXT,
    colour TEXT, status TEXT,
    undo TEXT,        -- {"tool", "args", "label", "compensating"}
    read TEXT,        -- {"tool", "args"}: re-reads the affected object
    expect TEXT,      -- state the read must return once undone
    after TEXT,       -- state the read returned right after the agent acted (conflict check)
    release TEXT,     -- {"tool", "args"}: what runs when a hold ends
    note TEXT, verify TEXT, hold_until TEXT
)
"""
JSON_COLS = {"args", "result", "undo", "read", "expect", "after", "release", "verify"}
PUBLIC = ["id", "ts", "agent", "service", "tool", "title", "args", "result", "colour", "status",
          "undo", "note", "verify", "hold_until"]
IN_EFFECT = ("done", "held")


def now_iso(offset_seconds: float = 0) -> str:
    t = datetime.now(UTC).timestamp() + offset_seconds
    return datetime.fromtimestamp(t, UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Bus:
    """Fan-out of (event, data) pairs to every connected SSE client."""

    def __init__(self) -> None:
        self._subs: set[asyncio.Queue] = set()

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._subs.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    def publish(self, event: str, data: Any) -> None:
        for q in list(self._subs):
            try:
                q.put_nowait((event, data))
            except asyncio.QueueFull:
                pass


def public(row: dict) -> dict:
    out = {k: row.get(k) for k in PUBLIC}
    if row.get("undo"):
        out["undo"] = {"tool": row["undo"]["tool"], "label": row["undo"].get("label", "")}
    return out


class Journal:
    def __init__(self, path: Path, bus: Bus) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute(SCHEMA)
        self.lock = threading.Lock()
        self.bus = bus

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict:
        d = dict(row)
        for k in JSON_COLS:
            if d.get(k) is not None:
                d[k] = json.loads(d[k])
        return d

    @staticmethod
    def _encode(fields: dict) -> dict:
        return {k: (json.dumps(v) if k in JSON_COLS and v is not None else v) for k, v in fields.items()}

    def add(self, **fields: Any) -> dict:
        fields.setdefault("ts", now_iso())
        enc = self._encode(fields)
        cols = ", ".join(enc)
        marks = ", ".join("?" for _ in enc)
        with self.lock:
            cur = self.db.execute(f"INSERT INTO actions ({cols}) VALUES ({marks})", list(enc.values()))
            row = self.get(cur.lastrowid)
        self.bus.publish("action", public(row))
        return row

    def update(self, id: int, **fields: Any) -> dict:
        enc = self._encode(fields)
        sets = ", ".join(f"{k} = ?" for k in enc)
        with self.lock:
            self.db.execute(f"UPDATE actions SET {sets} WHERE id = ?", [*enc.values(), id])
            row = self.get(id)
        self.bus.publish("action", public(row))
        return row

    def get(self, id: int) -> dict:
        row = self.db.execute("SELECT * FROM actions WHERE id = ?", (id,)).fetchone()
        if row is None:
            raise KeyError(id)
        return self._decode(row)

    def all(self) -> list[dict]:
        return [self._decode(r) for r in self.db.execute("SELECT * FROM actions ORDER BY id")]

    def in_effect_after(self, to_id: int) -> list[dict]:
        """Rows newer than to_id that are still in effect, newest first: the rewind order."""
        rows = self.db.execute(
            "SELECT * FROM actions WHERE id > ? AND status IN (?, ?) ORDER BY id DESC", (to_id, *IN_EFFECT)
        )
        return [self._decode(r) for r in rows]

    def clear(self) -> None:
        with self.lock:
            self.db.execute("DELETE FROM actions")
        self.bus.publish("reset", {})
