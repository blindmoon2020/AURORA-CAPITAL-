"""Review cadence: every horizon the owner asked for, with a concrete instruction, not a chart.

The platform must be able to say, on a daily, weekly, monthly, quarterly, semi-annual and annual
basis, *which* holding to buy or sell, *how much*, at *what price*, and *why*. This module builds
those instructions from the gap between the current book and the target weights, plus the risk
triggers that outrank any rebalance.

Two rules keep it honest:

* An instruction always carries an amount and a price basis. "Reduce equity" is not advice.
* A trigger (stop, drawdown brake, drift beyond tolerance) is reported as a trigger. A calendar
  review is not allowed to dress itself up as an urgent signal.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

CADENCES: Tuple[str, ...] = ("daily", "weekly", "monthly", "quarterly", "semiannual", "annual")

# how far a sleeve may drift from target before the cadence acts on it
DRIFT_TOLERANCE: Dict[str, float] = {
    "daily": 0.10,        # only a real break, not noise
    "weekly": 0.07,
    "monthly": 0.05,
    "quarterly": 0.03,
    "semiannual": 0.03,
    "annual": 0.02,
}

@dataclass(frozen=True)
class Instruction:
    symbol: str
    side: str                    # "buy" / "sell"
    weight_delta: float          # signed, share of portfolio
    amount: float                # money, in the client's currency
    units: Optional[float]       # None when the price is unknown
    price_basis: Optional[float]
    reason: str
    urgency: str                 # "trigger" / "scheduled"

    def line(self) -> str:
        price = f"@ {self.price_basis:,.2f}" if self.price_basis else "@ قیمت نامعلوم"
        return (f"{self.side} {self.symbol} {abs(self.weight_delta):.2%} "
                f"({abs(self.amount):,.0f}) {price} · {self.reason}")


@dataclass
class Review:
    cadence: str
    as_of: str
    instructions: List[Instruction] = field(default_factory=list)
    triggers: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        return not self.instructions and not self.triggers

    def to_dict(self) -> Dict[str, object]:
        return {
            "cadence": self.cadence,
            "as_of": self.as_of,
            "triggers": self.triggers,
            "notes": self.notes,
            "instructions": [i.__dict__ for i in self.instructions],
            "lines": [i.line() for i in self.instructions],
        }


def _triggers(current: Dict[str, float], caps: Dict[str, float],
              drawdown_pct: float, stop_breaches: List[str]) -> List[str]:
    out: List[str] = []
    for symbol in stop_breaches:
        out.append(f"{symbol}: حد ضرر لمس شد؛ بستن فوری پیش از هر بازبینی دیگری")
    if drawdown_pct >= caps.get("max_drawdown_pct", 100.0):
        out.append(f"افت {drawdown_pct:.1f}% به سقف مجاز رسید؛ کاهش ریسک اجباری است")
    risky = sum(v for k, v in current.items() if k not in ("cash", "fixed_income"))
    if risky > caps.get("risk_asset_cap", 1.0) + 1e-9:
        out.append(f"سهم دارایی پرریسک {risky:.1%} از سقف "
                   f"{caps['risk_asset_cap']:.0%} گذشت")
    return out


def review(cadence: str, current: Dict[str, float], target: Dict[str, float],
           capital: float, prices: Optional[Dict[str, float]] = None,
           caps: Optional[Dict[str, float]] = None,
           drawdown_pct: float = 0.0, stop_breaches: Optional[List[str]] = None,
           as_of: str = "") -> Review:
    if cadence not in CADENCES:
        raise ValueError(f"دوره بازبینی ناشناخته: {cadence}")
    prices = prices or {}
    caps = caps or {}
    out = Review(cadence=cadence, as_of=as_of)

    out.triggers.extend(_triggers(current, caps, drawdown_pct, stop_breaches or []))
    tolerance = DRIFT_TOLERANCE[cadence] * (0.5 if out.triggers else 1.0)

    for sleeve in sorted(set(current) | set(target)):
        have = current.get(sleeve, 0.0)
        want = target.get(sleeve, 0.0)
        delta = want - have
        if abs(delta) < tolerance:
            continue
        price = prices.get(sleeve)
        out.instructions.append(Instruction(
            symbol=sleeve,
            side="buy" if delta > 0 else "sell",
            weight_delta=round(delta, 4),
            amount=round(abs(delta) * capital, 2),
            units=round(abs(delta) * capital / price, 4) if price else None,
            price_basis=price,
            reason=("اصلاح به وزن هدف" if not out.triggers else "کاهش ریسک پس از تریگر"),
            urgency="trigger" if out.triggers else "scheduled",
        ))

    if not out.instructions and not out.triggers:
        out.notes.append("هیچ اقدامی لازم نیست؛ سبد در محدوده هدف است")
    return out
