"""API dependencies: auth, pagination, correlation IDs."""

from __future__ import annotations

from typing import Annotated
from uuid import uuid4

from fastapi import Header, HTTPException, Query, Request

from app.collectors.market_data import MarketDataProvider
from app.config import get_settings
from app.services.pipeline import NewsAlphaPipeline
from app.trading.paper_broker import PaperBroker
from app.trading.risk import RiskManager


def pagination(
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> tuple[int, int]:
    return limit, offset


def correlation_id(request: Request) -> str:
    existing = request.headers.get("x-correlation-id")
    value = existing or str(uuid4())
    request.state.correlation_id = value
    return value


def require_admin(authorization: Annotated[str | None, Header()] = None) -> None:
    settings = get_settings()
    if not settings.auth_token:
        if not settings.demo_mode:
            raise HTTPException(
                status_code=503,
                detail="NEWSALPHA_ADMIN_TOKEN is required outside demo mode",
            )
        return
    expected = f"Bearer {settings.auth_token}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="admin token required")


def get_pipeline(request: Request) -> NewsAlphaPipeline:
    return request.app.state.pipeline


def get_broker(request: Request) -> PaperBroker:
    return request.app.state.broker


def get_market_provider(request: Request) -> MarketDataProvider:
    return request.app.state.market_provider


def get_risk_manager(request: Request) -> RiskManager:
    return request.app.state.risk_manager
