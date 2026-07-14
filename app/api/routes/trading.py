"""Paper portfolio and order endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import (
    get_broker,
    get_market_provider,
    get_pipeline,
    get_risk_manager,
    require_admin,
)
from app.collectors.market_data import MarketDataProvider
from app.schemas.signals import OrderRequest
from app.services.pipeline import NewsAlphaPipeline
from app.trading.paper_broker import PaperBroker
from app.trading.risk import RiskManager

router = APIRouter(prefix="/api/v1", tags=["paper-trading"])


def _marks(broker: PaperBroker, market_provider: MarketDataProvider) -> dict[str, float]:
    return {ticker: market_provider.snapshot(ticker).price for ticker in broker.positions}


@router.get("/portfolio")
def portfolio(
    broker: PaperBroker = Depends(get_broker),
    market_provider: MarketDataProvider = Depends(get_market_provider),
) -> dict[str, object]:
    with broker.locked():
        marks = _marks(broker, market_provider)
        return {
            "cash": broker.cash,
            "positions": broker.positions_snapshot(),
            "portfolio_value": broker.portfolio_value(marks),
            "realised_pnl": broker.realised_pnl,
            "unrealised_pnl": broker.unrealised_pnl(marks),
            "paper_trading_only": True,
        }


@router.get("/trades")
def trades(broker: PaperBroker = Depends(get_broker)) -> dict[str, object]:
    orders, fills = broker.trades_snapshot()
    return {"orders": orders, "fills": fills}


@router.post("/paper/orders", dependencies=[Depends(require_admin)])
def paper_order(
    request: OrderRequest,
    broker: PaperBroker = Depends(get_broker),
    risk_manager: RiskManager = Depends(get_risk_manager),
    market_provider: MarketDataProvider = Depends(get_market_provider),
    pipeline: NewsAlphaPipeline = Depends(get_pipeline),
) -> object:
    security = pipeline.security_master.get(request.ticker)
    if security is None:
        raise HTTPException(status_code=404, detail="ticker is not in the active security master")
    with broker.locked():
        price = market_provider.snapshot(request.ticker).price
        estimated_price = broker.estimated_fill_price(request.side, price)
        marks = _marks(broker, market_provider)
        marks[request.ticker] = price
        portfolio_value = broker.portfolio_value(marks)
        gross_exposure = sum(
            position.quantity * marks.get(ticker, position.average_price)
            for ticker, position in broker.positions.items()
        )
        sector_exposure = sum(
            position.quantity * marks.get(ticker, position.average_price)
            for ticker, position in broker.positions.items()
            if (linked := pipeline.security_master.get(ticker)) is not None
            and linked.sector == security.sector
        )
        decision = risk_manager.validate_order(
            side=request.side,
            quantity=request.quantity,
            estimated_price=estimated_price,
            portfolio_value=portfolio_value,
            open_positions=len(broker.positions),
            is_new_position=request.ticker not in broker.positions,
            gross_exposure=gross_exposure,
            sector_exposure=sector_exposure,
            daily_pnl=portfolio_value - broker.starting_cash,
            starting_equity=broker.starting_cash,
            kill_switch=broker.kill_switch,
        )
        if not decision.accepted:
            raise HTTPException(status_code=409, detail=decision.reasons)
        order = broker.submit_order(
            ticker=request.ticker,
            side=request.side,
            quantity=request.quantity,
            price=price,
            order_type=request.order_type,
            limit_price=request.limit_price,
        )
    if order.status == "rejected":
        raise HTTPException(status_code=409, detail=order.reason)
    return order


@router.post("/paper/kill-switch", dependencies=[Depends(require_admin)])
def kill_switch(broker: PaperBroker = Depends(get_broker)) -> dict[str, object]:
    broker.enable_kill_switch()
    return {"kill_switch": True, "live_trading": False}
