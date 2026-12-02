"""Suitability assessment v2: the questionnaire, the segments, and the model each segment gets.

Why this replaces the 12-item version:

* six dimensions instead of four, because "risk tolerance" alone cannot separate a client who
  panics at a 10% drawdown from one who panics at 30%;
* reverse-scored items, so a client who answers everything at one end of the scale produces an
  inconsistent profile instead of a clean score. Straight-lining is the most common failure of
  retail questionnaires and the easiest to detect;
* the segments are declared *in advance* (SEGMENTS below). The client is placed into a
  pre-existing bucket; the bucket is never invented after seeing the answers, which is how
  suitability questionnaires quietly become sales tools.

Scores are 0-100 per dimension. Nothing here predicts returns: this measures the client, not
the market, and the output is a constraint set plus a named model, never a promise.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------- dimensions
RISK = "risk_tolerance"
LOSS = "loss_aversion"
DISCIPLINE = "discipline"
KNOWLEDGE = "knowledge"
HORIZON = "horizon"
SOCIAL = "social_influence"          # herding / following the crowd

DIMENSIONS: Tuple[str, ...] = (RISK, LOSS, DISCIPLINE, KNOWLEDGE, HORIZON, SOCIAL)

DIMENSION_LABELS: Dict[str, str] = {
    RISK: "تحمل ریسک",
    LOSS: "زیان‌گریزی",
    DISCIPLINE: "نظم اجرایی",
    KNOWLEDGE: "دانش بازار",
    HORIZON: "افق زمانی",
    SOCIAL: "تأثیرپذیری از جمع",
}


@dataclass(frozen=True)
class Item:
    id: str
    text: str
    dimension: str
    options: Tuple[str, ...]
    reverse: bool = False           # high answer index = LOW dimension score


ITEMS: Tuple[Item, ...] = (
    Item("q1", "اگر سبد شما در یک ماه ۱۰٪ افت کند، چه می‌کنید؟", RISK,
         ("همه را می‌فروشم", "بخشی را می‌فروشم", "صبر می‌کنم", "اضافه می‌کنم")),
    Item("q2", "بزرگ‌ترین افت سرمایه‌ای که شب راحت می‌خوابید با آن چیست؟", RISK,
         ("۵٪", "۱۰٪", "۲۰٪", "بیش از ۳۰٪")),
    Item("q3", "اگر سرمایه اصلی شما فردا لازم شود، چه می‌کنید؟", RISK,
         ("بخشی از سبد را می‌فروشم", "از جای دیگر قرض می‌گیرم", "نقد دارم", "برنامه‌ام اینطور نیست")),
    Item("q4", "پس از سه معامله زیان‌ده پشت‌سرهم، معمولاً چه می‌کنید؟", DISCIPLINE,
         ("ریسک را چند برابر می‌کنم", "قواعد را کنار می‌گذارم", "با همان قاعده ادامه می‌دهم", "توقف می‌کنم و بازبینی می‌کنم")),
    Item("q5", "قبل از ورود به معامله، حد ضرر خود را از قبل می‌نویسید؟", DISCIPLINE,
         ("هرگز", "گاهی", "اغلب", "همیشه")),
    Item("q6", "ژورنال معاملات خود را چند وقت یک‌بار مرور می‌کنید؟", DISCIPLINE,
         ("هیچ‌وقت", "وقتی ضرر کنم", "ماهانه", "هفتگی")),
    Item("q7", "چند سال است در بازارهای مالی فعال هستید؟", KNOWLEDGE,
         ("کمتر از یک سال", "یک تا سه سال", "سه تا هفت سال", "بیش از هفت سال")),
    Item("q8", "معنی «کشش بازدهی» یا «افت حداکثری» را می‌دانید؟", KNOWLEDGE,
         ("نه", "نامش را شنیده‌ام", "تقریباً", "بله و خودم حساب می‌کنم")),
    Item("q9", "با ابزارهای این پلتفرم چقدر آشنا هستید؟", KNOWLEDGE,
         ("اولین تجربه‌ام است", "کمی", "متوسط", "زیاد")),
    Item("q10", "افق سرمایه‌گذاری شما چند سال است؟", HORIZON,
         ("کمتر از ۶ ماه", "۶ تا ۱۸ ماه", "۱ تا ۳ سال", "بیش از ۳ سال")),
    Item("q11", "پول این حساب تا چه زمانی به آن نیازی ندارید؟", HORIZON,
         ("همین ماه ممکن است لازم شود", "تا شش ماه", "تا دو سال", "بیش از سه سال")),
    Item("q12", "برای رسیدن به هدف، چقدر حاضرید صبر کنید؟", HORIZON,
         ("فوری", "چند ماه", "چند سال", "یک دهه")),
    Item("q13", "وقتی همه می‌گویند بازاری ترکیده، شما چه می‌کنید؟", SOCIAL,
         ("با جمع خارج می‌شوم", "کمی می‌فروشم", "منتظر می‌مانم", "فرصت خرید می‌بینم"), reverse=True),
    Item("q14", "تصمیم‌هایتان بیشتر از کجا می‌آید؟", SOCIAL,
         ("کانال‌های تلگرام", "دوستان و آشنایان", "تحلیل خودم", "ترکیب تحلیل و داده"), reverse=True),
    Item("q15", "اگر گروهی که دنبال می‌کنید سیگنال مخالف شما بدهد؟", SOCIAL,
         ("فوراً عوض می‌کنم", "تردید می‌کنم", "بررسی می‌کنم", "به قاعده خودم می‌مانم"), reverse=True),
    Item("q16", "در برابر وسوسه معامله بیش از حد چقدر مقاوم‌اید؟", DISCIPLINE,
         ("خیلی کم", "کم", "زیاد", "خیلی زیاد")),
    Item("q17", "احساس شما درباره از دست دادن ۱ میلیون تومان چیست؟", LOSS,
         ("تا هفته‌ها اذیت می‌شوم", "چند روز", "کمی", "طبیعی است"), reverse=True),
    Item("q18", "زیان را بیشتر از سود همان اندازه حس می‌کنید؟", LOSS,
         ("بسیار بیشتر", "بیشتر", "تاحدودی", "تقریباً برابر"), reverse=True),
    Item("q19", "اگر معامله‌ای کوچک ضرر داد، چقدر تمایل دارید فوراً جبران کنید؟", LOSS,
         ("خیلی زیاد", "زیاد", "کم", "هیچ"), reverse=True),
    Item("q20", "وقتی بازار بی‌جهت بالا می‌رود، چه می‌کنید؟", RISK,
         ("می‌ترسم و وارد نمی‌شوم", "کمی وارد می‌شوم", "طبق برنامه وارد می‌شوم", "طبق برنامه، بدون تغییر")),
    Item("q21", "کدام جمله به شما نزدیک‌تر است؟", KNOWLEDGE,
         ("سود تضمینی می‌خواهم", "سود ثابت و کم", "رشد بلندمدت", "رشد بالا و پذیرش نوسان")),
    Item("q22", "برنامه‌نویسی یا کار با اکسل را چقدر می‌دانید؟", KNOWLEDGE,
         ("هیچ", "کمی", "متوسط", "خوب")),
    Item("q23", "وقتی سبد ۳۰٪ افت کند چه حسی دارید؟", LOSS,
         ("شب خوابم نمی‌برد", "نگران می‌شوم", "طبیعی می‌دانم", "فرصت می‌بینم"), reverse=True),
    Item("q24", "چقدر به توصیه اینفلوئنسرها اعتماد دارید؟", SOCIAL,
         ("زیاد", "تاحدی", "کم", "اصلاً"), reverse=True),
)

# ------------------------------------------------------------------ segments
@dataclass(frozen=True)
class Segment:
    key: str
    label: str
    min_score: float
    max_score: float
    risk_asset_cap: float
    max_drawdown_pct: float
    models: Tuple[str, ...]          # ordered: first is the default recommendation


SEGMENTS: Tuple[Segment, ...] = (
    Segment("preservation", "حفظ سرمایه", 0, 25, 0.15, 6, ("capital_guard", "income_core")),
    Segment("cautious", "محتاط", 25, 40, 0.30, 10, ("income_core", "balanced_lite")),
    Segment("balanced", "متعادل", 40, 55, 0.55, 15, ("balanced", "balanced_lite", "growth")),
    Segment("growth", "رشدگرا", 55, 70, 0.75, 25, ("growth", "balanced", "global_equity")),
    Segment("aggressive", "تهاجمی", 70, 101, 0.90, 40, ("global_equity", "growth", "satellite")),
)


def segment_for(score: float) -> Segment:
    for seg in SEGMENTS:
        if seg.min_score <= score < seg.max_score:
            return seg
    return SEGMENTS[-1]


@dataclass(frozen=True)
class PsychProfile:
    scores: Dict[str, float]
    overall: float
    segment: str
    segment_label: str
    flags: Tuple[str, ...]
    consistency: float                 # 0..1, how internally consistent the answers were
    straight_lining: bool
    models: Tuple[str, ...] = field(default_factory=tuple)


def _dimension_score(items: Sequence[Item], answers: Dict[str, int], dim: str) -> Optional[float]:
    vals: List[float] = []
    for it in items:
        if it.dimension != dim or it.id not in answers:
            continue
        idx = answers[it.id]
        if not isinstance(idx, int) or not 0 <= idx < len(it.options):
            raise ValueError(f"پاسخ نامعتبر برای {it.id}: {idx!r}")
        value = (len(it.options) - 1 - idx) if it.reverse else idx
        vals.append(value / (len(it.options) - 1) * 100.0)
    return sum(vals) / len(vals) if vals else None


def assess(answers: Dict[str, int], items: Sequence[Item] = ITEMS) -> PsychProfile:
    """answers maps item id -> option index. Missing dimensions are reported, not invented."""
    if not answers:
        raise ValueError("پرسشنامه خالی است؛ بدون پاسخ نمی‌توان ارزیابی کرد")

    scores: Dict[str, float] = {}
    for dim in DIMENSIONS:
        value = _dimension_score(items, answers, dim)
        if value is not None:
            scores[dim] = round(value, 1)

    if RISK not in scores:
        raise ValueError("پاسخ‌های بخش تحمل ریسک برای ارزیابی لازم است")

    # overall: risk appetite carries the most weight, but a low discipline or a very high loss
    # aversion pulls the client down, because those are what actually break a plan in a drawdown
    # appetite rises with risk tolerance, horizon and knowledge; it falls with loss aversion and
    # crowd influence, which is why those two enter as (100 - score) and not as the score itself
    w = {RISK: 0.40, LOSS: 0.20, HORIZON: 0.10, SOCIAL: 0.10, KNOWLEDGE: 0.10, DISCIPLINE: 0.10}
    total = 0.0
    for k, v in scores.items():
        if k not in w:
            continue
        total += w[k] * ((100.0 - v) if k in (LOSS, SOCIAL) else v)
    weight_used = sum(w[k] for k in scores if k in w)
    overall = total / weight_used if weight_used else 0.0

    penalties = 0.0
    flags: List[str] = []
    if scores.get(LOSS, 0) >= 70 and scores.get(RISK, 0) >= 60:
        penalties += 6
        flags.append("تحمل اعلامی بالا اما زیان‌گریزی شدید: در اولین افت، برنامه رها می‌شود")
    if scores.get(DISCIPLINE, 100) <= 35:
        penalties += 5
        flags.append("نظم پایین: سبد باید خودکار مدیریت شود، نه دستی")
    if scores.get(SOCIAL, 0) >= 65:
        penalties += 4
        flags.append("تأثیرپذیری بالا از جمع: سیگنال‌های بیرونی باید مسدود یا محدود شوند")
    if scores.get(HORIZON, 100) <= 30 and scores.get(RISK, 0) >= 55:
        penalties += 8
        flags.append("افق کوتاه با ریسک بالا: ناسازگاری زمانی")

    overall = max(0.0, min(100.0, overall - penalties))
    seg = segment_for(overall)

    # consistency: how far the answers sit from a single straight line of behaviour
    per_item = [answers.get(it.id) for it in items if it.id in answers]
    spread = (max(per_item) - min(per_item)) if per_item else 0
    consistency = round(min(1.0, spread / 3.0), 2)
    straight = bool(per_item) and spread == 0

    if straight:
        flags.append("همه پاسخ‌ها یکسان: پرسشنامه با دقت پر نشده است")

    return PsychProfile(scores=scores, overall=round(overall, 1), segment=seg.key,
                        segment_label=seg.label, flags=tuple(flags), consistency=consistency,
                        straight_lining=straight, models=seg.models)


def questionnaire_payload() -> List[dict]:
    """JSON-ready items for the web form, with dimension and option labels."""
    return [{"id": it.id, "text": it.text, "dimension": it.dimension,
             "dimension_label": DIMENSION_LABELS[it.dimension],
             "options": [{"index": i, "label": label} for i, label in enumerate(it.options)]}
            for it in ITEMS]
