import argparse
import csv
from pathlib import Path

from .backtest import run_backtest
from .data import load_bars
from .strategy import sma_crossover


def main() -> None:
    parser = argparse.ArgumentParser(description="Educational SMA crossover backtest")
    parser.add_argument("--input", default="data/sample_prices.csv", help="CSV with date,close columns")
    parser.add_argument("--output", default="output/backtest.csv", help="where to write daily results")
    parser.add_argument("--short", type=int, default=5, help="short SMA window")
    parser.add_argument("--long", type=int, default=20, help="long SMA window")
    parser.add_argument("--cost-bps", type=float, default=5, help="cost per position change in basis points")
    parser.add_argument("--capital", type=float, default=100_000, help="starting capital")
    args = parser.parse_args()

    bars = load_bars(args.input)
    signals = sma_crossover([bar.close for bar in bars], args.short, args.long)
    rows, metrics = run_backtest(bars, signals, args.capital, args.cost_bps)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=rows[0].__dataclass_fields__.keys())
        writer.writeheader()
        writer.writerows(row.__dict__ for row in rows)

    print(f"Bars: {len(bars)} | SMA: {args.short}/{args.long} | cost: {args.cost_bps:g} bps")
    for name, value in metrics.items():
        if name == "final_equity":
            print(f"{name:>24}: {value:,.2f}")
        elif name == "sharpe":
            print(f"{name:>24}: {value:.2f}")
        else:
            print(f"{name:>24}: {value: .2%}")
    print(f"Daily results: {output}")
