"""A small, historical paper-trading simulator for one cash-equity position."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from math import floor, isfinite

from .data import Bar


@dataclass
class PaperOrder:
    order_id: int
    symbol: str
    submitted_date: str
    side: str
    quantity: int
    status: str = "PENDING"
    fill_date: str = ""
    fill_price: float = 0.0
    fee: float = 0.0
    message: str = ""


@dataclass(frozen=True)
class PaperFill:
    order_id: int
    date: str
    symbol: str
    side: str
    quantity: int
    price: float
    fee: float
    cash_after: float
    shares_after: int


@dataclass(frozen=True)
class AccountSnapshot:
    date: str
    target: int
    cash: float
    shares: int
    close: float
    market_value: float
    equity: float
    pending_order_id: int


@dataclass(frozen=True)
class PaperResult:
    snapshots: list[AccountSnapshot]
    orders: list[PaperOrder]
    fills: list[PaperFill]
    metrics: dict[str, float]


def _round_price(price: float) -> float:
    """Round a simulated A-share price to fen using ordinary half-up rounding."""
    return float(Decimal(str(price)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _max_drawdown(equities: list[float]) -> float:
    peak = equities[0]
    worst = 0.0
    for equity in equities:
        peak = max(peak, equity)
        worst = min(worst, equity / peak - 1)
    return worst


def run_paper_simulation(
    bars: list[Bar],
    targets: list[int],
    symbol: str = "000001",
    initial_cash: float = 100_000,
    allocation: float = 0.95,
    lot_size: int = 100,
    commission_bps: float = 5,
    slippage_bps: float = 5,
) -> PaperResult:
    """Replay target positions as next-session-open simulated market orders.

    Signals are assumed to be produced after each close. Orders therefore cannot
    fill until the next bar, which prevents same-day round trips in this daily-bar
    cash-equity simulator. A rejected order is retried if the target still differs
    from the account position at the next close.
    """
    if len(bars) != len(targets):
        raise ValueError("bars and targets must have equal length")
    if not bars:
        raise ValueError("at least one price bar is required")
    if any(target not in (0, 1) for target in targets):
        raise ValueError("targets must contain only 0 (flat) or 1 (long)")
    if any(bar.open is None for bar in bars):
        raise ValueError("paper simulation requires an 'open' column in the CSV")
    if not isfinite(initial_cash) or initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    if not 0 < allocation <= 1:
        raise ValueError("allocation must be greater than 0 and at most 1")
    if lot_size < 1:
        raise ValueError("lot_size must be at least 1")
    if not isfinite(commission_bps) or commission_bps < 0:
        raise ValueError("commission_bps cannot be negative")
    if not isfinite(slippage_bps) or not 0 <= slippage_bps < 10_000:
        raise ValueError("slippage_bps must be between 0 and 10000")

    fee_rate = commission_bps / 10_000
    slippage_rate = slippage_bps / 10_000
    cash = round(initial_cash, 2)
    shares = 0
    next_order_id = 1
    pending: PaperOrder | None = None
    orders: list[PaperOrder] = []
    fills: list[PaperFill] = []
    snapshots: list[AccountSnapshot] = []

    for index, bar in enumerate(bars):
        open_price = float(bar.open)  # validated above

        # Fill yesterday's close signal at today's open.
        if pending is not None:
            side_factor = 1 + slippage_rate if pending.side == "BUY" else 1 - slippage_rate
            fill_price = _round_price(open_price * side_factor)
            gross = round(pending.quantity * fill_price, 2)
            fee = round(gross * fee_rate, 2)

            if pending.side == "BUY":
                debit = round(gross + fee, 2)
                if debit > cash:
                    pending.status = "REJECTED"
                    pending.message = "insufficient cash at the next open"
                else:
                    cash = round(cash - debit, 2)
                    shares += pending.quantity
            elif pending.quantity > shares:
                pending.status = "REJECTED"
                pending.message = "sell quantity exceeds available shares"
            else:
                cash = round(cash + gross - fee, 2)
                shares -= pending.quantity

            if pending.status != "REJECTED":
                pending.status = "FILLED"
                pending.fill_date = bar.date
                pending.fill_price = fill_price
                pending.fee = fee
                fills.append(
                    PaperFill(
                        order_id=pending.order_id,
                        date=bar.date,
                        symbol=symbol,
                        side=pending.side,
                        quantity=pending.quantity,
                        price=fill_price,
                        fee=fee,
                        cash_after=cash,
                        shares_after=shares,
                    )
                )
            pending = None

        target = targets[index]
        market_value = round(shares * bar.close, 2)
        equity = round(cash + market_value, 2)
        next_pending_id = 0

        # The signal is known only after today's close; create an order for the
        # next session, never for today's open or close.
        is_long = shares > 0
        if target == 1 and not is_long:
            estimated_unit_cost = bar.close * (1 + slippage_rate + fee_rate)
            budget = cash * allocation
            quantity = floor(budget / (estimated_unit_cost * lot_size)) * lot_size
            order = PaperOrder(
                order_id=next_order_id,
                symbol=symbol,
                submitted_date=bar.date,
                side="BUY",
                quantity=quantity,
            )
            next_order_id += 1
            if quantity == 0:
                order.status = "REJECTED"
                order.message = "cash allocation is insufficient for one lot"
            else:
                pending = order
                next_pending_id = order.order_id
            orders.append(order)
        elif target == 0 and is_long:
            order = PaperOrder(
                order_id=next_order_id,
                symbol=symbol,
                submitted_date=bar.date,
                side="SELL",
                quantity=shares,
            )
            next_order_id += 1
            pending = order
            next_pending_id = order.order_id
            orders.append(order)

        snapshots.append(
            AccountSnapshot(
                date=bar.date,
                target=target,
                cash=cash,
                shares=shares,
                close=bar.close,
                market_value=market_value,
                equity=equity,
                pending_order_id=next_pending_id,
            )
        )

    total_return = snapshots[-1].equity / initial_cash - 1
    metrics = {
        "total_return": total_return,
        "max_drawdown": _max_drawdown([row.equity for row in snapshots]),
        "final_cash": cash,
        "final_shares": float(shares),
        "final_equity": snapshots[-1].equity,
        "filled_orders": float(len(fills)),
        "pending_orders": float(sum(order.status == "PENDING" for order in orders)),
    }
    return PaperResult(snapshots=snapshots, orders=orders, fills=fills, metrics=metrics)
