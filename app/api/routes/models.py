"""Model and backtest endpoints."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends

from app.api.dependencies import require_admin
from app.backtesting.engine import BacktestEvent, EventDrivenBacktester
from app.models.training import train_demo_model

router = APIRouter(prefix="/api/v1", tags=["models-backtests"])


@router.post("/models/train", dependencies=[Depends(require_admin)])
def train_model() -> dict[str, object]:
    return train_demo_model()


@router.get("/backtests")
def list_backtests() -> dict[str, object]:
    return {"runs": [{"id": "demo-backtest-001", "notice": "synthetic demo run"}]}


@router.post("/backtests/run", dependencies=[Depends(require_admin)])
def run_backtest() -> dict[str, object]:
    base = datetime(2026, 7, 12, 4, 0, tzinfo=UTC)
    event = BacktestEvent(
        ticker="RELIANCE",
        publication_ts=base,
        feature_available_ts=base + timedelta(minutes=5),
        entry_ts=base + timedelta(minutes=10),
        entry_price=2900.0,
        exit_ts=base + timedelta(minutes=120),
        exit_price=2935.0,
    )
    return EventDrivenBacktester().run([event])
