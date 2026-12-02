import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from aurora.execution import broker as bk
from aurora.saas.auth import AuthService
from aurora.web import app as web


def _service():
    svc = AuthService()
    svc.register("aziz", "correct horse battery")
    return svc


class LoginPageTests(unittest.TestCase):
    def test_the_login_page_loads_without_a_session_and_sets_no_token(self):
        res = web.handle("GET", "/login")
        self.assertEqual(res.status, 200)
        self.assertIn('data-app="AURORA"', res.body)
        self.assertIn("fetch('/api/login'", res.body)
        self.assertNotIn("aurora_token", res.headers.get("Set-Cookie", ""))

    def test_the_login_page_carries_the_security_headers(self):
        res = web.handle("GET", "/login")
        self.assertEqual(res.headers["X-Frame-Options"], "DENY")
        self.assertIn("default-src 'none'", res.headers["Content-Security-Policy"])

    def test_login_sets_an_httponly_strict_cookie(self):
        svc = _service()
        res = web.handle("POST", "/api/login",
                         json.dumps({"user_id": "aziz", "password": "correct horse battery"}),
                         auth=svc)
        self.assertEqual(res.status, 200)
        cookie = res.headers.get("Set-Cookie", "")
        self.assertIn("aurora_session=", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertIn("Secure", cookie)

    def test_wrong_password_returns_401_and_no_cookie(self):
        svc = _service()
        res = web.handle("POST", "/api/login",
                         json.dumps({"user_id": "aziz", "password": "nope"}), auth=svc)
        self.assertEqual(res.status, 401)
        self.assertNotIn("aurora_session", res.headers.get("Set-Cookie", ""))


class PortalSessionTests(unittest.TestCase):
    def _token(self, svc):
        return svc.login("aziz", "correct horse battery")

    def test_the_client_area_redirects_without_a_session(self):
        res = web.handle("GET", "/app", auth=_service())
        self.assertEqual(res.status, 303)
        self.assertEqual(res.headers["Location"], "/login")

    def test_the_client_area_opens_with_the_cookie(self):
        svc = _service()
        token = self._token(svc)
        res = web.handle("GET", "/app", headers={"cookie": f"aurora_session={token}"}, auth=svc)
        self.assertEqual(res.status, 200)
        self.assertIn('data-area="portal"', res.body)

    def test_a_forged_cookie_is_treated_as_no_session(self):
        res = web.handle("GET", "/app", headers={"cookie": "aurora_session=forged"},
                         auth=_service())
        self.assertEqual(res.status, 303)

    def test_the_cookie_also_authorises_api_calls(self):
        svc = _service()
        token = self._token(svc)
        res = web.handle("GET", "/api/languages",
                         headers={"cookie": f"aurora_session={token}"}, auth=svc)
        self.assertEqual(res.status, 200)

    def test_logout_clears_the_cookie(self):
        svc = _service()
        token = self._token(svc)
        res = web.handle("POST", "/api/logout", headers={"cookie": f"aurora_session={token}"},
                         auth=svc)
        self.assertEqual(res.status, 200)
        self.assertIn("Max-Age=0", res.headers.get("Set-Cookie", ""))

    def test_the_portal_wizard_calls_only_local_endpoints(self):
        from aurora.web import portal
        html = portal.render()
        for path in ("/api/assessment", "/api/assess", "/api/identity", "/api/proposal"):
            self.assertIn(path, html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)


class BrokerPathTests(unittest.TestCase):
    def test_paper_fill_applies_cost_in_the_right_direction(self):
        b = bk.PaperBroker(cost_bps=10, clock=lambda: 1790000000)
        ack = b.submit({"symbol": "BTC-USD", "side": "buy", "qty": 2, "price": 100.0})
        self.assertEqual(ack.status, bk.FILLED)
        self.assertAlmostEqual(ack.fill_price, 100.1)
        sell = b.submit({"symbol": "BTC-USD", "side": "sell", "qty": 2, "price": 100.0})
        self.assertAlmostEqual(sell.fill_price, 99.9)

    def test_a_closed_venue_is_refused_rather_than_queued(self):
        # 2026-12-02 is a Wednesday; 02:00 UTC is 21:00 in New York, after the close
        closed = int(datetime(2026, 12, 2, 2, 0, tzinfo=timezone.utc).timestamp())
        b = bk.PaperBroker(clock=lambda: closed)
        ack = b.submit({"symbol": "SPY", "side": "buy", "qty": 1, "price": 600.0})
        self.assertEqual(ack.status, bk.REJECTED)
        self.assertIn("بسته", ack.note)

    def test_manual_ticket_is_written_and_never_claims_a_fill(self):
        with TemporaryDirectory() as tmp:
            # 08:00 UTC is 11:30 in Tehran: inside the 09:00-12:30 session. 09:00 UTC would be
            # exactly the closing bell, and a venue is closed at its close, not open.
            open_ts = int(datetime(2026, 12, 2, 8, 0, tzinfo=timezone.utc).timestamp())
            b = bk.ManualTicketBroker("XTSE_IR", ticket_dir=tmp, clock=lambda: open_ts)
            ack = b.submit({"symbol": "فولاد", "side": "buy", "qty": 100, "price": 5000})
            self.assertEqual(ack.status, bk.PENDING_MANUAL)
            self.assertEqual(ack.filled_qty, 0.0)
            self.assertTrue((Path(tmp) / f"{ack.ticket_id}.csv").exists())

    def test_an_unrouted_venue_is_rejected_by_name(self):
        router = bk.BrokerRouter().add("XNYS", bk.PaperBroker(clock=lambda: 1790000000))
        ack = router.submit({"symbol": "BTC-USD", "side": "buy", "qty": 1, "price": 1})
        self.assertEqual(ack.status, bk.REJECTED)
        self.assertIn("XCRYPTO", ack.note)

    def test_reconciliation_reports_a_quantity_disagreement(self):
        ack = bk.BrokerAck("T1", "XNYS", bk.FILLED, "ok", 1, filled_qty=10.0, fill_price=100.0)
        problems = bk.reconcile([ack], {"T1": {"status": "filled", "filled_qty": 8.0}})
        self.assertEqual(len(problems), 1)
        self.assertIn("اختلاف", problems[0]["issue"])

    def test_a_missing_ticket_in_the_broker_report_is_a_problem(self):
        ack = bk.BrokerAck("T2", "XNYS", bk.PENDING_MANUAL, "pending", 1)
        problems = bk.reconcile([ack], {})
        self.assertEqual(problems[0]["ticket_id"], "T2")


if __name__ == "__main__":
    unittest.main()
