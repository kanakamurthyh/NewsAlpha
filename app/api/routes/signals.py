"""Signal and recommendation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_pipeline, pagination, require_admin
from app.schemas.common import Page
from app.schemas.events import ExtractedEvent
from app.schemas.signals import Recommendation
from app.services.pipeline import NewsAlphaPipeline

router = APIRouter(prefix="/api/v1", tags=["signals"])


@router.get("/events", response_model=Page[ExtractedEvent])
def list_events(
    page: tuple[int, int] = Depends(pagination),
    pipeline: NewsAlphaPipeline = Depends(get_pipeline),
) -> Page[ExtractedEvent]:
    limit, offset = page
    items = pipeline.latest_state().events
    return Page(items=items[offset : offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/signals", response_model=Page[Recommendation])
def list_signals(
    page: tuple[int, int] = Depends(pagination),
    pipeline: NewsAlphaPipeline = Depends(get_pipeline),
) -> Page[Recommendation]:
    limit, offset = page
    items = pipeline.latest_state().recommendations
    return Page(items=items[offset : offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/signals/{signal_id}", response_model=Recommendation)
def get_signal(
    signal_id: str,
    pipeline: NewsAlphaPipeline = Depends(get_pipeline),
) -> Recommendation:
    signals = pipeline.latest_state().recommendations
    signal = next((candidate for candidate in signals if candidate.signal_id == signal_id), None)
    if signal is None:
        raise HTTPException(status_code=404, detail="signal not found")
    return signal


@router.get("/tickers/{ticker}/timeline")
def ticker_timeline(
    ticker: str,
    pipeline: NewsAlphaPipeline = Depends(get_pipeline),
) -> dict[str, object]:
    state = pipeline.latest_state()
    return {
        "ticker": ticker.upper(),
        "news": [item for item in state.items if ticker.upper() in item.related_tickers],
        "events": [event for event in state.events if event.ticker == ticker.upper()],
        "signals": [signal for signal in state.recommendations if signal.ticker == ticker.upper()],
    }


@router.post("/ingestion/run", dependencies=[Depends(require_admin)])
def run_ingestion(
    pipeline: NewsAlphaPipeline = Depends(get_pipeline),
) -> dict[str, int]:
    state = pipeline.run_ingestion()
    return {
        "items": len(state.items),
        "events": len(state.events),
        "signals": len(state.recommendations),
        "errors": len(state.errors),
    }


@router.post("/signals/evaluate", dependencies=[Depends(require_admin)])
def evaluate_signals(
    pipeline: NewsAlphaPipeline = Depends(get_pipeline),
) -> dict[str, int]:
    state = pipeline.run_ingestion()
    return {"evaluated": len(state.recommendations)}
