"""Common enums and primitives."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class SourceReliability(StrEnum):
    OFFICIAL_EXCHANGE = "official_exchange"
    OFFICIAL_COMPANY = "official_company"
    LICENSED_NEWS = "licensed_news"
    PERMITTED_RSS = "permitted_rss"
    DEMO_SYNTHETIC = "demo_synthetic"
    UNVERIFIED = "unverified"


RELIABILITY_SCORES: dict[SourceReliability, float] = {
    SourceReliability.OFFICIAL_EXCHANGE: 0.95,
    SourceReliability.OFFICIAL_COMPANY: 0.90,
    SourceReliability.LICENSED_NEWS: 0.82,
    SourceReliability.PERMITTED_RSS: 0.72,
    SourceReliability.DEMO_SYNTHETIC: 0.80,
    SourceReliability.UNVERIFIED: 0.30,
}


class SentimentLabel(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class ImpactDirection(StrEnum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"
    MIXED = "mixed"


class TimeHorizon(StrEnum):
    INTRADAY = "intraday"
    SWING = "swing"
    LONG_TERM = "long_term"


class RecommendationAction(StrEnum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    WATCH_BULLISH = "WATCH_BULLISH"
    NO_TRADE = "NO_TRADE"
    WATCH_BEARISH = "WATCH_BEARISH"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"
    EXIT_OR_AVOID = "EXIT_OR_AVOID"


class EventType(StrEnum):
    EARNINGS_RESULTS = "EARNINGS_RESULTS"
    GUIDANCE = "GUIDANCE"
    ORDER_WIN = "ORDER_WIN"
    CONTRACT_CANCELLATION = "CONTRACT_CANCELLATION"
    M_AND_A = "M_AND_A"
    MANAGEMENT_CHANGE = "MANAGEMENT_CHANGE"
    REGULATORY_ACTION = "REGULATORY_ACTION"
    LEGAL_DISPUTE = "LEGAL_DISPUTE"
    PRODUCT_LAUNCH = "PRODUCT_LAUNCH"
    PLANT_SHUTDOWN = "PLANT_SHUTDOWN"
    CAPACITY_EXPANSION = "CAPACITY_EXPANSION"
    CREDIT_RATING = "CREDIT_RATING"
    DIVIDEND_BUYBACK = "DIVIDEND_BUYBACK"
    FUNDRAISING = "FUNDRAISING"
    SHARE_DILUTION = "SHARE_DILUTION"
    PROMOTER_TRANSACTION = "PROMOTER_TRANSACTION"
    INSIDER_TRANSACTION = "INSIDER_TRANSACTION"
    GOVERNMENT_POLICY = "GOVERNMENT_POLICY"
    SECTOR_DEVELOPMENT = "SECTOR_DEVELOPMENT"
    OPERATIONAL_DISRUPTION = "OPERATIONAL_DISRUPTION"
    FRAUD_GOVERNANCE = "FRAUD_GOVERNANCE"
    ANALYST_RATING = "ANALYST_RATING"
    MARKET_COMMENTARY = "MARKET_COMMENTARY"
    RUMOUR = "RUMOUR"


class TimestampedModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    created_at: datetime | None = None
    updated_at: datetime | None = None


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    model_config = ConfigDict(extra="forbid")

    items: list[T]
    total: int
    limit: int = Field(ge=1, le=500)
    offset: int = Field(ge=0)


class SourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    reliability: SourceReliability
    url: HttpUrl | None = None
    document_id: str | None = None
