import unittest

from aurora.execution import order_state as osm
from aurora.governance import model_card as mc
from aurora.monitoring import drift as dr


class OrderLifecycleTests(unittest.TestCase):
    def make(self, qty=100.0):
        return osm.Order(symbol="SPY", side="buy", qty=qty, ts=1_000)

    def test_a_new_order_cannot_be_filled_before_the_broker_acks_it(self):
        order = self.make()
        with self.assertRaises(osm.OrderError):
            order.fill(osm.Fill("f1", 10, 100.0, 1_001))

    def test_ack_then_full_fill_reaches_filled_with_an_average_price(self):
        order = self.make().ack(1_001, broker_id="B-1")
        order.fill(osm.Fill("f1", 60, 100.0, 1_002))
        order.fill(osm.Fill("f2", 40, 110.0, 1_003))
        self.assertEqual(order.state, osm.FILLED)
        self.assertAlmostEqual(order.avg_price, 104.0)
        self.assertEqual(order.remaining, 0.0)

    def test_a_partial_fill_keeps_the_order_open(self):
        order = self.make().ack(1_001).fill(osm.Fill("f1", 25, 100.0, 1_002))
        self.assertEqual(order.state, osm.PARTIAL)
        self.assertEqual(order.remaining, 75.0)
        self.assertTrue(order.is_open)

    def test_the_same_fill_id_twice_is_not_double_counted(self):
        order = self.make().ack(1_001)
        order.fill(osm.Fill("dup", 50, 100.0, 1_002))
        order.fill(osm.Fill("dup", 50, 100.0, 1_002))
        self.assertEqual(order.filled_qty, 50.0)

    def test_an_overfill_raises_instead_of_clamping(self):
        order = self.make().ack(1_001)
        with self.assertRaises(osm.OrderError):
            order.fill(osm.Fill("f1", 101, 100.0, 1_002))

    def test_cancel_after_a_partial_fill_keeps_what_was_filled(self):
        order = self.make().ack(1_001).fill(osm.Fill("f1", 40, 100.0, 1_002)).cancel(1_003)
        self.assertEqual(order.state, osm.CANCELED)
        self.assertEqual(order.filled_qty, 40.0)
        self.assertFalse(order.is_open)

    def test_terminal_states_accept_nothing(self):
        order = self.make().ack(1_001).cancel(1_002)
        with self.assertRaises(osm.OrderError):
            order.fill(osm.Fill("late", 1, 100.0, 1_003))
        with self.assertRaises(osm.OrderError):
            order.cancel(1_004)

    def test_reject_requires_a_reason(self):
        order = self.make()
        with self.assertRaises(osm.OrderError):
            order.reject("", 1_001)
        order.reject("نماد متوقف است", 1_002)
        self.assertEqual(order.state, osm.REJECTED)
        self.assertEqual(order.reject_reason, "نماد متوقف است")

    def test_invalid_orders_are_refused_at_construction(self):
        with self.assertRaises(osm.OrderError):
            osm.Order(symbol="SPY", side="hold", qty=1, ts=1)
        with self.assertRaises(osm.OrderError):
            osm.Order(symbol="SPY", side="buy", qty=0, ts=1)

    def test_fill_validation(self):
        with self.assertRaises(osm.OrderError):
            osm.Fill("", 1, 100.0, 1)
        with self.assertRaises(osm.OrderError):
            osm.Fill("f", 0, 100.0, 1)
        with self.assertRaises(osm.OrderError):
            osm.Fill("f", 1, -5, 1)

    def test_every_transition_is_logged_with_a_timestamp(self):
        order = self.make().ack(1_001).fill(osm.Fill("f1", 100, 100.0, 1_002))
        events = [e["event"] for e in order.events]
        self.assertEqual(events.count("transition"), 2)
        self.assertTrue(all("ts" in e for e in order.events))

    def test_to_dict_is_json_ready(self):
        order = self.make().ack(1_001).fill(osm.Fill("f1", 100, 100.0, 1_002))
        payload = order.to_dict()
        self.assertEqual(payload["state"], osm.FILLED)
        self.assertEqual(payload["fills"][0]["fill_id"], "f1")

    def test_reconcile_reports_a_quantity_mismatch(self):
        order = self.make().ack(1_001).fill(osm.Fill("f1", 100, 100.0, 1_002))
        problems = osm.reconcile_with_broker(order, reported_filled_qty=90)
        self.assertEqual(len(problems), 1)
        self.assertIn("SPY", problems[0])

    def test_reconcile_is_silent_when_the_books_agree(self):
        order = self.make().ack(1_001).fill(osm.Fill("f1", 100, 100.0, 1_002))
        self.assertEqual(osm.reconcile_with_broker(order, 100, 100.0), [])


class ModelCardTests(unittest.TestCase):
    def card(self, oos):
        return mc.ModelCard(
            name="probe", version="1.0", owner="AURORA", hypothesis="h",
            universe=["SPY"], data_source="test", period="p", parameters={"a": 1},
            in_sample=oos, out_of_sample=oos,
            intended_use="research", not_intended_for="live money",
            limitations=["small sample"], created="2026-12-01")

    def test_weak_metrics_are_rejected_by_the_pre_registered_rule(self):
        card = self.card(mc.Metrics(trades=147, profit_factor=0.9, deflated_sharpe=0.0, pbo=0.5))
        verdict = card.verdict()
        self.assertEqual(verdict["status"], mc.STATUS_REJECTED)
        self.assertEqual(len(verdict["blocking"]), 4)

    def test_strong_metrics_are_approved(self):
        card = self.card(mc.Metrics(trades=400, profit_factor=1.5, deflated_sharpe=0.97, pbo=0.1))
        self.assertEqual(card.verdict()["status"], mc.STATUS_APPROVED)

    def test_a_card_cannot_be_written_as_approved_by_hand(self):
        card = self.card(mc.Metrics(trades=10, profit_factor=9.9, deflated_sharpe=9.9, pbo=0.0))
        self.assertEqual(card.verdict()["status"], mc.STATUS_REJECTED)

    def test_the_rendered_card_states_the_verdict_and_the_rule(self):
        text = self.card(mc.Metrics(147, 0.9, 0.0, 0.5)).render_markdown()
        self.assertIn(mc.STATUS_REJECTED, text)
        self.assertIn("قاعده پیش‌ثبت‌شده", text)
        self.assertIn("نه وعده بازده", text)

    def test_config_hash_changes_with_parameters(self):
        a = self.card(mc.Metrics(1, 1, 0, 0))
        b = self.card(mc.Metrics(1, 1, 0, 0))
        b.parameters = {"a": 2}
        self.assertNotEqual(a.config_hash(), b.config_hash())

    def test_the_real_trend_card_is_rejected(self):
        self.assertEqual(mc.aurora_trend_card().verdict()["status"], mc.STATUS_REJECTED)


class DriftTests(unittest.TestCase):
    def test_psi_is_near_zero_for_the_same_distribution(self):
        ref = [float(i % 50) for i in range(500)]
        self.assertLess(dr.psi(ref, ref), 0.01)

    def test_psi_is_large_when_the_distribution_shifts(self):
        ref = [float(i % 50) for i in range(500)]
        shifted = [float(i % 50 + 30) for i in range(500)]
        self.assertGreater(dr.psi(ref, shifted), dr.PSI_DRIFT)

    def test_ks_is_zero_for_identical_samples_and_one_for_disjoint(self):
        a = [1.0, 2.0, 3.0]
        self.assertAlmostEqual(dr.ks_statistic(a, a), 0.0)
        self.assertAlmostEqual(dr.ks_statistic([1.0, 1.1], [9.0, 9.1]), 1.0)

    def test_empty_input_is_an_error_not_a_zero(self):
        with self.assertRaises(ValueError):
            dr.psi([], [1.0])
        with self.assertRaises(ValueError):
            dr.ks_statistic([], [1.0])

    def test_data_drift_produces_a_drift_alert(self):
        ref = {"vol": [0.01 + 0.001 * (i % 10) for i in range(300)]}
        live = {"vol": [0.05 + 0.001 * (i % 10) for i in range(300)]}
        alerts = dr.data_drift(ref, live)
        self.assertTrue(any(a.severity == "drift" for a in alerts))

    def test_a_missing_live_sample_is_reported(self):
        alerts = dr.data_drift({"vol": [0.01, 0.02]}, {})
        self.assertTrue(any("نرسیده" in a.detail for a in alerts))

    def test_model_drift_detects_a_halved_hit_rate(self):
        alerts = dr.model_drift("trend", {"hit_rate": 0.60}, {"hit_rate": 0.30})
        self.assertTrue(any(a.severity == "drift" for a in alerts))

    def test_staleness_uses_days(self):
        alert = dr.staleness(last_ts=0, now_ts=5 * 86400)
        self.assertIsNotNone(alert)
        self.assertIsNone(dr.staleness(0, 1 * 86400))

    def test_weekly_report_status_and_render(self):
        report = dr.weekly_report(
            week="2026-W49",
            reference={"vol": [0.01 + 0.001 * (i % 5) for i in range(100)]},
            live={"vol": [0.09 + 0.001 * (i % 5) for i in range(100)]},
            baseline_metrics={"hit_rate": 0.6}, recent_metrics={"hit_rate": 0.2},
            last_data_ts=0, now_ts=10 * 86400)
        self.assertEqual(report.status, "drift")
        text = report.render()
        self.assertIn("گزارش پایش هفتگی", text)
        self.assertIn("تصمیم انسانی", text)

    def test_a_clean_week_is_reported_as_stable(self):
        report = dr.weekly_report(week="2026-W50")
        self.assertEqual(report.status, "stable")
        self.assertIn("هیچ انحرافی", report.render())


if __name__ == "__main__":
    unittest.main()


class EndpointTests(unittest.TestCase):
    def test_order_endpoint_returns_the_audited_lifecycle(self):
        from aurora.web import endpoints
        out = endpoints.order_lifecycle({"symbol": "SPY", "side": "buy", "qty": 100, "ts": 1000,
                                        "fills": [{"fill_id": "a", "qty": 40, "price": 100},
                                                  {"fill_id": "b", "qty": 60, "price": 110}]})
        self.assertEqual(out["state"], osm.FILLED)
        self.assertAlmostEqual(out["avg_price"], 106.0)

    def test_order_endpoint_reports_a_broker_mismatch(self):
        from aurora.web import endpoints
        out = endpoints.order_lifecycle({"symbol": "SPY", "side": "buy", "qty": 100, "ts": 1,
                                        "fills": [{"fill_id": "a", "qty": 100, "price": 100}],
                                        "reported_filled_qty": 80})
        self.assertEqual(len(out["reconcile"]), 1)

    def test_model_cards_endpoint_exposes_the_rule_and_the_verdict(self):
        from aurora.web import endpoints
        out = endpoints.model_cards()
        self.assertEqual(len(out["cards"]), 1)
        self.assertIn("status", out["cards"][0]["verdict"])
        self.assertEqual(out["funding_rule"]["min_oos_trades"], 300)

    def test_drift_endpoint_flags_a_broken_week(self):
        from aurora.web import endpoints
        out = endpoints.drift_week({"week": "2026-W49",
                                   "baseline_metrics": {"hit_rate": 0.6},
                                   "recent_metrics": {"hit_rate": 0.1}})
        self.assertEqual(out["status"], "drift")
        self.assertTrue(out["alerts"])
