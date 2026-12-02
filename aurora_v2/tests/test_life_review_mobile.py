import json
import unittest

from aurora.advice import psychometrics as psy
from aurora.advice import psy_life, psy_life_items as li
from aurora.advice import review as rv
from aurora.web import app as webapp
from aurora.web import mobile


def brave_answers():
    return {it.id: 3 for it in psy.ITEMS}


def risky_life():
    return {it.id: 0 for it in li.LIFE_ITEMS}


def calm_life():
    return {it.id: 3 for it in li.LIFE_ITEMS}


class LifeTests(unittest.TestCase):
    def test_the_instrument_has_twelve_life_items_in_four_dimensions(self):
        self.assertEqual(len(li.LIFE_ITEMS), 12)
        self.assertEqual(set(li.LIFE_DIMENSIONS),
                         {it.dimension for it in li.LIFE_ITEMS})

    def test_a_brave_client_with_a_house_deposit_is_downgraded(self):
        """The whole point of part 2: psychology says 90%, life says no."""
        psych = psy.assess(brave_answers())
        out = psy_life.combine(psych, psy_life.assess_life(risky_life()))
        self.assertEqual(psych.segment, "aggressive")
        self.assertLess(out["effective_risk_cap"], 0.5)
        self.assertTrue(out["tightened"])
        self.assertTrue(any("نقدینگی" in f or "تعهد" in f for f in out["flags"]))

    def test_a_brave_client_with_a_comfortable_life_keeps_the_cap(self):
        psych = psy.assess(brave_answers())
        life = psy_life.assess_life(calm_life())
        out = psy_life.combine(psych, life)
        self.assertEqual(life.risk_multiplier, 1.0)
        self.assertEqual(out["effective_risk_cap"], psych.segment and 0.90)

    def test_missing_life_answers_raise_instead_of_guessing(self):
        with self.assertRaises(ValueError):
            psy_life.assess_life({})

    def test_the_multiplier_never_goes_below_the_floor(self):
        life = psy_life.assess_life(risky_life())
        self.assertGreaterEqual(life.risk_multiplier, 0.4)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.current = {"equity": 0.62, "cash": 0.08, "fixed_income": 0.20, "commodity": 0.10}
        self.target = {"equity": 0.50, "cash": 0.10, "fixed_income": 0.25, "commodity": 0.15}

    def test_monthly_review_emits_amounts_and_a_price_basis(self):
        r = rv.review("monthly", self.current, self.target, 1_000_000_000,
                      prices={"equity": 5000.0})
        equity = [i for i in r.instructions if i.symbol == "equity"][0]
        self.assertEqual(equity.side, "sell")
        self.assertAlmostEqual(equity.amount, 120_000_000.0, places=2)
        self.assertAlmostEqual(equity.units, 24000.0, places=2)
        self.assertEqual(equity.urgency, "scheduled")

    def test_daily_tolerance_ignores_noise_that_monthly_acts_on(self):
        # a 5% drift is noise for the daily job and a real gap for the monthly one
        current = {"equity": 0.55, "cash": 0.45}
        target = {"equity": 0.50, "cash": 0.50}
        daily = rv.review("daily", current, target, 1_000_000)
        monthly = rv.review("monthly", current, target, 1_000_000)
        self.assertEqual(len(daily.instructions), 0)
        self.assertGreater(len(monthly.instructions), 0)

    def test_a_stop_breach_outranks_the_calendar(self):
        r = rv.review("weekly", self.current, self.target, 1_000_000,
                      stop_breaches=["SPY"])
        self.assertTrue(r.triggers)
        self.assertTrue(all(i.urgency == "trigger" for i in r.instructions))

    def test_a_cap_breach_is_reported_as_a_trigger(self):
        r = rv.review("monthly", {"equity": 0.80, "cash": 0.20},
                      {"equity": 0.50, "cash": 0.50}, 1_000_000,
                      caps={"risk_asset_cap": 0.55})
        self.assertTrue(any("گذشت" in t for t in r.triggers))

    def test_unknown_cadence_is_refused(self):
        with self.assertRaises(ValueError):
            rv.review("hourly", {}, {}, 1.0)


class MobileTests(unittest.TestCase):
    def test_manifest_is_installable_on_both_platforms(self):
        m = json.loads(mobile.manifest())
        self.assertEqual(m["display"], "standalone")
        self.assertEqual(len(m["icons"]), 2)
        self.assertTrue(all(i["type"] == "image/svg+xml" for i in m["icons"]))

    def test_the_service_worker_never_caches_api_responses(self):
        self.assertIn("/api/", mobile.SERVICE_WORKER)
        self.assertIn("method !== 'GET'", mobile.SERVICE_WORKER)

    def test_the_app_layer_serves_every_mobile_route(self):
        for path in ("/manifest.webmanifest", "/sw.js", "/icon-192.svg", "/install"):
            res = webapp.handle("GET", path)
            self.assertEqual(res.status, 200, path)
            self.assertIn("X-Frame-Options", res.headers)

    def test_the_icon_is_generated_not_downloaded(self):
        svg = mobile.icon(512)
        self.assertTrue(svg.startswith("<svg"))
        # the only http in the file is the SVG namespace, not a fetched asset
        self.assertNotIn("<image", svg)
        self.assertNotIn("href", svg)


if __name__ == "__main__":
    unittest.main()
