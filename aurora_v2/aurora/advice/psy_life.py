"""Part 2 of the assessment: turns the life items into hard limits on the portfolio.

The rule this module exists to enforce: a client's *situation* can lower the risk he is allowed
to take, and nothing can raise it above what his psychology already allows. Risk is the minimum
of "what he can tolerate" and "what his life can absorb", never the average.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from aurora.advice import psychometrics as psy
from aurora.advice import psy_life_items as life


@dataclass(frozen=True)
class LifeProfile:
    scores: Dict[str, float]
    liquidity_need: str            # low / medium / high
    obligations_level: str         # low / medium / high
    experience_level: str          # none / basic / solid / veteran
    history_risk: str              # calm / reactive / panic
    risk_multiplier: float         # 0.4 .. 1.0 applied to the psychological cap
    flags: Tuple[str, ...]


def _avg(items, answers: Dict[str, int], dim: str) -> float:
    vals = []
    for it in items:
        if it.dimension != dim or it.id not in answers:
            continue
        idx = answers[it.id]
        if not isinstance(idx, int) or not 0 <= idx < len(it.options):
            raise ValueError(f"پاسخ نامعتبر برای {it.id}: {idx!r}")
        value = (len(it.options) - 1 - idx) if it.reverse else idx
        vals.append(value / (len(it.options) - 1) * 100.0)
    if not vals:
        raise ValueError(f"بخش {dim} پاسخ ندارد؛ بدون آن سقف ریسک قابل تعیین نیست")
    return sum(vals) / len(vals)


def assess_life(answers: Dict[str, int]) -> LifeProfile:
    exp = _avg(life.LIFE_ITEMS, answers, life.EXPERIENCE)
    liq = _avg(life.LIFE_ITEMS, answers, life.LIQUIDITY)
    obl = _avg(life.LIFE_ITEMS, answers, life.OBLIGATIONS)
    hist = _avg(life.LIFE_ITEMS, answers, life.HISTORY)

    flags = []
    # liquidity and obligations pull risk DOWN; experience and a calm history do not pull it up
    # beyond 1.0, because past calm is not evidence of future tolerance
    multiplier = 1.0
    if liq < 40:
        multiplier *= 0.6
        flags.append("نیاز نقدینگی بالا: بخش بزرگی از سرمایه باید در دسترس بماند")
    elif liq < 65:
        multiplier *= 0.8
        flags.append("نیاز نقدینگی متوسط: ذخیره نقدی حداقل دو برابر معمول")
    if obl < 40:
        multiplier *= 0.7
        flags.append("تعهدات سنگین: سقف ریسک به‌طور خودکار کاهش یافت")
    if hist < 40:
        multiplier *= 0.85
        flags.append("واکنش هیجانی در ضرر قبلی: قفل فروش اضطراری لازم است")
    if exp < 25:
        multiplier *= 0.9
        flags.append("تجربه بازار کم: ابزارهای پیچیده در پیشنهاد حذف شدند")

    multiplier = max(0.4, min(1.0, multiplier))
    return LifeProfile(
        scores={"experience": round(exp, 1), "liquidity": round(liq, 1),
                "obligations": round(obl, 1), "history": round(hist, 1)},
        liquidity_need="high" if liq < 40 else ("medium" if liq < 65 else "low"),
        obligations_level="high" if obl < 40 else ("medium" if obl < 65 else "low"),
        experience_level=("none" if exp < 25 else "basic" if exp < 50 else
                          "solid" if exp < 75 else "veteran"),
        history_risk="panic" if hist < 40 else ("reactive" if hist < 65 else "calm"),
        risk_multiplier=round(multiplier, 2),
        flags=tuple(flags),
    )


def combine(psych: psy.PsychProfile, life_profile: LifeProfile) -> Dict[str, object]:
    """The published cap is the tighter of the two: psychology says what he can stand, life says
    what he can afford. A high-tolerance client with a house deposit due in a year is a cautious
    client, and the platform must say so instead of flattering him."""
    base = psy.segment_for(psych.overall)
    effective_cap = round(base.risk_asset_cap * life_profile.risk_multiplier, 3)
    tightened = effective_cap < base.risk_asset_cap - 1e-9
    return {
        "segment": base.key,
        "segment_label": base.label,
        "psychological_cap": base.risk_asset_cap,
        "life_multiplier": life_profile.risk_multiplier,
        "effective_risk_cap": effective_cap,
        "tightened": tightened,
        "reason": ("سقف به دلیل شرایط زندگی کاهش یافت" if tightened
                   else "سقف روان‌شناختی بدون کاهش اعمال شد"),
        "flags": list(psych.flags) + list(life_profile.flags),
    }
