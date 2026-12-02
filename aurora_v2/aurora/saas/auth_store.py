"""Identity and sessions that survive a restart.

The in-memory `AuthService` was the audit's P0: users lived in a Python dict, so every restart
logged everyone out, two workers disagreed about who was signed in, and a revoked token could
come back with the process. This store puts both tables in the same SQLite database as the rest
of the platform, keeps only the *hash* of a session token, and makes revocation durable.

Deliberate limits, stated rather than hidden: the database is local, so this is single-node
durable, not multi-region. Moving to PostgreSQL is a connection change, not a rewrite, because
the SQL here is plain.
"""
from __future__ import annotations

import secrets
import time
from typing import Any, Dict, List, Optional

from aurora.data.db import Database
from aurora.saas.auth import _session_hash as session_hash, hash_password, verify_password

SESSION_TTL_SECONDS = 12 * 60 * 60
MIN_PASSWORD_LENGTH = 10
WEAK_PASSWORDS = {"password", "12345678910", "qwertyuiop", "password123", "admin12345"}

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        password_hash TEXT NOT NULL,
        created_ts INTEGER NOT NULL,
        locked_until INTEGER NOT NULL DEFAULT 0,
        failed_attempts INTEGER NOT NULL DEFAULT 0
    )""",
    """CREATE TABLE IF NOT EXISTS sessions (
        token_hash TEXT PRIMARY KEY,
        user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
        created_ts INTEGER NOT NULL,
        expires_ts INTEGER NOT NULL,
        revoked INTEGER NOT NULL DEFAULT 0
    )""",
    "CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id)",
)


def password_problem(password: str) -> Optional[str]:
    """Returns why a password is refused, or None when it is acceptable."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"رمز باید دست‌کم {MIN_PASSWORD_LENGTH} نویسه باشد"
    if password.lower() in WEAK_PASSWORDS:
        return "این رمز در فهرست رمزهای رایج و ناامن است"
    if password.isdigit():
        return "رمز تمام‌عددی پذیرفته نمی‌شود"
    return None


class AuthStore:
    """Durable users and sessions on top of `Database`."""

    def __init__(self, db: Database, clock=time.time,
                 ttl_seconds: int = SESSION_TTL_SECONDS) -> None:
        self.db = db
        self._clock = clock
        self.ttl = ttl_seconds
        for statement in SCHEMA:
            db.execute(statement)

    # ------------------------------------------------------------------ accounts
    def register(self, user_id: str, password: str) -> None:
        user_id = (user_id or "").strip().lower()
        if not user_id:
            raise ValueError("شناسه کاربر خالی است")
        problem = password_problem(password)
        if problem:
            raise ValueError(problem)
        existing = self.db.query("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
        if existing:
            raise ValueError("این شناسه قبلاً ثبت شده است")
        self.db.execute(
            "INSERT INTO users (user_id, password_hash, created_ts) VALUES (?, ?, ?)",
            (user_id, hash_password(password), int(self._clock())),
        )

    def exists(self, user_id: str) -> bool:
        rows = self.db.query("SELECT 1 FROM users WHERE user_id = ?", ((user_id or "").lower(),))
        return bool(rows)

    # ------------------------------------------------------------------- login
    def login(self, user_id: str, password: str, totp: Optional[str] = None) -> str:
        """TOTP is accepted but not yet enforced here: the store has no secret column, and a
        half-wired second factor is worse than none. The gap is listed in STATUS.md."""
        user_id = (user_id or "").strip().lower()
        now = int(self._clock())
        rows = self.db.query(
            "SELECT password_hash, locked_until, failed_attempts FROM users WHERE user_id = ?",
            (user_id,),
        )
        if not rows:
            # constant-ish work for unknown users so timing does not reveal existence
            verify_password(password, hash_password("dummy-password-for-timing", rounds=1000))
            raise PermissionError("شناسه یا رمز نادرست است")
        row = rows[0]
        if int(row["locked_until"]) > now:
            raise PermissionError("حساب موقتاً قفل است؛ بعداً تلاش کنید")
        if not verify_password(password, row["password_hash"]):
            attempts = int(row["failed_attempts"]) + 1
            lock_until = now + 15 * 60 if attempts >= 5 else 0
            self.db.execute(
                "UPDATE users SET failed_attempts = ?, locked_until = ? WHERE user_id = ?",
                (0 if lock_until else attempts, lock_until, user_id),
            )
            raise PermissionError("شناسه یا رمز نادرست است")
        self.db.execute(
            "UPDATE users SET failed_attempts = 0, locked_until = 0 WHERE user_id = ?", (user_id,)
        )
        token = secrets.token_urlsafe(32)
        self.db.execute(
            "INSERT INTO sessions (token_hash, user_id, created_ts, expires_ts) VALUES (?, ?, ?, ?)",
            (session_hash(token), user_id, now, now + self.ttl),
        )
        return token

    # ------------------------------------------------------------------ sessions
    def authenticate(self, token: str) -> Dict[str, Any]:
        if not token:
            raise PermissionError("نشست نامعتبر است")
        rows = self.db.query(
            "SELECT user_id, expires_ts, revoked FROM sessions WHERE token_hash = ?",
            (session_hash(token),),
        )
        if not rows:
            raise PermissionError("نشست نامعتبر است")
        row = rows[0]
        if int(row["revoked"]) or int(row["expires_ts"]) <= int(self._clock()):
            raise PermissionError("نشست منقضی یا باطل شده است")
        return {"user_id": row["user_id"]}

    def logout(self, token: str) -> bool:
        return bool(self.db.execute(
            "UPDATE sessions SET revoked = 1 WHERE token_hash = ?", (session_hash(token),)
        ))

    def revoke_all(self, user_id: str) -> int:
        return self.db.execute(
            "UPDATE sessions SET revoked = 1 WHERE user_id = ?", (user_id.strip().lower(),)
        )

    def rotate(self, token: str) -> str:
        """Issues a fresh token and revokes the old one: a stolen token dies on rotation."""
        who = self.authenticate(token)
        self.logout(token)
        return self.login_for(who["user_id"])

    def login_for(self, user_id: str) -> str:
        now = int(self._clock())
        token = secrets.token_urlsafe(32)
        self.db.execute(
            "INSERT INTO sessions (token_hash, user_id, created_ts, expires_ts) VALUES (?, ?, ?, ?)",
            (session_hash(token), user_id, now, now + self.ttl),
        )
        return token

    def active_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        return self.db.query(
            "SELECT created_ts, expires_ts FROM sessions WHERE user_id = ? AND revoked = 0"
            " AND expires_ts > ? ORDER BY created_ts DESC",
            (user_id.strip().lower(), int(self._clock())),
        )
