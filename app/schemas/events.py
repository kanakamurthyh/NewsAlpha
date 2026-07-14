"""Validated NLP extraction schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import EventType, ImpactDirection, SentimentLabel, TimeHorizon


class EntityLink(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    canonical_name: str
    matched_text: str
    confidence: float = Field(ge=0.0, le=1.0)
    exchange: str = "NSE"
    sector: str


class NumericalFact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    value: float
    unit: str
    currency: str | None = None
    period: str | None = None
    role: str = "actual"
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_text: str


class ExtractedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    event_type: EventType
    event_time: datetime
    sentiment: SentimentLabel
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    impact_direction: ImpactDirection
    impact_magnitude: float = Field(ge=0.0, le=1.0)
    time_horizon: TimeHorizon = TimeHorizon.INTRADAY
    entity_confidence: float = Field(ge=0.0, le=1.0)
    source_reliability: float = Field(ge=0.0, le=1.0)
    evidence: list[str]
    uncertainties: list[str] = Field(default_factory=list)
    numerical_facts: list[NumericalFact] = Field(default_factory=list)
    model_version: str = "deterministic-event-v1"
