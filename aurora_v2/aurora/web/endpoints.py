"""The three endpoints added with the order machine, the model card and drift monitoring.

They live beside `api.py` rather than inside it so the original surface stays small and each new
capability arrives as its own tested unit: `order_lifecycle`, `model_cards`, `drift_week`.
"""
from __future__ import annotations

from typing import Any, Dict

from aurora.execution import order_state as osm
from aurora.governance import model_card as mc
from aurora.monitoring import drift as dr


def order_lifecycle(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Run one order through its legal states and return the audited result.

    Stateless on purpose: this proves the state machine. A persistent order book lives behind the
    execution layer, not inside an HTTP handler.
    """
    ts = int(payload.get("ts", 0))
    order = osm.Order(symbol=str(payload.get("symbol", "")),
                      side=str(payload.get("side", "buy")),
                      qty=float(payload.get("qty", 0) or 0), ts=ts)
    order.ack(ts + 1, broker_id=payload.get("broker_id"))
    for i, raw in enumerate(payload.get("fills") or []):
        order.fill(osm.Fill(str(raw.get("fill_id") or f"f{i}"),
                            float(raw["qty"]), float(raw["price"]),
                            int(raw.get("ts", ts + 2 + i)),
                            float(raw.get("fee", 0.0))))
    if payload.get("cancel") and order.is_open:
        order.cancel(order.ts + 1)
    out = order.to_dict()
    reported = payload.get("reported_filled_qty")
    out["reconcile"] = (osm.reconcile_with_broker(order, float(reported))
                        if reported is not None else [])
    return out


def model_cards() -> Dict[str, Any]:
    card = mc.aurora_trend_card()
    return {"cards": [card.to_dict()], "funding_rule": dict(mc.FUNDING_RULE)}


def drift_week(payload: Dict[str, Any]) -> Dict[str, Any]:
    report = dr.weekly_report(
        week=str(payload.get("week", "current")),
        reference=payload.get("reference"), live=payload.get("live"),
        baseline_metrics=payload.get("baseline_metrics"),
        recent_metrics=payload.get("recent_metrics"),
        last_data_ts=payload.get("last_data_ts"), now_ts=payload.get("now_ts"))
    return {"week": report.week, "status": report.status,
            "alerts": [a.line() for a in report.alerts],
            "markdown": report.render()}
