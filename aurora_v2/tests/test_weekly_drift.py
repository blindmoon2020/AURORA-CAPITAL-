import json
import math
import random
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from aurora.core.types import Candle
from aurora.monitoring import weekly as wk


def candles(n, drift=0.0, vol=0.01, seed=7):
    rnd = random.Random(seed)
    price, out = 100.0, []
    for i in range(n):
        price *= 1 + drift + rnd.gauss(0, vol)
        out.append(Candle(ts=1700000000 + i * 86400, open=price, high=price * 1.005,
                          low=price * 0.995, close=price, volume=1000))
    return out


class WeeklyDriftTests(unittest.TestCase):
    def test_first_run_creates_the_baseline_and_says_so(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "baseline.json"
            rep = wk.run_weekly(["AAA"], lambda s: candles(400), baseline_path=path)
            self.assertTrue(rep["baseline_created"])
            self.assertEqual(rep["status"], "baseline")
            self.assertTrue(path.exists())

    def test_an_unchanged_market_is_stable(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "baseline.json"
            wk.run_weekly(["AAA"], lambda s: candles(400), baseline_path=path)
            rep = wk.run_weekly(["AAA"], lambda s: candles(400, seed=11), baseline_path=path)
            self.assertEqual(rep["status"], "stable")
            self.assertEqual(rep["symbols"][0]["state"], "stable")

    def test_a_volatility_regime_change_is_flagged_as_drift(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "baseline.json"
            wk.run_weekly(["AAA"], lambda s: candles(400, vol=0.002), baseline_path=path)
            rep = wk.run_weekly(["AAA"], lambda s: candles(400, vol=0.05, seed=3), baseline_path=path)
            self.assertEqual(rep["status"], "drift")
            self.assertGreater(rep["symbols"][0]["psi_max"], 0.25)

    def test_a_failed_fetch_is_a_named_gap_not_a_silent_zero(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "baseline.json"
            def boom(symbol):
                raise ConnectionError("offline")
            rep = wk.run_weekly(["AAA"], boom, baseline_path=path)
            self.assertEqual(len(rep["gaps"]), 1)
            self.assertIn("ConnectionError", rep["gaps"][0])
            self.assertEqual(rep["status"], "no_data")

    def test_short_history_is_refused_rather_than_called_stable(self):
        with TemporaryDirectory() as d:
            rep = wk.run_weekly(["AAA"], lambda s: candles(50),
                                baseline_path=Path(d) / "b.json")
            self.assertIn("داده کافی نیست", rep["gaps"][0])

    def test_live_data_never_overwrites_the_reference(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "baseline.json"
            wk.run_weekly(["AAA"], lambda s: candles(400, vol=0.002), baseline_path=path)
            before = json.loads(path.read_text())
            wk.run_weekly(["AAA"], lambda s: candles(400, vol=0.05, seed=3), baseline_path=path)
            self.assertEqual(json.loads(path.read_text()), before)

    def test_report_renders_the_status_and_the_gaps(self):
        with TemporaryDirectory() as d:
            rep = wk.run_weekly(["AAA", "BBB"], lambda s: candles(400) if s == "AAA" else (_ for _ in ()).throw(ValueError("x")),
                                baseline_path=Path(d) / "b.json")
            text = wk.render(rep)
            self.assertIn("گزارش پایش هفتگی", text)
            self.assertIn("شکاف", text)
            self.assertIn("تصمیم نمی‌گیرد", text)


if __name__ == "__main__":
    unittest.main()


class FetchUnwrapTests(unittest.TestCase):
    def test_the_script_unwraps_candles_from_the_fetch_meta_tuple(self):
        """The first live run reported '2 candles' for every symbol: it was counting the
        (candles, meta) tuple. This test locks that bug shut."""
        import importlib.util
        import sys
        from unittest import mock

        spec = importlib.util.spec_from_file_location("weekly_drift_script", "scripts/weekly_drift.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["weekly_drift_script"] = mod
        spec.loader.exec_module(mod)

        payload = candles(300)
        with mock.patch("aurora.data.yahoo.fetch_yahoo", return_value=(payload, {"source": "yahoo"})):
            out = mod._fetch("SPY")
        self.assertIsInstance(out, list)
        self.assertEqual(len(out), len(payload))
