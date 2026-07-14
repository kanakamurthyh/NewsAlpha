"""Model evaluation utilities."""

from __future__ import annotations


def precision_at_threshold(
    probabilities: list[float], labels: list[int], threshold: float
) -> float:
    selected = [
        (prob, label)
        for prob, label in zip(probabilities, labels, strict=True)
        if prob >= threshold
    ]
    if not selected:
        return 0.0
    return sum(label for _, label in selected) / len(selected)
