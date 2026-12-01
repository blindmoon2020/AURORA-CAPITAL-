"""Run the weekly drift check on live data and write the report.

Used by the GitHub Actions cron and usable by hand:

    python3 scripts/weekly_drift.py --symbols SPY,GLD,EURUSD=X --out journal

It exits non-zero only on a genuine failure (report could not be written), never because the
market drifted: a drift alert is information for a human, not a crash.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aurora.data import yahoo                      # noqa: E402
from aurora.monitoring import weekly               # noqa: E402

DEFAULT_SYMBOLS = ["SPY", "GLD", "TLT", "EURUSD=X", "BTC-USD"]


def _fetch(symbol: str):
    # fetch_yahoo returns (candles, meta); the drift code wants candles only. Passing the
    # tuple straight through is how the first live run reported "2 candles" for every symbol.
    candles, _meta = yahoo.fetch_yahoo(symbol, interval="1d", range_="2y")
    return candles


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", default=",".join(DEFAULT_SYMBOLS))
    ap.add_argument("--baseline", default="journal/drift_baseline.json")
    ap.add_argument("--out", default="journal")
    args = ap.parse_args(argv)

    symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
    report = weekly.run_weekly(symbols, _fetch, baseline_path=args.baseline,
                               now=datetime.now(timezone.utc))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / f"drift_{report['week']}.md"
    md.write_text(weekly.render(report), encoding="utf-8")
    (out_dir / "drift_latest.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(weekly.render(report))
    print(f"گزارش نوشته شد: {md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
