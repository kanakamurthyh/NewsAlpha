"""Recommendation and paper-trading schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.common import EventType, RecommendationAction, SentimentLabel
from app.schemas.market import MarketConfirmation


class TextualSignal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sentiment: SentimentLabel
    score: float = Field(ge=-1.0, le=1.0)
    event_impact: float = Field(ge=0.0, le=1.0)
    surprise: float | None = None
    novelty: float = Field(ge=0.0, le=1.0)


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    signal_id: str = Field(pattern=r"^[0-9a-f]{24}$")
    ticker: str
    recommendation: RecommendationAction
    confidence: float = Field(ge=0.0, le=1.0)
    event_type: EventType
    headline: str
    textual_signal: TextualSignal
    market_confirmation: MarketConfirmation
    trade_quality_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        validation_alias=AliasChoices("trade_quality_score", "trade_quality_probability"),
        description="Transparent heuristic score; not a calibrated probability.",
    )
    entry_zone: str | None = None
    invalidation_condition: str | None = None
    risk_level: Literal["low", "medium", "high"]
    reasons: list[str]
    rejection_reasons: list[str]
    source_timestamp: datetime
    generated_at: datetime
    disclaimer: str = "Decision-support and paper-trading output only."


class OrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    side: Literal["BUY", "SELL"]
    quantity: int = Field(gt=0)
    order_type: Literal["market", "limit"] = "market"
    limit_price: float | None = Field(default=None, gt=0)
    stop_price: float | None = Field(default=None, gt=0)

    @field_validator("ticker", mode="before")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("ticker is required")
        return value

    @field_validator("side", mode="before")
    @classmethod
    def normalize_side(cls, value: str) -> str:
        value = value.strip().upper()
        if value not in {"BUY", "SELL"}:
            raise ValueError("side must be BUY or SELL")
        return value

    @field_validator("order_type", mode="before")
    @classmethod
    def normalize_order_type(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"market", "limit"}:
            raise ValueError("order_type must be market or limit")
        return value

    @model_validator(mode="after")
    def validate_prices(self) -> OrderRequest:
        if self.order_type == "limit" and self.limit_price is None:
            raise ValueError("limit_price is required for a limit order")
        if self.order_type == "market" and self.limit_price is not None:
            raise ValueError("limit_price is only valid for a limit order")
        if self.stop_price is not None:
            raise ValueError("stop orders are not implemented by the paper broker")
        return self
