"""The behavioural half of suitability: what the client will actually do under stress.

A risk score alone answers "how much can this person afford to lose". It does not answer the
question that decides whether the plan survives contact with a drawdown: will this person
abandon the plan at the bottom? That is a behaviour problem, and behaviour is measured, not
assumed.

Four dimensions, twelve items, three per dimension. Two items are reverse-scored on purpose:
a client who answers "never" to every question is not disciplined, they are agreeing with the
questionnaire, and the reverse item catches it.

The output is not a label. It is a set of *rules* the portfolio must obey for this client,
which the allocation layer reads directly, plus a roadmap that says when the plan is reviewed.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------- dimensions
TOLERANCE = "تحمل ریسک"
LOSS_AVERSION = "پرهیز از زیان"
DISCIPLINE = "نظم اجرا"
KNOWLEDGE = "دانش بازار"

DIMENSIONS: Tuple[str, ...] = (TOLERANCE, LOSS_AVERSION, DISCIPLINE, KNOWLEDGE)

DIMENSION_LABELS: Dict[str, str] = {
    TOLERANCE: "تحمل ریسک و نوسان",
    LOSS_AVERSION: "واکنش به زیان (هرچه بالاتر، حساس‌تر)",
    DISCIPLINE: "نظم در اجرای برنامه",
    KNOWLEDGE: "دانش و تجربه بازار",
}


@dataclass(frozen=True)
class Item:
    id: str
    dimension: str
    text: str
    options: Tuple[str, ...]        # four options, ascending in the dimension's raw scale
    reverse: bool = False           # reverse-scored: agreement means LESS of the trait
    weight: float = 1.0


ITEMS: Tuple[Item, ...] = (
    Item("t1", TOLERANCE, "سبد شما در یک ماه ۱۵٪ افت می‌کند. واکنش واقعی شما چیست؟",
         ("همه را می‌فروشم", "بخشی را می‌فروشم", "نگه می‌دارم و صبر می‌کنم",
          "اگر تحلیل پابرجا باشد اضافه می‌کنم")),
    Item("t2", TOLERANCE, "بیشترین افت‌ای که حاضرید ببینید و برنامه را رها نکنید؟",
         ("۵٪", "۱۰٪", "۲۰٪", "بیش از ۳۰٪")),
    Item("t3", TOLERANCE, "افق زمانی این پول چقدر است؟",
         ("کمتر از ۶ ماه", "۶ تا ۱۸ ماه", "۱۸ ماه تا ۳ سال", "بیش از ۳ سال")),

    Item("l1", LOSS_AVERSION, "زیان ۱۰ میلیونی را چقدر سنگین‌تر از سود ۱۰ میلیونی حس می‌کنید؟",
         ("تقریباً برابر", "کمی سنگین‌تر", "دو برابر", "خیلی بیشتر، شب را بیدار می‌مانم")),
    Item("l2", LOSS_AVERSION, "اگر معامله‌ای وارد زیان شود، معمولاً چه می‌کنید؟",
         ("طبق حد ضرر خارج می‌شوم", "کمی صبر می‌کنم", "حد ضرر را جابه‌جا می‌کنم",
          "بیشتر می‌خرم تا میانگین پایین بیاید")),
    Item("l3", LOSS_AVERSION, "به زیان‌های قبلی چقدر فکر می‌کنید؟",
         ("تقریباً هرگز", "گاهگاهی", "زیاد", "مدام؛ روی تصمیم بعدی اثر می‌گذارد")),

    Item("d1", DISCIPLINE, "برنامه‌ای نوشته‌اید که چه زمانی بخرید و چه زمانی بفروشید؟",
         ("نه، تصمیم لحظه‌ای می‌گیرم", "در ذهن دارم", "نوشته‌ام ولی پایبند نیستم",
          "نوشته‌ام و اجرا می‌کنم")),
    Item("d2", DISCIPLINE, "چند بار در ماه سبد را بدون دلیل برنامه‌ای تغییر می‌دهید؟",
         ("بیش از ۱۰ بار", "۵ تا ۱۰ بار", "۱ تا ۴ بار", "تقریباً هیچ")),
    Item("d3", DISCIPLINE, "وقتی خبر هیجانی می‌شنوید، پیش از تصمیم چقدر صبر می‌کنید؟",
         ("بلافاصله اقدام می‌کنم", "چند ساعت", "یک روز", "تا بررسی کامل برنامه")),

    Item("k1", KNOWLEDGE, "با کدام ابزارها کار کرده‌اید؟",
         ("هیچ", "سپرده و صندوق", "سهام و طلا", "مشتقه، اهرم و بازارهای جهانی")),
    Item("k2", KNOWLEDGE, "معنی «کشش قیمت» یا «نسبت شارپ» را می‌دانید؟",
         ("نه", "شنیده‌ام", "تقریباً می‌دانم", "می‌دانم و استفاده می‌کنم")),
    Item("k3", KNOWLEDGE, "بازارها را چقدر دنبال می‌کنید؟",
         ("تقریباً هیچ", "هفتگی", "روزانه", "روزانه با ثبت و مرور منظم")),
)

ITEMS_BY_ID: Dict[str, Item] = {i.id: i for i in ITEMS}


@dataclass(frozen=True)
class PsychProfile:
    scores: Dict[str, float]              # 0..100 per dimension
    overall: float
    band: str
    biases: Tuple[str, ...]
    rules: Dict[str, float]
    roadmap: Tuple[str, ...]
    warnings: Tuple[str, ...] = ()

    def line(self) -> str:
        parts = [f"{DIMENSION_LABELS[d]}: {self.scores[d]:.0f}" for d in DIMENSIONS]
        return " · ".join(parts)

    def as_dict(self) -> Dict[str, object]:
        return {"scores": dict(self.scores), "overall": self.overall, "band": self.band,
                "biases": list(self.biases), "rules": dict(self.rules),
                "roadmap": list(self.roadmap), "warnings": list(self.warnings)}


def _band_for(overall: float) -> str:
    if overall < 30:
        return "شکننده"
    if overall < 50:
        return "محتاط"
    if overall < 70:
        return "متعادل"
    return "پایدار"


def assess(answers: Dict[str, int]) -> PsychProfile:
    """answers maps item id -> option index (0..3). Missing items are named, never scored."""
    if not answers:
        raise ValueError("پرسشنامه روان‌سنجی خالی است")
    totals: Dict[str, List[float]] = {d: [] for d in DIMENSIONS}
    warnings: List[str] = []
    for item in ITEMS:
        if item.id not in answers:
            warnings.append(f"پرسش {item.id} بی‌پاسخ ماند و در امتیاز نیامد")
            continue
        idx = answers[item.id]
        if not isinstance(idx, int) or idx < 0 or idx >= len(item.options):
            raise ValueError(f"پاسخ نامعتبر برای {item.id}: {idx!r}")
        raw = idx / (len(item.options) - 1) * 100.0
        value = 100.0 - raw if item.reverse else raw
        totals[item.dimension].append(value * item.weight)

    scores: Dict[str, float] = {}
    for dim, values in totals.items():
        if not values:
            raise ValueError(f"برای سنجش «{DIMENSION_LABELS[dim]}» هیچ پاسخی نرسید")
        scores[dim] = round(sum(values) / len(values), 1)

    # loss aversion enters with a negative sign: high sensitivity lowers the usable risk budget
    overall = round(
        0.40 * scores[TOLERANCE]
        + 0.25 * (100.0 - scores[LOSS_AVERSION])
        + 0.20 * scores[DISCIPLINE]
        + 0.15 * scores[KNOWLEDGE], 1)

    biases: List[str] = []
    if scores[LOSS_AVERSION] >= 70 and scores[DISCIPLINE] < 55:
        biases.append("زیان‌گریزی شدید با نظم کم: خطر فروش در کف")
    if scores[TOLERANCE] >= 70 and scores[KNOWLEDGE] < 45:
        biases.append("اعتماد به ریسک بدون دانش کافی: خطر اهرم ناخواسته")
    if scores[DISCIPLINE] < 40:
        biases.append("نظم پایین: برنامه بدون قید اجرایی رها می‌شود")
    if scores[LOSS_AVERSION] >= 80:
        biases.append("حساسیت زیان بسیار بالا: اندازه پوزیشن باید کوچک‌تر از پروفایل باشد")
    if scores[KNOWLEDGE] >= 75 and scores[DISCIPLINE] >= 70 and scores[LOSS_AVERSION] >= 70:
        biases.append("الگوی معامله‌گر منظم ولی محتاط: ظرفیت رشد بدون افزایش ریسک")

    rules = _rules_for(scores, biases)
    roadmap = _roadmap_for(scores, biases)
    return PsychProfile(scores=scores, overall=overall, band=_band_for(overall),
                        biases=tuple(biases), rules=rules, roadmap=roadmap,
                        warnings=tuple(warnings))


def _rules_for(scores: Dict[str, float], biases: Sequence[str]) -> Dict[str, float]:
    """The behavioural output that the allocation layer must obey, as numbers."""
    max_single = 0.20
    max_positions = 12.0
    min_cash = 0.05
    review_days = 30.0
    drawdown_stop = 0.20

    if scores[LOSS_AVERSION] >= 70:
        max_single = min(max_single, 0.12)
        drawdown_stop = min(drawdown_stop, 0.12)
        review_days = 14.0
    if scores[DISCIPLINE] < 50:
        max_positions = min(max_positions, 6.0)
        min_cash = max(min_cash, 0.10)
        review_days = 7.0
    if scores[KNOWLEDGE] < 45:
        max_single = min(max_single, 0.10)
        min_cash = max(min_cash, 0.15)
    if scores[TOLERANCE] >= 70 and scores[KNOWLEDGE] >= 60:
        max_single = max(max_single, 0.15)
    if "زیان‌گریزی شدید با نظم کم" in biases:
        min_cash = max(min_cash, 0.20)
        review_days = 7.0

    return {"max_single_weight": round(max_single, 4),
            "max_positions": max_positions,
            "min_cash": round(min_cash, 4),
            "review_days": review_days,
            "drawdown_stop": round(drawdown_stop, 4),
            "requires_written_plan": 1.0 if scores[DISCIPLINE] < 60 else 0.0}


def _roadmap_for(scores: Dict[str, float], biases: Sequence[str]) -> Tuple[str, ...]:
    steps = [
        "گام ۱ — تکمیل پروفایل و پرسشنامه رفتاری (همین امروز)",
        "گام ۲ — ساخت سبد نخست بر پایه قواعد رفتاری، با نقد و اوراق به‌عنوان بالشتک",
        "گام ۳ — بازبینی ماهانه: انحراف از هدف، دلیل هر تغییر، تصمیم مکتوب",
        "گام ۴ — بازتنظیم فصلی: افزودن/کاهش با آستانه ۲٪ و ثبت هزینه",
        "گام ۵ — بازسنجی پروفایل سالانه یا پس از هر افت بزرگ",
    ]
    if scores[DISCIPLINE] < 50:
        steps.insert(2, "گام ۲.۵ — نوشتن برنامه یک‌صفحه‌ای: چه می‌خرم، چه می‌فروشم، چه وقت")
    if scores[LOSS_AVERSION] >= 70:
        steps.insert(2, "گام ۲.۲ — تعیین حد افت قابل‌تحمل به‌صورت عددی و پذیرش کتبی آن")
    if scores[KNOWLEDGE] < 45:
        steps.append("گام ۶ — آموزش پایه: هزینه، ریسک، و تفاوت سرمایه‌گذاری با معامله")
    return tuple(steps)


def explain(profile: PsychProfile) -> str:
    lines = ["# پروفایل رفتاری مشتری", "", f"- امتیاز کلی: {profile.overall:.0f}/۱۰۰ · گروه: **{profile.band}**",
             f"- {profile.line()}", ""]
    lines.append("## قواعدی که سبد باید رعایت کند")
    lines.append(f"- سقف هر ابزار: {profile.rules['max_single_weight']:.0%}")
    lines.append(f"- حداکثر تعداد پوزیشن: {profile.rules['max_positions']:.0f}")
    lines.append(f"- حداقل نقد: {profile.rules['min_cash']:.0%}")
    lines.append(f"- حد افت برای توقف: {profile.rules['drawdown_stop']:.0%}")
    lines.append(f"- دوره بازبینی: هر {profile.rules['review_days']:.0f} روز")
    if profile.rules["requires_written_plan"]:
        lines.append("- برنامه مکتوب الزامی است (نظم کمتر از ۶۰)")
    lines.append("")
    lines.append("## سوگیری‌های شناسایی‌شده")
    lines.extend([f"- {b}" for b in profile.biases] or ["- سوگیری برجسته‌ای دیده نشد"])
    lines.append("")
    lines.append("## نقشه راه مشتری")
    lines.extend([f"- {s}" for s in profile.roadmap])
    if profile.warnings:
        lines.append("")
        lines.append("## داده ناقص")
        lines.extend([f"- {w}" for w in profile.warnings])
    return "\n".join(lines)
