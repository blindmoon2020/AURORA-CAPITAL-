import json
import unittest

from aurora.advice import psychology as psy
from aurora.saas import customer_data as cd


class PsychologyTests(unittest.TestCase):
    def _answers(self, index=3):
        return {item.id: index for item in psy.ITEMS}

    def test_all_twelve_items_are_present_and_four_per_dimension(self):
        self.assertEqual(len(psy.ITEMS), 12)
        for dim in psy.DIMENSIONS:
            self.assertEqual(sum(1 for i in psy.ITEMS if i.dimension == dim), 3)

    def test_maximum_answers_produce_a_stable_profile(self):
        profile = psy.assess(self._answers(3))
        self.assertEqual(profile.band, "پایدار")
        self.assertGreaterEqual(profile.overall, 70)

    def test_minimum_answers_produce_a_fragile_profile(self):
        profile = psy.assess(self._answers(0))
        self.assertEqual(profile.band, "شکننده")

    def test_loss_aversion_lowers_the_overall_score(self):
        calm = self._answers(2)
        anxious = dict(calm)
        for item in psy.ITEMS:
            if item.dimension == psy.LOSS_AVERSION:
                anxious[item.id] = 3
        self.assertLess(psy.assess(anxious).overall, psy.assess(calm).overall)

    def test_high_loss_aversion_tightens_the_position_and_drawdown_rules(self):
        answers = self._answers(2)
        for item in psy.ITEMS:
            if item.dimension == psy.LOSS_AVERSION:
                answers[item.id] = 3
        rules = psy.assess(answers).rules
        self.assertLessEqual(rules["max_single_weight"], 0.12)
        self.assertLessEqual(rules["drawdown_stop"], 0.12)

    def test_low_discipline_forces_cash_and_frequent_review(self):
        answers = self._answers(2)
        for item in psy.ITEMS:
            if item.dimension == psy.DISCIPLINE:
                answers[item.id] = 0
        rules = psy.assess(answers).rules
        self.assertGreaterEqual(rules["min_cash"], 0.10)
        self.assertLessEqual(rules["review_days"], 7)
        self.assertEqual(rules["requires_written_plan"], 1.0)

    def test_risk_appetite_without_knowledge_is_flagged(self):
        answers = self._answers(1)
        for item in psy.ITEMS:
            if item.dimension == psy.TOLERANCE:
                answers[item.id] = 3
            if item.dimension == psy.KNOWLEDGE:
                answers[item.id] = 0
        profile = psy.assess(answers)
        self.assertTrue(any("دانش" in b for b in profile.biases))

    def test_missing_answers_are_named_not_scored_as_zero(self):
        answers = self._answers(2)
        answers.pop("d2")
        profile = psy.assess(answers)
        self.assertTrue(any("d2" in w for w in profile.warnings))

    def test_a_whole_missing_dimension_raises(self):
        answers = {k: v for k, v in self._answers(2).items() if not k.startswith("k")}
        with self.assertRaises(ValueError):
            psy.assess(answers)

    def test_invalid_answer_raises(self):
        answers = self._answers(2)
        answers["t1"] = 9
        with self.assertRaises(ValueError):
            psy.assess(answers)

    def test_roadmap_has_steps_and_report_contains_rules(self):
        profile = psy.assess(self._answers(1))
        self.assertGreaterEqual(len(profile.roadmap), 5)
        text = psy.explain(profile)
        self.assertIn("نقشه راه مشتری", text)
        self.assertIn("سقف هر ابزار", text)


class CustomerDataTests(unittest.TestCase):
    def test_national_code_is_masked(self):
        self.assertNotIn("0012345678", cd.redact("کد ملی: 0012345678"))

    def test_card_number_is_masked(self):
        self.assertNotIn("6037991234567890", cd.redact("کارت 6037 9912 3456 7890"))

    def test_iban_is_masked(self):
        masked = cd.redact("IR062960000000100324200001")
        self.assertNotIn("062960000000100324200001", masked)

    def test_mobile_and_email_are_masked(self):
        out = cd.redact("تماس 09121234567 و ایمیل ali.ansari@gmail.com")
        self.assertNotIn("09121234567", out)
        self.assertNotIn("ali.ansari@gmail.com", out)
        self.assertIn("gmail.com", out)

    def test_logging_a_bank_account_raises(self):
        with self.assertRaises(PermissionError):
            cd.assert_loggable({"event": "x", "bank_account": "123"})

    def test_safe_payload_is_returned(self):
        out = cd.assert_loggable({"event": "login", "client_id": "C-1"})
        self.assertEqual(out["client_id"], "C-1")

    def test_consent_is_required(self):
        with self.assertRaises(PermissionError):
            cd.require_consent(None, "analysis")
        consent = cd.Consent("C-1", ("analysis",), 0)
        cd.require_consent(consent, "analysis")
        with self.assertRaises(PermissionError):
            cd.require_consent(consent, "marketing")

    def test_retention_is_shorter_for_more_sensitive_data(self):
        self.assertLess(cd.retention_days(cd.RESTRICTED), cd.retention_days(cd.PUBLIC))

    def test_purge_after_retention(self):
        now = 10 ** 9
        self.assertTrue(cd.should_purge(now - 366 * 86400, cd.RESTRICTED, now))
        self.assertFalse(cd.should_purge(now - 10 * 86400, cd.RESTRICTED, now))

    def test_audit_chain_verifies_and_detects_tampering(self):
        trail = cd.AuditTrail()
        trail.append("consent", {"client_id": "C-1"}, ts=1)
        trail.append("onboard", {"client_id": "C-1"}, ts=2)
        self.assertTrue(trail.verify())
        trail.rows[0]["event"] = "tampered"
        self.assertFalse(trail.verify())

    def test_audit_trail_refuses_restricted_fields(self):
        with self.assertRaises(PermissionError):
            cd.AuditTrail().append("trade", {"trades": "..."})

    def test_posture_lists_restricted_fields(self):
        posture = cd.posture()
        self.assertIn("national_code", posture["restricted_fields"])
        self.assertIn("audit_chain", posture)


if __name__ == "__main__":
    unittest.main()
