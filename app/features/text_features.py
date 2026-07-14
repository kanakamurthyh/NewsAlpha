"""Structured text features."""

from __future__ import annotations

from app.schemas.events import ExtractedEvent


def text_feature_row(event: ExtractedEvent) -> dict[str, float]:
    return {
        "sentiment_score": event.sentiment_score,
        "impact_magnitude": event.impact_magnitude,
        "entity_confidence": event.entity_confidence,
        "source_reliability": event.source_reliability,
        "num_facts": float(len(event.numerical_facts)),
        "num_uncertainties": float(len(event.uncertainties)),
    }
