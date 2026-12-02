"""The 41 reference platforms, mapped to what AURORA actually does about each one.

A list of famous vendors is marketing. This module is the opposite: every row states what the
reference platform is good at, what AURORA does with that idea, and where AURORA stands today.
The `status` field is enforced by a test, so a row cannot quietly claim "adopted" without a
module behind it.

Status vocabulary:
  adopted  - an idea from that platform is implemented here, with a module named in `evidence`
  partial  - some of it exists, a named gap remains
  planned  - understood, not built; the reason is in `note`
  access   - needs a paid account, a licence or a broker agreement before any code can exist
  rejected - deliberately not copied, with the reason in `note`
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class Reference:
    n: int
    name: str
    domain: str
    capability: str
    status: str
    evidence: str = ""
    note: str = ""


REFERENCES: List[Reference] = [
    Reference(1, "BlackRock Aladdin", "مدیریت دارایی", "ریسک سبد و سناریوسازی", "partial",
              "aurora/risk/portfolio_risk.py، aurora/portfolio/stress.py",
              "VaR تاریخی و استرس هست؛ سناریوی چندعاملی و مدل عامل‌محور نهادی نیست"),
    Reference(2, "Charles River IMS", "مدیریت سرمایه", "چرخه سفارش و انطباق پیش از معامله", "adopted",
              "aurora/execution/order_state.py، aurora/risk/unified_gate.py",
              "ماشین وضعیت با پر شدن جزئی و تطبیق روزانه"),
    Reference(3, "Bloomberg AIM", "مدیریت سرمایه", "کنترل اجرا و تخصیص", "partial",
              "aurora/execution/broker.py", "مسیر کارگزار هست؛ اتصال FIX نیست"),
    Reference(4, "Addepar", "مدیریت ثروت", "تجمیع دارایی و گزارش مشتری", "partial",
              "aurora/web/portal.py، aurora/advice/holdings.py",
              "گزارش تک‌مشتری هست؛ تجمیع چند حساب و چند کارگزار نیست"),
    Reference(5, "MSCI BarraOne", "مدیریت ریسک", "مدل ریسک عاملی", "planned",
              "", "نیازمند داده فاکتوری تجاری و مجوز است"),
    Reference(6, "MSCI Barra PortfolioManager", "بهینه‌سازی سبد", "بهینه‌سازی با محدودیت", "partial",
              "aurora/portfolio/risk_budget.py", "سقف و ERC هست؛ بهینه‌ساز QP نیست"),
    Reference(7, "FactSet", "تحلیل مالی", "داده بنیادی و تخمین", "partial",
              "aurora/analysis/fundamental/ratios.py، aurora/data/edgar.py",
              "نسبت‌ها از صورت‌های SEC هست؛ تخمین تحلیلگران نیست"),
    Reference(8, "QuantConnect", "معاملات الگوریتمی", "پژوهش، بک‌تست، اجرا", "adopted",
              "aurora/backtest/runner.py، aurora/validation/walkforward.py", "بک‌تست next-bar-open با PBO و DSR"),
    Reference(9, "Microsoft Qlib", "هوش مصنوعی مالی", "خط تولید مدل ML", "planned",
              "", "بدون لبه اثبات‌شده، ML فقط overfitting گران‌تر است"),
    Reference(10, "NVIDIA Financial AI", "هوش مصنوعی مالی", "مدل‌های تخصصی", "rejected",
              "", "نیازمند GPU و داده نهادی؛ برای این مرحله توجیه ندارد"),
    Reference(11, "OpenBB", "داده و تحلیل", "تجمیع چند منبع داده", "adopted",
              "aurora/data/yahoo.py، aurora/data/fred.py، aurora/data/edgar.py، aurora/data/fmp.py",
              "همان ایده، آداپتور مستقل برای هر منبع"),
    Reference(12, "Koyfin", "تحلیل مالی", "داشبورد بنیادی و کلان", "partial",
              "aurora/web/dashboard.py", "داشبورد هست؛ عمق داده بنیادی محدود است"),
    Reference(13, "TradingView", "تحلیل تکنیکال", "نمودار و هشدار", "partial",
              "aurora/analysis/technical/methods.py، aurora/web/dashboard.py",
              "روش‌های تکنیکال و نمودار SVG هست؛ کتابخانه نمودار تعاملی نیست"),
    Reference(14, "TrendSpider", "تحلیل هوشمند", "تشخیص خودکار الگو", "planned", "",
              "تشخیص الگو بدون آزمون آماری، ادعاست"),
    Reference(15, "NautilusTrader", "موتور معاملاتی", "معماری رویدادمحور", "partial",
              "aurora/execution/", "لایه‌بندی رویدادمحور هست؛ صف رویداد و backtest زنده نیست"),
    Reference(16, "Freqtrade", "ربات معاملاتی", "اجرای خودکار", "rejected",
              "", "ربات خودکار بدون لبه اثبات‌شده ممنوع است"),
    Reference(17, "Hummingbot", "ربات معاملاتی", "بازارساز", "rejected", "",
              "بازارسازی نیازمند سرمایه و زیرساخت اتصال کم‌تأخیر است"),
    Reference(18, "MetaTrader 5", "معاملات مالی", "اجرای سفارش و EA", "rejected",
              "", "AURORA عمداً پلتفرم است نه EA؛ مسیر ایران بلیت دستی است"),
    Reference(19, "Backtrader", "بک‌تست", "آزمون استراتژی", "adopted",
              "aurora/backtest/runner.py، aurora/backtest/harness.py", "موتور خودمان با هزینه و گپ"),
    Reference(20, "Databento", "داده بازار", "داده تاریخی و زنده", "access", "",
              "داده نهادی پولی است؛ تصمیم مالک: فعلاً منابع رایگان"),
    Reference(21, "FINOS", "استاندارد مالی", "استانداردها", "partial",
              "aurora/core_contract.py", "قرارداد هسته داخلی هست؛ انطباق رسمی FINOS نیست"),
    Reference(22, "FINOS CDM", "استانداردسازی", "مدل مشترک معاملات", "planned", "",
              "نقشه‌برداری به CDM کار بزرگ و بدون مشتری نهادی زودهنگام است"),
    Reference(23, "Bloomberg Terminal", "اطلاعات مالی", "داده و اخبار", "access", "",
              "اشتراک گران؛ جایگزین رایگان در aurora/data/news_calendar.py"),
    Reference(24, "Reuters", "اخبار مالی", "خبر", "access", "", "API خبر پولی است"),
    Reference(25, "Forex Factory", "تقویم اقتصادی", "رویدادهای فارکس", "adopted",
              "aurora/data/news_calendar.py", "تقویم و قفل خبری در دروازه ریسک"),
    Reference(26, "Investing.com", "داده و تحلیل", "قیمت و تقویم", "partial",
              "aurora/data/", "قیمت از یاهو و آداپتورهای رایگان؛ تقویم از منبع آزاد"),
    Reference(27, "Finviz", "تحلیل سهام", "غربالگری", "partial",
              "aurora/analysis/combine.py", "رتبه‌بندی هست؛ غربالگر وب نیست"),
    Reference(28, "Portfolio Visualizer", "مدیریت پرتفوی", "تحلیل تخصیص", "adopted",
              "aurora/advice/models.py، aurora/portfolio/risk_budget.py",
              "چند مدل سبد با سقف دسته و ارز"),
    Reference(29, "Interactive Brokers", "بروکر و API", "دسترسی جهانی", "access",
              "aurora/execution/broker.py", "نیازمند حساب و توافق کارگزاری"),
    Reference(30, "Alpaca", "بروکر و API", "Paper trading", "access",
              "aurora/execution/broker.py", "کلید رایگان دارد ولی حساب و KYC لازم است"),
    Reference(31, "Saxo Bank", "بروکر", "چنددارایی", "access", "", "توافق نهادی لازم است"),
    Reference(32, "OANDA", "بروکر فارکس", "فارکس و API", "access", "",
              "برای مقیم ایران قابل اتکا نیست"),
    Reference(33, "IG", "بروکر", "شاخص و CFD", "access", "", "دسترسی ایران محدود است"),
    Reference(34, "Pepperstone", "بروکر", "فارکس و CFD", "access", "", "دسترسی ایران محدود است"),
    Reference(35, "XTB", "بروکر", "سهام و ETF", "access", "", "دسترسی ایران محدود است"),
    Reference(36, "eToro", "سرمایه‌گذاری اجتماعی", "کپی‌تریدینگ", "rejected", "",
              "کپی‌تریدینگ با اصول ریسک AURORA سازگار نیست"),
    Reference(37, "QuantConnect LEAN", "موتور الگوریتمی", "هسته متن‌باز", "partial",
              "aurora/backtest/runner.py", "ایده لایه‌بندی هست؛ LEAN وارد نشده"),
    Reference(38, "VectorBT", "تحلیل کوانت", "بک‌تست برداری", "planned", "",
              "وابستگی سنگین؛ فعلاً موتور ساده کافی است"),
    Reference(39, "Zipline Reloaded", "بک‌تست", "آزمون استراتژی", "planned", "",
              "داده bundle و نسخه‌های قدیمی؛ موتور خودمان کافی است"),
    Reference(40, "cTrader Algo", "معاملات الگوریتمی", "ربات C#", "rejected", "",
              "زبان و اکوسیستم متفاوت؛ مسیر ایران بلیت دستی است"),
    Reference(41, "NinjaTrader", "فیوچرز", "شبیه‌سازی و اجرا", "rejected", "",
              "فیوچرز آمریکا برای مشتری ایرانی مسیر مجاز ندارد"),
]

STATUS_LABELS = {
    "adopted": "پیاده‌شده",
    "partial": "ناقص",
    "planned": "برنامه‌ریزی‌شده",
    "access": "نیازمند دسترسی",
    "rejected": "رد شده",
}


def counts() -> dict:
    out = {k: 0 for k in STATUS_LABELS}
    for ref in REFERENCES:
        out[ref.status] = out.get(ref.status, 0) + 1
    return out


def by_status(status: str) -> List[Reference]:
    return [r for r in REFERENCES if r.status == status]


def render_markdown() -> str:
    rows = "\n".join(
        f"| {r.n} | {r.name} | {r.domain} | {r.capability} | "
        f"{STATUS_LABELS.get(r.status, r.status)} | {r.evidence or '—'} | {r.note or '—'} |"
        for r in REFERENCES
    )
    c = counts()
    return (
        "# ماتریس ۴۱ پلتفرم مرجع\n\n"
        f"جمع: {len(REFERENCES)} · پیاده‌شده {c['adopted']} · ناقص {c['partial']} · "
        f"برنامه‌ریزی‌شده {c['planned']} · نیازمند دسترسی {c['access']} · رد‌شده {c['rejected']}\n\n"
        "| # | پلتفرم | حوزه | قابلیت | وضعیت در AURORA | شاهد در کد | توضیح |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n" + rows + "\n"
    )
