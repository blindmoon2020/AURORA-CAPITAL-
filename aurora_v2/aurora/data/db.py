"""SQLite storage with the concurrency settings that actually matter.

SQLite is the right first database for this platform, and the wrong last one. The settings below
are what make it survive real concurrent clients:

* `journal_mode=WAL` — readers never block the writer;
* `busy_timeout` — a writer waits instead of failing instantly;
* `BEGIN IMMEDIATE` for writes — the write lock is taken up front, which avoids the classic
  "database is locked" upgrade deadlock when two transactions read then write;
* one connection per thread, because a SQLite connection is not shareable across threads.

The honest limit: SQLite allows exactly one writer at a time. That is fine for tens of
concurrent clients doing short writes, and wrong for a trading desk with hundreds of order
updates per second. `scaling_note()` states the threshold; the schema is written in plain SQL
so the same tables move to PostgreSQL without a rewrite.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email_hash    TEXT NOT NULL UNIQUE,
    created_at    INTEGER NOT NULL,
    segment       TEXT,
    kyc_level     TEXT NOT NULL DEFAULT 'L0',
    currency      TEXT NOT NULL DEFAULT 'USD'
);

CREATE TABLE IF NOT EXISTS assessments (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id     INTEGER NOT NULL REFERENCES clients(id),
    created_at    INTEGER NOT NULL,
    overall       REAL NOT NULL,
    segment       TEXT NOT NULL,
    scores_json   TEXT NOT NULL,
    flags_json    TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS proposals (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id     INTEGER NOT NULL REFERENCES clients(id),
    created_at    INTEGER NOT NULL,
    model_key     TEXT NOT NULL,
    weights_json  TEXT NOT NULL,
    capital       REAL NOT NULL,
    currency      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id     INTEGER NOT NULL REFERENCES clients(id),
    created_at    INTEGER NOT NULL,
    symbol        TEXT NOT NULL,
    side          TEXT NOT NULL,
    qty           REAL NOT NULL,
    state         TEXT NOT NULL,
    payload_json  TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS audit (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    ts            INTEGER NOT NULL,
    actor         TEXT NOT NULL,
    action        TEXT NOT NULL,
    payload_hash  TEXT NOT NULL,
    prev_hash     TEXT NOT NULL,
    hash          TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_assessments_client ON assessments(client_id, created_at);
CREATE INDEX IF NOT EXISTS idx_orders_client ON orders(client_id, created_at);
CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit(ts);
"""


class Database:
    def __init__(self, path: str | Path = "aurora.db", busy_timeout_ms: int = 5000) -> None:
        self.path = str(path)
        self.busy_timeout_ms = busy_timeout_ms
        self._local = threading.local()
        self.migrate()

    # ---------------------------------------------------------------- connections
    def _conn(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.path, timeout=self.busy_timeout_ms / 1000.0,
                                   isolation_level=None, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute(f"PRAGMA busy_timeout={self.busy_timeout_ms}")
            self._local.conn = conn
        return conn

    def migrate(self) -> None:
        conn = self._conn()
        conn.executescript(SCHEMA)

    def journal_mode(self) -> str:
        return str(self._conn().execute("PRAGMA journal_mode").fetchone()[0]).lower()

    # ------------------------------------------------------------------- writes
    @contextmanager
    def write(self, retries: int = 5):
        conn = self._conn()
        for attempt in range(retries):
            try:
                conn.execute("BEGIN IMMEDIATE")
                break
            except sqlite3.OperationalError:
                if attempt == retries - 1:
                    raise
                time.sleep(0.05 * (attempt + 1))
        try:
            yield conn
        except Exception:
            conn.execute("ROLLBACK")
            raise
        else:
            conn.execute("COMMIT")

    def execute(self, sql: str, params: Sequence[Any] = ()) -> int:
        with self.write() as conn:
            cur = conn.execute(sql, params)
            return int(cur.lastrowid or 0)

    def query(self, sql: str, params: Sequence[Any] = ()) -> List[Dict[str, Any]]:
        rows = self._conn().execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------ helpers
    def add_client(self, email_hash: str, currency: str = "USD", ts: Optional[int] = None) -> int:
        return self.execute(
            "INSERT INTO clients(email_hash, created_at, currency) VALUES (?,?,?)",
            (email_hash, int(ts or time.time()), currency))

    def add_assessment(self, client_id: int, overall: float, segment: str,
                       scores: Dict[str, float], flags: Iterable[str] = (),
                       ts: Optional[int] = None) -> int:
        return self.execute(
            "INSERT INTO assessments(client_id, created_at, overall, segment, scores_json, flags_json)"
            " VALUES (?,?,?,?,?,?)",
            (client_id, int(ts or time.time()), float(overall), segment,
             json.dumps(scores, ensure_ascii=False), json.dumps(list(flags), ensure_ascii=False)))

    def add_proposal(self, client_id: int, model_key: str, weights: Dict[str, float],
                     capital: float, currency: str, ts: Optional[int] = None) -> int:
        return self.execute(
            "INSERT INTO proposals(client_id, created_at, model_key, weights_json, capital, currency)"
            " VALUES (?,?,?,?,?,?)",
            (client_id, int(ts or time.time()), model_key,
             json.dumps(weights, ensure_ascii=False), float(capital), currency))

    def add_order(self, client_id: int, symbol: str, side: str, qty: float,
                  state: str, payload: Optional[Dict[str, Any]] = None,
                  ts: Optional[int] = None) -> int:
        return self.execute(
            "INSERT INTO orders(client_id, created_at, symbol, side, qty, state, payload_json)"
            " VALUES (?,?,?,?,?,?,?)",
            (client_id, int(ts or time.time()), symbol, side, float(qty), state,
             json.dumps(payload or {}, ensure_ascii=False)))

    def client_history(self, client_id: int) -> Dict[str, Any]:
        return {
            "client": (self.query("SELECT * FROM clients WHERE id=?", (client_id,)) or [None])[0],
            "assessments": self.query(
                "SELECT * FROM assessments WHERE client_id=? ORDER BY created_at DESC",
                (client_id,)),
            "proposals": self.query(
                "SELECT * FROM proposals WHERE client_id=? ORDER BY created_at DESC",
                (client_id,)),
            "orders": self.query(
                "SELECT * FROM orders WHERE client_id=? ORDER BY created_at DESC", (client_id,)),
        }


def scaling_note(writers_per_second: float = 0.0) -> Tuple[str, str]:
    """Returns (database_now, what_to_do_next)."""
    if writers_per_second < 20:
        return ("SQLite با WAL", "کافی است تا حدود ۲۰ نوشتن در ثانیه؛ مهاجرت لازم نیست")
    if writers_per_second < 200:
        return ("SQLite در آستانه ظرفیت", "مهاجرت به PostgreSQL؛ همان اسکیما بدون تغییر")
    return ("SQLite ناکافی", "PostgreSQL با اتصال‌استخر و replica خواندنی؛ SQLite فقط برای کش")
