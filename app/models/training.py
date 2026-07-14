"""Small auditable trade-quality classifier training."""

from __future__ import annotations

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import TimeSeriesSplit

FEATURE_NAMES = ["sentiment_score", "impact_magnitude", "relative_volume", "market_adjusted_return"]


def train_demo_model() -> dict[str, object]:
    rng = np.random.default_rng(42)
    x = rng.normal(size=(80, len(FEATURE_NAMES)))
    x[:, 0] += np.linspace(-1.0, 1.0, 80)
    y = ((x[:, 0] + 0.6 * x[:, 2] + x[:, 3]) > np.median(x[:, 0] + 0.6 * x[:, 2] + x[:, 3])).astype(
        int
    )
    split = TimeSeriesSplit(n_splits=4)
    aucs: list[float] = []
    for train_idx, test_idx in split.split(x):
        model = LogisticRegression(class_weight="balanced", random_state=42)
        calibrated = CalibratedClassifierCV(model, cv=2)
        calibrated.fit(x[train_idx], y[train_idx])
        probabilities = calibrated.predict_proba(x[test_idx])[:, 1]
        aucs.append(float(roc_auc_score(y[test_idx], probabilities)))
    return {
        "model_type": "calibrated_logistic_regression",
        "features": FEATURE_NAMES,
        "validation_auc_mean": sum(aucs) / len(aucs),
        "validation_auc_folds": aucs,
        "samples": len(x),
        "split": "time_series",
        "deployed": False,
        "demo_notice": "Synthetic labels for pipeline verification only.",
    }
