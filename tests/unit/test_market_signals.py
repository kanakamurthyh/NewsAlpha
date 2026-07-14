from __future__ import annotations

from datetime import timedelta

from app.collectors.market_data import DemoMarketDataProvider
from app.config import Settings
from app.schemas.common import ImpactDirection, RecommendationAction
from app.schemas.events import ExtractedEvent
from app.schemas.market import MarketConfirmation
from app.schemas.signals import TextualSignal
from app.signals.market_confirmation import confirm_market
from app.signals.signal_fusion import fuse_signal


def test_market_confirmation_requires_same_time_volume_and_vwap() -> None:
    settings = Settings()
    provider = DemoMarketDataProvider(settings)
    snapshot = provider.snapshot("RELIANCE")
    source_ts = snapshot.timestamp - timedelta(minutes=30)
    confirmation = confirm_market(
        snapshot, ImpactDirection.BULLISH, source_ts, snapshot.timestamp, settings
    )
    assert confirmation.above_vwap
    assert confirmation.volume_confirmed
    assert confirmation.market_adjusted_return > 0


def test_demo_market_snapshot_is_stable_across_repeated_calls() -> None:
    provider = DemoMarketDataProvider(Settings())
    first = provider.snapshot("RELIANCE")
    provider.snapshot("INFY")
    second = provider.snapshot("RELIANCE")
    assert first == second


def test_market_confirmation_rejects_news_from_the_future() -> None:
    settings = Settings()
    snapshot = DemoMarketDataProvider(settings).snapshot("RELIANCE")
    confirmation = confirm_market(
        snapshot,
        ImpactDirection.BULLISH,
        snapshot.timestamp + timedelta(minutes=1),
        snapshot.timestamp,
        settings,
    )
    assert confirmation.stale_or_priced_in
    assert "news timestamp is later than the market snapshot" in confirmation.rejection_reasons


def test_no_trade_when_price_confirmation_missing() -> None:
    settings = Settings()
    event = ExtractedEvent(
        ticker="INFY",
        event_type="PRODUCT_LAUNCH",
        event_time=DemoMarketDataProvider(settings).snapshot("INFY").timestamp,
        sentiment="positive",
        sentiment_score=0.9,
        impact_direction="bullish",
        impact_magnitude=0.8,
        entity_confidence=0.95,
        source_reliability=0.9,
        evidence=["launch"],
    )
    textual = TextualSignal(sentiment="positive", score=0.9, event_impact=0.8, novelty=0.9)
    market = MarketConfirmation(
        above_vwap=True,
        price_confirmed=True,
        vwap_slope_ok=True,
        relative_volume=0.8,
        volume_confirmed=False,
        sector_confirmed=True,
        market_return_confirmed=True,
        market_adjusted_return=0.01,
        sector_adjusted_return=0.01,
        spread_acceptable=True,
        volatility_safe=True,
        stale_or_priced_in=False,
        reasons=[],
        rejection_reasons=["relative volume is below threshold"],
    )
    action, confidence, _, rejections = fuse_signal(event, textual, market, settings)
    assert action == RecommendationAction.NO_TRADE
    assert confidence <= 0.45
    assert rejections
