from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

from .data import Bar


@dataclass(frozen=True)
class ResultRow:
    date: str
    close: float
    signal: int
    position: int
    strategy_return: float
    benchmark_return: float
    equity: float
    benchmark_equity: float


def _max_drawdown(equities: list[float]) -> float:
    peak = equities[0]
    worst = 0.0
    for equity in equities:
        peak = max(peak, equity)
        worst = min(worst, equity / peak - 1)
    return worst


def run_backtest(
    bars: list[Bar], signals: list[int], initial_capital: float = 100_000,
    cost_bps: float = 5,
) -> tuple[list[ResultRow], dict[str, float]]:
    if len(bars) != len(signals):
        raise ValueError("bars and signals must have equal length")
    if initial_capital <= 0 or cost_bps < 0:
        raise ValueError("capital must be positive and cost_bps cannot be negative")

    rows: list[ResultRow] = []
    equity = benchmark_equity = initial_capital
    previous_position = 0
    returns: list[float] = []
    for index, bar in enumerate(bars):
        # Today's close-generated signal is applied on the following bar.
        position = signals[index - 1] if index > 0 else 0
        daily_return = bar.close / bars[index - 1].close - 1 if index > 0 else 0.0
        turnover = abs(position - previous_position)
        net_return = position * daily_return - turnover * cost_bps / 10_000
        benchmark_return = daily_return
        equity *= 1 + net_return
        benchmark_equity *= 1 + benchmark_return
        rows.append(ResultRow(bar.date, bar.close, signals[index], position,
                              net_return, benchmark_return, equity, benchmark_equity))
        if index > 0:
            returns.append(net_return)
        previous_position = position
                
    periods = max(len(bars) - 1, 1)
    total_return = equity / initial_capital - 1
    annualized_return = (equity / initial_capital) ** (252 / periods) - 1
    mean = sum(returns) / len(returns) if returns else 0.0
    variance = sum((value - mean) ** 2 for value in returns) / max(len(returns) - 1, 1)
    volatility = sqrt(variance) * sqrt(252)
    metrics = {
        "total_return": total_return,
        "annualized_return": annualized_return,
        "annualized_volatility": volatility,
        "sharpe": (mean / sqrt(variance) * sqrt(252)) if variance > 0 else 0.0,
        "max_drawdown": _max_drawdown([row.equity for row in rows]),
        "benchmark_return": benchmark_equity / initial_capital - 1,
        "final_equity": equity,
    }
    return rows, metrics
