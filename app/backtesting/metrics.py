"""Backtest performance metrics."""

from __future__ import annotations

import math


def max_drawdown(equity: list[float]) -> float:
    peak = -math.inf
    worst = 0.0
    for value in equity:
        peak = max(peak, value)
        if peak > 0:
            worst = min(worst, (value - peak) / peak)
    return abs(worst)


def sharpe_ratio(returns: list[float]) -> float:
    if not returns:
        return 0.0
    mean = sum(returns) / len(returns)
    variance = sum((ret - mean) ** 2 for ret in returns) / len(returns)
    std = math.sqrt(variance)
    return 0.0 if std == 0 else mean / std * math.sqrt(252)


def profit_factor(trade_pnls: list[float]) -> float | None:
    gains = sum(pnl for pnl in trade_pnls if pnl > 0)
    losses = abs(sum(pnl for pnl in trade_pnls if pnl < 0))
    if losses == 0:
        return None if gains > 0 else 0.0
    return gains / losses
