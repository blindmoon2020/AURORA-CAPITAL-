"""The client dashboard: assessment first, identity second, portfolio third, and a journal.

Design decisions worth stating, because they were review findings:

* the page opens on the psychological assessment, not on a price chart. A retail client who sees
  a chart first is being sold a trade; a client who sees an assessment first is being placed in
  a suitability category, which is the legal order of operations in every regulated market;
* charts are inline SVG built from data the platform actually has. When there is no history the
  panel says so instead of drawing a decorative line;
* eleven locales, with `dir` driven by the locale, and a switcher that works without JavaScript;
* no client data is embedded in the page and nothing loads from the network.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from aurora.advice import models as mdl
from aurora.advice import psychometrics as psy
from aurora.saas import kyc, vault
from aurora.web import api, i18n

_CSS = """
:root{--bg:#0b0f14;--panel:#131a23;--line:#222c38;--ink:#e8eef6;--muted:#8b98a9;
--accent:#3b82f6;--good:#22c55e;--warn:#f59e0b;--bad:#ef4444}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:Vazirmatn,Tahoma,system-ui,sans-serif;
line-height:1.75;font-size:15px}
header{display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap;
padding:16px 22px;border-bottom:1px solid var(--line);position:sticky;top:0;background:rgba(11,15,20,.94)}
.brand{font-weight:700;letter-spacing:.4px;font-size:17px}
.brand small{color:var(--muted);font-weight:400;margin-inline-start:8px;font-size:12px}
nav.langs{display:flex;gap:6px;flex-wrap:wrap}
nav.langs a{color:var(--muted);text-decoration:none;font-size:12px;border:1px solid var(--line);
border-radius:999px;padding:3px 9px}
nav.langs a.on{color:#fff;border-color:var(--accent);background:#16233a}
main{max-width:1120px;margin:0 auto;padding:22px 18px 70px}
h2{font-size:15px;margin:26px 0 10px;color:#cbd5e1;font-weight:600}
h2 span{color:var(--muted);font-weight:400;font-size:12px;margin-inline-start:8px}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px}
.k{color:var(--muted);font-size:12px;margin-bottom:4px}
.v{font-size:20px;font-weight:600;font-variant-numeric:tabular-nums}
.steps{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.step{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px}
.step b{display:block;font-size:13px;margin-bottom:6px}
.step p{margin:0;color:var(--muted);font-size:12.5px}
table{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);
border-radius:12px;overflow:hidden;font-size:13px}
th,td{padding:9px 12px;text-align:start;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:500;font-size:12px}
tr:last-child td{border-bottom:none}
.bar{height:9px;border-radius:999px;background:#1d2733;overflow:hidden}
.bar i{display:block;height:100%;background:linear-gradient(90deg,#3b82f6,#22c55e)}
.note{background:#0f1720;border:1px solid var(--line);border-inline-start:3px solid var(--warn);
border-radius:10px;padding:12px 14px;color:#cbd5e1;font-size:12.5px;margin-top:12px}
.ok{color:var(--good)} .warn{color:var(--warn)} .bad{color:var(--bad)}
footer{color:var(--muted);text-align:center;font-size:12px;padding:20px}
"""


def _journal_rows(limit: int = 6) -> List[Dict[str, Any]]:
    path = Path("journal/paper_book.json")
    if not path.exists():
        return []
    try:
        book = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    rows: List[Dict[str, Any]] = []
    for key in ("fills", "trades", "orders"):
        for item in (book.get(key) or [])[-limit:]:
            if isinstance(item, dict):
                rows.append(item)
    return rows[-limit:]


def _equity_points() -> List[float]:
    path = Path("journal/paper_book.json")
    if not path.exists():
        return []
    try:
        book = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    series = book.get("equity_curve") or []
    out = [float(p) for p in series if isinstance(p, (int, float))]
    return out[-120:]


def _sparkline(points: List[float], width: int = 640, height: int = 120) -> str:
    if len(points) < 2:
        return ""
    lo, hi = min(points), max(points)
    span = (hi - lo) or 1.0
    step = width / (len(points) - 1)
    coords = [(round(i * step, 2), round(height - (p - lo) / span * (height - 8) - 4, 2))
              for i, p in enumerate(points)]
    line = " ".join(f"{x},{y}" for x, y in coords)
    area = f"0,{height} " + line + f" {width},{height}"
    return (f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" '
            f'preserveAspectRatio="none" role="img">'
            f'<polygon points="{area}" fill="rgba(59,130,246,.14)"/>'
            f'<polyline points="{line}" fill="none" stroke="#3b82f6" stroke-width="2"/></svg>')


def _bars(weights: Dict[str, float]) -> str:
    rows = []
    for key, value in sorted(weights.items(), key=lambda kv: -kv[1]):
        rows.append(f'<div style="margin-bottom:9px"><div class="k">'
                    f'{psy_labels.get(key, key)} · {value * 100:.1f}%</div>'
                    f'<div class="bar"><i style="width:{max(1.5, value * 100):.1f}%"></i></div></div>')
    return "".join(rows)


psy_labels = {"cash": "نقد", "fixed_income": "درآمد ثابت", "equity": "سهام",
              "commodity": "کالا و طلا", "crypto": "رمزارز", "other": "سایر"}


def render(locale: str = i18n.DEFAULT_LOCALE, health: Optional[Dict[str, Any]] = None) -> str:
    t = lambda key: i18n.translate(key, locale)          # noqa: E731
    health = health or api.health()
    rtl = i18n.is_rtl(locale)
    direction = "rtl" if rtl else "ltr"

    lang_links = "".join(
        f'<a href="/?lang={item["code"]}" class="{"on" if item["code"] == locale else ""}">'
        f'{item["label"]}</a>' for item in i18n.supported())

    default_model = mdl.model("balanced")
    journal = _journal_rows()
    equity = _equity_points()
    vault_state = vault.self_check()

    kyc_rows = "".join(
        f"<tr><td>{kyc.LEVEL_LABELS[lvl]}</td><td>{', '.join(a for a in kyc.ACTION_REQUIREMENTS if kyc.ACTION_REQUIREMENTS[a] == lvl)}</td></tr>"
        for lvl in ("L0", "L1", "L2", "L3"))

    model_rows = "".join(
        f"<tr><td>{m.label}</td><td>{m.horizon_years}</td>"
        f"<td>{sum(m.weights.get(k, 0) for k in mdl.RISK_ASSETS) * 100:.0f}%</td>"
        f"<td>{m.drawdown_expectation}</td></tr>" for m in mdl.MODELS)

    seg_rows = "".join(
        f"<tr><td>{s.label}</td><td>{s.min_score:g}–{min(s.max_score, 100):g}</td>"
        f"<td>{s.risk_asset_cap * 100:.0f}%</td><td>{s.max_drawdown_pct}%</td>"
        f"<td>{mdl.model(s.models[0]).label}</td></tr>" for s in psy.SEGMENTS)

    if journal:
        j_rows = "".join(
            f"<tr><td>{j.get('symbol', '—')}</td><td>{j.get('side', '—')}</td>"
            f"<td>{j.get('qty', j.get('units', '—'))}</td><td>{j.get('price', '—')}</td>"
            f"<td>{j.get('ts', j.get('time', '—'))}</td></tr>" for j in journal)
        journal_block = (f"<table><thead><tr><th>نماد</th><th>سمت</th><th>مقدار</th>"
                         f"<th>قیمت</th><th>زمان</th></tr></thead><tbody>{j_rows}</tbody></table>")
    else:
        journal_block = ('<div class="note">هنوز معامله‌ای ثبت نشده است. ژورنال از معاملات واقعی '
                         'پر می‌شود، نه از داده نمونه.</div>')

    chart_block = (_sparkline(equity) if equity else
                   '<div class="note">منحنی سرمایه وقتی رسم می‌شود که تاریخچه معاملات وجود داشته '
                   'باشد؛ خط تزئینی رسم نمی‌کنیم.</div>')

    vault_badge = ('<span class="ok">فعال · AES-256-GCM</span>' if vault_state["status"] == "ok"
                   else f'<span class="bad">بسته (fail-closed)</span> '
                        f'<span class="k">— {vault_state["reason"]}</span>')

    return f"""<!DOCTYPE html><html lang="{locale}" dir="{direction}" data-app="AURORA"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t('app')} · {t('tagline')}</title><style>{_CSS}</style></head><body>
<header><div class="brand">{t('app')}<small>{t('tagline')}</small></div>
<nav class="langs">{lang_links}</nav></header>
<main>
  <div class="grid">
    <div class="card"><div class="k">{t('language')}</div><div class="v">{len(i18n.LOCALES)}</div></div>
    <div class="card"><div class="k">ابزار</div><div class="v">{health.get('instruments', 0)}</div></div>
    <div class="card"><div class="k">بورس</div><div class="v">{health.get('venues', 0)}</div></div>
    <div class="card"><div class="k">دسته‌های ریسک</div><div class="v">{len(psy.SEGMENTS)}</div></div>
    <div class="card"><div class="k">مدل‌های سبد</div><div class="v">{len(mdl.MODELS)}</div></div>
  </div>

  <h2>مسیر مشتری <span>ترتیب اجباری است</span></h2>
  <div class="steps">
    <div class="step"><b>۱ · {t('step_assessment')}</b>
      <p>{len(psy.ITEMS)} پرسش در شش بعد؛ مشتری پیش از هر چیز در یک دسته از پیش تعریف‌شده قرار می‌گیرد.</p></div>
    <div class="step"><b>۲ · {t('step_identity')}</b>
      <p>کد ملی، مدرک، تطبیق چهره و نشانی. تا سطح L2 معامله فعال نمی‌شود.</p></div>
    <div class="step"><b>۳ · {t('step_portfolio')}</b>
      <p>مدل نام‌دار بر اساس سرمایه و ارز مشتری، با سقف دارایی پرریسک همان دسته.</p></div>
  </div>

  <h2>{t('chart')}</h2>
  {chart_block}

  <h2>{t('model')} <span>نمونه: {default_model.label}</span></h2>
  {_bars(default_model.weights)}
  <table><thead><tr><th>مدل</th><th>افق</th><th>سهم پرریسک</th><th>انتظار افت</th></tr></thead>
  <tbody>{model_rows}</tbody></table>

  <h2>دسته‌بندی مشتری <span>از قبل تعریف‌شده</span></h2>
  <table><thead><tr><th>دسته</th><th>امتیاز</th><th>سقف پرریسک</th><th>حد افت</th>
  <th>مدل پیش‌فرض</th></tr></thead><tbody>{seg_rows}</tbody></table>

  <h2>{t('journal')}</h2>
  {journal_block}

  <h2>{t('security')} <span>{t('data_protection')}</span></h2>
  <div class="card"><div class="k">وضعیت رمزنگاری داده حساس</div><div class="v">{vault_badge}</div></div>
  <table><thead><tr><th>سطح</th><th>دسترسی‌های مجاز</th></tr></thead><tbody>{kyc_rows}</tbody></table>

  <div class="note">{t('disclaimer')} · {t('data_protection')}</div>
</main><footer>{t('app')} · {len(i18n.LOCALES)} زبان · {health.get('coverage', '')}</footer>
</body></html>"""
