from __future__ import annotations

from collections.abc import Sequence


def moving_average(values: Sequence[float], window: int) -> list[float | None]:
    """Return a simple moving average, leaving warm-up values as None."""
    if window < 1:
        raise ValueError("window must be at least 1")
    result: list[float | None] = [None] * len(values)
    running = 0.0
    for index, value in enumerate(values):
        running += value
        if index >= window:
            running -= values[index - window]
        if index >= window - 1:
            result[index] = running / window
    return result


def sma_crossover(closes: Sequence[float], short_window: int, long_window: int) -> list[int]:
    """Generate long/flat targets from an SMA crossover at each close."""
    if short_window >= long_window:
        raise ValueError("short_window must be smaller than long_window")
    short = moving_average(closes, short_window)
    long = moving_average(closes, long_window)
    return [
        int(fast is not None and slow is not None and fast > slow)
        for fast, slow in zip(short, long)
    ]
