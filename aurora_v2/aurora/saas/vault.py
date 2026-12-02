"""Field-level encryption for customer data, with a deliberate refusal path.

A platform that stores identity numbers, bank accounts and portfolio holdings has exactly one
acceptable default: encrypted at rest, authenticated, with the key outside the database.

This module does NOT implement cryptography. AES-256-GCM comes from `cryptography`, a library
audited for this purpose. If the library is absent the vault **fails closed**: it raises rather
than writing plaintext, because a silent fallback to "store it anyway" is how customer data
leaks. The deployment requirement is therefore explicit and testable.

Key material: `AURORA_VAULT_KEY`, base64 of 32 random bytes. It is never derived from a
password by default, because a passphrase that a human can remember is a passphrase an
attacker can guess.
"""
from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from typing import Dict, Optional

AAD_PREFIX = b"aurora-vault-v1:"


class CryptoUnavailable(RuntimeError):
    """Raised when encryption is required but the crypto library is not installed."""


class VaultError(RuntimeError):
    """Raised for key problems and for tampered ciphertext."""


def _load_aesgcm():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # type: ignore
        return AESGCM
    except Exception:  # pragma: no cover - depends on the deployment image
        return None


def available() -> bool:
    return _load_aesgcm() is not None


def _key_from_env(env: Optional[Dict[str, str]] = None) -> bytes:
    env = env if env is not None else os.environ
    raw = env.get("AURORA_VAULT_KEY", "")
    if not raw:
        raise VaultError("کلید AURORA_VAULT_KEY تنظیم نشده است")
    try:
        key = base64.b64decode(raw, validate=True)
    except Exception as exc:
        raise VaultError("AURORA_VAULT_KEY باید base64 معتبر باشد") from exc
    if len(key) != 32:
        raise VaultError("طول کلید باید ۳۲ بایت (AES-256) باشد")
    return key


@dataclass
class Vault:
    key: bytes

    @classmethod
    def from_env(cls, env: Optional[Dict[str, str]] = None) -> "Vault":
        if not available():
            raise CryptoUnavailable(
                "کتابخانه cryptography نصب نیست؛ ذخیره داده حساس انجام نمی‌شود. "
                "نصب: pip install cryptography")
        return cls(key=_key_from_env(env))

    def seal(self, plaintext: str, field_name: str) -> str:
        AESGCM = _load_aesgcm()
        if AESGCM is None:
            raise CryptoUnavailable("رمزنگاری در دسترس نیست")
        if not isinstance(plaintext, str):
            raise TypeError("فقط رشته رمز می‌شود")
        nonce = os.urandom(12)
        aad = AAD_PREFIX + field_name.encode("utf-8")
        blob = AESGCM(self.key).encrypt(nonce, plaintext.encode("utf-8"), aad)
        return base64.b64encode(nonce + blob).decode("ascii")

    def open(self, sealed: str, field_name: str) -> str:
        AESGCM = _load_aesgcm()
        if AESGCM is None:
            raise CryptoUnavailable("رمزنگاری در دسترس نیست")
        try:
            raw = base64.b64decode(sealed, validate=True)
        except Exception as exc:
            raise VaultError("داده رمزشده معتبر نیست") from exc
        if len(raw) < 13:
            raise VaultError("داده رمزشده کوتاه‌تر از حد مجاز است")
        nonce, blob = raw[:12], raw[12:]
        aad = AAD_PREFIX + field_name.encode("utf-8")
        try:
            return AESGCM(self.key).decrypt(nonce, blob, aad).decode("utf-8")
        except Exception as exc:
            raise VaultError("رمزگشایی ناموفق: کلید یا داده دستکاری شده است") from exc


def self_check() -> Dict[str, object]:
    """Deployment probe: what the platform will do with sensitive fields right now."""
    if not available():
        return {"status": "fail_closed", "reason": "cryptography نصب نیست",
                "sensitive_storage": False}
    try:
        _key_from_env()
    except VaultError as exc:
        return {"status": "fail_closed", "reason": str(exc), "sensitive_storage": False}
    return {"status": "ok", "sensitive_storage": True, "algorithm": "AES-256-GCM"}
