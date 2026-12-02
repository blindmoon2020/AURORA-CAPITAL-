"""The client-facing endpoints: assessment, identity, proposal, languages.

Kept apart from `api.py` so the onboarding surface can grow without touching the read-only
status surface. Every function returns JSON-ready dicts and raises on bad input; the HTTP layer
turns exceptions into 400s with the message, never a traceback.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from aurora.advice import holdings as hd
from aurora.advice import models as mdl
from aurora.advice import psychometrics as psy
from aurora.saas import kyc, vault
from aurora.web import i18n


def languages() -> Dict[str, Any]:
    return {"default": i18n.DEFAULT_LOCALE, "locales": i18n.supported(),
            "missing": i18n.missing_keys()}


def assessment_form(locale: str = i18n.DEFAULT_LOCALE) -> Dict[str, Any]:
    return {"locale": locale, "items": psy.questionnaire_payload(),
            "dimensions": [{"key": d, "label": psy.DIMENSION_LABELS[d]} for d in psy.DIMENSIONS],
            "segments": [{"key": s.key, "label": s.label, "min": s.min_score,
                          "max": min(s.max_score, 100), "risk_cap": s.risk_asset_cap,
                          "models": list(s.models)} for s in psy.SEGMENTS]}


def assess(payload: Dict[str, Any]) -> Dict[str, Any]:
    answers = payload.get("answers") or {}
    if not isinstance(answers, dict):
        raise ValueError("پاسخ‌ها باید به شکل شناسه‌پرسش → شماره گزینه باشند")
    clean = {str(k): int(v) for k, v in answers.items()}
    profile = psy.assess(clean)
    return {
        "overall": profile.overall,
        "segment": profile.segment,
        "segment_label": profile.segment_label,
        "scores": profile.scores,
        "flags": list(profile.flags),
        "consistency": profile.consistency,
        "straight_lining": profile.straight_lining,
        "models": list(profile.models),
    }


def identity_check(payload: Dict[str, Any]) -> Dict[str, Any]:
    data = payload.get("identity") or {}
    if not isinstance(data, dict):
        raise ValueError("بدنه احراز هویت باید شیء باشد")
    allowed = set(kyc.Identity.__dataclass_fields__)      # type: ignore[attr-defined]
    ident = kyc.Identity(**{k: v for k, v in data.items() if k in allowed})
    result = kyc.verify(ident)
    out = kyc.summary(result)
    out["vault"] = vault.self_check()
    return out


def proposal(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Segment -> named models -> detailed holdings in the client's own currency."""
    answers = payload.get("answers") or {}
    if not answers:
        raise ValueError("برای پیشنهاد سبد، ارزیابی روان‌شناختی لازم است")
    profile = psy.assess({str(k): int(v) for k, v in answers.items()})

    capital = float(payload.get("capital") or 0.0)
    currency = str(payload.get("currency") or "USD").upper()
    if capital <= 0:
        raise ValueError("سرمایه باید بزرگ‌تر از صفر باشد")
    if currency not in mdl.CURRENCIES:
        raise ValueError(f"ارز پشتیبانی نمی‌شود: {currency}")

    plans: List[Dict[str, Any]] = []
    for prop in mdl.propose(profile):
        detail = hd.expand(prop.weights, capital, prices=payload.get("prices") or {},
                           max_single=payload.get("max_single") or 0.0)
        plans.append({
            "model": prop.model.key,
            "label": prop.model.label,
            "horizon": prop.model.horizon_years,
            "summary": prop.model.summary,
            "drawdown_expectation": prop.model.drawdown_expectation,
            "weights": prop.weights,
            "notes": prop.notes,
            "holdings": [{"symbol": h.symbol, "name": h.name, "class": h.asset_class,
                          "venue": h.venue, "country": h.country,
                          "weight": round(h.weight, 4), "notional": round(h.notional, 2)}
                         for h in detail.holdings],
            "gaps": detail.gaps,
        })

    return {
        "segment": profile.segment,
        "segment_label": profile.segment_label,
        "overall": profile.overall,
        "capital": capital,
        "currency": currency,
        "currency_label": mdl.CURRENCIES[currency]["label"],
        "stablecoin_note": mdl.stablecoin_note(currency),
        "plans": plans,
        "disclaimer": "پیشنهاد با دلیل است، نه وعده سود؛ هیچ بازدهی تضمین نمی‌شود",
    }
