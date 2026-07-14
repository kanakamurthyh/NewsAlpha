"""Runtime configuration for NewsAlpha.

Settings are intentionally environment-driven. Demo mode is enabled by default
so the project can run without paid data, broker, NLP, or LLM credentials.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default
    return float(raw)


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    return int(raw)


def _get_optional(name: str) -> str | None:
    raw = os.getenv(name)
    if raw is None:
        return None
    value = raw.strip()
    return value or None


def _get_csv(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = os.getenv(name)
    if raw is None:
        return default
    return tuple(value.strip() for value in raw.split(",") if value.strip())


@dataclass(frozen=True)
class Settings:
    app_name: str = "NewsAlpha"
    environment: str = field(default_factory=lambda: os.getenv("NEWSALPHA_ENV", "demo"))
    demo_mode: bool = field(default_factory=lambda: _get_bool("NEWSALPHA_DEMO_MODE", True))
    log_level: str = field(default_factory=lambda: os.getenv("NEWSALPHA_LOG_LEVEL", "INFO"))
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://newsalpha:newsalpha@postgres:5432/newsalpha",
        )
    )
    auth_token: str | None = field(default_factory=lambda: _get_optional("NEWSALPHA_ADMIN_TOKEN"))
    allow_live_trading: bool = field(
        default_factory=lambda: _get_bool("NEWSALPHA_ALLOW_LIVE_TRADING", False)
    )
    live_trading_ack: str | None = field(
        default_factory=lambda: _get_optional("NEWSALPHA_LIVE_TRADING_ACK")
    )
    default_exchange: str = field(default_factory=lambda: os.getenv("NEWSALPHA_EXCHANGE", "NSE"))
    timezone: str = field(default_factory=lambda: os.getenv("NEWSALPHA_TIMEZONE", "Asia/Kolkata"))
    allowed_origins: tuple[str, ...] = field(
        default_factory=lambda: _get_csv(
            "NEWSALPHA_ALLOWED_ORIGINS",
            ("http://localhost:8501", "http://127.0.0.1:8501"),
        )
    )
    entity_confidence_threshold: float = field(
        default_factory=lambda: _get_float("ENTITY_CONFIDENCE_THRESHOLD", 0.78)
    )
    source_reliability_threshold: float = field(
        default_factory=lambda: _get_float("SOURCE_RELIABILITY_THRESHOLD", 0.70)
    )
    bullish_sentiment_threshold: float = field(
        default_factory=lambda: _get_float("BULLISH_SENTIMENT_THRESHOLD", 0.60)
    )
    bearish_sentiment_threshold: float = field(
        default_factory=lambda: _get_float("BEARISH_SENTIMENT_THRESHOLD", -0.60)
    )
    relative_volume_threshold: float = field(
        default_factory=lambda: _get_float("RELATIVE_VOLUME_THRESHOLD", 1.50)
    )
    market_adjusted_return_threshold: float = field(
        default_factory=lambda: _get_float("MARKET_ADJUSTED_RETURN_THRESHOLD", 0.002)
    )
    spread_threshold_bps: float = field(
        default_factory=lambda: _get_float("SPREAD_THRESHOLD_BPS", 30.0)
    )
    vwap_slope_threshold: float = field(
        default_factory=lambda: _get_float("VWAP_SLOPE_THRESHOLD", 0.0)
    )
    news_max_age_minutes: int = field(default_factory=lambda: _get_int("NEWS_MAX_AGE_MINUTES", 240))
    risk_per_trade: float = field(default_factory=lambda: _get_float("RISK_PER_TRADE", 0.005))
    max_portfolio_exposure: float = field(
        default_factory=lambda: _get_float("MAX_PORTFOLIO_EXPOSURE", 0.60)
    )
    max_open_positions: int = field(default_factory=lambda: _get_int("MAX_OPEN_POSITIONS", 8))
    max_sector_exposure: float = field(
        default_factory=lambda: _get_float("MAX_SECTOR_EXPOSURE", 0.25)
    )
    max_daily_loss: float = field(default_factory=lambda: _get_float("MAX_DAILY_LOSS", 0.02))
    paper_starting_cash: float = field(
        default_factory=lambda: _get_float("PAPER_STARTING_CASH", 1_000_000.0)
    )
    deterministic_seed: int = field(default_factory=lambda: _get_int("DETERMINISTIC_SEED", 42))

    def __post_init__(self) -> None:
        bounded = {
            "entity_confidence_threshold": self.entity_confidence_threshold,
            "source_reliability_threshold": self.source_reliability_threshold,
            "max_portfolio_exposure": self.max_portfolio_exposure,
            "max_sector_exposure": self.max_sector_exposure,
            "max_daily_loss": self.max_daily_loss,
        }
        for name, value in bounded.items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be between 0 and 1")
        if not -1.0 <= self.bearish_sentiment_threshold < self.bullish_sentiment_threshold <= 1.0:
            raise ValueError("sentiment thresholds must be ordered within [-1, 1]")
        non_negative = {
            "relative_volume_threshold": self.relative_volume_threshold,
            "market_adjusted_return_threshold": self.market_adjusted_return_threshold,
            "spread_threshold_bps": self.spread_threshold_bps,
            "vwap_slope_threshold": self.vwap_slope_threshold,
            "risk_per_trade": self.risk_per_trade,
        }
        for name, value in non_negative.items():
            if value < 0:
                raise ValueError(f"{name} must be non-negative")
        if self.news_max_age_minutes < 0 or self.max_open_positions <= 0:
            raise ValueError("age and position limits must be positive")
        if self.paper_starting_cash <= 0:
            raise ValueError("paper_starting_cash must be positive")
        if self.risk_per_trade > 1:
            raise ValueError("risk_per_trade cannot exceed 1")
        if self.max_sector_exposure > self.max_portfolio_exposure:
            raise ValueError("max_sector_exposure cannot exceed max_portfolio_exposure")
        try:
            ZoneInfo(self.timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"unknown timezone: {self.timezone}") from exc

    @property
    def live_trading_enabled(self) -> bool:
        return self.allow_live_trading and self.live_trading_ack == "I_ACCEPT_LIVE_RISK"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
