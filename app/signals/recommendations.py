"""Recommendation builder."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime

from app.config import Settings
from app.schemas.events import ExtractedEvent
from app.schemas.market import MarketConfirmation
from app.schemas.news import CollectedItem
from app.schemas.signals import Recommendation, TextualSignal
from app.signals.signal_fusion import fuse_signal


def build_recommendation(
    item: CollectedItem,
    event: ExtractedEvent,
    textual: TextualSignal,
    market: MarketConfirmation,
    settings: Settings,
    trade_quality_score: float | None = None,
) -> Recommendation:
    action, confidence, reasons, rejections = fuse_signal(event, textual, market, settings)
    signal_material = f"{item.raw_source_hash}:{event.ticker}:{event.event_type.value}".encode()
    signal_id = hashlib.sha256(signal_material).hexdigest()[:24]
    risk_level = "medium"
    if not market.volatility_safe or not market.spread_acceptable:
        risk_level = "high"
    elif confidence >= 0.80:
        risk_level = "low"
    return Recommendation(
        signal_id=signal_id,
        ticker=event.ticker,
        recommendation=action,
        confidence=confidence,
        event_type=event.event_type,
        headline=item.headline,
        textual_signal=textual,
        market_confirmation=market,
        trade_quality_score=(trade_quality_score if action.value != "NO_TRADE" else None),
        entry_zone=None,
        invalidation_condition=(
            "Price closes back across VWAP with weakening same-time volume"
            if action.value != "NO_TRADE"
            else None
        ),
        risk_level=risk_level,
        reasons=reasons,
        rejection_reasons=rejections,
        source_timestamp=item.publication_ts,
        generated_at=datetime.now(tz=UTC),
    )
