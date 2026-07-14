from __future__ import annotations

from datetime import UTC, datetime

from app.collectors.announcements import DemoAnnouncementCollector
from app.collectors.base import InMemoryDeduplicator
from app.collectors.news import DemoNewsCollector
from app.nlp.cleaning import normalize_timestamp
from app.nlp.entity_linking import SecurityMaster
from app.nlp.event_extraction import EventExtractor
from app.nlp.sentiment import SentimentAnalyzer
from app.nlp.surprise import SurpriseEngine, extract_numerical_facts
from app.schemas.common import EventType, ImpactDirection


def test_duplicate_detection_rejects_same_hash() -> None:
    item = DemoNewsCollector().collect()[0]
    dedupe = InMemoryDeduplicator()
    assert dedupe.accept(item)
    assert not dedupe.accept(item)


def test_deduplicator_evicts_old_entries_at_capacity() -> None:
    base = DemoNewsCollector().collect()[0]
    second = base.model_copy(
        update={
            "headline": "Completely unrelated second story",
            "body": "A separate operational update with different words.",
            "raw_source_hash": "b" * 64,
        }
    )
    dedupe = InMemoryDeduplicator(max_items=1)
    assert dedupe.accept(base)
    assert dedupe.accept(second)
    assert dedupe.accept(base)


def test_timestamp_normalization_uses_source_timezone() -> None:
    normalized = normalize_timestamp("2026-07-12T09:30:00+05:30")
    assert normalized == datetime(2026, 7, 12, 4, 0, tzinfo=UTC)


def test_entity_linking_maps_alias_to_ticker() -> None:
    links = SecurityMaster.demo().link("Reliance Industries receives a large order", None)
    assert links[0].ticker == "RELIANCE"
    assert links[0].confidence >= 0.9


def test_event_extraction_schema_for_order_win() -> None:
    item = DemoNewsCollector().collect()[0]
    entity = SecurityMaster.demo().link(item.headline, item.related_tickers)[0]
    sentiment = SentimentAnalyzer().analyze(item.headline, item.body)
    event = EventExtractor().extract(item, entity, sentiment)
    assert event.event_type == EventType.ORDER_WIN
    assert event.impact_direction == ImpactDirection.BULLISH
    assert event.entity_confidence >= 0.9


def test_event_extraction_does_not_match_product_inside_production() -> None:
    item = DemoAnnouncementCollector().collect()[0]
    entity = SecurityMaster.demo().link(item.headline, item.related_tickers)[0]
    sentiment = SentimentAnalyzer().analyze(item.headline, item.body)
    event = EventExtractor().extract(item, entity, sentiment)
    assert event.event_type == EventType.PLANT_SHUTDOWN
    assert event.impact_direction == ImpactDirection.BEARISH


def test_surprise_unavailable_does_not_invent_expectations() -> None:
    result = SurpriseEngine().calculate(actual=100.0, expected=None)
    assert result.expectation_status == "unavailable"
    assert result.surprise is None


def test_surprise_does_not_divide_by_zero_expectation() -> None:
    result = SurpriseEngine().calculate(actual=100.0, expected=0.0)
    assert result.expectation_status == "unavailable"
    assert result.surprise is None
    assert result.notes


def test_numerical_fact_extraction_preserves_original_unit() -> None:
    facts = extract_numerical_facts("Order value was Rs 250 crore with 12 percent growth")
    assert facts[0].currency in {"Rs", "Rs."}
    assert facts[0].unit == "crore"
    assert facts[1].unit == "percent"
