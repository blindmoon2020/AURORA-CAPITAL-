"""The authenticated area: a five-step wizard that drives the same JSON API the app uses.

Step order is a product decision, not a layout one: psychology first, because the segment it
produces constrains everything after it; identity second, because a portfolio may not be shown
to an unverified person; money last, because the amount only chooses among models the segment
already allows.
"""
from __future__ import annotations

from aurora.web import i18n

_CSS = """
:root{--bg:#0b0f14;--panel:#131a23;--line:#222c38;--ink:#e8eef6;--muted:#8b98a9;
--accent:#3b82f6;--good:#22c55e;--warn:#f59e0b;--bad:#ef4444}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);line-height:1.75;
font-family:Vazirmatn,Tahoma,system-ui,sans-serif}
header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;
padding:14px 20px;border-bottom:1px solid var(--line)}
.brand{font-weight:700}
main{max-width:960px;margin:0 auto;padding:22px 18px 70px}
.steps{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:22px}
.steps span{font-size:12px;color:var(--muted);border:1px solid var(--line);
border-radius:999px;padding:4px 12px}
.steps span.on{color:var(--ink);border-color:var(--accent);background:#132133}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:16px}
h2{margin:0 0 12px;font-size:16px}
label{display:block;font-size:12.5px;color:var(--muted);margin:10px 0 5px}
input,select{width:100%;padding:10px;border-radius:9px;border:1px solid var(--line);
background:#0e141c;color:var(--ink);font-family:inherit;font-size:14px}
button{padding:11px 18px;border:0;border-radius:9px;background:var(--accent);color:#fff;
font-weight:600;cursor:pointer;font-family:inherit}
button.ghost{background:transparent;border:1px solid var(--line);color:var(--ink)}
.row{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}
.q{border-bottom:1px solid var(--line);padding:10px 0}
.q:last-child{border-bottom:0}
.q p{margin:0 0 6px;font-size:13.5px}
.opts{display:flex;gap:8px;flex-wrap:wrap}
.opts label{display:inline-flex;align-items:center;gap:6px;margin:0;padding:5px 10px;
border:1px solid var(--line);border-radius:999px;font-size:12px;color:var(--ink);cursor:pointer}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:8px 6px;border-bottom:1px solid var(--line);text-align:start}
.muted{color:var(--muted);font-size:12.5px}
.pill{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:2px 10px;font-size:12px}
.err{color:var(--bad);font-size:13px;min-height:18px}
"""

_JS = """
const T = sessionStorage.getItem('aurora_token');
const S = { answers: {}, psych: {}, identity: {}, capital: null, currency: 'IRR',
            segment: null, locale: 'fa' };
if (!T) location.assign('/login');
const api = async (path, body) => {
  const res = await fetch(path, {
    method: body === undefined ? 'GET' : 'POST',
    headers: Object.assign({'Content-Type': 'application/json'},
                            T ? {Authorization: 'Bearer ' + T} : {}),
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  if (res.status === 401) { sessionStorage.removeItem('aurora_token'); location.assign('/login'); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || ('HTTP ' + res.status));
  return data;
};
const el = (id) => document.getElementById(id);
const fail = (e) => { el('err').textContent = e.message || String(e); };

async function boot() {
  try {
    const form = await api('/api/assessment');
    el('psych').innerHTML = form.items.map((it) => `
      <div class="q"><p>${it.text}</p>
        <div class="opts">${it.options.map((o, i) =>
          `<label><input type="radio" name="${it.id}" value="${i}"> ${o.label}</label>`).join('')}
        </div></div>`).join('');
    el('err').textContent = '';
  } catch (e) { fail(e); }
}

async function step1() {
  try {
    const answers = {};
    for (const it of document.querySelectorAll('#psych .q')) {
      const pick = it.querySelector('input:checked');
      if (!pick) throw new Error('هر پرسش باید پاسخ داشته باشد');
      answers[pick.name] = Number(pick.value);
    }
    const out = await api('/api/assess', { psych_answers: answers });
    S.psych = answers; S.segment = out.segment;
    el('res1').innerHTML = `<p><b>${out.segment_title}</b> · ${out.overall}/100</p>
      <p class="muted">${(out.flags || []).join(' · ') || 'بدون نشانه رفتاری'}</p>`;
    el('kyc').style.display = '';
  } catch (e) { fail(e); }
}

async function step2() {
  try {
    const body = { full_name: el('name').value, national_id: el('nid').value,
                   birth_date: el('dob').value, country: el('country').value,
                   doc_type: el('doctype').value, doc_expiry: el('docexp').value,
                   phone: el('phone').value, email: el('email').value };
    const out = await api('/api/identity', body);
    S.identity = body;
    el('res2').innerHTML = `<p>سطح احراز: <span class="pill">${out.level}</span>
      ${out.can_trade ? '· امکان معامله دارد' : '· معامله مسدود تا تکمیل مدارک'}</p>
      <p class="muted">${out.blockers.join(' · ') || 'همه بررسی‌ها گذشت'}</p>`;
    el('money').style.display = '';
  } catch (e) { fail(e); }
}

async function step3() {
  try {
    const out = await api('/api/proposal', { psych_answers: S.psych,
      capital: Number(el('capital').value), currency: el('currency').value });
    el('res3').innerHTML = out.plans.map((p) => `
      <div class="card"><h2>${p.title} ${p.recommended ? '<span class="pill">پیشنهاد ما</span>' : ''}</h2>
        <p class="muted">${p.notes.join(' · ')}</p>
        <table><thead><tr><th>دارایی</th><th>وزن</th><th>مبلغ</th></tr></thead><tbody>
        ${Object.entries(p.weights).map(([k, v]) =>
          `<tr><td>${k}</td><td>${(v * 100).toFixed(1)}%</td>
           <td>${(v * p.capital).toLocaleString('fa-IR')} ${p.currency}</td></tr>`).join('')}
        </tbody></table></div>`).join('');
  } catch (e) { fail(e); }
}

function logout() {
  fetch('/api/logout', {method: 'POST'}).finally(() => {
    sessionStorage.removeItem('aurora_token'); location.assign('/');
  });
}
document.addEventListener('DOMContentLoaded', boot);
"""


def render(locale: str = i18n.DEFAULT_LOCALE) -> str:
    direction = i18n.LOCALES.get(locale, {}).get("dir", "ltr")
    return f"""<!DOCTYPE html>
<html lang="{locale}" dir="{direction}" data-app="AURORA" data-area="portal"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AURORA · client area</title><style>{_CSS}</style></head>
<body>
<header><div class="brand">AURORA <span class="muted">client area</span></div>
  <button class="ghost" onclick="logout()">خروج</button></header>
<main>
  <div class="steps"><span class="on">۱ روانشناسی</span><span>۲ احراز هویت</span>
    <span>۳ سرمایه و ارز</span><span>۴ سبد</span></div>
  <div class="err" id="err"></div>

  <section class="card"><h2>۱ · ارزیابی روانشناسی</h2>
    <p class="muted">پیش از هر پیشنهاد، ارزیابی گرفته می‌شود. پاسخ‌ها دسته شما را تعیین می‌کنند.</p>
    <div id="psych"></div>
    <div id="res1" class="card" style="background:#0e141c"></div>
    <button onclick="step1()">ثبت ارزیابی</button>
  </section>

  <section class="card" id="kyc" style="display:none"><h2>۲ · احراز هویت</h2>
    <div class="row">
      <div><label>نام و نام خانوادگی</label><input id="name"></div>
      <div><label>کد ملی</label><input id="nid" inputmode="numeric"></div>
      <div><label>تاریخ تولد</label><input id="dob" type="date"></div>
      <div><label>کشور</label><input id="country" value="IR"></div>
      <div><label>نوع مدرک</label>
        <select id="doctype"><option value="passport">گذرنامه</option>
        <option value="national_id">کارت ملی</option></select></div>
      <div><label>انقضای مدرک</label><input id="docexp" type="date"></div>
      <div><label>موبایل</label><input id="phone" inputmode="tel"></div>
      <div><label>ایمیل</label><input id="email" type="email"></div>
    </div>
    <div id="res2" class="card" style="background:#0e141c"></div>
    <button onclick="step2()">بررسی مدارک</button>
  </section>

  <section class="card" id="money" style="display:none"><h2>۳ · سرمایه و ارز</h2>
    <div class="row">
      <div><label>مبلغ سرمایه</label><input id="capital" inputmode="decimal" value="1000000000"></div>
      <div><label>ارز</label><select id="currency">
        <option value="IRR">ریال ایران</option><option value="AED">درهم امارات</option>
        <option value="IQD">دینار عراق</option><option value="USD">دلار</option>
        <option value="EUR">یورو</option><option value="CHF">فرانک سوئیس</option>
        <option value="USDT">تتر</option><option value="USDC">USD Coin</option>
      </select></div>
    </div>
    <button onclick="step3()">دریافت سبدهای پیشنهادی</button>
  </section>

  <div id="res3"></div>
</main><script>{_JS}</script></body></html>"""
