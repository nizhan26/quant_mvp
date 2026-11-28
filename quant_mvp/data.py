from __future__ import annotations

import csv
from dataclasses import dataclass
from math import isfinite
from pathlib import Path


@dataclass(frozen=True)
class Bar:
    date: str
    close: float
    open: float | None = None


def load_bars(path: str | Path) -> list[Bar]:
    """Load and validate date/close columns from a CSV file."""
    with Path(path).open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or not {"date", "close"}.issubset(reader.fieldnames):
            raise ValueError("CSV must contain date and close columns")
        bars = []
        for line_number, row in enumerate(reader, start=2):
            try:
                date = (row["date"] or "").strip()
                close = float(row["close"])
                open_price = (
                    float(row["open"])
                    if "open" in reader.fieldnames and (row["open"] or "").strip()
                    else None
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid date/open/close value on CSV line {line_number}") from exc
            if not date or not isfinite(close) or close <= 0:
                raise ValueError(f"Date must be present and close must be positive on line {line_number}")
            if open_price is not None and (not isfinite(open_price) or open_price <= 0):
                raise ValueError(f"Open must be positive when present on line {line_number}")
            bars.append(Bar(date, close, open_price))
    if len(bars) < 2:
        raise ValueError("CSV must contain at least two price rows")
    if any(bars[i].date <= bars[i - 1].date for i in range(1, len(bars))):
        raise ValueError("CSV dates must be unique and in ascending order")
    return bars
