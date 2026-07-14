"""Position accounting."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Position:
    ticker: str
    quantity: int = 0
    average_price: float = 0.0

    def apply_fill(self, side: str, quantity: int, price: float) -> float:
        normalized_side = side.upper()
        if normalized_side not in {"BUY", "SELL"}:
            raise ValueError("side must be BUY or SELL")
        if quantity <= 0 or price <= 0:
            raise ValueError("quantity and price must be positive")
        if normalized_side == "BUY":
            new_quantity = self.quantity + quantity
            self.average_price = (
                (self.quantity * self.average_price + quantity * price) / new_quantity
                if new_quantity
                else 0.0
            )
            self.quantity = new_quantity
            return 0.0
        if quantity > self.quantity:
            raise ValueError("cannot sell more than the current position")
        realised = (price - self.average_price) * quantity
        self.quantity -= quantity
        if self.quantity <= 0:
            self.quantity = 0
            self.average_price = 0.0
        return realised
