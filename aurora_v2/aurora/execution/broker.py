"""The broker path: one interface, three honest implementations, and no pretending.

Reality that shapes this file: the Iranian broker the owner registered with (Mofid) offers no
API, only a web form. So the "broker path" cannot be a single REST client. It is a router that
sends each venue's order to whatever that venue actually supports:

* `PaperBroker` fills against the price it is given, with costs, and says so;
* `ManualTicketBroker` writes a ticket file a human pastes into the broker's web form, and
  returns `pending_manual` - never `filled`, because nothing was filled;
* a venue with no route is rejected with a named reason instead of silently disappearing.

Every implementation refuses to submit when the venue is closed: an order sent into a closed
market is not an order, it is a queue entry that fills at a price nobody chose.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from aurora.core import asset_universe as au
from aurora.core import market_clock

FILLED = "filled"
PENDING_MANUAL = "pending_manual"
REJECTED = "rejected"
PARTIAL = "partial"


@dataclass(frozen=True)
class BrokerAck:
    ticket_id: str
    venue: str
    status: str
    note: str
    submitted_ts: int
    filled_qty: float = 0.0
    fill_price: Optional[float] = None

    def to_dict(self) -> Dict[str, object]:
        return {
            "ticket_id": self.ticket_id, "venue": self.venue, "status": self.status,
            "note": self.note, "submitted_ts": self.submitted_ts,
            "filled_qty": self.filled_qty, "fill_price": self.fill_price,
        }


def venue_of(symbol: str) -> str:
    """The venue an instrument trades on, or "—" when the symbol is not in the catalogue."""
    try:
        return au.get(symbol).venue
    except Exception:
        return "—"


def _now_utc(ts: Optional[int] = None) -> datetime:
    return datetime.fromtimestamp(ts, tz=timezone.utc) if ts else datetime.now(tz=timezone.utc)


class PaperBroker:
    """Immediate fill at the price handed in. Used for the demo account and the tests."""

    name = "paper"

    def __init__(self, cost_bps: float = 10.0, clock=None) -> None:
        self.cost_bps = cost_bps
        self._clock = clock or (lambda: int(datetime.now(tz=timezone.utc).timestamp()))
        self._seq = 0

    def submit(self, order: Dict[str, object]) -> BrokerAck:
        symbol = str(order.get("symbol", ""))
        venue = venue_of(symbol)
        when = _now_utc(self._clock())
        if venue != "—":
            is_open, reason = market_clock.is_venue_open(venue, when)
            if not is_open:
                return BrokerAck("", venue, REJECTED, f"بازار بسته است: {reason}",
                                 int(when.timestamp()))
        price = order.get("price")
        qty = float(order.get("qty", 0) or 0)
        if price is None or qty <= 0:
            return BrokerAck("", venue, REJECTED, "قیمت یا مقدار نامعتبر است",
                             int(when.timestamp()))
        self._seq += 1
        slip = 1.0 + (self.cost_bps / 10000.0) * (1 if str(order.get("side")) == "buy" else -1)
        return BrokerAck(f"PAPER-{self._seq:06d}", venue, FILLED,
                         f"پر شده با هزینه {self.cost_bps:.0f} نقطه پایه",
                         int(when.timestamp()), qty, round(float(price) * slip, 6))


class ManualTicketBroker:
    """Mofid-style: write a ticket a human submits. Status is pending until reconciled."""

    name = "manual"

    def __init__(self, venue: str, ticket_dir: str | Path = "journal/tickets",
                 clock=None) -> None:
        self.venue = venue
        self.dir = Path(ticket_dir)
        self._clock = clock or (lambda: int(datetime.now(tz=timezone.utc).timestamp()))
        self._seq = 0

    def submit(self, order: Dict[str, object]) -> BrokerAck:
        when = _now_utc(self._clock())
        is_open, reason = market_clock.is_venue_open(self.venue, when)
        if not is_open:
            return BrokerAck("", self.venue, REJECTED, f"بازار بسته است: {reason}",
                             int(when.timestamp()))
        qty = float(order.get("qty", 0) or 0)
        if qty <= 0:
            return BrokerAck("", self.venue, REJECTED, "مقدار نامعتبر است", int(when.timestamp()))
        self._seq += 1
        ticket_id = f"MAN-{self.venue}-{self._seq:05d}"
        self.dir.mkdir(parents=True, exist_ok=True)
        line = ",".join(str(order.get(k, "")) for k in
                        ("symbol", "side", "qty", "price", "note"))
        (self.dir / f"{ticket_id}.csv").write_text(
            "symbol,side,qty,price,note\n" + line + "\n", encoding="utf-8")
        return BrokerAck(ticket_id, self.venue, PENDING_MANUAL,
                         "بلیت نوشته شد؛ ورود دستی در سامانه کارگزار لازم است",
                         int(when.timestamp()))


class BrokerRouter:
    """Venue -> broker. Anything unrouted is rejected by name, never dropped."""

    def __init__(self, routes: Optional[Dict[str, object]] = None, default=None) -> None:
        self.routes = dict(routes or {})
        self.default = default

    def add(self, venue: str, broker) -> "BrokerRouter":
        self.routes[venue] = broker
        return self

    def broker_for(self, symbol: str):
        venue = venue_of(symbol)
        return venue, (self.routes.get(venue) or self.default)

    def submit(self, order: Dict[str, object]) -> BrokerAck:
        venue, broker = self.broker_for(str(order.get("symbol", "")))
        if broker is None:
            return BrokerAck("", venue, REJECTED,
                             f"هیچ کارگزاری برای بورس {venue} پیکربندی نشده است",
                             int(datetime.now(tz=timezone.utc).timestamp()))
        return broker.submit(order)


def reconcile(tickets: Sequence[BrokerAck],
              reported: Dict[str, Dict[str, object]]) -> List[Dict[str, object]]:
    """Compare what we sent with what the broker says. Disagreement is reported, not fixed."""
    problems: List[Dict[str, object]] = []
    for ack in tickets:
        if ack.status == REJECTED:
            continue
        row = reported.get(ack.ticket_id)
        if row is None:
            problems.append({"ticket_id": ack.ticket_id, "issue": "بلیت در گزارش کارگزار نیست"})
            continue
        if str(row.get("status")) == "rejected":
            problems.append({"ticket_id": ack.ticket_id, "issue": "کارگزار رد کرده است"})
            continue
        broker_qty = float(row.get("filled_qty", 0) or 0)
        if ack.filled_qty and abs(broker_qty - ack.filled_qty) > 1e-9:
            problems.append({"ticket_id": ack.ticket_id,
                             "issue": f"اختلاف مقدار: ما {ack.filled_qty} · کارگزار {broker_qty}"})
    return problems
