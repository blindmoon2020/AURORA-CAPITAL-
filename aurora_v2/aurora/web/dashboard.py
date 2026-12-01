"""The client-facing dashboard: one page, no external requests, readable in Persian.

The web-design review's point was blunt - there was no interface at all, so nothing could be
shown to a client or an investor. This page is the smallest honest answer: it renders the live
state from the API, states what the platform does not know, and loads nothing from the network,
so it works in the same offline conditions the rest of AURORA is designed for.

No client data is embedded here. The page is a shell; numbers arrive from /health and
/api/questionnaire, which are the endpoints that do not require a session.
"""
from __future__ import annotations

from aurora.saas import customer_data as cd
from aurora.advice import psychology as psy
from aurora.web import api

_CSS = """
:root{--bg:#0d1117;--panel:#151b23;--line:#232b36;--ink:#e6edf3;--muted:#8b949e;
--up:#3fb950;--down:#f85149;--accent:#2f81f7}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font-family:Vazirmatn,Tahoma,"Segoe UI",system-ui,sans-serif;direction:rtl;line-height:1.7}
header{padding:22px 26px;border-bottom:1px solid var(--line);display:flex;
justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:10px}
h1{font-size:19px;margin:0;font-weight:600;letter-spacing:.2px}
.tag{color:var(--muted);font-size:12px}
main{max-width:1040px;margin:0 auto;padding:24px 20px 60px}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(190px,1fr))}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}
.k{color:var(--muted);font-size:12px;margin-bottom:6px}
.v{font-size:24px;font-weight:600;font-variant-numeric:tabular-nums}
h2{font-size:15px;margin:30px 0 12px;font-weight:600}
table{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);
border-radius:12px;overflow:hidden;font-size:13px}
th,td{padding:10px 12px;text-align:right;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:500;font-size:12px}
tr:last-child td{border-bottom:0}
.note{border-right:3px solid var(--accent);background:#111a26;padding:12px 14px;
border-radius:8px;color:var(--muted);font-size:13px;margin-top:18px}
.bad{color:var(--down)}.ok{color:var(--up)}
footer{color:var(--muted);font-size:12px;text-align:center;padding:24px}
"""


def render() -> str:
    """Static shell plus a tiny renderer; data is fetched by the browser from the same origin."""
    health = api.health()
    questions = api.questionnaire().get("questions", [])
    psych_rows = "".join(
        f"<tr><td>{i.id}</td><td>{psy.DIMENSION_LABELS[i.dimension]}</td>"
        f"<td>{i.text}</td></tr>" for i in psy.ITEMS)
    posture = cd.posture()
    restricted = "، ".join(posture["restricted_fields"])
    retention = " · ".join(f"{k}: {v} روز" for k, v in posture["retention_days"].items())
    rows = "".join(
        f"<tr><td>{q.get('id','')}</td><td>{q.get('text','')}</td>"
        f"<td>{len(q.get('options', []))}</td></tr>" for q in questions
    )
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AURORA · داشبورد</title><style>{_CSS}</style></head>
<body>
<header>
  <h1>AURORA · پلتفرم سرمایه‌گذاری و معاملات</h1>
  <span class="tag">وضعیت زنده سامانه · نسخهٔ تحلیلی</span>
</header>
<main>
  <div class="grid">
    <div class="card"><div class="k">ابزارهای ثبت‌شده</div>
      <div class="v">{health.get('instruments', 0)}</div></div>
    <div class="card"><div class="k">بورس‌ها</div>
      <div class="v">{health.get('venues', 0)}</div></div>
    <div class="card"><div class="k">کلاس دارایی</div>
      <div class="v">{health.get('asset_classes', 0)}</div></div>
    <div class="card"><div class="k">تست‌های سبز</div>
      <div class="v ok">{health.get('tests', '—')}</div></div>
  </div>

  <h2>پرسشنامه ریسک</h2>
  <table>
    <thead><tr><th>شناسه</th><th>پرسش</th><th>گزینه</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>

  <h2>پرسشنامه رفتاری (روان‌سنجی)</h2>
  <table>
    <thead><tr><th>شناسه</th><th>بُعد</th><th>پرسش</th></tr></thead>
    <tbody>{psych_rows}</tbody>
  </table>

  <h2>امنیت و داده مشتری</h2>
  <table>
    <thead><tr><th>مورد</th><th>وضعیت اجراشده</th></tr></thead>
    <tbody>
      <tr><td>فیلدهایی که هرگز لاگ نمی‌شوند</td><td>{restricted}</td></tr>
      <tr><td>ماسک‌گذاری شناسه‌ها</td><td>{"، ".join(posture["redaction_patterns"])}</td></tr>
      <tr><td>مدت نگه‌داری داده</td><td>{retention}</td></tr>
      <tr><td>زنجیره حسابرسی</td><td>{posture["audit_chain"]}</td></tr>
      <tr><td>رمزنگاری در سکون</td><td>{posture["encryption_at_rest"]}</td></tr>
    </tbody>
  </table>

  <div class="note">
    این صفحه فقط وضعیت سامانه و پرسشنامه را نشان می‌دهد. پروفایل و سبد هر مشتری از مسیرهای
    محافظت‌شده و پس از ورود باز می‌شود؛ داده‌ای در این صفحه ذخیره نمی‌شود.
  </div>
  <div class="note">
    AURORA هیچ بازدهی را تضمین نمی‌کند. خروجی‌ها پیشنهاد با دلیل هستند، نه وعدهٔ سود.
  </div>
</main>
<footer>AURORA · داشبورد وضعیت · هیچ منبع بیرونی بارگذاری نمی‌شود</footer>
</body></html>"""
