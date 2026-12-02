"""Life and situation items for the AURORA assessment (part 2 of the instrument).

Part 1 (psychometrics.py) measures the *person*: appetite, loss aversion, discipline, knowledge,
horizon, crowd influence. Part 2 measures the *life around the person*: real experience with
markets, money that must stay liquid, obligations that cannot be paused, and what happened the
last time a position hurt. A client is not only how brave he feels; he is also the money he
cannot afford to lose and the deadline he cannot move.

Nothing here is scored as "good" or "bad". A short horizon is not a character flaw, it is a fact
that caps risk. That is why these dimensions enter the profile as *limits* and not as penalties.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

EXPERIENCE = "experience"
LIQUIDITY = "liquidity"
OBLIGATIONS = "obligations"
HISTORY = "history"

LIFE_DIMENSIONS: Tuple[str, ...] = (EXPERIENCE, LIQUIDITY, OBLIGATIONS, HISTORY)


@dataclass(frozen=True)
class LifeItem:
    id: str
    dimension: str
    text: str
    options: Tuple[str, ...]
    reverse: bool = False


LIFE_ITEMS: Tuple[LifeItem, ...] = (
    LifeItem("L01", EXPERIENCE, "چند سال است در بازارهای مالی به‌طور جدی فعالیت می‌کنید؟",
             ("هیچ", "کمتر از یک سال", "یک تا سه سال", "بیش از پنج سال")),
    LifeItem("L02", EXPERIENCE, "با کدام ابزارها واقعاً معامله کرده‌اید (نه فقط مطالعه)؟",
             ("هیچ", "سهام یا ETF", "سهام و اوراق", "سهام، اوراق، ارز، کالا و رمزارز")),
    LifeItem("L03", EXPERIENCE, "بیشترین افت سرمایه‌ای که تجربه کرده‌اید چقدر بود؟",
             ("هرگز افت نداشته‌ام", "کمتر از ۱۰٪", "۱۰ تا ۳۰٪", "بیش از ۳۰٪")),
    LifeItem("L04", LIQUIDITY, "چه مقدار از این سرمایه ممکن است در ۱۲ ماه آینده لازم شود؟",
             ("بیش از نیمی", "بین یک‌سوم تا نیمی", "کمتر از یک‌سوم", "هیچ؛ همه بلندمدت است")),
    LifeItem("L05", LIQUIDITY, "اگر نیاز فوری به پول پیدا کنید، از کجا تأمین می‌کنید؟",
             ("فقط از همین سرمایه", "وام یا فروش دارایی", "درآمد ماهانه", "پس‌انداز جداگانه کافی")),
    LifeItem("L06", LIQUIDITY, "درآمد ماهانه شما در برابر هزینه‌ها چگونه است؟",
             ("کمتر از هزینه‌ها", "تقریباً برابر", "بیشتر با حاشیه کم", "بیشتر با حاشیه قابل‌توجه")),
    LifeItem("L07", OBLIGATIONS, "چند نفر به درآمد شما وابسته‌اند؟",
             ("بیش از چهار نفر", "سه تا چهار نفر", "یک تا دو نفر", "هیچ‌کس")),
    LifeItem("L08", OBLIGATIONS, "تعهد مالی ثابت (وام، اجاره، اقساط) دارید؟",
             ("بیش از ۵۰٪ درآمد", "۳۰ تا ۵۰٪ درآمد", "کمتر از ۳۰٪", "بدون تعهد ثابت")),
    LifeItem("L09", OBLIGATIONS, "بیمه درمانی و پوشش اضطراری دارید؟",
             ("هیچ‌کدام", "فقط یکی", "هر دو، ناقص", "هر دو، کامل")),
    LifeItem("L10", HISTORY, "دفعه قبل که سرمایه‌تان ضرر کرد چه کردید؟",
             ("همه را فروختم", "بخشی را فروختم", "دست نزدم", "با برنامه اضافه کردم")),
    LifeItem("L11", HISTORY, "برنامه معاملاتی یا سرمایه‌گذاری مکتوب دارید؟",
             ("هیچ", "در ذهنم", "یادداشت کوتاه", "برنامه مکتوب با قواعد")),
    LifeItem("L12", HISTORY, "آیا تا امروز از توصیه‌ای که گرفته‌اید پشیمان شده‌اید و چرا؟",
             ("بله، چند بار و بدون بررسی", "بله، یک بار", "کم", "نه؛ بررسی می‌کنم و می‌پذیرم")),
)
