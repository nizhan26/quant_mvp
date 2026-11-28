"""Fetch one A-share daily history from AKShare and save a backtest-ready CSV."""

from __future__ import annotations

import argparse
from pathlib import Path

import akshare as ak


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="000001", help="A-share code, e.g. 000001")
    parser.add_argument("--start", default="20251124", help="start date in YYYYMMDD")
    parser.add_argument("--end", default="20261124", help="end date in YYYYMMDD")
    parser.add_argument(
        "--adjust",
        choices=("none", "qfq", "hfq"),
        default="qfq",
        help="price adjustment: none (raw prices), qfq (forward), or hfq (backward)",
    )
    parser.add_argument(
        "--output",
        default="output/akshare_000001.csv",
        help="destination CSV (defaults to output/)",
    )
    args = parser.parse_args()

    # This call delegates the HTTP request and response parsing to AKShare.
    # See akshare/stock/quote/stock_hist_em.py: stock_zh_a_hist_em.
    raw = ak.stock_zh_a_hist_em(
        symbol=args.symbol,
        period="daily",
        start_date=args.start,
        end_date=args.end,
        adjust={"none": "", "qfq": "qfq", "hfq": "hfq"}[args.adjust],
    )
    if raw.empty:
        raise SystemExit("AKShare returned no rows; check the symbol, dates, or data source.")

    # AKShare uses Chinese column names; rename only the fields this MVP needs.
    prices = raw.rename(
        columns={
            "日期": "date",
            "开盘": "open",
            "最高": "high",
            "最低": "low",
            "收盘": "close",
            "成交量": "volume",
        }
    )[["date", "open", "high", "low", "close", "volume"]]
    prices = prices.sort_values("date").dropna(subset=["date", "close"])

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    prices.to_csv(output, index=False, encoding="utf-8")

    print(f"Rows: {len(prices)} | Symbol: {args.symbol} | Adjust: {args.adjust}")
    print(f"Date range: {prices['date'].iloc[0]} to {prices['date'].iloc[-1]}")
    print(f"Saved: {output}")
    print("First rows:")
    print(prices.head().to_string(index=False))


if __name__ == "__main__":
    main()
