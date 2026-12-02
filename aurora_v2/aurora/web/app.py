"""The platform's HTTP surface, written so it can be tested without a socket.

Two decisions shape this file.

First, routing is a pure function: `handle()` takes a method, a path, a body and headers and
returns a status, headers and a body. A real server is a thin wrapper around it. That means the
security behaviour - auth, rate limiting, body caps, headers - is covered by ordinary tests
instead of by hoping the socket code is right.

Second, the security defaults are deny: an unknown path is 404 without echoing it back, an
unauthenticated call to a client endpoint is 401, a body over the cap is 413 *before* parsing,
and every response carries a fixed header set. The dashboard is served from the same origin
with a CSP that allows no remote script, so a compromised CDN cannot become a compromised
client account.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

from aurora.saas.auth import AuthService
from aurora.web import api

MAX_BODY_BYTES = 64 * 1024
RATE_LIMIT_CALLS = 60
RATE_LIMIT_WINDOW = 60.0

SECURITY_HEADERS: Dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Content-Security-Policy": ("default-src 'none'; style-src 'unsafe-inline'; "
                                "img-src data:; connect-src 'self'; form-action 'self'; "
                                "frame-ancestors 'none'; base-uri 'none'"),
    "Cache-Control": "no-store",
}

PUBLIC_PATHS = {"/health", "/", "/login", "/api/questionnaire", "/api/login", "/api/register"}


@dataclass
class Response:
    status: int
    body: str
    headers: Dict[str, str] = field(default_factory=dict)

    def with_security(self) -> "Response":
        merged = dict(SECURITY_HEADERS)
        merged.update(self.headers)
        return Response(self.status, self.body, merged)


class RateLimiter:
    """Fixed-window counter per client key. Simple, and its failure mode is refusal."""

    def __init__(self, calls: int = RATE_LIMIT_CALLS, window: float = RATE_LIMIT_WINDOW,
                 clock=time.monotonic) -> None:
        self.calls = calls
        self.window = window
        self._clock = clock
        self._buckets: Dict[str, Tuple[float, int]] = {}

    def allow(self, key: str) -> bool:
        now = self._clock()
        start, count = self._buckets.get(key, (now, 0))
        if now - start >= self.window:
            self._buckets[key] = (now, 1)
            return True
        if count >= self.calls:
            return False
        self._buckets[key] = (start, count + 1)
        return True


def _cookie_token(headers: Dict[str, str]) -> str:
    """The session cookie is HttpOnly, so page navigation can carry a session the JS cannot read."""
    raw = headers.get("cookie") or ""
    for part in raw.split(";"):
        name, _, value = part.strip().partition("=")
        if name == "aurora_session":
            return value.strip()
    return ""


def _json(status: int, payload: Dict[str, Any]) -> Response:
    return Response(status, json.dumps(payload, ensure_ascii=False),
                    {"Content-Type": "application/json; charset=utf-8"})


def handle(method: str, path: str, body: str = "", headers: Optional[Dict[str, str]] = None,
           auth: Optional[AuthService] = None,
           limiter: Optional[RateLimiter] = None,
           client: str = "127.0.0.1") -> Response:
    headers = {k.lower(): v for k, v in (headers or {}).items()}
    if limiter is not None and not limiter.allow(client):
        return _json(429, {"error": "تعداد درخواست بیش از حد مجاز است"}).with_security()

    if len(body.encode("utf-8")) > MAX_BODY_BYTES:
        return _json(413, {"error": "حجم درخواست بیش از حد مجاز است"}).with_security()

    if method == "GET" and path in ("/manifest.webmanifest", "/sw.js", "/install",
                                    "/icon-192.svg", "/icon-512.svg"):
        from aurora.web import mobile
        ctype, body = mobile.routes()[path]
        return Response(200, body, {"Content-Type": ctype}).with_security()

    if method == "GET" and path == "/health":
        return _json(200, api.health()).with_security()

    if method == "GET" and path.split("?")[0] == "/":
        from aurora.web import i18n
        from aurora.web.dashboard import render
        query = path.split("?", 1)[1] if "?" in path else ""
        locale = i18n.DEFAULT_LOCALE
        for part in query.split("&"):
            if part.startswith("lang="):
                candidate = part.split("=", 1)[1]
                locale = candidate if candidate in i18n.LOCALES else i18n.DEFAULT_LOCALE
        return Response(200, render(locale),
                        {"Content-Type": "text/html; charset=utf-8"}).with_security()

    if method == "GET" and path.split("?")[0] == "/login":
        from aurora.web import login as login_page
        return Response(200, login_page.render(),
                        {"Content-Type": "text/html; charset=utf-8"}).with_security()

    if method == "GET" and path.split("?")[0] == "/app":
        from aurora.web import portal
        token = _cookie_token(headers)
        if auth is None or not token:
            return Response(303, "", {"Location": "/login"}).with_security()
        try:
            auth.authenticate(token)
        except PermissionError:
            return Response(303, "", {"Location": "/login"}).with_security()
        return Response(200, portal.render(),
                        {"Content-Type": "text/html; charset=utf-8"}).with_security()

    if path not in PUBLIC_PATHS:
        token = headers.get("authorization", "") or _cookie_token(headers)
        if token.lower().startswith("bearer "):
            token = token[7:]
        if auth is None:
            return _json(401, {"error": "احراز هویت لازم است"}).with_security()
        try:
            auth.authenticate(token)
        except PermissionError:
            return _json(401, {"error": "نشست نامعتبر یا منقضی است"}).with_security()

    if method == "GET" and path == "/api/questionnaire":
        return _json(200, api.questionnaire()).with_security()

    if method == "GET" and path.startswith("/api/venue/"):
        symbol = path.rsplit("/", 1)[-1]
        try:
            return _json(200, api.venue_status(symbol)).with_security()
        except Exception as exc:                      # unknown symbol must not leak a traceback
            return _json(400, {"error": str(exc)}).with_security()

    if method == "POST" and path == "/api/login":
        if auth is None:
            return _json(503, {"error": "سرویس احراز هویت پیکربندی نشده است"}).with_security()
        try:
            payload = json.loads(body or "{}")
        except json.JSONDecodeError:
            return _json(400, {"error": "بدنه درخواست JSON معتبر نیست"}).with_security()
        if not isinstance(payload, dict):
            return _json(400, {"error": "بدنه درخواست باید شیء JSON باشد"}).with_security()
        try:
            token = auth.login(str(payload.get("user_id", "")), str(payload.get("password", "")),
                               payload.get("totp"))
        except PermissionError as exc:
            return _json(401, {"error": str(exc)}).with_security()
        response = _json(200, {"token": token, "token_type": "bearer"}).with_security()
        response.headers["Set-Cookie"] = (
            f"aurora_session={token}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=3600")
        return response

    if method == "POST" and path == "/api/register":
        if auth is None or not hasattr(auth, "register"):
            return _json(503, {"error": "ثبت‌نام در این پیکربندی فعال نیست"}).with_security()
        try:
            payload = json.loads(body or "{}")
        except json.JSONDecodeError:
            return _json(400, {"error": "بدنه درخواست JSON معتبر نیست"}).with_security()
        if not isinstance(payload, dict):
            return _json(400, {"error": "بدنه درخواست باید شیء JSON باشد"}).with_security()
        try:
            auth.register(str(payload.get("user_id", "")), str(payload.get("password", "")))
        except ValueError as exc:
            return _json(400, {"error": str(exc)}).with_security()
        return _json(201, {"ok": True,
                           "user_id": str(payload.get("user_id", "")).strip().lower()}).with_security()

    if method == "POST" and path == "/api/logout":
        token = (headers.get("authorization") or "")[7:].strip()
        if auth is not None and token:
            try:
                auth.logout(token)
            except Exception:
                pass
        response = _json(200, {"ok": True}).with_security()
        response.headers["Set-Cookie"] = (
            "aurora_session=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0")
        return response

    if method == "GET" and path == "/api/languages":
        from aurora.web import onboarding_api
        return _json(200, onboarding_api.languages()).with_security()

    if method == "GET" and path == "/api/assessment":
        from aurora.web import onboarding_api
        return _json(200, onboarding_api.assessment_form()).with_security()

    if method == "POST" and path in ("/api/assess", "/api/identity", "/api/proposal"):
        from aurora.web import onboarding_api
        try:
            payload = json.loads(body or "{}")
        except json.JSONDecodeError:
            return _json(400, {"error": "بدنه درخواست JSON معتبر نیست"}).with_security()
        if not isinstance(payload, dict):
            return _json(400, {"error": "بدنه درخواست باید شیء JSON باشد"}).with_security()
        handler = {"/api/assess": onboarding_api.assess,
                   "/api/identity": onboarding_api.identity_check,
                   "/api/proposal": onboarding_api.proposal}[path]
        try:
            return _json(200, handler(payload)).with_security()
        except (ValueError, KeyError, TypeError) as exc:
            return _json(400, {"error": str(exc)}).with_security()

    if method == "GET" and path == "/api/model-cards":
        from aurora.web import endpoints
        return _json(200, endpoints.model_cards()).with_security()

    if method == "POST" and path in ("/api/order", "/api/drift"):
        from aurora.web import endpoints
        try:
            payload = json.loads(body or "{}")
        except json.JSONDecodeError:
            return _json(400, {"error": "بدنه درخواست JSON معتبر نیست"}).with_security()
        if not isinstance(payload, dict):
            return _json(400, {"error": "بدنه درخواست باید شیء JSON باشد"}).with_security()
        try:
            result = (endpoints.order_lifecycle(payload) if path.endswith("order")
                      else endpoints.drift_week(payload))
        except Exception as exc:
            return _json(400, {"error": str(exc)}).with_security()
        return _json(200, result).with_security()

    if method == "POST" and path in ("/api/onboard", "/api/rebalance"):
        try:
            payload = json.loads(body or "{}")
        except json.JSONDecodeError:
            return _json(400, {"error": "بدنه درخواست JSON معتبر نیست"}).with_security()
        if not isinstance(payload, dict):
            return _json(400, {"error": "بدنه درخواست باید شیء JSON باشد"}).with_security()
        try:
            result = api.onboard(payload) if path.endswith("onboard") else api.rebalance(payload)
            return _json(200, result).with_security()
        except (ValueError, KeyError) as exc:
            return _json(400, {"error": str(exc)}).with_security()

    return _json(404, {"error": "مسیر یافت نشد"}).with_security()


def serve(host: str = "127.0.0.1", port: int = 8000, auth: Optional[AuthService] = None) -> None:
    """Blocking stdlib server. Kept deliberately thin: all decisions live in handle()."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    limiter = RateLimiter()

    class Handler(BaseHTTPRequestHandler):
        server_version = "AURORA"
        sys_version = ""

        def _dispatch(self) -> None:                       # noqa: N802 (stdlib naming)
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(min(length, MAX_BODY_BYTES)) if length else b""
            response = handle(self.command, self.path, raw.decode("utf-8", "replace"),
                              dict(self.headers), auth, limiter,
                              client=self.client_address[0])
            payload = response.body.encode("utf-8")
            self.send_response(response.status)
            for key, value in response.headers.items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        do_GET = _dispatch
        do_POST = _dispatch

        def log_message(self, fmt: str, *args: Any) -> None:
            return                                        # no client data in stdout logs

    ThreadingHTTPServer((host, port), Handler).serve_forever()
