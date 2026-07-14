"""Configurable risk controls."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import Settings


@dataclass(frozen=True)
class RiskDecision:
    accepted: bool
    quantity: int
    reasons: list[str]


class RiskManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def position_size(
        self,
        *,
        portfolio_value: float,
        price: float,
        atr: float,
        open_positions: int,
        current_exposure: float,
        daily_pnl: float,
        kill_switch: bool = False,
    ) -> RiskDecision:
        reasons: list[str] = []
        if portfolio_value <= 0:
            reasons.append("portfolio value must be positive")
        if kill_switch:
            reasons.append("global kill switch is enabled")
        if open_positions >= self.settings.max_open_positions:
            reasons.append("maximum open positions reached")
        if current_exposure >= self.settings.max_portfolio_exposure:
            reasons.append("maximum portfolio exposure reached")
        if daily_pnl <= -portfolio_value * self.settings.max_daily_loss:
            reasons.append("maximum daily loss reached")
        if price <= 0 or atr <= 0:
            reasons.append("valid price and ATR are required")
        if reasons:
            return RiskDecision(False, 0, reasons)
        risk_amount = portfolio_value * self.settings.risk_per_trade
        quantity = int(risk_amount / atr)
        remaining_exposure = max(0.0, self.settings.max_portfolio_exposure - current_exposure)
        max_affordable = int((portfolio_value * remaining_exposure) / price)
        final_quantity = max(0, min(quantity, max_affordable))
        if final_quantity <= 0:
            return RiskDecision(False, 0, ["no remaining risk or exposure capacity"])
        return RiskDecision(True, final_quantity, ["risk checks passed"])

    def validate_order(
        self,
        *,
        side: str,
        quantity: int,
        estimated_price: float,
        portfolio_value: float,
        open_positions: int,
        is_new_position: bool,
        gross_exposure: float,
        sector_exposure: float,
        daily_pnl: float,
        starting_equity: float | None = None,
        kill_switch: bool = False,
    ) -> RiskDecision:
        reasons: list[str] = []
        side = side.upper()
        if side not in {"BUY", "SELL"}:
            reasons.append("side must be BUY or SELL")
        if quantity <= 0 or estimated_price <= 0 or portfolio_value <= 0:
            reasons.append("quantity, price and portfolio value must be positive")
        if kill_switch:
            reasons.append("global kill switch is enabled")
        if side == "BUY" and not reasons:
            notional = quantity * estimated_price
            loss_limit_base = starting_equity or portfolio_value
            if daily_pnl <= -loss_limit_base * self.settings.max_daily_loss:
                reasons.append("maximum daily loss reached")
            if is_new_position and open_positions >= self.settings.max_open_positions:
                reasons.append("maximum open positions reached")
            if gross_exposure + notional > portfolio_value * self.settings.max_portfolio_exposure:
                reasons.append("order would exceed maximum portfolio exposure")
            if sector_exposure + notional > portfolio_value * self.settings.max_sector_exposure:
                reasons.append("order would exceed maximum sector exposure")
        if reasons:
            return RiskDecision(False, 0, reasons)
        return RiskDecision(True, quantity, ["risk checks passed"])
