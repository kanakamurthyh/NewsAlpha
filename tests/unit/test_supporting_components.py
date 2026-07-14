from __future__ import annotations

import pytest

from app.backtesting.metrics import max_drawdown, profit_factor, sharpe_ratio
from app.backtesting.walk_forward import purged_walk_forward_indices
from app.features.feature_pipeline import merge_features
from app.logging import _redact_value, redact
from app.models.evaluation import precision_at_threshold
from app.models.inference import rule_based_trade_quality
from app.models.registry import InMemoryModelRegistry, ModelVersion
from app.models.training import train_demo_model
from app.monitoring.metrics import MetricsRegistry


def test_feature_merge_rejects_silent_overwrites() -> None:
    assert merge_features({"a": 1.0}, {"b": 2.0}) == {"a": 1.0, "b": 2.0}
    with pytest.raises(ValueError, match="duplicate feature"):
        merge_features({"a": 1.0}, {"a": 2.0})


def test_model_and_metric_helpers_cover_edge_cases() -> None:
    assert precision_at_threshold([0.9, 0.2], [1, 0], 0.8) == 1.0
    assert precision_at_threshold([0.1], [1], 0.8) == 0.0
    assert (
        0
        <= rule_based_trade_quality(
            {"sentiment_score": -1.0, "price_confirmed": 1.0, "impact_magnitude": 0.8}
        )
        <= 1
    )
    assert max_drawdown([100.0, 120.0, 90.0]) == 0.25
    assert sharpe_ratio([]) == 0.0
    assert profit_factor([10.0]) is None


def test_registry_metrics_and_walk_forward_validate_state() -> None:
    registry = InMemoryModelRegistry()
    version = ModelVersion(name="quality", version="1", stage="demo")
    registry.register(version)
    assert registry.latest("quality") == version
    with pytest.raises(ValueError, match="unique"):
        registry.register(version)

    metrics = MetricsRegistry()
    metrics.increment("processed", 2)
    assert metrics.snapshot() == {"processed": 2}
    with pytest.raises(ValueError):
        metrics.increment("processed", -1)

    folds = list(purged_walk_forward_indices(12, train_size=5, test_size=2, embargo=1))
    assert folds[0] == ([0, 1, 2, 3, 4], [6, 7])
    with pytest.raises(ValueError):
        list(purged_walk_forward_indices(10, train_size=0, test_size=2))


def test_demo_training_is_explicitly_not_deployed() -> None:
    result = train_demo_model()
    assert result["deployed"] is False
    assert result["samples"] == 80
    assert len(result["validation_auc_folds"]) == 4


def test_logging_redacts_nested_secrets_and_database_urls() -> None:
    assert redact("token=abc") == "token=***"
    assert redact("postgresql://user:pass@db/name") == "postgresql://user:***@db/name"
    assert _redact_value({"password": "hidden", "nested": ["secret=value"]}) == {
        "password": "***",
        "nested": ["secret=***"],
    }
