"""Textual signal scoring."""

from __future__ import annotations

from app.schemas.common import ImpactDirection
from app.schemas.events import ExtractedEvent
from app.schemas.signals import TextualSignal


def build_textual_signal(event: ExtractedEvent, surprise: float | None = None) -> TextualSignal:
    direction_multiplier = {
        ImpactDirection.BULLISH: 1.0,
        ImpactDirection.BEARISH: -1.0,
        ImpactDirection.NEUTRAL: 0.0,
        ImpactDirection.MIXED: 0.0,
    }[event.impact_direction]
    score = event.sentiment_score * 0.5 + direction_multiplier * event.impact_magnitude * 0.5
    novelty = 0.85 if event.uncertainties else 0.95
    return TextualSignal(
        sentiment=event.sentiment.value,
        score=max(-1.0, min(1.0, score)),
        event_impact=event.impact_magnitude,
        surprise=surprise,
        novelty=novelty,
    )
