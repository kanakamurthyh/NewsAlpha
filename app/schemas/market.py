"""Market data and confirmation schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Candle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    timestamp: datetime
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(ge=0)
    vwap: float | None = Field(default=None, gt=0)

    @field_validator("timestamp")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("timestamp must be timezone-aware")
        return value

    @model_validator(mode="after")
    def validate_ohlc(self) -> Candle:
        if self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            raise ValueError("OHLC values are inconsistent")
        if self.low > self.high:
            raise ValueError("low cannot exceed high")
        return self


class MarketSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    timestamp: datetime
    price: float = Field(gt=0)
    vwap: float = Field(gt=0)
    vwap_slope: float
    relative_volume: float = Field(ge=0)
    stock_return: float
    benchmark_return: float
    sector_return: float
    beta: float = 1.0
    bid_ask_spread_bps: float | None = Field(default=None, ge=0)
    realised_volatility: float = Field(ge=0)
    atr_percentile: float = Field(ge=0.0, le=1.0)
    peer_median_return: float = 0.0

    @field_validator("timestamp")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("timestamp must be timezone-aware")
        return value


class MarketConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    above_vwap: bool
    price_confirmed: bool
    vwap_slope_ok: bool
    relative_volume: float
    volume_confirmed: bool
    sector_confirmed: bool
    market_return_confirmed: bool
    market_adjusted_return: float
    sector_adjusted_return: float
    spread_acceptable: bool
    volatility_safe: bool
    stale_or_priced_in: bool
    reasons: list[str]
    rejection_reasons: list[str]
