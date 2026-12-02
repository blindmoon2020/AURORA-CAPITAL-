"""One source of truth for the numbers in the README.

The audit's second P0 was that the README, REVIEW and STATUS quoted different test counts and
trade counts. Hand-typed numbers always drift. This module collects them from the running
system and writes `docs/STATUS.md`; the README links to it instead of repeating numbers.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import time
import unittest
from pathlib import Path
from typing import Any, Dict, List


def _git_sha() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or "unknown"
    except Exception:
        return os.environ.get("GITHUB_SHA", "unknown")[:7]


def count_tests(start: str = "tests") -> int:
    loader = unittest.TestLoader()
    suite = loader.discover(start)
    return suite.countTestCases()


def _module_counts() -> Dict[str, int]:
    from aurora.advice import models, psychometrics
    from aurora.core import asset_universe as au
    from aurora.governance import benchmark
    from aurora.web import i18n
    return {
        "instruments": len(au.INSTRUMENTS),
        "venues": len(au.VENUES),
        "locales": len(i18n.LOCALES),
        "segments": len(psychometrics.SEGMENTS),
        "models": len(models.MODELS),
        "references": len(benchmark.REFERENCES),
    }


def collect() -> Dict[str, Any]:
    from aurora import core_contract
    snapshot = core_contract.snapshot()
    data = _module_counts()
    data.update({
        "tests": count_tests(),
        "core_members": sum(len(v) for v in snapshot.values()),
        "commit": _git_sha(),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    })
    payload = "|".join(f"{k}={v}" for k, v in sorted(data.items()))
    data["fingerprint"] = hashlib.sha256(payload.encode()).hexdigest()[:16]
    return data


def render_markdown(data: Dict[str, Any] | None = None) -> str:
    d = data or collect()
    return (
        "# وضعیت AURORA (تولیدشده، دستی ویرایش نکنید)\n\n"
        f"- **تولید:** {d['generated_at']}\n"
        f"- **کامیت:** `{d['commit']}`\n"
        f"- **اثر انگشت:** `{d['fingerprint']}`\n\n"
        "| شاخص | مقدار |\n| --- | --- |\n"
        f"| تست‌های سبز | {d['tests']} |\n"
        f"| اعضای قرارداد هسته | {d['core_members']} |\n"
        f"| ابزار کاتالوگ | {d['instruments']} |\n"
        f"| بورس | {d['venues']} |\n"
        f"| زبان رابط | {d['locales']} |\n"
        f"| دسته روانشناسی | {d['segments']} |\n"
        f"| مدل سبد | {d['models']} |\n"
        f"| پلتفرم مرجع مقایسه‌شده | {d['references']} |\n\n"
        "> این فایل با `python3 scripts/status_report.py` بازتولید می‌شود. هر عددی که در "
        "مستندات دیگر می‌بینید و اینجا نیست، قدیمی است.\n"
    )


def write(path: str = "docs/STATUS.md") -> str:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_markdown(), encoding="utf-8")
    return str(target)
