"""The login page: one form, no remote script, no inline secret.

The page posts to /api/login. On success the server also sets an HttpOnly cookie, so the
authenticated area can be opened by ordinary navigation; the token in the JSON body is for
the API calls the page itself makes.
"""
from __future__ import annotations

from aurora.web import i18n

_STRINGS = {
    "fa": {"title": "ورود به آرورا", "user": "شناسه کاربری", "pass": "رمز عبور",
           "code": "کد تأیید دومرحله‌ای (اختیاری)", "submit": "ورود",
           "note": "ارتباط شما رمزنگاری‌شده است. رمز عبور هرگز در مرورگر ذخیره نمی‌شود.",
           "back": "بازگشت به صفحه اصلی"},
    "en": {"title": "Sign in to AURORA", "user": "User ID", "pass": "Password",
           "code": "Two-factor code (optional)", "submit": "Sign in",
           "note": "Your connection is encrypted. The password is never stored in the browser.",
           "back": "Back to the home page"},
    "ar": {"title": "تسجيل الدخول إلى أورورا", "user": "معرف المستخدم", "pass": "كلمة المرور",
           "code": "رمز التحقق بخطوتين (اختياري)", "submit": "دخول",
           "note": "اتصالك مشفر. لا تُحفظ كلمة المرور في المتصفح أبداً.",
           "back": "العودة إلى الصفحة الرئيسية"},
}

_CSS = """
:root{--bg:#0b0f14;--panel:#131a23;--line:#222c38;--ink:#e8eef6;--muted:#8b98a9;--accent:#3b82f6;--bad:#ef4444}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;background:
radial-gradient(1200px 600px at 50% -10%,#16202c 0%,var(--bg) 60%);
color:var(--ink);font-family:Vazirmatn,Tahoma,system-ui,sans-serif}
.card{width:min(420px,92vw);background:var(--panel);border:1px solid var(--line);
border-radius:16px;padding:28px 26px 24px}
h1{margin:0 0 4px;font-size:20px;letter-spacing:.2px}
.sub{color:var(--muted);font-size:12.5px;margin-bottom:22px}
label{display:block;font-size:12.5px;color:var(--muted);margin:14px 0 6px}
input{width:100%;padding:11px 12px;border-radius:10px;border:1px solid var(--line);
background:#0e141c;color:var(--ink);font-size:14px;font-family:inherit}
input:focus{outline:2px solid var(--accent);outline-offset:1px}
button{width:100%;margin-top:20px;padding:12px;border:0;border-radius:10px;cursor:pointer;
background:var(--accent);color:#fff;font-size:14.5px;font-weight:600;font-family:inherit}
button[disabled]{opacity:.6;cursor:progress}
.err{margin-top:14px;color:var(--bad);font-size:13px;min-height:18px}
.note{margin-top:18px;color:var(--muted);font-size:11.5px;line-height:1.8}
a{color:var(--muted);font-size:12px;text-decoration:none}
"""

_JS = """
const f = document.getElementById('f'), btn = document.getElementById('b'),
      err = document.getElementById('e');
f.addEventListener('submit', async (ev) => {
  ev.preventDefault();
  err.textContent = ''; btn.disabled = true;
  try {
    const res = await fetch('/api/login', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        user_id: document.getElementById('u').value.trim(),
        password: document.getElementById('p').value,
        totp: document.getElementById('t').value.trim() || null
      })
    });
    const data = await res.json();
    if (!res.ok) { err.textContent = data.error || 'login failed'; return; }
    sessionStorage.setItem('aurora_token', data.token);
    location.assign('/app');
  } catch (e) {
    err.textContent = 'network error';
  } finally { btn.disabled = false; }
});
"""


def render(locale: str = i18n.DEFAULT_LOCALE) -> str:
    locale = locale if locale in _STRINGS else "en"
    t = _STRINGS[locale]
    direction = i18n.LOCALES.get(locale, {}).get("dir", "ltr")
    return f"""<!DOCTYPE html>
<html lang="{locale}" dir="{direction}" data-app="AURORA"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t['title']}</title><style>{_CSS}</style></head>
<body><main class="card">
  <h1>{t['title']}</h1>
  <div class="sub">AURORA · {t['note'][:0]}secure client area</div>
  <form id="f" autocomplete="on" novalidate>
    <label for="u">{t['user']}</label>
    <input id="u" name="user_id" autocomplete="username" required>
    <label for="p">{t['pass']}</label>
    <input id="p" name="password" type="password" autocomplete="current-password" required>
    <label for="t">{t['code']}</label>
    <input id="t" name="totp" inputmode="numeric" autocomplete="one-time-code">
    <button id="b" type="submit">{t['submit']}</button>
    <div class="err" id="e" role="alert"></div>
  </form>
  <div class="note">{t['note']}</div>
  <div style="margin-top:10px"><a href="/">{t['back']}</a></div>
</main><script>{_JS}</script></body></html>"""
