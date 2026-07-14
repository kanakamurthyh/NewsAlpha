"""Market confirmation features."""

from __future__ import annotations

from app.schemas.market import MarketConfirmation


def market_feature_row(confirmation: MarketConfirmation) -> dict[str, float]:
    return {
        "above_vwap": float(confirmation.above_vwap),
        "price_confirmed": float(confirmation.price_confirmed),
        "vwap_slope_ok": float(confirmation.vwap_slope_ok),
        "relative_volume": confirmation.relative_volume,
        "volume_confirmed": float(confirmation.volume_confirmed),
        "sector_confirmed": float(confirmation.sector_confirmed),
        "market_adjusted_return": confirmation.market_adjusted_return,
        "sector_adjusted_return": confirmation.sector_adjusted_return,
        "market_return_confirmed": float(confirmation.market_return_confirmed),
        "spread_acceptable": float(confirmation.spread_acceptable),
        "volatility_safe": float(confirmation.volatility_safe),
        "stale_or_priced_in": float(confirmation.stale_or_priced_in),
    }
