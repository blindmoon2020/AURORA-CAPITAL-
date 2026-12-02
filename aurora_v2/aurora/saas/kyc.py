"""KYC: what we can actually verify, and what we refuse to pretend to verify.

The honest shape of identity verification in a platform like this:

* there are levels (L0 nothing, L1 contact, L2 document + liveness, L3 address/proof of funds),
  and each product action requires a minimum level. Trading is not enabled at L1;
* the checks we can run locally are deterministic and testable: national-ID checksum, card
  Luhn, IBAN shape, date of birth >= 18, document expiry, name normalisation;
* sanctions and PEP screening need a paid provider. The result is `unavailable`, never
  `clear`. A compliance officer must see "not screened" rather than a false green tick.

Nothing in this module stores an identity document. It returns a verdict plus the minimum
data needed to justify it; persistence belongs to the vault (encrypted) and the audit log.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple

from aurora import privacy

L0, L1, L2, L3 = "L0", "L1", "L2", "L3"
LEVEL_ORDER = {L0: 0, L1: 1, L2: 2, L3: 3}

LEVEL_LABELS = {
    L0: "بدون احراز هویت",
    L1: "تماس تأییدشده (ایمیل و موبایل)",
    L2: "مدرک هویتی و تطبیق چهره",
    L3: "اثبات نشانی و منبع وجوه",
}

# what each action needs. Read this before enabling a button in the UI.
ACTION_REQUIREMENTS: Dict[str, str] = {
    "view_demo": L0,
    "risk_assessment": L0,
    "proposal_preview": L1,
    "open_portfolio": L2,
    "deposit": L2,
    "trade": L2,
    "withdraw": L3,
}

SANCTIONS_PROVIDER = None          # wired to a paid screening API when one is funded


@dataclass
class Check:
    name: str
    passed: bool
    detail: str
    blocking: bool = True


@dataclass
class Identity:
    full_name: str
    birth_date: Optional[str] = None          # ISO yyyy-mm-dd
    national_id: Optional[str] = None         # 10-digit Iranian code, or passport number
    country: str = "IR"
    doc_type: Optional[str] = None            # "passport" | "national_id" | "residence"
    doc_number: Optional[str] = None
    doc_expiry: Optional[str] = None          # ISO
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    iban: Optional[str] = None
    card_number: Optional[str] = None
    liveness_passed: bool = False
    proof_of_address: bool = False
    source_of_funds: Optional[str] = None


@dataclass
class KYCResult:
    level: str
    checks: List[Check] = field(default_factory=list)
    sanctions: str = "unavailable"
    pep: str = "unavailable"
    notes: List[str] = field(default_factory=list)

    @property
    def blockers(self) -> List[str]:
        return [f"{c.name}: {c.detail}" for c in self.checks if c.blocking and not c.passed]

    def allows(self, action: str) -> bool:
        need = ACTION_REQUIREMENTS.get(action, L3)
        return LEVEL_ORDER[self.level] >= LEVEL_ORDER[need] and not self.blockers


def _norm_name(name: str) -> str:
    n = unicodedata.normalize("NFKC", name or "").strip()
    n = re.sub(r"\s+", " ", n)
    return n


def _age(birth: str, today: date) -> Optional[int]:
    try:
        b = datetime.strptime(birth, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
    return today.year - b.year - ((today.month, today.day) < (b.month, b.day))


def _iban_ok(iban: str) -> bool:
    raw = re.sub(r"\s+", "", iban or "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", raw):
        return False
    rearranged = raw[4:] + raw[:4]
    digits = "".join(str(int(ch, 36)) for ch in rearranged)
    return int(digits) % 97 == 1


def verify(identity: Identity, today: Optional[date] = None) -> KYCResult:
    today = today or date.today()
    checks: List[Check] = []
    notes: List[str] = []

    name = _norm_name(identity.full_name)
    checks.append(Check("نام کامل", len(name.split()) >= 2,
                        "نام و نام خانوادگی ثبت شد" if len(name.split()) >= 2
                        else "نام کامل نیست؛ حداقل نام و نام خانوادگی لازم است"))

    age = _age(identity.birth_date or "", today)
    checks.append(Check("سن", age is not None and age >= 18,
                        f"سن {age}" if age is not None else "تاریخ تولد نامعتبر است"))

    if identity.country == "IR" and identity.national_id:
        ok = privacy.iran_national_id_valid(identity.national_id)
        checks.append(Check("کد ملی", ok, "کد ملی معتبر است" if ok else "چکسام کد ملی نمی‌خواند"))

    if identity.doc_type and identity.doc_number:
        checks.append(Check("مدرک هویتی", True, f"{identity.doc_type} ثبت شد"))
        if identity.doc_expiry:
            try:
                exp = datetime.strptime(identity.doc_expiry, "%Y-%m-%d").date()
                checks.append(Check("اعتبار مدرک", exp > today,
                                    "مدرک منقضی شده است" if exp <= today else "مدرک معتبر است"))
            except ValueError:
                checks.append(Check("اعتبار مدرک", False, "تاریخ انقضا نامعتبر است"))
    else:
        checks.append(Check("مدرک هویتی", False, "مدرک هویتی ثبت نشده است"))

    checks.append(Check("تطبیق چهره", identity.liveness_passed,
                        "تطبیق چهره انجام شد" if identity.liveness_passed
                        else "تطبیق چهره انجام نشده است"))

    if identity.card_number:
        ok = privacy.luhn(identity.card_number)
        checks.append(Check("شماره کارت", ok, "شماره کارت معتبر است" if ok else "شماره کارت نامعتبر است"))

    if identity.iban:
        ok = _iban_ok(identity.iban)
        checks.append(Check("شبا/IBAN", ok, "شبا معتبر است" if ok else "شبا معتبر نیست"))

    if identity.phone:
        ok = bool(re.fullmatch(r"\+?\d{10,15}", re.sub(r"[\s-]", "", identity.phone)))
        checks.append(Check("موبایل", ok, "شماره موبایل ثبت شد" if ok else "شماره موبایل نامعتبر است",
                            blocking=False))

    if identity.email:
        ok = bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", identity.email))
        checks.append(Check("ایمیل", ok, "ایمیل ثبت شد" if ok else "ایمیل نامعتبر است",
                            blocking=False))

    if identity.proof_of_address:
        checks.append(Check("اثبات نشانی", True, "مدرک نشانی ثبت شد", blocking=False))
    if identity.source_of_funds:
        checks.append(Check("منبع وجوه", True, identity.source_of_funds, blocking=False))

    # level from what actually passed
    blocking_failures = [c for c in checks if c.blocking and not c.passed]
    contact_ok = any(c.name in ("موبایل", "ایمیل") and c.passed for c in checks)
    if blocking_failures:
        level = L1 if contact_ok else L0
    elif identity.proof_of_address and identity.source_of_funds:
        level = L3
    else:
        level = L2

    if SANCTIONS_PROVIDER is None:
        notes.append("پایش تحریم و PEP انجام نشده است؛ نتیجه «نامشخص» است نه «پاک»")
    notes.append("مدارک هویتی در این ماژول ذخیره نمی‌شوند؛ فقط حکم و دلیل نگه داشته می‌شود")

    return KYCResult(level=level, checks=checks, notes=notes)


def summary(result: KYCResult) -> Dict[str, object]:
    return {
        "level": result.level,
        "level_label": LEVEL_LABELS[result.level],
        "allowed_actions": [a for a in ACTION_REQUIREMENTS if result.allows(a)],
        "blockers": result.blockers,
        "sanctions": result.sanctions,
        "pep": result.pep,
        "notes": result.notes,
        "checks": [{"name": c.name, "passed": c.passed, "detail": c.detail,
                    "blocking": c.blocking} for c in result.checks],
    }
