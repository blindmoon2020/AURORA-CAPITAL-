"""Drift monitoring: is the model, or the data feeding it, still the thing we measured?

Three different failures look identical in a P&L chart and must be separated:

* **data drift** — the distribution of what we feed the model has moved (a provider changed its
  adjustment, a symbol's volatility regime shifted);
* **model drift** — the same inputs no longer produce the same quality of decisions (hit rate or
  expectancy decayed against its own baseline);
* **staleness** — nothing is broken, the data is simply old.

Nothing here decides to trade. It produces a weekly report with alerts that a human acts on,
because an automatic "retrain" on drifted data is how a model learns the wrong thing.

Statistics are implemented in stdlib on purpose: PSI and a two-sample KS statistic are a dozen
lines each, and adding scipy to the runtime for them would break the zero-dependency rule.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

# Thresholds are conventions, not laws: PSI < 0.1 stable, 0.1-0.25 watch, > 0.25 drift.
PSI_WATCH = 0.10
PSI_DRIFT = 0.25
KS_WATCH = 0.10
KS_DRIFT = 0.20
DECAY_WATCH = 0.25          # 25% relative drop against baseline
STALE_DAYS = 3


@dataclass
class Alert:
    kind: str               # data / model / staleness
    subject: str
    severity: str           # watch / drift
    detail: str

    def line(self) -> str:
        return f"[{self.severity}] {self.kind} · {self.subject}: {self.detail}"


def _bins(expected: Sequence[float], bins: int = 10) -> List[float]:
    ordered = sorted(expected)
    if not ordered:
        raise ValueError("برای ساخت بین، داده مرجع لازم است")
    cuts = [ordered[int(i * (len(ordered) - 1) / bins)] for i in range(bins + 1)]
    return cuts


def _histogram(values: Sequence[float], cuts: Sequence[float]) -> List[float]:
    counts = [0.0] * (len(cuts) - 1)
    for v in values:
        placed = False
        for i in range(len(cuts) - 1):
            if cuts[i] <= v < cuts[i + 1] or (i == len(cuts) - 2 and v >= cuts[i + 1]):
                counts[i] += 1
                placed = True
                break
        if not placed:
            counts[0 if v < cuts[0] else len(counts) - 1] += 1
    total = sum(counts) or 1.0
    return [c / total for c in counts]


def psi(expected: Sequence[float], actual: Sequence[float], bins: int = 10) -> float:
    """Population Stability Index between a reference and a live sample."""
    if not expected or not actual:
        raise ValueError("PSI با نمونه خالی محاسبه نمی‌شود")
    cuts = _bins(expected, bins)
    e = _histogram(expected, cuts)
    a = _histogram(actual, cuts)
    total = 0.0
    for ei, ai in zip(e, a):
        ei = max(ei, 1e-6)
        ai = max(ai, 1e-6)
        total += (ai - ei) * _ln(ai / ei)
    return total


def _ln(x: float) -> float:
    import math
    return math.log(x)


def ks_statistic(a: Sequence[float], b: Sequence[float]) -> float:
    """Two-sample Kolmogorov-Smirnov distance: the largest gap between the two CDFs."""
    if not a or not b:
        raise ValueError("KS با نمونه خالی محاسبه نمی‌شود")
    sa, sb = sorted(a), sorted(b)
    i = j = 0
    gap = 0.0
    while i < len(sa) and j < len(sb):
        # equal values must advance BOTH sides: advancing one makes identical samples look
        # like a 1/n gap, which is the classic way a KS implementation reports false drift
        if sa[i] == sb[j]:
            i += 1
            j += 1
        elif sa[i] < sb[j]:
            i += 1
        else:
            j += 1
        gap = max(gap, abs(i / len(sa) - j / len(sb)))
    return gap


def relative_decay(baseline: float, recent: float) -> float:
    """How much a metric fell relative to its baseline. Positive = worse."""
    if baseline == 0:
        return 0.0
    return (baseline - recent) / abs(baseline)


def data_drift(reference: Dict[str, Sequence[float]],
               live: Dict[str, Sequence[float]]) -> List[Alert]:
    alerts: List[Alert] = []
    for name in sorted(set(reference) & set(live)):
        score = psi(reference[name], live[name])
        distance = ks_statistic(reference[name], live[name])
        if score >= PSI_DRIFT or distance >= KS_DRIFT:
            alerts.append(Alert("data", name, "drift",
                                f"PSI {score:.3f} · KS {distance:.3f} — توزیع ورودی عوض شده"))
        elif score >= PSI_WATCH or distance >= KS_WATCH:
            alerts.append(Alert("data", name, "watch",
                                f"PSI {score:.3f} · KS {distance:.3f} — زیر نظر"))
    for name in sorted(set(reference) - set(live)):
        alerts.append(Alert("data", name, "drift", "نمونه تازه‌ای برای این ورودی نرسیده"))
    return alerts


def model_drift(subject: str, baseline: Dict[str, float],
                recent: Dict[str, float]) -> List[Alert]:
    """Compare live quality against the values recorded in the model card."""
    alerts: List[Alert] = []
    for metric in sorted(set(baseline) & set(recent)):
        decay = relative_decay(baseline[metric], recent[metric])
        if decay >= DECAY_WATCH * 2:
            alerts.append(Alert("model", f"{subject}.{metric}", "drift",
                                f"افت {decay:.0%} نسبت به کارت مدل "
                                f"({baseline[metric]:.3f} → {recent[metric]:.3f})"))
        elif decay >= DECAY_WATCH:
            alerts.append(Alert("model", f"{subject}.{metric}", "watch",
                                f"افت {decay:.0%} نسبت به کارت مدل"))
    return alerts


def staleness(last_ts: int, now_ts: int, max_days: int = STALE_DAYS) -> Optional[Alert]:
    age_days = (now_ts - last_ts) / 86400.0
    if age_days > max_days:
        return Alert("staleness", "آخرین داده", "drift",
                     f"{age_days:.1f} روز قدیمی است (سقف {max_days} روز)")
    return None


@dataclass
class DriftReport:
    week: str
    alerts: List[Alert] = field(default_factory=list)

    @property
    def status(self) -> str:
        if any(a.severity == "drift" for a in self.alerts):
            return "drift"
        if self.alerts:
            return "watch"
        return "stable"

    def render(self) -> str:
        lines = [f"# گزارش پایش هفتگی — {self.week}", "",
                 f"- وضعیت: **{self.status}**",
                 f"- تعداد هشدار: {len(self.alerts)}", ""]
        if not self.alerts:
            lines.append("هیچ انحرافی دیده نشد. سکوت یعنی داده و مدل همان چیزی است که اندازه گرفتیم.")
        else:
            lines += [f"- {a.line()}" for a in self.alerts]
        lines += ["", "این گزارش خودکار تصمیم نمی‌گیرد؛ تصمیم انسانی لازم است."]
        return "\n".join(lines)


def weekly_report(week: str,
                  reference: Optional[Dict[str, Sequence[float]]] = None,
                  live: Optional[Dict[str, Sequence[float]]] = None,
                  baseline_metrics: Optional[Dict[str, float]] = None,
                  recent_metrics: Optional[Dict[str, float]] = None,
                  last_data_ts: Optional[int] = None,
                  now_ts: Optional[int] = None,
                  subject: str = "model") -> DriftReport:
    report = DriftReport(week=week)
    if reference and live:
        report.alerts += data_drift(reference, live)
    if baseline_metrics and recent_metrics:
        report.alerts += model_drift(subject, baseline_metrics, recent_metrics)
    if last_data_ts is not None and now_ts is not None:
        alert = staleness(last_data_ts, now_ts)
        if alert:
            report.alerts.append(alert)
    return report
