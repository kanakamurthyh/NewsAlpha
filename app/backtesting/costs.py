"""Configurable transaction cost models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CostProfile:
    brokerage_bps: float = 3.0
    taxes_bps: float = 2.0
    slippage_bps: float = 5.0
    spread_bps: float = 10.0

    def __post_init__(self) -> None:
        if min(self.brokerage_bps, self.taxes_bps, self.slippage_bps, self.spread_bps) < 0:
            raise ValueError("transaction cost components must be non-negative")

    def round_trip_cost(self, notional: float) -> float:
        if notional < 0:
            raise ValueError("notional must be non-negative")
        total_bps = 2 * (self.brokerage_bps + self.taxes_bps + self.slippage_bps) + self.spread_bps
        return notional * total_bps / 10_000
