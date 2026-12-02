"""Named model portfolios, and money in more than one currency.

Two design rules:

* a client is never handed a bare percentage. They are handed a *named model* from a published
  catalogue, with the weights, the reason, and the currency they actually think in;
* no exchange rate is ever invented. Rates arrive as an argument. A missing rate is reported
  as a gap, because a guessed FX rate in a portfolio proposal is a silent loss of money.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from aurora.advice import psychometrics as psy


@dataclass(frozen=True)
class ModelPortfolio:
    key: str
    label: str
    weights: Dict[str, float]
    horizon_years: str
    summary: str
    drawdown_expectation: str


MODELS: Tuple[ModelPortfolio, ...] = (
    ModelPortfolio(
        "capital_guard", "نگهبان سرمایه",
        {"cash": 0.30, "fixed_income": 0.50, "commodity": 0.10, "equity": 0.08, "other": 0.02},
        "۶ تا ۱۲ ماه",
        "هدف حفظ قدرت خرید است، نه رشد. نوسان کم و قابل تحمل.",
        "افت مورد انتظار در سال بد: ۵ تا ۸ درصد",
    ),
    ModelPortfolio(
        "income_core", "درآمد ثابت هسته",
        {"fixed_income": 0.45, "cash": 0.15, "equity": 0.22, "commodity": 0.12,
         "crypto": 0.02, "other": 0.04},
        "۱ تا ۲ سال",
        "جریان درآمدی پایدار با مشارکت محدود در رشد بازار.",
        "افت مورد انتظار در سال بد: ۸ تا ۱۲ درصد",
    ),
    ModelPortfolio(
        "balanced_lite", "متعادل سبک",
        {"fixed_income": 0.35, "equity": 0.35, "commodity": 0.14, "cash": 0.10,
         "crypto": 0.03, "other": 0.03},
        "۲ تا ۳ سال",
        "نسخه محتاط‌تر سبد متعادل برای کسی که افت ۱۵٪ را هنوز آزارنده می‌داند.",
        "افت مورد انتظار در سال بد: ۱۰ تا ۱۵ درصد",
    ),
    ModelPortfolio(
        "balanced", "متعادل",
        {"equity": 0.45, "fixed_income": 0.28, "commodity": 0.14, "cash": 0.07,
         "crypto": 0.03, "other": 0.03},
        "۳ تا ۵ سال",
        "رشد متوسط با نوسان قابل قبول؛ ستون فقرات پیشنهاد برای بیشتر مشتریان.",
        "افت مورد انتظار در سال بد: ۱۲ تا ۱۸ درصد",
    ),
    ModelPortfolio(
        "growth", "رشد",
        {"equity": 0.60, "fixed_income": 0.15, "commodity": 0.12, "cash": 0.05,
         "crypto": 0.05, "other": 0.03},
        "۵ تا ۷ سال",
        "رشد سرمایه با پذیرش افت‌های بزرگ‌تر در دوره‌های بحرانی.",
        "افت مورد انتظار در سال بد: ۲۰ تا ۲۸ درصد",
    ),
    ModelPortfolio(
        "global_equity", "سهام جهانی",
        {"equity": 0.78, "commodity": 0.10, "fixed_income": 0.05, "cash": 0.03,
         "crypto": 0.02, "other": 0.02},
        "۷ سال و بیشتر",
        "حداکثر مشارکت در رشد بازارهای سهام، با نوسان بالا.",
        "افت مورد انتظار در سال بد: ۳۰ تا ۴۰ درصد",
    ),
    ModelPortfolio(
        "satellite", "ماهواره‌ای تهاجمی",
        {"equity": 0.70, "crypto": 0.12, "commodity": 0.10, "cash": 0.05, "other": 0.03},
        "۷ سال و بیشتر",
        "سهام متمرکز به‌همراه دارایی‌های پرنوسان؛ فقط برای بخش کوچکی از سرمایه مناسب است.",
        "افت مورد انتظار در سال بد: ۳۵ تا ۵۰ درصد",
    ),
)

MODEL_INDEX: Dict[str, ModelPortfolio] = {m.key: m for m in MODELS}


def model(key: str) -> ModelPortfolio:
    if key not in MODEL_INDEX:
        raise KeyError(f"مدل ناشناخته: {key}")
    return MODEL_INDEX[key]


@dataclass(frozen=True)
class Proposal:
    model: ModelPortfolio
    weights: Dict[str, float]          # after the client's caps are applied
    notes: List[str]


def propose(profile: psy.PsychProfile, risk_scale: float = 1.0) -> List[Proposal]:
    """Every segment gets its default model plus alternatives, all capped by the segment."""
    seg = psy.segment_for(profile.overall)
    out: List[Proposal] = []
    for key in seg.models:
        m = model(key)
        weights, notes = _apply_caps(m.weights, seg.risk_asset_cap * risk_scale)
        out.append(Proposal(model=m, weights=weights, notes=notes))
    return out


RISK_ASSETS = ("equity", "commodity", "crypto", "other")


def _apply_caps(weights: Dict[str, float], cap: float) -> Tuple[Dict[str, float], List[str]]:
    risky = sum(weights.get(k, 0.0) for k in RISK_ASSETS)
    notes: List[str] = []
    if risky <= cap + 1e-12:
        total = sum(weights.values())
        return {k: round(v / total, 4) for k, v in weights.items() if v > 0}, notes

    factor = cap / risky if risky else 0.0
    scaled = {k: v * factor if k in RISK_ASSETS else v for k, v in weights.items()}
    freed = risky - cap
    scaled["fixed_income"] = scaled.get("fixed_income", 0.0) + freed * 0.65
    scaled["cash"] = scaled.get("cash", 0.0) + freed * 0.35
    total = sum(scaled.values())
    notes.append(f"سقف دارایی پرریسک این دسته {cap:.0%} است؛ "
                 f"{freed:.0%} به درآمد ثابت و نقد منتقل شد")
    out = {k: round(v / total, 4) for k, v in scaled.items() if v > 0}
    # rounding to four decimals can push the risky sleeve a hair over the cap; trim the largest
    # risky bucket so the published number never violates the client's own limit
    risky_after = sum(out.get(k, 0.0) for k in RISK_ASSETS)
    excess = round(risky_after - cap, 6)
    if excess > 0:
        biggest = max(RISK_ASSETS, key=lambda k: out.get(k, 0.0))
        out[biggest] = round(out.get(biggest, 0.0) - excess, 6)
        out["cash"] = round(out.get("cash", 0.0) + excess, 6)
    return {k: v for k, v in out.items() if v > 0}, notes


# ------------------------------------------------------------------ currency
CURRENCIES: Dict[str, Dict[str, object]] = {
    "IRR": {"label": "ریال ایران", "symbol": "﷼", "decimals": 0, "peg": None},
    "AED": {"label": "درهم امارات", "symbol": "د.إ", "decimals": 2, "peg": "USD"},
    "SAR": {"label": "ریال عربستان", "symbol": "﷼", "decimals": 2, "peg": "USD"},
    "IQD": {"label": "دینار عراق", "symbol": "ع.د", "decimals": 0, "peg": "USD"},
    "USD": {"label": "دلار آمریکا", "symbol": "$", "decimals": 2, "peg": None},
    "EUR": {"label": "یورو", "symbol": "€", "decimals": 2, "peg": None},
    "CHF": {"label": "فرانک سوئیس", "symbol": "CHF", "decimals": 2, "peg": None},
    "USDT": {"label": "تتر", "symbol": "₮", "decimals": 2, "peg": "USD"},
    "USDC": {"label": "استیبل‌کوین USDC", "symbol": "USDC", "decimals": 2, "peg": "USD"},
}


def convert(amount: float, source: str, target: str,
            rates: Dict[str, float]) -> float:
    """rates maps currency -> units per 1 USD. Missing rates raise instead of guessing."""
    if source not in CURRENCIES or target not in CURRENCIES:
        raise KeyError(f"ارز پشتیبانی نمی‌شود: {source}->{target}")
    if source == target:
        return float(amount)
    missing = [c for c in (source, target) if c != "USD" and c not in rates]
    if missing:
        raise ValueError(f"نرخ تبدیل برای {', '.join(missing)} موجود نیست؛ عدد حدسی مجاز نیست")
    per_usd_source = 1.0 if source == "USD" else rates[source]
    per_usd_target = 1.0 if target == "USD" else rates[target]
    usd = amount / per_usd_source
    return usd * per_usd_target


def stablecoin_note(code: str) -> Optional[str]:
    if code in ("USDT", "USDC"):
        return ("این دارایی به دلار لنگر انداخته اما تضمین قانونی ندارد؛ "
                "ریسک ناشر و ریسک انسداد حساب باید در سبد دیده شود")
    return None
