"""The mobile surface: an installable app (Android and iOS) served by the same origin.

Why a PWA and not two native binaries: the platform's contract with the customer is "your book,
your instructions, your journal, on your phone, even when the network is bad". A PWA delivers
that today with one codebase, installs from the browser on both platforms, and works offline
from a cache. A native shell (Capacitor or Swift/Kotlin) can wrap this same HTML later without
rewriting the product; that is a packaging step, not a redesign.

What this module refuses to do: claim a native app store presence it does not have. The manifest
and the service worker are real, the icons are generated SVG, and the offline cache holds only
the shell - never client data, which must not be written to a phone's cache.
"""
from __future__ import annotations

import json
from typing import Dict

APP_NAME = "AURORA"
APP_SHORT = "AURORA"
THEME = "#0b0f14"
BACKGROUND = "#0b0f14"


def manifest(start_url: str = "/", scope: str = "/") -> str:
    """The web app manifest: what makes the page installable on Android and iOS."""
    return json.dumps({
        "name": f"{APP_NAME} · پلتفرم سرمایه‌گذاری",
        "short_name": APP_SHORT,
        "description": "سامانه تصمیم‌گیری سرمایه‌گذاری با پرونده ریسک، احراز هویت و ژورنال.",
        "lang": "fa",
        "dir": "rtl",
        "start_url": start_url,
        "scope": scope,
        "display": "standalone",
        "orientation": "portrait",
        "background_color": BACKGROUND,
        "theme_color": THEME,
        "categories": ["finance", "productivity"],
        "icons": [
            {"src": "/icon-192.svg", "sizes": "192x192", "type": "image/svg+xml", "purpose": "any maskable"},
            {"src": "/icon-512.svg", "sizes": "512x512", "type": "image/svg+xml", "purpose": "any maskable"},
        ],
        "shortcuts": [
            {"name": "ارزیابی ریسک", "url": "/app?step=psy"},
            {"name": "سبد من", "url": "/app?step=portfolio"},
        ],
    }, ensure_ascii=False)


SERVICE_WORKER = """// AURORA service worker: shell only. No client data is ever cached here.
const CACHE = 'aurora-shell-v1';
const SHELL = ['/', '/login', '/manifest.webmanifest', '/icon-192.svg'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((keys) =>
    Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  // API responses are never cached: a stale portfolio on a phone is a wrong instruction.
  if (e.request.method !== 'GET' || url.pathname.startsWith('/api/')) return;
  e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request)));
});
"""


def icon(size: int = 192) -> str:
    """A generated mark: no remote asset, no binary to lose in a merge."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 100 100">
<rect width="100" height="100" rx="22" fill="{THEME}"/>
<path d="M22 74 L44 30 L56 52 L68 34 L80 74" fill="none" stroke="#3b82f6" stroke-width="7"
 stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="68" cy="34" r="6" fill="#22c55e"/>
</svg>"""


def install_page(locale: str = "fa") -> str:
    """A small page that tells the customer how to add AURORA to the home screen."""
    text = {
        "fa": ("نصب آرورا روی گوشی", "در اندروید از منوی مرورگر «افزودن به صفحه اصلی» را بزنید. "
               "در آیفون دکمه اشتراک‌گذاری و سپس «Add to Home Screen».",
               "نصب شد؛ از این پس آفلاین هم باز می‌شود."),
        "en": ("Install AURORA", "On Android use the browser menu, Add to Home screen. "
               "On iPhone tap Share, then Add to Home Screen.",
               "Installed. It now opens offline too."),
    }.get(locale, ("Install AURORA", "Add to home screen from your browser menu.", "Installed."))
    return f"""<!DOCTYPE html><html lang="{locale}" dir="{'rtl' if locale == 'fa' else 'ltr'}" data-app="AURORA">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="{THEME}"><link rel="manifest" href="/manifest.webmanifest">
<title>{text[0]}</title>
<style>body{{margin:0;background:{THEME};color:#e8eef6;font-family:Tahoma,system-ui,sans-serif;
display:grid;place-items:center;min-height:100vh;padding:24px;text-align:center}}
main{{max-width:420px}}h1{{font-size:20px}}p{{color:#8b98a9;line-height:1.9}}
button{{background:#3b82f6;color:#fff;border:0;border-radius:12px;padding:12px 18px;font-size:15px}}
</style></head><body><main>
<h1>{text[0]}</h1><p>{text[1]}</p>
<button id="go" onclick="location.assign('/app')">AURORA</button>
<p id="state" aria-live="polite"></p>
</main><script>
if ('serviceWorker' in navigator) {{
  navigator.serviceWorker.register('/sw.js').then(function () {{
    document.getElementById('state').textContent = {json.dumps(text[2], ensure_ascii=False)};
  }}).catch(function () {{}});
}}
</script></body></html>"""


def routes() -> Dict[str, object]:
    """Everything the app layer needs to mount, in one place."""
    return {
        "/manifest.webmanifest": ("application/manifest+json", manifest()),
        "/sw.js": ("text/javascript; charset=utf-8", SERVICE_WORKER),
        "/icon-192.svg": ("image/svg+xml", icon(192)),
        "/icon-512.svg": ("image/svg+xml", icon(512)),
        "/install": ("text/html; charset=utf-8", install_page()),
    }
