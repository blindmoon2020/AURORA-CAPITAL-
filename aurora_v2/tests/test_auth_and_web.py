import json
import time
import unittest

from aurora.saas.auth import (AuthService, hash_password, verify_password)
from aurora.web import api
from aurora.web import app as webapp


class PasswordTests(unittest.TestCase):
    def test_a_password_round_trips(self):
        stored = hash_password("correct horse battery")
        self.assertTrue(verify_password("correct horse battery", stored))

    def test_a_wrong_password_is_refused(self):
        stored = hash_password("correct horse battery")
        self.assertFalse(verify_password("correct horse batterY", stored))

    def test_the_salt_is_per_user_so_equal_passwords_differ(self):
        self.assertNotEqual(hash_password("same-password"), hash_password("same-password"))

    def test_a_short_password_is_rejected_at_creation(self):
        with self.assertRaises(ValueError):
            hash_password("short")

    def test_a_corrupt_hash_fails_closed(self):
        self.assertFalse(verify_password("anything", "not-a-hash"))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_000_000.0
        self.auth = AuthService(clock=lambda: self.now)
        self.auth.register("client-1", "a-long-enough-password")

    def test_login_returns_a_token_that_authenticates(self):
        token = self.auth.login("client-1", "a-long-enough-password")
        self.assertEqual(self.auth.authenticate(token).user_id, "client-1")

    def test_a_bad_password_is_refused(self):
        with self.assertRaises(PermissionError):
            self.auth.login("client-1", "wrong-password")

    def test_an_unknown_user_is_refused(self):
        with self.assertRaises(PermissionError):
            self.auth.login("ghost", "a-long-enough-password")

    def test_the_idle_timeout_expires_a_session(self):
        token = self.auth.login("client-1", "a-long-enough-password")
        self.now += 31 * 60
        with self.assertRaises(PermissionError):
            self.auth.authenticate(token)

    def test_logout_kills_the_session(self):
        token = self.auth.login("client-1", "a-long-enough-password")
        self.assertTrue(self.auth.logout(token))
        with self.assertRaises(PermissionError):
            self.auth.authenticate(token)

    def test_repeated_failures_lock_the_account(self):
        for _ in range(5):
            with self.assertRaises(PermissionError):
                self.auth.login("client-1", "wrong-password")
        with self.assertRaises(PermissionError) as ctx:
            self.auth.login("client-1", "a-long-enough-password")
        self.assertIn("قفل", str(ctx.exception))

    def test_sessions_are_stored_hashed_never_in_the_clear(self):
        token = self.auth.login("client-1", "a-long-enough-password")
        user = self.auth.user("client-1")
        self.assertNotIn(token, user.sessions)


class TotpTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_700_000_000.0
        self.auth = AuthService(clock=lambda: self.now)
        self.auth.register("client-2", "another-long-password")
        self.secret = self.auth.enable_totp("client-2")

    def test_the_current_code_is_accepted(self):
        code = AuthService.totp_at(self.secret, self.now)
        token = self.auth.login("client-2", "another-long-password", code)
        self.assertTrue(self.auth.authenticate(token).mfa)

    def test_a_missing_code_is_refused_when_2fa_is_on(self):
        with self.assertRaises(PermissionError) as ctx:
            self.auth.login("client-2", "another-long-password")
        self.assertIn("دومرحله", str(ctx.exception))

    def test_the_same_code_cannot_be_replayed(self):
        code = AuthService.totp_at(self.secret, self.now)
        self.auth.login("client-2", "another-long-password", code)
        with self.assertRaises(PermissionError):
            self.auth.login("client-2", "another-long-password", code)


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.auth = AuthService()
        self.auth.register("client-3", "yet-another-password")
        self.token = self.auth.login("client-3", "yet-another-password")

    def test_health_is_public_and_carries_security_headers(self):
        res = webapp.handle("GET", "/health")
        self.assertEqual(res.status, 200)
        self.assertEqual(res.headers["X-Frame-Options"], "DENY")
        self.assertIn("Content-Security-Policy", res.headers)

    def test_the_dashboard_renders_without_a_session(self):
        res = webapp.handle("GET", "/")
        self.assertEqual(res.status, 200)
        self.assertIn('data-app="AURORA"', res.body)
        self.assertIn('dir="rtl"', res.body)

    def test_a_client_endpoint_without_a_token_is_refused(self):
        res = webapp.handle("POST", "/api/onboard", "{}", {}, self.auth)
        self.assertEqual(res.status, 401)

    def test_a_client_endpoint_with_a_token_works(self):
        payload = api.questionnaire()
        answers = {q["id"]: 2 for q in payload["questions"]}
        body = ('{"answers":' + str({k: v for k, v in answers.items()}).replace("'", '"')
                + ',"capital":1000000,"paid_until":"2030-01-01","today":"2026-12-01"}')
        res = webapp.handle("POST", "/api/onboard", body,
                            {"Authorization": f"Bearer {self.token}"}, self.auth)
        self.assertEqual(res.status, 200)
        self.assertIn("profile", res.body)

    def test_broken_json_is_a_400_not_a_crash(self):
        res = webapp.handle("POST", "/api/onboard", "{not json",
                            {"Authorization": f"Bearer {self.token}"}, self.auth)
        self.assertEqual(res.status, 400)

    def test_an_oversized_body_is_refused_before_parsing(self):
        res = webapp.handle("POST", "/api/onboard", "x" * (webapp.MAX_BODY_BYTES + 1),
                            {"Authorization": f"Bearer {self.token}"}, self.auth)
        self.assertEqual(res.status, 413)

    def test_an_unknown_path_is_404(self):
        res = webapp.handle("GET", "/admin/secrets",
                            headers={"Authorization": f"Bearer {self.token}"}, auth=self.auth)
        self.assertEqual(res.status, 404)

    def test_the_rate_limiter_refuses_after_the_cap(self):
        clock = [0.0]
        limiter = webapp.RateLimiter(calls=2, window=60, clock=lambda: clock[0])
        self.assertTrue(limiter.allow("1.2.3.4"))
        self.assertTrue(limiter.allow("1.2.3.4"))
        self.assertFalse(limiter.allow("1.2.3.4"))
        clock[0] = 61.0
        self.assertTrue(limiter.allow("1.2.3.4"))

    def test_the_limiter_is_applied_by_the_router(self):
        limiter = webapp.RateLimiter(calls=1, window=60, clock=lambda: 0.0)
        self.assertEqual(webapp.handle("GET", "/health", limiter=limiter).status, 200)
        self.assertEqual(webapp.handle("GET", "/health", limiter=limiter).status, 429)


if __name__ == "__main__":
    unittest.main()


class LoginRouteTests(unittest.TestCase):
    def _service(self):
        from aurora.saas.auth import AuthService
        svc = AuthService()
        svc.register("aziz", "correct horse battery")
        return svc

    def test_login_returns_a_bearer_token(self):
        from aurora.web import app as web
        svc = self._service()
        res = web.handle("POST", "/api/login",
                         body='{"user_id": "aziz", "password": "correct horse battery"}',
                         auth=svc)
        self.assertEqual(res.status, 200)
        self.assertIn("token", json.loads(res.body))

    def test_wrong_password_is_401_and_says_nothing_useful(self):
        from aurora.web import app as web
        svc = self._service()
        res = web.handle("POST", "/api/login", body='{"user_id": "aziz", "password": "nope"}',
                         auth=svc)
        self.assertEqual(res.status, 401)
        self.assertNotIn("aziz", res.body)

    def test_a_valid_token_opens_a_protected_route_and_logout_closes_it(self):
        from aurora.web import app as web
        svc = self._service()
        token = json.loads(web.handle("POST", "/api/login",
                                      body='{"user_id": "aziz", "password": "correct horse battery"}',
                                      auth=svc).body)["token"]
        headers = {"authorization": f"Bearer {token}"}
        self.assertEqual(web.handle("GET", "/api/model-cards", headers=headers, auth=svc).status, 200)
        web.handle("POST", "/api/logout", headers=headers, auth=svc)
        self.assertEqual(web.handle("GET", "/api/model-cards", headers=headers, auth=svc).status, 401)

    def test_login_is_rate_limited_like_everything_else(self):
        from aurora.web import app as web
        svc = self._service()
        limiter = web.RateLimiter(calls=2, window=60)
        codes = [web.handle("POST", "/api/login", body='{"user_id":"x","password":"y"}',
                            auth=svc, limiter=limiter).status for _ in range(4)]
        self.assertIn(429, codes)
