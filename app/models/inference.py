"""Trade-quality inference helpers."""

from __future__ import annotations


def rule_based_trade_quality(features: dict[str, float]) -> float:
    """Return a bounded, direction-agnostic fallback quality score.

    This is an auditable heuristic, not a calibrated probability.
    """
    score = 0.10
    score += min(0.20, abs(features.get("sentiment_score", 0.0)) * 0.20)
    score += min(0.15, features.get("impact_magnitude", 0.0) * 0.15)
    score += min(0.25, features.get("relative_volume", 0.0) / 10)
    score += 0.10 if features.get("price_confirmed", 0.0) else 0.0
    score += 0.10 if features.get("sector_confirmed", 0.0) else 0.0
    score += 0.10 if features.get("market_return_confirmed", 0.0) else 0.0
    return max(0.0, min(1.0, score))
