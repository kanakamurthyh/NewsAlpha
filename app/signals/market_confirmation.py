"""Price and volume confirmation rules."""

from __future__ import annotations

from datetime import datetime

from app.config import Settings
from app.schemas.common import ImpactDirection
from app.schemas.market import MarketConfirmation, MarketSnapshot


def confirm_market(
    snapshot: MarketSnapshot,
    direction: ImpactDirection,
    source_timestamp: datetime,
    generated_at: datetime,
    settings: Settings,
) -> MarketConfirmation:
    if source_timestamp.tzinfo is None or generated_at.tzinfo is None:
        raise ValueError("market confirmation timestamps must be timezone-aware")
    age_minutes = (generated_at - source_timestamp).total_seconds() / 60
    market_adjusted = snapshot.stock_return - snapshot.beta * snapshot.benchmark_return
    sector_adjusted = snapshot.stock_return - snapshot.sector_return
    bullish = direction == ImpactDirection.BULLISH
    bearish = direction == ImpactDirection.BEARISH
    above_vwap = snapshot.price > snapshot.vwap
    price_ok = above_vwap if bullish else (snapshot.price < snapshot.vwap if bearish else False)
    vwap_slope_ok = (
        snapshot.vwap_slope > settings.vwap_slope_threshold
        if bullish
        else (snapshot.vwap_slope < -settings.vwap_slope_threshold if bearish else False)
    )
    volume_confirmed = snapshot.relative_volume >= settings.relative_volume_threshold
    sector_confirmed = (
        sector_adjusted > 0 if bullish else (sector_adjusted < 0 if bearish else False)
    )
    return_ok = (
        market_adjusted > settings.market_adjusted_return_threshold
        if bullish
        else (market_adjusted < -settings.market_adjusted_return_threshold if bearish else False)
    )
    spread_acceptable = (
        snapshot.bid_ask_spread_bps is not None
        and snapshot.bid_ask_spread_bps <= settings.spread_threshold_bps
    )
    volatility_safe = snapshot.atr_percentile <= 0.85 and snapshot.realised_volatility <= 0.01
    timestamp_order_valid = age_minutes >= 0
    fresh = timestamp_order_valid and age_minutes <= settings.news_max_age_minutes
    rejections: list[str] = []
    reasons: list[str] = []
    if price_ok:
        reasons.append("price is on the expected side of VWAP")
    else:
        rejections.append("price is not on the expected side of VWAP")
    if vwap_slope_ok:
        reasons.append("VWAP slope agrees with the event direction")
    else:
        rejections.append("VWAP slope does not agree with the event direction")
    if volume_confirmed:
        reasons.append(f"relative volume is {snapshot.relative_volume:.2f}x same-time median")
    else:
        rejections.append("relative volume is below threshold")
    if sector_confirmed:
        reasons.append("stock return is confirmed relative to its sector")
    else:
        rejections.append("sector-relative confirmation is weak")
    if return_ok:
        reasons.append("market-adjusted return agrees with the event direction")
    else:
        rejections.append("market-adjusted return confirmation is weak")
    if not spread_acceptable:
        rejections.append("spread data is unavailable or wider than allowed")
    if not volatility_safe:
        rejections.append("volatility filter rejected the signal")
    if not timestamp_order_valid:
        rejections.append("news timestamp is later than the market snapshot")
    elif not fresh:
        rejections.append("news is stale for intraday decision support")
    return MarketConfirmation(
        above_vwap=above_vwap,
        price_confirmed=price_ok,
        vwap_slope_ok=vwap_slope_ok,
        relative_volume=snapshot.relative_volume,
        volume_confirmed=volume_confirmed,
        sector_confirmed=sector_confirmed,
        market_return_confirmed=return_ok,
        market_adjusted_return=market_adjusted,
        sector_adjusted_return=sector_adjusted,
        spread_acceptable=spread_acceptable,
        volatility_safe=volatility_safe,
        stale_or_priced_in=not fresh,
        reasons=reasons,
        rejection_reasons=rejections,
    )
