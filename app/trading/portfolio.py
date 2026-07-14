"""Portfolio helpers."""

from __future__ import annotations

from app.trading.paper_broker import PaperBroker


def current_exposure(broker: PaperBroker, marks: dict[str, float]) -> float:
    total = broker.portfolio_value(marks)
    if total <= 0:
        return 0.0
    gross = sum(
        position.quantity * marks.get(ticker, position.average_price)
        for ticker, position in broker.positions.items()
    )
    return gross / total
