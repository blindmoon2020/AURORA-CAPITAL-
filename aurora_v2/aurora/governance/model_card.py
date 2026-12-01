"""Model cards: one page per model that says what it is, what it was measured on, and what it is not.

The audit's finding was blunt: AURORA measured its strategies carefully and then described them
only in commit messages. That is not auditable. A model card is the institutional minimum (the
practice comes from model-risk management, e.g. SR 11-7 in banking): version, hypothesis, data,
parameters, in-sample and out-of-sample numbers, the pre-registered funding rule, known
limitations, intended and forbidden use, and a verdict.

The card cannot claim a result that the metrics do not contain: `verdict()` recomputes the
pre-registered rule from the numbers, so a card cannot be written as "approved" by hand.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

# The funding rule was fixed BEFORE the results were seen (AURORA research log). It is repeated
# here so a model card is judged by the rule, not by whoever is writing the card.
FUNDING_RULE = {
    "min_oos_trades": 300,
    "min_oos_profit_factor": 1.3,
    "min_deflated_sharpe": 0.95,
    "max_pbo": 0.20,
}

STATUS_APPROVED = "تأییدشده برای سرمایه"
STATUS_REJECTED = "رد شده"
STATUS_RESEARCH = "تحقیقاتی (بدون سرمایه)"


@dataclass
class Metrics:
    trades: int
    profit_factor: float
    deflated_sharpe: float
    pbo: float
    avg_r: Optional[float] = None
    max_drawdown_pct: Optional[float] = None

    def fails(self) -> List[str]:
        reasons: List[str] = []
        if self.trades < FUNDING_RULE["min_oos_trades"]:
            reasons.append(
                f"تعداد معامله خارج‌از‌نمونه {self.trades} < {FUNDING_RULE['min_oos_trades']}")
        if self.profit_factor < FUNDING_RULE["min_oos_profit_factor"]:
            reasons.append(
                f"نسبت سود {self.profit_factor:.2f} < {FUNDING_RULE['min_oos_profit_factor']}")
        if self.deflated_sharpe < FUNDING_RULE["min_deflated_sharpe"]:
            reasons.append(
                f"شارپ تعدیل‌شده {self.deflated_sharpe:.2f} < {FUNDING_RULE['min_deflated_sharpe']}")
        if self.pbo > FUNDING_RULE["max_pbo"]:
            reasons.append(f"PBO {self.pbo:.2f} > {FUNDING_RULE['max_pbo']}")
        return reasons


@dataclass
class ModelCard:
    name: str
    version: str
    owner: str
    hypothesis: str
    universe: List[str]
    data_source: str
    period: str
    parameters: Dict[str, object]
    in_sample: Metrics
    out_of_sample: Metrics
    intended_use: str
    not_intended_for: str
    limitations: List[str]
    created: str
    notes: List[str] = field(default_factory=list)

    def config_hash(self) -> str:
        payload = json.dumps({"params": self.parameters, "universe": self.universe,
                              "version": self.version}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    def verdict(self) -> Dict[str, object]:
        fails = self.out_of_sample.fails()
        status = STATUS_APPROVED if not fails else STATUS_REJECTED
        return {"status": status, "blocking": fails, "rule": dict(FUNDING_RULE)}

    def to_dict(self) -> Dict[str, object]:
        out = asdict(self)
        out["config_hash"] = self.config_hash()
        out["verdict"] = self.verdict()
        return out

    def render_markdown(self) -> str:
        v = self.verdict()
        lines = [
            f"# کارت مدل — {self.name} `{self.version}`",
            "",
            f"- **مالک:** {self.owner} · **تاریخ:** {self.created}",
            f"- **اثر انگشت پیکربندی:** `{self.config_hash()}`",
            f"- **حکم:** {v['status']}",
            "",
            "## فرضیه",
            "",
            self.hypothesis,
            "",
            "## داده",
            "",
            f"- منبع: {self.data_source}",
            f"- بازه: {self.period}",
            f"- جهان نمادها: {'، '.join(self.universe)}",
            "",
            "## پارامترها",
            "",
            "| پارامتر | مقدار |",
            "| --- | --- |",
        ]
        for k, val in self.parameters.items():
            lines.append(f"| {k} | {val} |")
        lines += ["", "## نتیجه اندازه‌گیری‌شده", "",
                  "| سنجه | درون‌نمونه | خارج‌از‌نمونه |",
                  "| --- | --- | --- |",
                  f"| تعداد معامله | {self.in_sample.trades} | {self.out_of_sample.trades} |",
                  f"| نسبت سود | {self.in_sample.profit_factor:.2f} | "
                  f"{self.out_of_sample.profit_factor:.2f} |",
                  f"| شارپ تعدیل‌شده | {self.in_sample.deflated_sharpe:.2f} | "
                  f"{self.out_of_sample.deflated_sharpe:.2f} |",
                  f"| PBO | {self.in_sample.pbo:.2f} | {self.out_of_sample.pbo:.2f} |",
                  f"| میانگین R | {self.in_sample.avg_r} | {self.out_of_sample.avg_r} |",
                  "", "## قاعده پیش‌ثبت‌شده سرمایه‌گذاری", "",
                  f"معامله خارج‌از‌نمونه ≥ {FUNDING_RULE['min_oos_trades']} · "
                  f"نسبت سود ≥ {FUNDING_RULE['min_oos_profit_factor']} · "
                  f"شارپ تعدیل‌شده ≥ {FUNDING_RULE['min_deflated_sharpe']} · "
                  f"PBO ≤ {FUNDING_RULE['max_pbo']}", ""]
        if v["blocking"]:
            lines += ["**موانع:**", ""] + [f"- {r}" for r in v["blocking"]] + [""]
        lines += ["## کاربرد مجاز", "", self.intended_use, "",
                  "## کاربرد ممنوع", "", self.not_intended_for, "",
                  "## محدودیت‌های شناخته‌شده", ""]
        lines += [f"- {x}" for x in self.limitations] or ["- ثبت نشده"]
        if self.notes:
            lines += ["", "## یادداشت‌ها", ""] + [f"- {n}" for n in self.notes]
        lines += ["", "---", "",
                  "این کارت یک سند اندازه‌گیری است، نه وعده بازده. هیچ عددی در آن تضمین آینده نیست."]
        return "\n".join(lines)

    def write(self, directory: str = "docs/model_cards") -> Path:
        folder = Path(directory)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{self.name.replace(' ', '_')}_{self.version}.md"
        path.write_text(self.render_markdown(), encoding="utf-8")
        return path


def aurora_trend_card(created: str = "2026-12-01") -> ModelCard:
    """The real card for the trend rulebook we actually measured (10 symbols, 147 trades)."""
    return ModelCard(
        name="trend_pullback_rulebook",
        version="1.0",
        owner="AURORA",
        hypothesis=("در روند تأییدشده با ساختار سوئینگ و EMA، ورود در پولبک به سطح شکسته‌شده "
                    "با حد ضرر پشت سوئینگ و هدف ۲R بازده مثبت دارد."),
        universe=["SPY", "QQQ", "AAPL", "MSFT", "JPM", "KO", "XOM", "GLD", "TLT", "EURUSD"],
        data_source="Yahoo chart (روزانه، ۱۰ سال)",
        period="2016-01 .. 2026-11",
        parameters={"ema_fast": 50, "ema_slow": 200, "structure_weight": 2,
                    "stop_buffer_atr": 0.25, "target_r": 2.0, "cost_bps": 10},
        in_sample=Metrics(trades=147, profit_factor=0.0, deflated_sharpe=0.0, pbo=0.5,
                          avg_r=-0.356),
        out_of_sample=Metrics(trades=147, profit_factor=0.0, deflated_sharpe=0.0, pbo=0.5,
                              avg_r=-0.356),
        intended_use="مقایسه روش‌های تکنیکال و سنجش اثر تغییر یک متغیر در پژوهش",
        not_intended_for="اجرای سرمایه واقعی؛ تولید سیگنال برای مشتری",
        limitations=[
            "نسبت سود در این نمونه محاسبه نشد چون سنجه R مبنای گزارش بود",
            "نمونه تک‌دوره است و آزمون خارج‌از‌نمونه مستقل ندارد",
            "بازارهای ایران و کالا در نمونه نیستند",
            "هزینه ۱۰ bps فرض است تا زمانی که TCA واقعی از کارگزار برسد",
        ],
        created=created,
        notes=["میانگین R منفی است؛ روش رد می‌شود نه اینکه دوباره تنظیم شود."],
    )
