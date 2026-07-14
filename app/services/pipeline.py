"""End-to-end demo and production pipeline orchestration."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from threading import RLock

from app.collectors.announcements import DemoAnnouncementCollector
from app.collectors.base import BaseCollector, InMemoryDeduplicator
from app.collectors.market_data import DemoMarketDataProvider, MarketDataProvider
from app.collectors.news import DemoNewsCollector
from app.config import Settings, get_settings
from app.database.repositories import InMemoryRepository, Repository
from app.features.feature_pipeline import merge_features
from app.features.market_features import market_feature_row
from app.features.text_features import text_feature_row
from app.models.inference import rule_based_trade_quality
from app.monitoring.metrics import MetricsRegistry
from app.nlp.entity_linking import SecurityMaster
from app.nlp.event_extraction import EventExtractor
from app.nlp.sentiment import SentimentAnalyzer
from app.schemas.events import ExtractedEvent
from app.schemas.news import CollectedItem, Security
from app.schemas.signals import Recommendation
from app.signals.market_confirmation import confirm_market
from app.signals.recommendations import build_recommendation
from app.signals.textual_signal import build_textual_signal

logger = logging.getLogger(__name__)


@dataclass
class PipelineState:
    items: list[CollectedItem] = field(default_factory=list)
    events: list[ExtractedEvent] = field(default_factory=list)
    recommendations: list[Recommendation] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class NewsAlphaPipeline:
    def __init__(
        self,
        settings: Settings | None = None,
        market_provider: MarketDataProvider | None = None,
        security_master: SecurityMaster | None = None,
        collectors: list[BaseCollector] | None = None,
        sentiment_analyzer: SentimentAnalyzer | None = None,
        repository: Repository | None = None,
        metrics: MetricsRegistry | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        if not self.settings.demo_mode and (
            market_provider is None
            or collectors is None
            or security_master is None
            or repository is None
        ):
            raise RuntimeError(
                "non-demo mode requires explicit market, collector, security-master and repository adapters"
            )
        self.market_provider = market_provider or DemoMarketDataProvider(self.settings)
        self.security_master = security_master or SecurityMaster.demo()
        self.collectors = (
            collectors
            if collectors is not None
            else [DemoNewsCollector(), DemoAnnouncementCollector()]
        )
        self.sentiment = sentiment_analyzer or SentimentAnalyzer()
        self.repository = repository if repository is not None else InMemoryRepository()
        self.metrics = metrics if metrics is not None else MetricsRegistry()
        self.event_extractor = EventExtractor()
        self.state = PipelineState()
        self._initialized = False
        self._lock = RLock()

    def run_ingestion(self) -> PipelineState:
        with self._lock:
            self.metrics.increment("pipeline_runs")
            raw_items: list[CollectedItem] = []
            errors: list[str] = []
            for collector in self.collectors:
                try:
                    raw_items.extend(collector.collect())
                except Exception:
                    logger.exception(
                        "collector failed", extra={"extra_fields": {"collector": collector.name}}
                    )
                    errors.append(f"{collector.name}: collection failed")
            deduplicator = InMemoryDeduplicator()
            items = [item for item in raw_items if deduplicator.accept(item)]
            self.metrics.increment("collected_items", len(raw_items))
            self.metrics.increment("accepted_items", len(items))
            events: list[ExtractedEvent] = []
            recommendations: list[Recommendation] = []
            for item in items:
                try:
                    self.repository.upsert_article(item)
                    text = f"{item.headline} {item.body}"
                    links = self.security_master.link(text, item.related_tickers)
                    if not links:
                        errors.append(f"{item.raw_source_hash}: no security entity could be linked")
                        continue
                    entity = links[0]
                    sentiment = self.sentiment.analyze(item.headline, item.body)
                    event = self.event_extractor.extract(item, entity, sentiment)
                    self.repository.add_event(item, event)
                    textual = build_textual_signal(event)
                    snapshot = self.market_provider.snapshot(event.ticker)
                    market = confirm_market(
                        snapshot,
                        event.impact_direction,
                        item.publication_ts,
                        snapshot.timestamp,
                        self.settings,
                    )
                    recommendation = build_recommendation(
                        item,
                        event,
                        textual,
                        market,
                        self.settings,
                        trade_quality_score=rule_based_trade_quality(
                            merge_features(
                                text_feature_row(event),
                                market_feature_row(market),
                            )
                        ),
                    )
                    self.repository.add_recommendation(recommendation)
                    recommendations.append(recommendation)
                    events.append(event)
                except Exception:
                    logger.exception(
                        "item processing failed",
                        extra={"extra_fields": {"raw_source_hash": item.raw_source_hash}},
                    )
                    errors.append(f"{item.raw_source_hash}: processing failed")
            self.state = PipelineState(
                items=items,
                events=events,
                recommendations=recommendations,
                errors=errors,
            )
            self.metrics.increment("extracted_events", len(events))
            self.metrics.increment("recommendations", len(recommendations))
            self.metrics.increment("processing_errors", len(errors))
            self._initialized = True
            return self._copy_state()

    def run_demo_ingestion(self) -> PipelineState:
        if not self.settings.demo_mode:
            raise RuntimeError("run_demo_ingestion is unavailable outside demo mode")
        return self.run_ingestion()

    def list_securities(self) -> list[Security]:
        return self.security_master.securities

    def latest_state(self) -> PipelineState:
        with self._lock:
            if not self._initialized:
                return self.run_ingestion()
            return self._copy_state()

    def _copy_state(self) -> PipelineState:
        return PipelineState(
            items=list(self.state.items),
            events=list(self.state.events),
            recommendations=list(self.state.recommendations),
            errors=list(self.state.errors),
        )
