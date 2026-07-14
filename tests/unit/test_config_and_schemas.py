from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.schemas.signals import OrderRequest


def test_settings_read_environment_at_instance_creation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELATIVE_VOLUME_THRESHOLD", "2.25")
    assert Settings().relative_volume_threshold == 2.25


def test_settings_reject_invalid_thresholds() -> None:
    with pytest.raises(ValueError, match="entity_confidence_threshold"):
        Settings(entity_confidence_threshold=1.1)


def test_order_request_normalizes_and_validates_fields() -> None:
    request = OrderRequest(ticker=" infy ", side="buy", quantity=1)
    assert request.ticker == "INFY"
    assert request.side == "BUY"
    with pytest.raises(ValidationError):
        OrderRequest(ticker="INFY", side="BUY", quantity=1, stop_price=100)
