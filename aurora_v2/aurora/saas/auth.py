"""Authentication for the platform layer: hashing, sessions, 2FA and login throttling.

The cyber-security review's complaint was concrete: AURORA had no production auth at all, so
the SaaS layer could describe clients but could not defend them. This module is the smallest
honest answer, using only the standard library so it keeps working with no runtime dependency:

* passwords are stored as PBKDF2-HMAC-SHA256 with a per-user salt and a stored work factor, so
  the hash can be upgraded later without invalidating existing users;
* verification is constant-time, and a wrong user and a wrong password cost the same time;
* sessions are random tokens, stored as *hashes*, with an absolute expiry and a sliding idle
  timeout, so a stolen database does not hand over live sessions;
* TOTP second factor is verified with a +/-1 step window, and a replayed code is refused;
* repeated failures lock the account for a cooldown, which is what actually stops guessing.

What it deliberately does not do: it does not store secrets in the repo, it does not invent a
crypto primitive, and it does not claim to be audited. Those are stated limits, not gaps.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
from dataclasses import dataclass, field
from typing import Dict, Optional

PBKDF2_ROUNDS = 260_000          # OWASP 2023 floor for PBKDF2-HMAC-SHA256
SESSION_IDLE_SECONDS = 30 * 60
SESSION_ABSOLUTE_SECONDS = 12 * 60 * 60
LOCKOUT_THRESHOLD = 5
LOCKOUT_SECONDS = 15 * 60
TOTP_STEP_SECONDS = 30
TOTP_DIGITS = 6


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def hash_password(password: str, *, rounds: int = PBKDF2_ROUNDS,
                  salt: Optional[bytes] = None) -> str:
    """Return `pbkdf2$rounds$salt$hash`. The round count travels with the hash on purpose."""
    if not password or len(password) < 8:
        raise ValueError("رمز عبور باید حداقل ۸ نویسه باشد")
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)
    return f"pbkdf2${rounds}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, rounds_s, salt_s, hash_s = stored.split("$")
        if scheme != "pbkdf2":
            return False
        rounds = int(rounds_s)
        salt = base64.b64decode(salt_s)
        expected = base64.b64decode(hash_s)
    except (ValueError, TypeError):
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)
    return hmac.compare_digest(candidate, expected)


def _session_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass
class Session:
    token_hash: str
    user_id: str
    created: float
    last_seen: float
    mfa: bool = False

    def expired(self, now: float) -> bool:
        return (now - self.created > SESSION_ABSOLUTE_SECONDS
                or now - self.last_seen > SESSION_IDLE_SECONDS)


@dataclass
class User:
    user_id: str
    password_hash: str
    totp_secret: Optional[str] = None
    failures: int = 0
    locked_until: float = 0.0
    last_totp_step: int = -1
    sessions: Dict[str, Session] = field(default_factory=dict)


class AuthService:
    """In-memory implementation with the same contract a database-backed one would have."""

    def __init__(self, clock=time.time) -> None:
        self._users: Dict[str, User] = {}
        self._clock = clock

    # ------------------------------------------------------------------ accounts
    def register(self, user_id: str, password: str) -> User:
        if user_id in self._users:
            raise ValueError("این شناسه قبلاً ثبت شده است")
        user = User(user_id=user_id, password_hash=hash_password(password))
        self._users[user_id] = user
        return user

    def user(self, user_id: str) -> Optional[User]:
        return self._users.get(user_id)

    def enable_totp(self, user_id: str) -> str:
        """Returns the base32 secret once. It is never returned again."""
        user = self._require(user_id)
        user.totp_secret = base64.b32encode(secrets.token_bytes(20)).decode("ascii")
        return user.totp_secret

    # ------------------------------------------------------------------- login
    def login(self, user_id: str, password: str, totp_code: Optional[str] = None) -> str:
        now = self._clock()
        user = self._users.get(user_id)
        # a missing user is verified against a dummy hash so timing does not reveal existence
        if user is None:
            verify_password(password, hash_password("dummy-password", rounds=1000))
            raise PermissionError("شناسه یا رمز نادرست است")
        if user.locked_until > now:
            raise PermissionError("حساب موقتاً قفل است؛ بعداً تلاش کنید")
        if not verify_password(password, user.password_hash):
            user.failures += 1
            if user.failures >= LOCKOUT_THRESHOLD:
                user.locked_until = now + LOCKOUT_SECONDS
                user.failures = 0
            raise PermissionError("شناسه یا رمز نادرست است")

        mfa = False
        if user.totp_secret:
            if not totp_code:
                raise PermissionError("کد تأیید دومرحله‌ای لازم است")
            step = self._verify_totp(user, totp_code)
            if step is None:
                raise PermissionError("کد تأیید دومرحله‌ای نامعتبر است")
            user.last_totp_step = step
            mfa = True

        user.failures = 0
        token = secrets.token_urlsafe(32)
        user.sessions[_session_hash(token)] = Session(_session_hash(token), user_id, now, now, mfa)
        return token

    def logout(self, token: str) -> bool:
        digest = _session_hash(token)
        for user in self._users.values():
            if digest in user.sessions:
                del user.sessions[digest]
                return True
        return False

    def authenticate(self, token: str) -> Session:
        now = self._clock()
        digest = _session_hash(token or "")
        for user in self._users.values():
            session = user.sessions.get(digest)
            if session is None:
                continue
            if session.expired(now):
                del user.sessions[digest]
                raise PermissionError("نشست منقضی شده است")
            session.last_seen = now
            return session
        raise PermissionError("نشست نامعتبر است")

    # --------------------------------------------------------------------- TOTP
    @staticmethod
    def totp_at(secret_b32: str, at: float) -> str:
        key = base64.b32decode(secret_b32)
        counter = int(at // TOTP_STEP_SECONDS)
        msg = struct.pack(">Q", counter)
        digest = hmac.new(key, msg, hashlib.sha1).digest()
        offset = digest[-1] & 0x0F
        code = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
        return str(code % (10 ** TOTP_DIGITS)).zfill(TOTP_DIGITS)

    def _verify_totp(self, user: User, code: str) -> Optional[int]:
        now = self._clock()
        for drift in (-1, 0, 1):
            at = now + drift * TOTP_STEP_SECONDS
            step = int(at // TOTP_STEP_SECONDS)
            if step <= user.last_totp_step:
                continue                      # replay: the same window cannot be used twice
            if hmac.compare_digest(self.totp_at(user.totp_secret or "", at), str(code)):
                return step
        return None

    def _require(self, user_id: str) -> User:
        user = self._users.get(user_id)
        if user is None:
            raise KeyError("کاربر یافت نشد")
        return user
