"""Deterministic event extraction with schema-validated output."""

from __future__ import annotations

import re

from app.nlp.sentiment import SentimentResult
from app.nlp.surprise import extract_numerical_facts
from app.schemas.common import (
    RELIABILITY_SCORES,
    EventType,
    ImpactDirection,
    SentimentLabel,
    TimeHorizon,
)
from app.schemas.events import EntityLink, ExtractedEvent
from app.schemas.news import CollectedItem

EVENT_RULES: list[tuple[EventType, tuple[str, ...], ImpactDirection, float]] = [
    (
        EventType.ORDER_WIN,
        ("order win", "contract win", "wins", "awarded contract", "received a large order"),
        ImpactDirection.BULLISH,
        0.72,
    ),
    (EventType.REGULATORY_ACTION, ("regulator", "penalty"), ImpactDirection.BEARISH, 0.62),
    (EventType.PRODUCT_LAUNCH, ("launch", "platform", "product"), ImpactDirection.BULLISH, 0.45),
    (EventType.PLANT_SHUTDOWN, ("shutdown", "plant"), ImpactDirection.BEARISH, 0.65),
    (EventType.CAPACITY_EXPANSION, ("capacity", "expansion"), ImpactDirection.BULLISH, 0.60),
    (EventType.DIVIDEND_BUYBACK, ("dividend", "buyback"), ImpactDirection.BULLISH, 0.50),
    (EventType.RUMOUR, ("rumour", "unverified"), ImpactDirection.MIXED, 0.15),
]


class EventExtractor:
    def extract(
        self,
        item: CollectedItem,
        entity: EntityLink,
        sentiment: SentimentResult,
    ) -> ExtractedEvent:
        text = f"{item.headline} {item.body}".lower()
        event_type = EventType.MARKET_COMMENTARY
        direction = ImpactDirection.NEUTRAL
        magnitude = 0.20
        for candidate, keywords, candidate_direction, candidate_magnitude in EVENT_RULES:
            if any(_contains_keyword(text, keyword) for keyword in keywords):
                event_type = candidate
                direction = candidate_direction
                magnitude = candidate_magnitude
                break
        if sentiment.label == SentimentLabel.NEGATIVE and direction == ImpactDirection.BULLISH:
            direction = ImpactDirection.MIXED
            magnitude *= 0.7
        if sentiment.label == SentimentLabel.POSITIVE and direction == ImpactDirection.BEARISH:
            direction = ImpactDirection.MIXED
            magnitude *= 0.7
        uncertainties = []
        if "did not disclose" in text or "not provide" in text:
            uncertainties.append("key financial magnitude not disclosed")
        return ExtractedEvent(
            ticker=entity.ticker,
            event_type=event_type,
            event_time=item.exchange_ts or item.publication_ts,
            sentiment=sentiment.label,
            sentiment_score=sentiment.score,
            impact_direction=direction,
            impact_magnitude=magnitude,
            time_horizon=TimeHorizon.INTRADAY,
            entity_confidence=entity.confidence,
            source_reliability=RELIABILITY_SCORES[item.source_reliability],
            evidence=[item.headline],
            uncertainties=uncertainties,
            numerical_facts=extract_numerical_facts(item.body),
            model_version="deterministic-event-v1",
        )


def _contains_keyword(text: str, keyword: str) -> bool:
    escaped = re.escape(keyword.lower())
    if " " in keyword:
        return re.search(rf"(?<!\w){escaped}(?!\w)", text) is not None
    return re.search(rf"\b{escaped}\b", text) is not None
