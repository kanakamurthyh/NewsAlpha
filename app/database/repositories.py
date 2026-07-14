"""Repository interfaces with demo in-memory implementation."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from threading import RLock
from typing import Any, Protocol

from app.schemas.events import ExtractedEvent
from app.schemas.news import CollectedItem
from app.schemas.signals import Recommendation


class Repository(Protocol):
    def upsert_article(self, item: CollectedItem) -> bool: ...

    def add_event(self, item: CollectedItem, event: ExtractedEvent) -> None: ...

    def add_recommendation(self, recommendation: Recommendation) -> None: ...

    def list_recommendations(self) -> list[Recommendation]: ...


class InMemoryRepository:
    def __init__(self) -> None:
        self.articles: dict[str, CollectedItem] = {}
        self.events: dict[tuple[str, str, str, str], ExtractedEvent] = {}
        self.recommendations: dict[str, Recommendation] = {}
        self._lock = RLock()

    def upsert_article(self, item: CollectedItem) -> bool:
        with self._lock:
            existed = item.raw_source_hash in self.articles
            self.articles[item.raw_source_hash] = item
            return not existed

    def add_event(self, item: CollectedItem, event: ExtractedEvent) -> None:
        key = (
            item.raw_source_hash,
            event.ticker,
            event.event_type.value,
            event.model_version,
        )
        with self._lock:
            self.events[key] = event

    def add_recommendation(self, recommendation: Recommendation) -> None:
        with self._lock:
            self.recommendations[recommendation.signal_id] = recommendation

    def list_recommendations(self) -> list[Recommendation]:
        with self._lock:
            return list(self.recommendations.values())


class SqlAlchemyRepository:
    """PostgreSQL repository for articles, events and recommendations."""

    def __init__(
        self,
        session_factory: Callable[[], AbstractContextManager[Any]] | None = None,
    ) -> None:
        if session_factory is None:
            from app.database.session import session_scope

            session_factory = session_scope
        self._session_factory = session_factory

    @staticmethod
    def _is_postgresql(session: Any) -> bool:
        return str(session.get_bind().dialect.name) == "postgresql"

    def upsert_article(self, item: CollectedItem) -> bool:
        from sqlalchemy import select

        from app.database.models import ArticleOrm

        with self._session_factory() as session:
            metadata = {
                "document_id": item.document_id,
                "author_or_org": item.author_or_org,
                "language": item.language,
                "related_tickers": item.related_tickers,
                "processing_status": item.processing_status,
                "is_demo": item.is_demo,
                "item_type": item.item_type,
            }
            values = {
                "raw_source_hash": item.raw_source_hash,
                "source": item.source,
                "source_reliability": item.source_reliability.value,
                "original_url": item.original_url,
                "headline": item.headline,
                "body": item.body,
                "publication_ts": item.publication_ts,
                "ingestion_ts": item.ingestion_ts,
                "exchange_ts": item.exchange_ts,
                "primary_ticker": item.related_tickers[0] if item.related_tickers else None,
                "metadata_json": metadata,
            }
            article = session.scalar(
                select(ArticleOrm).where(ArticleOrm.raw_source_hash == item.raw_source_hash)
            )
            created = article is None
            if self._is_postgresql(session):
                from sqlalchemy.dialects.postgresql import insert

                statement = insert(ArticleOrm).values(**values)
                update_values = {
                    name: getattr(statement.excluded, name)
                    for name in values
                    if name != "raw_source_hash"
                }
                session.execute(
                    statement.on_conflict_do_update(
                        index_elements=[ArticleOrm.raw_source_hash],
                        set_=update_values,
                    )
                )
                return created
            if article is None:
                article = ArticleOrm(raw_source_hash=item.raw_source_hash)
                session.add(article)
            for name, value in values.items():
                setattr(article, name, value)
            return created

    def add_event(self, item: CollectedItem, event: ExtractedEvent) -> None:
        from sqlalchemy import select

        from app.database.models import ArticleOrm, EventOrm

        with self._session_factory() as session:
            article_id = session.scalar(
                select(ArticleOrm.id).where(ArticleOrm.raw_source_hash == item.raw_source_hash)
            )
            if article_id is None:
                raise RuntimeError("article must be persisted before its event")
            values = {
                "article_id": article_id,
                "ticker": event.ticker,
                "event_type": event.event_type.value,
                "model_version": event.model_version,
                "impact_direction": event.impact_direction.value,
                "impact_magnitude": event.impact_magnitude,
                "entity_confidence": event.entity_confidence,
                "payload_json": event.model_dump(mode="json"),
            }
            if self._is_postgresql(session):
                from sqlalchemy.dialects.postgresql import insert

                statement = insert(EventOrm).values(**values)
                session.execute(
                    statement.on_conflict_do_update(
                        constraint="uq_events_article_ticker_type_model",
                        set_={
                            "impact_direction": statement.excluded.impact_direction,
                            "impact_magnitude": statement.excluded.impact_magnitude,
                            "entity_confidence": statement.excluded.entity_confidence,
                            "payload_json": statement.excluded.payload_json,
                        },
                    )
                )
                return
            stored = session.scalar(
                select(EventOrm).where(
                    EventOrm.article_id == article_id,
                    EventOrm.ticker == event.ticker,
                    EventOrm.event_type == event.event_type.value,
                    EventOrm.model_version == event.model_version,
                )
            )
            if stored is None:
                stored = EventOrm()
                session.add(stored)
            for name, value in values.items():
                setattr(stored, name, value)

    def add_recommendation(self, recommendation: Recommendation) -> None:
        from sqlalchemy import select

        from app.database.models import RecommendationOrm

        with self._session_factory() as session:
            values = {
                "signal_id": recommendation.signal_id,
                "ticker": recommendation.ticker,
                "recommendation": recommendation.recommendation.value,
                "generated_at": recommendation.generated_at,
                "payload_json": recommendation.model_dump(mode="json"),
            }
            if self._is_postgresql(session):
                from sqlalchemy.dialects.postgresql import insert

                statement = insert(RecommendationOrm).values(**values)
                session.execute(
                    statement.on_conflict_do_update(
                        index_elements=[RecommendationOrm.signal_id],
                        set_={
                            name: getattr(statement.excluded, name)
                            for name in values
                            if name != "signal_id"
                        },
                    )
                )
                return
            stored = session.scalar(
                select(RecommendationOrm).where(
                    RecommendationOrm.signal_id == recommendation.signal_id
                )
            )
            if stored is None:
                stored = RecommendationOrm()
                session.add(stored)
            for name, value in values.items():
                setattr(stored, name, value)

    def list_recommendations(self) -> list[Recommendation]:
        from sqlalchemy import select

        from app.database.models import RecommendationOrm

        with self._session_factory() as session:
            rows = session.scalars(
                select(RecommendationOrm).order_by(RecommendationOrm.generated_at)
            ).all()
            return [Recommendation.model_validate(row.payload_json) for row in rows]
