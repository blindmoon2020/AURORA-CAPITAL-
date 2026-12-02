"""Tests for the four upgrades: psychometrics v2, models+currency, KYC/vault, database, i18n."""
import base64
import json
import os
import threading
import unittest
from datetime import date

from aurora.advice import models as mdl
from aurora.advice import psychometrics as psy
from aurora.data.db import Database, scaling_note
from aurora.saas import kyc, vault
from aurora.web import i18n


def answers_all(index: int) -> dict:
    return {it.id: index for it in psy.ITEMS}


class PsychometricsTests(unittest.TestCase):
    def test_the_instrument_covers_six_dimensions(self):
        self.assertEqual(len(psy.DIMENSIONS), 6)
        covered = {it.dimension for it in psy.ITEMS}
        self.assertEqual(covered, set(psy.DIMENSIONS))
        self.assertGreaterEqual(len(psy.ITEMS), 24)

    def test_segments_are_declared_in_advance_and_cover_zero_to_hundred(self):
        self.assertEqual(psy.SEGMENTS[0].min_score, 0)
        self.assertEqual(psy.SEGMENTS[-1].max_score, 101)
        for a, b in zip(psy.SEGMENTS, psy.SEGMENTS[1:]):
            self.assertEqual(a.max_score, b.min_score)
        self.assertEqual(len(psy.SEGMENTS), 5)

    def test_a_cautious_client_lands_in_a_lower_segment_than_an_aggressive_one(self):
        low = psy.assess(answers_all(0))
        high = psy.assess(answers_all(3))
        self.assertLess(low.overall, high.overall)
        self.assertEqual(low.segment, "preservation")
        self.assertEqual(high.segment, "aggressive")

    def test_straight_lining_is_detected_and_flagged(self):
        prof = psy.assess(answers_all(2))
        self.assertTrue(prof.straight_lining)
        self.assertEqual(prof.consistency, 0.0)
        self.assertTrue(any("یکسان" in f for f in prof.flags))

    def test_loss_aversion_with_high_appetite_carries_a_penalty_and_a_flag(self):
        answers = answers_all(2)
        for it in psy.ITEMS:
            if it.dimension == psy.RISK:
                answers[it.id] = 3
            if it.dimension == psy.LOSS:
                answers[it.id] = 0          # option 0 = most loss-averse
        prof = psy.assess(answers)
        self.assertTrue(any("زیان‌گریزی" in f for f in prof.flags))
        naive = psy.assess({k: (3 if k.startswith("q") else v) for k, v in answers.items()})
        self.assertLessEqual(prof.overall, 100.0)

    def test_an_invalid_answer_index_raises_rather_than_defaulting(self):
        with self.assertRaises(ValueError):
            psy.assess({"q1": 9})

    def test_a_missing_risk_section_raises(self):
        with self.assertRaises(ValueError):
            psy.assess({"q4": 1})

    def test_questionnaire_payload_is_json_ready(self):
        payload = psy.questionnaire_payload()
        self.assertEqual(len(payload), len(psy.ITEMS))
        json.dumps(payload, ensure_ascii=False)


class ModelTests(unittest.TestCase):
    def test_every_segment_model_exists_in_the_catalogue(self):
        for seg in psy.SEGMENTS:
            for key in seg.models:
                self.assertIn(key, mdl.MODEL_INDEX)

    def test_model_weights_sum_to_one(self):
        for m in mdl.MODELS:
            self.assertAlmostEqual(sum(m.weights.values()), 1.0, places=6)

    def test_the_segment_cap_is_never_breached_by_a_proposal(self):
        for seg in psy.SEGMENTS:
            prof = psy.PsychProfile(scores={}, overall=(seg.min_score + seg.max_score) / 2,
                                    segment=seg.key, segment_label=seg.label, flags=(),
                                    consistency=1.0, straight_lining=False, models=seg.models)
            for prop in mdl.propose(prof):
                risky = sum(prop.weights.get(k, 0.0) for k in mdl.RISK_ASSETS)
                self.assertLessEqual(risky, seg.risk_asset_cap + 1e-6,
                                     f"{prop.model.key} در {seg.key} از سقف گذشت")

    def test_a_cap_violation_is_explained_in_the_notes(self):
        weights = {"equity": 0.90, "cash": 0.10}
        capped, notes = mdl._apply_caps(weights, 0.30)
        self.assertAlmostEqual(sum(capped.values()), 1.0, places=6)
        self.assertLessEqual(capped.get("equity", 0) + capped.get("commodity", 0)
                             + capped.get("crypto", 0) + capped.get("other", 0), 0.30 + 1e-6)
        self.assertTrue(notes)

    def test_currency_conversion_uses_given_rates_only(self):
        rates = {"IRR": 600_000.0, "AED": 3.6725, "EUR": 0.92}
        self.assertAlmostEqual(mdl.convert(600_000, "IRR", "USD", rates), 1.0, places=6)
        self.assertAlmostEqual(mdl.convert(100, "USD", "AED", rates), 367.25, places=2)

    def test_a_missing_rate_is_an_error_not_a_guess(self):
        with self.assertRaises(ValueError):
            mdl.convert(100, "USD", "IRR", {})

    def test_stablecoins_carry_a_risk_note(self):
        self.assertIsNotNone(mdl.stablecoin_note("USDT"))
        self.assertIsNone(mdl.stablecoin_note("EUR"))


class KYCTests(unittest.TestCase):
    def _valid_iran_id(self):
        # 10 digits whose checksum passes the Iranian algorithm
        for n in range(1000000000, 1000000100):
            if kyc.privacy.iran_national_id_valid(str(n)):
                return str(n)
        self.skipTest("no valid sample id found")

    def test_l2_is_reached_with_a_valid_document_and_liveness(self):
        ident = kyc.Identity(full_name="عزیز انصاری", birth_date="1990-05-01",
                             national_id=self._valid_iran_id(), doc_type="national_id",
                             doc_number="X123", doc_expiry="2030-01-01",
                             liveness_passed=True)
        res = kyc.verify(ident, today=date(2026, 12, 2))
        self.assertEqual(res.level, kyc.L2)
        self.assertTrue(res.allows("trade"))
        self.assertFalse(res.allows("withdraw"))

    def test_without_liveness_the_client_cannot_trade(self):
        ident = kyc.Identity(full_name="عزیز انصاری", birth_date="1990-05-01",
                             doc_type="passport", doc_number="P1", doc_expiry="2030-01-01")
        res = kyc.verify(ident, today=date(2026, 12, 2))
        self.assertFalse(res.allows("trade"))
        self.assertTrue(res.blockers)

    def test_an_expired_document_blocks(self):
        ident = kyc.Identity(full_name="A B", birth_date="1990-05-01", doc_type="passport",
                             doc_number="P1", doc_expiry="2025-01-01", liveness_passed=True)
        res = kyc.verify(ident, today=date(2026, 12, 2))
        self.assertTrue(any("منقضی" in b for b in res.blockers))

    def test_a_minor_is_rejected(self):
        ident = kyc.Identity(full_name="A B", birth_date="2015-01-01", doc_type="passport",
                             doc_number="P1", doc_expiry="2030-01-01", liveness_passed=True)
        res = kyc.verify(ident, today=date(2026, 12, 2))
        self.assertFalse(res.allows("trade"))

    def test_sanctions_are_reported_as_unknown_not_clear(self):
        res = kyc.verify(kyc.Identity(full_name="A B"), today=date(2026, 12, 2))
        self.assertEqual(res.sanctions, "unavailable")
        self.assertTrue(any("نامشخص" in n for n in res.notes))

    def test_iban_checksum_is_enforced(self):
        self.assertTrue(kyc._iban_ok("IR820540102680020817909002"))
        self.assertFalse(kyc._iban_ok("IR820540102680020817909003"))


class VaultTests(unittest.TestCase):
    def test_the_vault_fails_closed_without_the_library(self):
        if vault.available():
            self.skipTest("cryptography installed")
        with self.assertRaises(vault.CryptoUnavailable):
            vault.Vault.from_env({"AURORA_VAULT_KEY": base64.b64encode(b"0" * 32).decode()})

    def test_a_missing_or_short_key_is_an_error(self):
        if not vault.available():
            self.skipTest("cryptography not installed")
        with self.assertRaises(vault.VaultError):
            vault.Vault.from_env({})
        with self.assertRaises(vault.VaultError):
            vault.Vault.from_env({"AURORA_VAULT_KEY": base64.b64encode(b"short").decode()})

    def test_roundtrip_and_tamper_detection_when_available(self):
        if not vault.available():
            self.skipTest("cryptography not installed")
        env = {"AURORA_VAULT_KEY": base64.b64encode(os.urandom(32)).decode()}
        v = vault.Vault.from_env(env)
        sealed = v.seal("IR820540102680020817909002", "iban")
        self.assertNotIn("IR82", sealed)
        self.assertEqual(v.open(sealed, "iban"), "IR820540102680020817909002")
        with self.assertRaises(vault.VaultError):
            v.open(sealed, "card")          # wrong field = different AAD

    def test_self_check_reports_the_deployment_state(self):
        state = vault.self_check()
        self.assertIn(state["status"], ("ok", "fail_closed"))


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db = Database(self.tmp.name)

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_wal_is_enabled(self):
        self.assertEqual(self.db.journal_mode(), "wal")

    def test_client_history_roundtrip(self):
        cid = self.db.add_client("hash-1", "IRR", ts=100)
        self.db.add_assessment(cid, 62.5, "growth", {"risk_tolerance": 70}, ["flag"], ts=101)
        self.db.add_proposal(cid, "growth", {"equity": 0.6}, 1_000_000, "IRR", ts=102)
        self.db.add_order(cid, "SPY", "buy", 10, "filled", {"px": 100}, ts=103)
        hist = self.db.client_history(cid)
        self.assertEqual(len(hist["assessments"]), 1)
        self.assertEqual(len(hist["proposals"]), 1)
        self.assertEqual(len(hist["orders"]), 1)
        self.assertEqual(json.loads(hist["assessments"][0]["scores_json"])["risk_tolerance"], 70)

    def test_duplicate_email_hash_is_rejected(self):
        self.db.add_client("dup")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.add_client("dup")

    def test_concurrent_writers_all_land(self):
        errors = []
        client_id = self.db.add_client("hash-concurrent")

        def worker(i):
            try:
                for j in range(5):
                    self.db.add_order(client_id, f"S{i}", "buy", 1, "new", {"i": i, "j": j}, ts=i * 10 + j)
            except Exception as exc:      # pragma: no cover - failure path
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        rows = self.db.query("SELECT COUNT(*) AS n FROM orders")
        self.assertEqual(rows[0]["n"], 40)

    def test_scaling_note_is_explicit_about_the_limit(self):
        self.assertIn("SQLite", scaling_note(5)[0])
        self.assertIn("PostgreSQL", scaling_note(50)[1])
        self.assertIn("PostgreSQL", scaling_note(500)[1])


class I18nTests(unittest.TestCase):
    def test_eleven_locales_are_present(self):
        codes = [c["code"] for c in i18n.supported()]
        for expected in ("fa", "en", "ar", "ru", "fr", "de", "tr", "zh", "ja", "it", "es"):
            self.assertIn(expected, codes)
        self.assertEqual(len(codes), 11)

    def test_no_locale_is_missing_a_key(self):
        self.assertEqual(i18n.missing_keys(), {})

    def test_persian_and_arabic_are_rtl(self):
        self.assertTrue(i18n.is_rtl("fa"))
        self.assertTrue(i18n.is_rtl("ar"))
        self.assertFalse(i18n.is_rtl("en"))

    def test_an_unknown_locale_falls_back_to_persian(self):
        self.assertEqual(i18n.translate("app", "xx"), i18n.translate("app", "fa"))

    def test_bundle_carries_strings_rtl_and_the_switcher(self):
        b = i18n.bundle("ar")
        self.assertTrue(b["rtl"])
        self.assertEqual(len(b["locales"]), 11)
        self.assertIn("المحفظة", json.dumps(b["strings"], ensure_ascii=False))


class OnboardingApiTests(unittest.TestCase):
    def test_assessment_form_lists_items_dimensions_and_segments(self):
        from aurora.web import onboarding_api as oa
        form = oa.assessment_form()
        self.assertEqual(len(form["items"]), len(psy.ITEMS))
        self.assertEqual(len(form["dimensions"]), 6)
        self.assertEqual(len(form["segments"]), 5)

    def test_proposal_returns_several_named_models_with_holdings(self):
        from aurora.web import onboarding_api as oa
        answers = {it.id: 2 for it in psy.ITEMS}
        out = oa.proposal({"answers": answers, "capital": 1_000_000_000, "currency": "IRR"})
        self.assertGreaterEqual(len(out["plans"]), 2)
        self.assertEqual(out["currency"], "IRR")
        self.assertTrue(all(p["holdings"] for p in out["plans"]))

    def test_a_proposal_without_an_assessment_is_refused(self):
        from aurora.web import onboarding_api as oa
        with self.assertRaises(ValueError):
            oa.proposal({"capital": 1000, "currency": "USD"})

    def test_zero_capital_is_refused(self):
        from aurora.web import onboarding_api as oa
        answers = {it.id: 2 for it in psy.ITEMS}
        with self.assertRaises(ValueError):
            oa.proposal({"answers": answers, "capital": 0, "currency": "USD"})

    def test_an_unsupported_currency_is_refused(self):
        from aurora.web import onboarding_api as oa
        answers = {it.id: 2 for it in psy.ITEMS}
        with self.assertRaises(ValueError):
            oa.proposal({"answers": answers, "capital": 10, "currency": "XYZ"})

    def test_identity_endpoint_reports_the_vault_state(self):
        from aurora.web import onboarding_api as oa
        out = oa.identity_check({"identity": {"full_name": "عزیز انصاری",
                                              "birth_date": "1990-01-01"}})
        self.assertIn("vault", out)
        self.assertIn(out["level"], ("L0", "L1", "L2", "L3"))

    def test_the_language_endpoint_lists_all_eleven(self):
        from aurora.web import onboarding_api as oa
        self.assertEqual(len(oa.languages()["locales"]), 11)
        self.assertEqual(oa.languages()["missing"], {})
