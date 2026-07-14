"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import Callable
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health, models, news, signals, trading
from app.collectors.market_data import MarketDataProvider
from app.config import Settings, get_settings
from app.logging import configure_logging
from app.services.pipeline import NewsAlphaPipeline
from app.trading.paper_broker import PaperBroker
from app.trading.risk import RiskManager


def create_app(
    *,
    settings: Settings | None = None,
    pipeline_service: NewsAlphaPipeline | None = None,
    market_provider: MarketDataProvider | None = None,
    broker: PaperBroker | None = None,
    risk_manager: RiskManager | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(
        title="NewsAlpha API",
        version="0.1.0",
        description="News sentiment and market-confirmation paper-trading assistant.",
    )
    app.state.pipeline = pipeline_service or NewsAlphaPipeline(settings=settings)
    app.state.market_provider = market_provider or app.state.pipeline.market_provider
    app.state.broker = broker or PaperBroker(cash=settings.paper_starting_cash)
    app.state.risk_manager = risk_manager or RiskManager(settings)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
    )

    @app.middleware("http")
    async def add_correlation_id(
        request: Request, call_next: Callable[[Request], object]
    ) -> Response:
        correlation = request.headers.get("x-correlation-id") or str(uuid4())
        request.state.correlation_id = correlation
        response = await call_next(request)  # type: ignore[misc]
        response.headers["x-correlation-id"] = correlation
        return response

    app.include_router(health.router)
    app.include_router(news.router)
    app.include_router(signals.router)
    app.include_router(trading.router)
    app.include_router(models.router)
    return app


app = create_app()
