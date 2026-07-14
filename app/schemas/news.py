"""Schemas for collected information items."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.common import SourceReliability


class CollectedItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    source_reliability: SourceReliability
    original_url: str | None = None
    document_id: str | None = None
    headline: str = Field(min_length=3, max_length=500)
    body: str = Field(min_length=1)
    publication_ts: datetime
    ingestion_ts: datetime
    exchange_ts: datetime | None = None
    author_or_org: str
    language: str = "en"
    related_tickers: list[str] = Field(default_factory=list)
    raw_source_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    processing_status: str = "new"
    is_demo: bool = False
    item_type: Literal["news", "announcement"] = "news"

    @field_validator("publication_ts", "ingestion_ts", "exchange_ts", mode="before")
    @classmethod
    def require_timezone(cls, value: datetime | str | None) -> datetime | None:
        if value is None:
            return None
        parsed = (
            datetime.fromisoformat(value.replace("Z", "+00:00"))
            if isinstance(value, str)
            else value
        )
        if parsed.tzinfo is None:
            msg = "timestamps must be timezone-aware"
            raise ValueError(msg)
        return parsed

    @field_validator("related_tickers", mode="before")
    @classmethod
    def normalize_tickers(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(ticker.strip().upper() for ticker in value if ticker.strip()))

    @model_validator(mode="after")
    def validate_timestamp_order(self) -> CollectedItem:
        if self.ingestion_ts < self.publication_ts:
            raise ValueError("ingestion_ts cannot be earlier than publication_ts")
        if self.exchange_ts is not None and self.exchange_ts > self.ingestion_ts:
            raise ValueError("exchange_ts cannot be later than ingestion_ts")
        return self


class Security(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    company_name: str
    aliases: list[str]
    exchange: str = "NSE"
    sector: str
    industry: str
    benchmark_index: str
    sector_index: str
    active: bool = True

    @field_validator("ticker", mode="before")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        return value.strip().upper()
