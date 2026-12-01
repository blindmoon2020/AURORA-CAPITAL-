"""The order state machine: what an order is allowed to become, and what it must never become.

The gap this closes (named in the audit): AURORA recorded fills, but had no lifecycle. An order
that is cancelled after a partial fill, an exchange that sends the same fill twice, or a broker
that reports more quantity than was ordered are all normal events in live trading, and each one
silently corrupts the book if the code has no explicit states.

Rules enforced here, all of them tested:
* only the transitions in ALLOWED are legal; anything else raises instead of guessing;
* a fill id is idempotent: the same id twice is ignored, not double counted;
* an overfill is an error, never a silent clamp, because clamping hides a broker bug;
* terminal states are terminal: no fill, cancel or ack lands after FILLED/REJECTED/CANCELED;
* every transition is appended to an event log with a timestamp, so the history is auditable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

NEW = "new"
ACKED = "acked"
PARTIAL = "partially_filled"
FILLED = "filled"
CANCELED = "canceled"
REJECTED = "rejected"
EXPIRED = "expired"

TERMINAL = (FILLED, CANCELED, REJECTED, EXPIRED)

ALLOWED: Dict[str, set] = {
    NEW: {ACKED, REJECTED, CANCELED, EXPIRED},
    ACKED: {PARTIAL, FILLED, CANCELED, EXPIRED},
    PARTIAL: {PARTIAL, FILLED, CANCELED, EXPIRED},
    FILLED: set(),
    CANCELED: set(),
    REJECTED: set(),
    EXPIRED: set(),
}


class OrderError(ValueError):
    """Any illegal order operation. Raised, never swallowed."""


@dataclass(frozen=True)
class Fill:
    fill_id: str
    qty: float
    price: float
    ts: int
    fee: float = 0.0

    def __post_init__(self) -> None:
        if not self.fill_id:
            raise OrderError("شناسه پر شدن خالی است؛ بدون آن نمی‌توان تکرار را تشخیص داد")
        if self.qty <= 0:
            raise OrderError("مقدار پر شدن باید مثبت باشد")
        if self.price <= 0:
            raise OrderError("قیمت پر شدن باید مثبت باشد")
        if self.fee < 0:
            raise OrderError("کارمزد منفی معنا ندارد")


@dataclass
class Order:
    symbol: str
    side: str                      # "buy" / "sell"
    qty: float
    ts: int
    limit_price: Optional[float] = None
    state: str = NEW
    broker_id: Optional[str] = None
    fills: List[Fill] = field(default_factory=list)
    events: List[dict] = field(default_factory=list)
    reject_reason: str = ""

    def __post_init__(self) -> None:
        if self.side not in ("buy", "sell"):
            raise OrderError(f"جهت سفارش نامعتبر است: {self.side!r}")
        if self.qty <= 0:
            raise OrderError("مقدار سفارش باید مثبت باشد")
        self._log("created", qty=self.qty)

    # ---------------------------------------------------------------- helpers
    def _log(self, event: str, **extra) -> None:
        row = {"event": event, "state": self.state, "ts": self.ts}
        row.update(extra)
        self.events.append(row)

    def _transition(self, new_state: str, **extra) -> None:
        if new_state not in ALLOWED[self.state]:
            raise OrderError(f"گذار نامجاز از «{self.state}» به «{new_state}»")
        self.state = new_state
        self._log("transition", to=new_state, **extra)

    @property
    def filled_qty(self) -> float:
        return sum(f.qty for f in self.fills)

    @property
    def remaining(self) -> float:
        return max(0.0, self.qty - self.filled_qty)

    @property
    def avg_price(self) -> Optional[float]:
        if not self.fills:
            return None
        notional = sum(f.qty * f.price for f in self.fills)
        return notional / self.filled_qty

    @property
    def fees(self) -> float:
        return sum(f.fee for f in self.fills)

    @property
    def is_open(self) -> bool:
        return self.state not in TERMINAL

    # ------------------------------------------------------------- lifecycle
    def ack(self, ts: int, broker_id: Optional[str] = None) -> "Order":
        self.ts = ts
        self._transition(ACKED)
        self.broker_id = broker_id
        return self

    def reject(self, reason: str, ts: int) -> "Order":
        if not reason:
            raise OrderError("رد سفارش بدون دلیل ثبت نمی‌شود")
        self.ts = ts
        self.reject_reason = reason
        self._transition(REJECTED, reason=reason)
        return self

    def cancel(self, ts: int) -> "Order":
        self.ts = ts
        self._transition(CANCELED, filled_qty=self.filled_qty)
        return self

    def expire(self, ts: int) -> "Order":
        self.ts = ts
        self._transition(EXPIRED, filled_qty=self.filled_qty)
        return self

    def fill(self, fill: Fill) -> "Order":
        """Apply a fill. Idempotent by fill_id; an overfill raises."""
        if fill.fill_id in {f.fill_id for f in self.fills}:
            return self                      # the exchange re-sent a fill we already booked
        if not self.is_open:
            raise OrderError(f"سفارش در وضعیت «{self.state}» پر شدن نمی‌پذیرد")
        if self.state not in (ACKED, PARTIAL):
            raise OrderError("پیش از تأیید کارگزار، پر شدن ثبت نمی‌شود")
        if fill.qty > self.remaining + 1e-9:
            raise OrderError(
                f"پرشدن بیش از باقی‌مانده: {fill.qty} در برابر {self.remaining:.6f}")
        self.fills.append(fill)
        self.ts = fill.ts
        if self.remaining <= 1e-9:
            self._transition(FILLED, avg_price=self.avg_price)
        else:
            self._transition(PARTIAL, filled_qty=self.filled_qty, remaining=self.remaining)
        return self

    # --------------------------------------------------------------- reports
    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol, "side": self.side, "qty": self.qty,
            "state": self.state, "filled_qty": self.filled_qty,
            "remaining": self.remaining, "avg_price": self.avg_price,
            "fees": self.fees, "broker_id": self.broker_id,
            "reject_reason": self.reject_reason,
            "fills": [f.__dict__ for f in self.fills],
            "events": list(self.events),
        }


def reconcile_with_broker(order: Order, reported_filled_qty: float,
                          reported_avg_price: Optional[float] = None,
                          tolerance: float = 1e-6) -> List[str]:
    """Compare our book with the broker's report; return every disagreement in words.

    Reconciliation never 'fixes' the local order automatically. A mismatch means one of the two
    sides is wrong and a human has to look, so the function only reports.
    """
    problems: List[str] = []
    if abs(reported_filled_qty - order.filled_qty) > tolerance:
        problems.append(
            f"{order.symbol}: مقدار پر شده نزد کارگزار {reported_filled_qty} است، "
            f"در دفتر ما {order.filled_qty}")
    if reported_avg_price is not None and order.avg_price is not None:
        if abs(reported_avg_price - order.avg_price) > 1e-6 * max(1.0, order.avg_price):
            problems.append(
                f"{order.symbol}: میانگین قیمت کارگزار {reported_avg_price:.6f} است، "
                f"در دفتر ما {order.avg_price:.6f}")
    if order.state == FILLED and order.remaining > tolerance:
        problems.append(f"{order.symbol}: وضعیت «پر شده» با باقی‌مانده {order.remaining} نمی‌خواند")
    return problems
