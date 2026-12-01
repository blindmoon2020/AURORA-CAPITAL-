"""The weekly drift run: the monitoring of `drift.py`, executed on live data.

`drift.py` answers "is this week different from the baseline?". It cannot answer it alone,
because a baseline has to exist first and it has to be written by the same code that reads it.
This module supplies the loop:

    first run  -> measure the reference distribution, store it, and say so
    later runs -> compare this week against the stored reference and classify

Three refusals are built in, because each one is how drift monitoring usually lies:

* a symbol that fails to fetch is reported as a gap, never silently dropped from the average;
* a baseline is never overwritten by live data, or the reference quietly follows the drift;
* fewer observations than the minimum produce "not enough data", not "stable".
"""
from __future__ import annotations

import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence

from aurora.monitoring import drift as dr

FEATURES = ("ret_1d", "vol_20d", "atr_pct")
MIN_OBS = 250
WINDOW = 60
# The comparison window, and how many of its points are genuinely new information.
# `vol_20d` and `atr_pct` are rolling statistics, so neighbouring values share 20 and 14 days:
# treating 250 overlapping points as 250 independent ones is exactly how drift monitoring
# produces a false alarm every other week. The KS critical value is computed on the EFFECTIVE
# sample size, and PSI is reported as a magnitude rather than used as a threshold.
WINDOW = 250
OVERLAP = {"ret_1d": 1, "vol_20d": 20, "atr_pct": 14}


def _returns(closes: Sequence[float]) -> List[float]:
    return [(b / a) - 1.0 for a, b in zip(closes, closes[1:]) if a > 0]


def features_from_candles(candles: Sequence) -> Dict[str, List[float]]:
    """Three slow-moving distribution features, not the price itself.

    Price levels always drift (that is what a market does); the shape of returns is what
    changes when a model's world changes, so that is what gets measured.
    """
    closes = [float(c.close) for c in candles]
    highs = [float(c.high) for c in candles]
    lows = [float(c.low) for c in candles]
    rets = _returns(closes)
    out: Dict[str, List[float]] = {"ret_1d": rets}
    vol, atr = [], []
    for i in range(20, len(rets) + 1):
        window = rets[i - 20:i]
        vol.append(statistics.pstdev(window) if len(window) > 1 else 0.0)
    for i in range(14, len(closes)):
        trs = [max(highs[j] - lows[j], abs(highs[j] - closes[j - 1]),
                   abs(lows[j] - closes[j - 1])) for j in range(i - 13, i + 1)]
        atr.append((sum(trs) / len(trs)) / closes[i] if closes[i] > 0 else 0.0)
    out["vol_20d"] = vol
    out["atr_pct"] = atr
    return out


def _psi(reference: Sequence[float], current: Sequence[float], bins: int = 10) -> float:
    """Population stability index with equal-frequency reference bins."""
    if len(reference) < 10 or len(current) < 10:
        return 0.0
    edges = sorted(reference)
    cuts = [edges[min(len(edges) - 1, int(len(edges) * i / bins))] for i in range(1, bins)]
    def bucket(v: float) -> int:
        lo = 0
        for i, cut in enumerate(cuts):
            if v <= cut:
                return i
        return len(cuts)
    ref_counts = [0] * (len(cuts) + 1)
    cur_counts = [0] * (len(cuts) + 1)
    for v in reference:
        ref_counts[bucket(v)] += 1
    for v in current:
        cur_counts[bucket(v)] += 1
    total = 0.0
    for r, c in zip(ref_counts, cur_counts):
        rp = max(r / len(reference), 1e-6)
        cp = max(c / len(current), 1e-6)
        total += (cp - rp) * math.log(cp / rp)
    return total


def load_baseline(path: str | Path) -> Dict[str, Dict[str, List[float]]]:
    p = Path(path)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def save_baseline(path: str | Path, baseline: Dict[str, Dict[str, List[float]]]) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(baseline, ensure_ascii=False), encoding="utf-8")
    return p


def run_weekly(symbols: Iterable[str], fetch: Callable[[str], Sequence],
               baseline_path: str | Path = "journal/drift_baseline.json",
               now: Optional[datetime] = None, min_obs: int = MIN_OBS) -> Dict[str, object]:
    """One weekly pass. Returns the report; never raises for a single bad symbol."""
    now = now or datetime.now(timezone.utc)
    week = f"{now.isocalendar()[0]}-W{now.isocalendar()[1]:02d}"
    baseline = load_baseline(baseline_path)
    fresh: Dict[str, Dict[str, List[float]]] = dict(baseline)
    rows: List[Dict[str, object]] = []
    gaps: List[str] = []
    created = not baseline

    for symbol in symbols:
        try:
            candles = list(fetch(symbol))
        except Exception as exc:                       # a failed fetch is a gap, not a zero
            gaps.append(f"{symbol}: دریافت داده ناموفق ({type(exc).__name__})")
            continue
        if len(candles) < min_obs:
            gaps.append(f"{symbol}: داده کافی نیست ({len(candles)} کندل، حداقل {min_obs})")
            continue
        feats = features_from_candles(candles)
        row: Dict[str, object] = {"symbol": symbol, "observations": len(candles), "features": {}}
        if created or symbol not in baseline:
            fresh[symbol] = {k: v[-500:] for k, v in feats.items()}
            row["state"] = "baseline"
        else:
            worst, states = 0.0, []
            for name in FEATURES:
                ref = baseline[symbol].get(name) or []
                cur = feats.get(name) or []
                if len(ref) < 10 or len(cur) < 10:
                    row["features"][name] = {"note": "داده کافی برای مقایسه نیست"}
                    continue
                psi = _psi(ref, cur[-WINDOW:])
                ks = dr.ks_statistic(ref, cur[-WINDOW:])
                n_eff = max(10.0, min(len(cur), WINDOW) / OVERLAP.get(name, 1))
                crit_watch = 1.36 * math.sqrt(2.0 / n_eff)      # 5% level, distribution free
                crit_drift = 1.63 * math.sqrt(2.0 / n_eff)      # 1% level
                state = ("drift" if ks > crit_drift else
                         "watch" if ks > crit_watch else "stable")
                worst = max(worst, psi)
                states.append(state)
                row["features"][name] = {"psi": round(psi, 4), "ks": round(ks, 4),
                                         "ks_crit": round(crit_drift, 4), "state": state}
            row["state"] = ("drift" if "drift" in states else
                            "watch" if "watch" in states else "stable")
            row["psi_max"] = round(worst, 4)
        rows.append(row)

    if created and rows:
        save_baseline(baseline_path, fresh)

    statuses = [r.get("state") for r in rows]
    overall = ("baseline" if created and rows else
               "drift" if "drift" in statuses else
               "watch" if "watch" in statuses else
               "no_data" if not rows else "stable")
    alerts = [f"{r['symbol']}: {r['state']}" for r in rows if r.get("state") in ("drift", "watch")]
    return {"week": week, "status": overall, "symbols": rows, "gaps": gaps,
            "alerts": alerts, "baseline_created": created}


def render(report: Dict[str, object]) -> str:
    lines = [f"# گزارش پایش هفتگی — {report['week']}", "",
             f"- وضعیت: **{report['status']}**",
             f"- نمادها: {len(report['symbols'])} · شکاف: {len(report['gaps'])}"]
    if report.get("baseline_created"):
        lines.append("- این نخستین اجرا بود؛ توزیع مرجع ساخته شد و از هفته آینده مقایسه می‌شود")
    if report["symbols"]:
        lines += ["", "| نماد | وضعیت | PSI بیشینه |", "| --- | --- | --- |"]
        for row in report["symbols"]:
            lines.append(f"| {row['symbol']} | {row.get('state', '—')} | {row.get('psi_max', '—')} |")
    if report["gaps"]:
        lines += ["", "## شکاف‌ها"] + [f"- {g}" for g in report["gaps"]]
    lines += ["", "پایش انحراف تصمیم نمی‌گیرد؛ فقط می‌گوید توزیع این هفته با مرجع یکی نیست."]
    return "\n".join(lines) + "\n"
