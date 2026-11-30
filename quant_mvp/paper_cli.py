"""Run the local A-share paper account against daily OHLCV CSV data."""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, fields
from pathlib import Path

from .data import load_bars
from .paper import AccountSnapshot, PaperFill, PaperOrder, run_paper_simulation
from .strategy import sma_crossover


def _write_csv(path: Path, rows: list[object], row_type: type) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [field.name for field in fields(row_type)]
    with path.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(asdict(row) for row in rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="daily CSV with date,open,close columns")
    parser.add_argument("--symbol", default="000001", help="A-share code, e.g. 000001")
    parser.add_argument("--output-prefix", default="output/paper", help="prefix for output CSV files")
    parser.add_argument("--short", type=int, default=5, help="short SMA window")
    parser.add_argument("--long", type=int, default=20, help="long SMA window")
    parser.add_argument("--cash", type=float, default=100_000, help="starting virtual cash")
    parser.add_argument("--allocation", type=float, default=0.95, help="cash fraction to use per entry")
    parser.add_argument("--lot-size", type=int, default=100, help="shares per buy lot for this instrument")
    parser.add_argument("--commission-bps", type=float, default=5, help="simulated commission per side")
    parser.add_argument("--slippage-bps", type=float, default=5, help="simulated adverse price movement")
    args = parser.parse_args()

    bars = load_bars(args.input)
    signals = sma_crossover([bar.close for bar in bars], args.short, args.long)
    result = run_paper_simulation(
        bars=bars,
        targets=signals,
        symbol=args.symbol,
        initial_cash=args.cash,
        allocation=args.allocation,
        lot_size=args.lot_size,
        commission_bps=args.commission_bps,
        slippage_bps=args.slippage_bps,
    )

    prefix = Path(args.output_prefix)
    account_path = prefix.with_name(prefix.name + "_account.csv")
    orders_path = prefix.with_name(prefix.name + "_orders.csv")
    fills_path = prefix.with_name(prefix.name + "_fills.csv")
    _write_csv(account_path, result.snapshots, AccountSnapshot)
    _write_csv(orders_path, result.orders, PaperOrder)
    _write_csv(fills_path, result.fills, PaperFill)

    print(f"Bars: {len(bars)} | Symbol: {args.symbol} | SMA: {args.short}/{args.long}")
    print(f"Filled orders: {int(result.metrics['filled_orders'])}")
    print(f"Pending orders: {int(result.metrics['pending_orders'])}")
    print(f"Total return: {result.metrics['total_return']:.2%}")
    print(f"Max drawdown: {result.metrics['max_drawdown']:.2%}")
    print(f"Final cash: {result.metrics['final_cash']:,.2f}")
    print(f"Final shares: {int(result.metrics['final_shares'])}")
    print(f"Final equity: {result.metrics['final_equity']:,.2f}")
    print(f"Account: {account_path} | Orders: {orders_path} | Fills: {fills_path}")


if __name__ == "__main__":
    main()
