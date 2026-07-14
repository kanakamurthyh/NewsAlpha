"""SQLAlchemy ORM models for production persistence."""

from __future__ import annotations

from datetime import datetime
from typing import Any

try:
    from sqlalchemy import (
        JSON,
        Boolean,
        DateTime,
        Float,
        ForeignKey,
        Index,
        Integer,
        String,
        Text,
        UniqueConstraint,
    )
    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
except ModuleNotFoundError:  # pragma: no cover - dependency installed in project env
    SQLALCHEMY_AVAILABLE = False
    DeclarativeBase = object  # type: ignore[misc,assignment]
else:
    SQLALCHEMY_AVAILABLE = True


if SQLALCHEMY_AVAILABLE:
    JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")

    class Base(DeclarativeBase):
        pass

    class SecurityOrm(Base):
        __tablename__ = "securities"
        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        ticker: Mapped[str] = mapped_column(String(32), unique=True, index=True)
        company_name: Mapped[str] = mapped_column(String(255))
        exchange: Mapped[str] = mapped_column(String(32), index=True)
        sector: Mapped[str] = mapped_column(String(128), index=True)
        industry: Mapped[str] = mapped_column(String(128))
        benchmark_index: Mapped[str] = mapped_column(String(64))
        sector_index: Mapped[str] = mapped_column(String(64))
        active: Mapped[bool] = mapped_column(Boolean, default=True)

    class ArticleOrm(Base):
        __tablename__ = "articles"
        __table_args__ = (
            UniqueConstraint("raw_source_hash", name="uq_articles_raw_source_hash"),
            Index("ix_articles_pub_ticker", "publication_ts", "primary_ticker"),
        )
        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        source: Mapped[str] = mapped_column(String(128), index=True)
        source_reliability: Mapped[str] = mapped_column(String(64))
        original_url: Mapped[str | None] = mapped_column(Text)
        headline: Mapped[str] = mapped_column(String(500))
        body: Mapped[str] = mapped_column(Text)
        publication_ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
        ingestion_ts: Mapped[datetime] = mapped_column(DateTime(timezone=True))
        exchange_ts: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
        raw_source_hash: Mapped[str] = mapped_column(String(128))
        primary_ticker: Mapped[str | None] = mapped_column(String(32), index=True)
        metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)

    class EventOrm(Base):
        __tablename__ = "events"
        __table_args__ = (
            UniqueConstraint(
                "article_id",
                "ticker",
                "event_type",
                "model_version",
                name="uq_events_article_ticker_type_model",
            ),
        )
        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), index=True)
        ticker: Mapped[str] = mapped_column(String(32), index=True)
        event_type: Mapped[str] = mapped_column(String(64), index=True)
        impact_direction: Mapped[str] = mapped_column(String(32))
        impact_magnitude: Mapped[float] = mapped_column(Float)
        entity_confidence: Mapped[float] = mapped_column(Float)
        model_version: Mapped[str] = mapped_column(String(128))
        payload_json: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
        article: Mapped[ArticleOrm] = relationship()

    class RecommendationOrm(Base):
        __tablename__ = "recommendations"
        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        signal_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
        ticker: Mapped[str] = mapped_column(String(32), index=True)
        recommendation: Mapped[str] = mapped_column(String(32), index=True)
        generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
        payload_json: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE)

else:
    Base = object  # type: ignore[assignment]
