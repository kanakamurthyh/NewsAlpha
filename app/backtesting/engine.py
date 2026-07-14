"""Event-driven demo backtester with timestamp alignment checks."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.backtesting.costs import CostProfile
from app.backtesting.metrics import max_drawdown, profit_factor, sharpe_ratio


@dataclass(frozen=True)
class BacktestEvent:
    ticker: str
    publication_ts: datetime
    feature_available_ts: datetime
    entry_ts: datetime
    entry_price: float
    exit_ts: datetime
    exit_price: float
    side: str = "LONG"

    def __post_init__(self) -> None:
        timestamps = (
            self.publication_ts,
            self.feature_available_ts,
            self.entry_ts,
            self.exit_ts,
        )
        if any(timestamp.tzinfo is None for timestamp in timestamps):
            raise ValueError("backtest timestamps must be timezone-aware")
        if self.entry_price <= 0 or self.exit_price <= 0:
            raise ValueError("backtest prices must be positive")
        if self.side not in {"LONG", "SHORT"}:
            raise ValueError("side must be LONG or SHORT")


class LookAheadError(ValueError):
    """Raised when historical alignment would leak future information."""


class EventDrivenBacktester:
    def __init__(
        self, cost_profile: CostProfile | None = None, starting_cash: float = 1_000_000.0
    ) -> None:
        if starting_cash <= 0:
            raise ValueError("starting cash must be positive")
        self.cost_profile = cost_profile or CostProfile()
        self.starting_cash = starting_cash

    def run(self, events: list[BacktestEvent]) -> dict[str, object]:
        ordered_events = sorted(events, key=lambda event: event.entry_ts)
        for previous, current in zip(ordered_events, ordered_events[1:], strict=False):
            if current.entry_ts < previous.exit_ts:
                raise ValueError(
                    "overlapping trades are not supported by this capital-accounting model"
                )
        equity = [self.starting_cash]
        trade_pnls: list[float] = []
        gross_trade_pnls: list[float] = []
        transaction_costs: list[float] = []
        for event in ordered_events:
            self._validate_alignment(event)
            notional = equity[-1] * 0.10
            shares = int(notional / event.entry_price)
            if shares <= 0:
                raise ValueError("insufficient simulated capital for one share")
            gross = (event.exit_price - event.entry_price) * shares
            if event.side == "SHORT":
                gross *= -1
            costs = self.cost_profile.round_trip_cost(shares * event.entry_price)
            pnl = gross - costs
            gross_trade_pnls.append(gross)
            transaction_costs.append(costs)
            trade_pnls.append(pnl)
            equity.append(equity[-1] + pnl)
        returns = [(equity[i] - equity[i - 1]) / equity[i - 1] for i in range(1, len(equity))]
        return {
            "starting_cash": self.starting_cash,
            "ending_equity": equity[-1],
            "gross_return": sum(gross_trade_pnls) / self.starting_cash,
            "net_return": (equity[-1] - self.starting_cash) / self.starting_cash,
            "max_drawdown": max_drawdown(equity),
            "sharpe_ratio": sharpe_ratio(returns),
            "profit_factor": profit_factor(trade_pnls),
            "win_rate": sum(1 for pnl in trade_pnls if pnl > 0) / len(trade_pnls)
            if trade_pnls
            else 0.0,
            "number_of_trades": len(trade_pnls),
            "trade_pnls": trade_pnls,
            "gross_trade_pnls": gross_trade_pnls,
            "transaction_costs": transaction_costs,
            "equity_curve": equity,
            "demo_notice": "Synthetic demo backtest; not real performance.",
        }

    @staticmethod
    def _validate_alignment(event: BacktestEvent) -> None:
        if not (
            event.publication_ts <= event.feature_available_ts <= event.entry_ts <= event.exit_ts
        ):
            raise LookAheadError(
                "publication, feature, entry and exit timestamps are not leakage-safe"
            )
