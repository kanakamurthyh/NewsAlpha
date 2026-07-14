"""Transparent rule-based signal fusion."""

from __future__ import annotations

from app.config import Settings
from app.schemas.common import ImpactDirection, RecommendationAction
from app.schemas.events import ExtractedEvent
from app.schemas.market import MarketConfirmation
from app.schemas.signals import TextualSignal


def fuse_signal(
    event: ExtractedEvent,
    textual: TextualSignal,
    market: MarketConfirmation,
    settings: Settings,
    *,
    long_only: bool = True,
) -> tuple[RecommendationAction, float, list[str], list[str]]:
    reasons = [*market.reasons]
    rejections = [*market.rejection_reasons]
    bullish = (
        event.impact_direction == ImpactDirection.BULLISH
        and textual.score >= settings.bullish_sentiment_threshold
    )
    bearish = (
        event.impact_direction == ImpactDirection.BEARISH
        and textual.score <= settings.bearish_sentiment_threshold
    )
    if event.entity_confidence < settings.entity_confidence_threshold:
        rejections.append("entity-linking confidence is below threshold")
    if event.source_reliability < settings.source_reliability_threshold:
        rejections.append("source reliability is below threshold")
    if not (bullish or bearish):
        rejections.append("textual sentiment and event impact are not strong enough")
    confirmation_ok = (
        market.price_confirmed
        and market.vwap_slope_ok
        and market.volume_confirmed
        and market.sector_confirmed
        and market.market_return_confirmed
        and market.spread_acceptable
        and market.volatility_safe
        and not market.stale_or_priced_in
        and not market.rejection_reasons
    )
    if not confirmation_ok or rejections:
        return (
            RecommendationAction.NO_TRADE,
            min(max(abs(textual.score) * 0.4, 0.05), 0.45),
            reasons,
            rejections,
        )
    confidence = min(
        0.95,
        0.25
        + abs(textual.score) * 0.25
        + event.impact_magnitude * 0.15
        + min(market.relative_volume / 4.0, 0.25)
        + event.source_reliability * 0.10,
    )
    if bullish:
        action = (
            RecommendationAction.BUY if confidence >= 0.78 else RecommendationAction.WATCH_BULLISH
        )
    else:
        action = (
            RecommendationAction.EXIT_OR_AVOID
            if long_only
            else (
                RecommendationAction.SELL if confidence < 0.86 else RecommendationAction.STRONG_SELL
            )
        )
    reasons.insert(0, "textual signal and market confirmation agree")
    return action, confidence, reasons, rejections
