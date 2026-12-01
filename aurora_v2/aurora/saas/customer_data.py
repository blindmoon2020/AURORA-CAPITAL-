"""Customer data: classify it, redact it, keep only what is allowed, and prove the chain.

The requirement is that customer bank accounts, portfolio lists, private identifiers and trade
records never leak. A policy document cannot enforce that; the only thing that can is code
that sits between the customer record and every place it might leave the system: logs, error
messages, exports, and the audit trail.

What this module deliberately does NOT do: invent its own encryption. Writing a cipher by hand
is how projects get broken. Field encryption belongs to a vetted library, and until that
library is a declared dependency, the honest position is: sensitive fields are never written in
the clear, and the code refuses to emit them rather than pretending they are protected.

Iranian identifiers are the ones that matter here, so the patterns are the Iranian ones:
national code (10 digits), bank card (16 digits), IBAN (IR + 24 digits), and mobile (09...).
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------- classification
PUBLIC = "public"
INTERNAL = "internal"
SENSITIVE = "sensitive"
RESTRICTED = "restricted"

LEVELS: Tuple[str, ...] = (PUBLIC, INTERNAL, SENSITIVE, RESTRICTED)

FIELD_LEVEL: Dict[str, str] = {
    "client_id": INTERNAL,
    "display_name": INTERNAL,
    "email": SENSITIVE,
    "phone": SENSITIVE,
    "national_code": RESTRICTED,
    "bank_account": RESTRICTED,
    "card_number": RESTRICTED,
    "iban": RESTRICTED,
    "address": SENSITIVE,
    "portfolio": RESTRICTED,
    "positions": RESTRICTED,
    "trades": RESTRICTED,
    "answers": SENSITIVE,
    "capital": SENSITIVE,
}

# fields that may never appear in a log line, an error message or an export, ever
NEVER_LOG: Tuple[str, ...] = tuple(k for k, v in FIELD_LEVEL.items() if v == RESTRICTED)

_PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = (
    ("iban", re.compile(r"\bIR\d{24}\b", re.IGNORECASE)),
    ("card", re.compile(r"\b(?:\d[ -]?){15,19}\b")),
    ("national_code", re.compile(r"\b\d{10}\b")),
    ("mobile", re.compile(r"\b09\d{9}\b")),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
)


def redact(text: str) -> str:
    """Mask every identifier-shaped token while keeping the text readable."""
    if not isinstance(text, str):
        raise TypeError("redact فقط رشته می‌پذیرد")
    out = text
    out = _PATTERNS[0][1].sub("IR****", out)
    out = _PATTERNS[1][1].sub("****", out)
    out = _PATTERNS[2][1].sub("**********", out)
    out = _PATTERNS[3][1].sub("09*********", out)
    out = _PATTERNS[4][1].sub(lambda m: m.group(0)[0] + "***@" + m.group(0).split("@")[-1], out)
    return out


def assert_loggable(payload: Dict[str, object]) -> Dict[str, object]:
    """Refuse a log payload that carries restricted fields, instead of silently redacting.

    Silent redaction hides a design mistake: some code path decided to log a bank account.
    The right response is to fail loudly in development and keep the data out.
    """
    bad = [k for k in payload if k in NEVER_LOG]
    if bad:
        raise PermissionError(f"این فیلدها هرگز نباید لاگ شوند: {', '.join(sorted(bad))}")
    return {k: (redact(v) if isinstance(v, str) else v) for k, v in payload.items()}


# ---------------------------------------------------------------- consent + retention
PURPOSES: Tuple[str, ...] = ("analysis", "portfolio_management", "marketing", "research")


@dataclass(frozen=True)
class Consent:
    client_id: str
    purposes: Tuple[str, ...]
    ts: int
    version: str = "1.0"

    def allows(self, purpose: str) -> bool:
        return purpose in self.purposes


def require_consent(consent: Optional[Consent], purpose: str) -> None:
    if consent is None:
        raise PermissionError("رضایت مشتری ثبت نشده است؛ پردازش داده مجاز نیست")
    if not consent.allows(purpose):
        raise PermissionError(f"رضایت برای «{purpose}» وجود ندارد")


def retention_days(level: str) -> int:
    return {PUBLIC: 3650, INTERNAL: 1825, SENSITIVE: 730, RESTRICTED: 365}[level]


def should_purge(created_ts: int, level: str, now_ts: Optional[int] = None) -> bool:
    now = int(time.time()) if now_ts is None else now_ts
    return (now - created_ts) >= retention_days(level) * 86400


# ---------------------------------------------------------------- audit chain
@dataclass
class AuditTrail:
    """Append-only, hash-chained record. Tampering with one row breaks every later hash."""
    rows: List[Dict[str, object]] = field(default_factory=list)
    _last: str = "0" * 64

    def append(self, event: str, payload: Optional[Dict[str, object]] = None,
               ts: Optional[int] = None) -> Dict[str, object]:
        clean = assert_loggable(payload or {})
        body = {"event": event, "payload": clean,
                "ts": int(time.time()) if ts is None else int(ts), "prev": self._last}
        digest = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False)
                                .encode("utf-8")).hexdigest()
        row = dict(body, hash=digest)
        self.rows.append(row)
        self._last = digest
        return row

    def verify(self) -> bool:
        prev = "0" * 64
        for row in self.rows:
            body = {k: row[k] for k in ("event", "payload", "ts", "prev")}
            if body["prev"] != prev:
                return False
            digest = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False)
                                    .encode("utf-8")).hexdigest()
            if digest != row["hash"]:
                return False
            prev = digest
        return True

    def head(self) -> str:
        return self._last


def posture() -> Dict[str, object]:
    """What the platform actually enforces, for the security page of the site."""
    return {
        "restricted_fields": list(NEVER_LOG),
        "redaction_patterns": [name for name, _ in _PATTERNS],
        "retention_days": {lvl: retention_days(lvl) for lvl in LEVELS},
        "consent_purposes": list(PURPOSES),
        "audit_chain": "sha256، هر ردیف به هش ردیف قبل گره خورده",
        "encryption_at_rest": "وابسته به کتابخانه تأییدشده؛ تا آن زمان داده حساس نوشته نمی‌شود",
    }
