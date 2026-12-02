import json
import os
import tempfile
import unittest

from aurora.data.db import Database
from aurora.saas.auth_store import AuthStore, password_problem
from aurora.web import app as webapp


def fresh_store():
    path = os.path.join(tempfile.mkdtemp(), "auth.db")
    db = Database(path)
    db.migrate()
    return AuthStore(db), path


class DurableAuthTests(unittest.TestCase):
    def test_a_session_survives_a_process_restart(self):
        store, path = fresh_store()
        store.register("aziz", "Str0ng-pass-2026")
        token = store.login("aziz", "Str0ng-pass-2026")
        reborn = AuthStore(Database(path))
        self.assertEqual(reborn.authenticate(token)["user_id"], "aziz")

    def test_revocation_is_durable(self):
        store, path = fresh_store()
        store.register("aziz", "Str0ng-pass-2026")
        token = store.login("aziz", "Str0ng-pass-2026")
        AuthStore(Database(path)).logout(token)
        with self.assertRaises(PermissionError):
            AuthStore(Database(path)).authenticate(token)

    def test_rotation_kills_the_old_token_and_keeps_the_user(self):
        store, _ = fresh_store()
        store.register("aziz", "Str0ng-pass-2026")
        first = store.login("aziz", "Str0ng-pass-2026")
        second = store.rotate(first)
        self.assertNotEqual(first, second)
        self.assertEqual(store.authenticate(second)["user_id"], "aziz")
        with self.assertRaises(PermissionError):
            store.authenticate(first)

    def test_five_wrong_passwords_lock_the_account(self):
        store, _ = fresh_store()
        store.register("aziz", "Str0ng-pass-2026")
        for _ in range(5):
            with self.assertRaises(PermissionError):
                store.login("aziz", "wrong-password-1")
        with self.assertRaises(PermissionError) as caught:
            store.login("aziz", "Str0ng-pass-2026")
        self.assertIn("قفل", str(caught.exception))

    def test_weak_passwords_are_refused_with_a_reason(self):
        self.assertIsNotNone(password_problem("123"))
        self.assertIsNotNone(password_problem("1234567890"))
        self.assertIsNotNone(password_problem("password"))
        self.assertIsNone(password_problem("Str0ng-pass-2026"))

    def test_duplicate_registration_is_refused(self):
        store, _ = fresh_store()
        store.register("aziz", "Str0ng-pass-2026")
        with self.assertRaises(ValueError):
            store.register("AZIZ", "Str0ng-pass-2026")

    def test_identity_is_case_insensitive_on_the_way_in_and_out(self):
        store, _ = fresh_store()
        store.register("Aziz", "Str0ng-pass-2026")
        token = store.login("AZIZ", "Str0ng-pass-2026")
        self.assertEqual(store.authenticate(token)["user_id"], "aziz")


class RegisterRouteTests(unittest.TestCase):
    def setUp(self):
        self.store, _ = fresh_store()

    def test_register_then_login_then_reach_the_private_area(self):
        created = webapp.handle("POST", "/api/register",
                                json.dumps({"user_id": "aziz", "password": "Str0ng-pass-2026"}),
                                {}, auth=self.store)
        self.assertEqual(created.status, 201)
        logged = webapp.handle("POST", "/api/login",
                               json.dumps({"user_id": "aziz", "password": "Str0ng-pass-2026"}),
                               {}, auth=self.store)
        self.assertEqual(logged.status, 200)
        token = json.loads(logged.body)["token"]
        page = webapp.handle("GET", "/app", "", {"cookie": f"aurora_session={token}"},
                             auth=self.store)
        self.assertEqual(page.status, 200)

    def test_register_is_public_but_rate_limited_like_everything_else(self):
        limiter = webapp.RateLimiter(calls=2, window=60)
        for _ in range(2):
            webapp.handle("POST", "/api/register",
                          json.dumps({"user_id": "x", "password": "Str0ng-pass-2026"}),
                          {}, auth=self.store, limiter=limiter)
        blocked = webapp.handle("POST", "/api/register",
                                json.dumps({"user_id": "y", "password": "Str0ng-pass-2026"}),
                                {}, auth=self.store, limiter=limiter)
        self.assertEqual(blocked.status, 429)

    def test_a_short_password_gets_400_not_500(self):
        res = webapp.handle("POST", "/api/register",
                            json.dumps({"user_id": "aziz", "password": "123"}), {}, auth=self.store)
        self.assertEqual(res.status, 400)
        self.assertIn("رمز", json.loads(res.body)["error"])


class BenchmarkTests(unittest.TestCase):
    def test_all_forty_one_references_are_present_and_counted(self):
        from aurora.governance import benchmark
        self.assertEqual(len(benchmark.REFERENCES), 41)
        self.assertEqual(sum(benchmark.counts().values()), 41)
        self.assertEqual([r.n for r in benchmark.REFERENCES], list(range(1, 42)))

    def test_every_adopted_reference_names_a_module_that_exists(self):
        import pathlib
        from aurora.governance import benchmark
        for ref in benchmark.by_status("adopted"):
            self.assertTrue(ref.evidence, f"{ref.name} claims adoption with no evidence")
            for token in ref.evidence.replace("،", ",").split(","):
                token = token.strip()
                if token.startswith("aurora/"):
                    path = token.rstrip("/")
                    self.assertTrue(pathlib.Path(path).exists() or pathlib.Path(path + ".py").exists(),
                                    f"{ref.name}: missing {token}")

    def test_every_reference_states_a_known_status(self):
        from aurora.governance import benchmark
        for ref in benchmark.REFERENCES:
            self.assertIn(ref.status, benchmark.STATUS_LABELS)
            if ref.status in ("planned", "access", "rejected"):
                self.assertTrue(ref.note, f"{ref.name} needs a reason")


class StatusTests(unittest.TestCase):
    def test_status_collects_live_numbers(self):
        from aurora.governance import status
        data = status.collect()
        for key in ("tests", "core_members", "instruments", "venues", "locales",
                    "segments", "models", "references", "commit", "fingerprint"):
            self.assertIn(key, data)
        self.assertGreater(data["tests"], 900)
        self.assertEqual(data["references"], 41)
        self.assertEqual(data["locales"], 11)

    def test_the_rendered_status_has_no_hand_written_number(self):
        from aurora.governance import status
        text = status.render_markdown({"tests": 1, "core_members": 2, "instruments": 3,
                                       "venues": 4, "locales": 5, "segments": 6,
                                       "models": 7, "references": 8, "commit": "abc1234",
                                       "generated_at": "2026-12-02T00:00:00Z",
                                       "fingerprint": "deadbeef"})
        self.assertIn("| تست‌های سبز | 1 |", text)
        self.assertIn("abc1234", text)


if __name__ == "__main__":
    unittest.main()
