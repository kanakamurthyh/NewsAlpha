from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.backtesting.costs import CostProfile
from app.backtesting.engine import BacktestEvent, EventDrivenBacktester, LookAheadError
from app.config import Settings
from app.trading.paper_broker import PaperBroker
from app.trading.risk import RiskManager


def test_risk_manager_sizes_position_from_atr() -> None:
    decision = RiskManager(Settings()).position_size(
        portfolio_value=1_000_000,
        price=1000,
        atr=20,
        open_positions=0,
        current_exposure=0.0,
        daily_pnl=0.0,
    )
    assert decision.accepted
    assert decision.quantity == 250


def test_paper_broker_fills_and_tracks_position() -> None:
    broker = PaperBroker(cash=100_000, slippage_bps=0, spread_bps=0)
    order = broker.submit_order(ticker="RELIANCE", side="BUY", quantity=10, price=1000)
    assert order.status == "filled"
    assert broker.cash == 90_000
    assert broker.positions["RELIANCE"].quantity == 10


def test_paper_broker_tracks_realised_pnl_and_removes_closed_position() -> None:
    broker = PaperBroker(cash=100_000, slippage_bps=0, spread_bps=0)
    broker.submit_order(ticker="RELIANCE", side="BUY", quantity=10, price=1000)
    broker.submit_order(ticker="RELIANCE", side="SELL", quantity=10, price=1010)
    assert broker.realised_pnl == 100
    assert "RELIANCE" not in broker.positions


def test_paper_broker_order_ids_are_scoped_to_each_broker() -> None:
    first = PaperBroker(cash=10_000, slippage_bps=0, spread_bps=0)
    second = PaperBroker(cash=10_000, slippage_bps=0, spread_bps=0)
    assert (
        first.submit_order(ticker="INFY", side="BUY", quantity=1, price=100).order_id
        == "PAPER-000001"
    )
    assert (
        second.submit_order(ticker="INFY", side="BUY", quantity=1, price=100).order_id
        == "PAPER-000001"
    )


def test_transaction_cost_profile_round_trip() -> None:
    assert (
        CostProfile(brokerage_bps=1, taxes_bps=1, slippage_bps=1, spread_bps=2).round_trip_cost(
            100_000
        )
        == 80.0
    )


def test_backtest_rejects_lookahead_leakage() -> None:
    base = datetime(2026, 7, 12, 4, 0, tzinfo=UTC)
    event = BacktestEvent(
        ticker="RELIANCE",
        publication_ts=base,
        feature_available_ts=base + timedelta(minutes=10),
        entry_ts=base + timedelta(minutes=5),
        entry_price=100,
        exit_ts=base + timedelta(minutes=30),
        exit_price=101,
    )
    with pytest.raises(LookAheadError):
        EventDrivenBacktester().run([event])


def test_backtest_rejects_overlapping_trades() -> None:
    base = datetime(2026, 7, 12, 4, 0, tzinfo=UTC)
    first = BacktestEvent(
        ticker="RELIANCE",
        publication_ts=base,
        feature_available_ts=base + timedelta(minutes=1),
        entry_ts=base + timedelta(minutes=2),
        entry_price=100,
        exit_ts=base + timedelta(minutes=30),
        exit_price=101,
    )
    second = BacktestEvent(
        ticker="INFY",
        publication_ts=base,
        feature_available_ts=base + timedelta(minutes=2),
        entry_ts=base + timedelta(minutes=10),
        entry_price=100,
        exit_ts=base + timedelta(minutes=40),
        exit_price=101,
    )
    with pytest.raises(ValueError, match="overlapping trades"):
        EventDrivenBacktester().run([first, second])
