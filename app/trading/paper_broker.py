"""Deterministic paper broker."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import count
from threading import RLock

from app.trading.positions import Position


@dataclass(frozen=True)
class Fill:
    order_id: str
    ticker: str
    side: str
    quantity: int
    price: float
    timestamp: datetime
    realised_pnl: float = 0.0


@dataclass(frozen=True)
class Order:
    order_id: str
    ticker: str
    side: str
    quantity: int
    order_type: str
    status: str
    reason: str | None = None


@dataclass
class PaperBroker:
    cash: float
    slippage_bps: float = 5.0
    spread_bps: float = 10.0
    positions: dict[str, Position] = field(default_factory=dict)
    fills: list[Fill] = field(default_factory=list)
    orders: list[Order] = field(default_factory=list)
    kill_switch: bool = False
    realised_pnl: float = 0.0
    starting_cash: float = field(init=False)
    _counter: count = field(default_factory=lambda: count(1), init=False, repr=False)
    _lock: RLock = field(default_factory=RLock, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.cash <= 0:
            raise ValueError("paper cash must be positive")
        if self.slippage_bps < 0 or self.spread_bps < 0:
            raise ValueError("slippage and spread must be non-negative")
        self.starting_cash = self.cash

    def submit_order(
        self,
        *,
        ticker: str,
        side: str,
        quantity: int,
        price: float,
        order_type: str = "market",
        limit_price: float | None = None,
    ) -> Order:
        with self._lock:
            order_id = f"PAPER-{next(self._counter):06d}"
            ticker = ticker.strip().upper()
            side = side.upper()
            order_type = order_type.lower()
            if side not in {"BUY", "SELL"}:
                return self._reject(order_id, ticker, side, quantity, order_type, "invalid side")
            if order_type not in {"market", "limit"}:
                return self._reject(
                    order_id, ticker, side, quantity, order_type, "unsupported order type"
                )
            if self.kill_switch:
                return self._reject(
                    order_id, ticker, side, quantity, order_type, "kill switch enabled"
                )
            if quantity <= 0 or price <= 0:
                return self._reject(
                    order_id,
                    ticker,
                    side,
                    quantity,
                    order_type,
                    "invalid order size or price",
                )
            fill_price = self._fill_price(side, price)
            if order_type == "limit":
                if limit_price is None:
                    return self._reject(
                        order_id, ticker, side, quantity, order_type, "limit price required"
                    )
                if side == "BUY" and fill_price > limit_price:
                    return self._reject(
                        order_id, ticker, side, quantity, order_type, "buy limit not reached"
                    )
                if side == "SELL" and fill_price < limit_price:
                    return self._reject(
                        order_id, ticker, side, quantity, order_type, "sell limit not reached"
                    )
            notional = fill_price * quantity
            if side == "BUY" and notional > self.cash:
                return self._reject(
                    order_id, ticker, side, quantity, order_type, "insufficient paper cash"
                )
            position = self.positions.get(ticker)
            if side == "SELL" and (position is None or position.quantity < quantity):
                return self._reject(
                    order_id, ticker, side, quantity, order_type, "insufficient paper position"
                )
            if position is None:
                position = Position(ticker=ticker)
                self.positions[ticker] = position
            if side == "BUY":
                self.cash -= notional
            else:
                self.cash += notional
            realised = position.apply_fill(side, quantity, fill_price)
            self.realised_pnl += realised
            if position.quantity == 0:
                self.positions.pop(ticker, None)
            fill = Fill(
                order_id,
                ticker,
                side,
                quantity,
                fill_price,
                datetime.now(tz=UTC),
                realised,
            )
            self.fills.append(fill)
            order = Order(order_id, ticker, side, quantity, order_type, "filled")
            self.orders.append(order)
            return order

    def _fill_price(self, side: str, price: float) -> float:
        direction = 1 if side == "BUY" else -1
        return price * (1 + direction * (self.slippage_bps + self.spread_bps / 2) / 10_000)

    def estimated_fill_price(self, side: str, price: float) -> float:
        side = side.upper()
        if side not in {"BUY", "SELL"} or price <= 0:
            raise ValueError("a valid side and positive price are required")
        return self._fill_price(side, price)

    @contextmanager
    def locked(self) -> Iterator[None]:
        with self._lock:
            yield

    def _reject(
        self,
        order_id: str,
        ticker: str,
        side: str,
        quantity: int,
        order_type: str,
        reason: str,
    ) -> Order:
        order = Order(order_id, ticker, side, quantity, order_type, "rejected", reason)
        self.orders.append(order)
        return order

    def portfolio_value(self, marks: dict[str, float]) -> float:
        with self._lock:
            value = self.cash
            for ticker, position in self.positions.items():
                value += position.quantity * marks.get(ticker, position.average_price)
            return value

    def unrealised_pnl(self, marks: dict[str, float]) -> float:
        with self._lock:
            return sum(
                (marks.get(ticker, position.average_price) - position.average_price)
                * position.quantity
                for ticker, position in self.positions.items()
            )

    def positions_snapshot(self) -> dict[str, Position]:
        with self._lock:
            return {
                ticker: Position(
                    ticker=position.ticker,
                    quantity=position.quantity,
                    average_price=position.average_price,
                )
                for ticker, position in self.positions.items()
            }

    def trades_snapshot(self) -> tuple[list[Order], list[Fill]]:
        with self._lock:
            return list(self.orders), list(self.fills)

    def enable_kill_switch(self) -> None:
        with self._lock:
            self.kill_switch = True
