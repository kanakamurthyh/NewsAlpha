"""Hybrid sentiment interface with deterministic fallback."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.schemas.common import SentimentLabel

POSITIVE_WORDS = {
    "wins",
    "win",
    "growth",
    "launch",
    "expansion",
    "buyback",
    "dividend",
    "upgrade",
    "major",
    "large",
    "record",
    "improves",
}
NEGATIVE_WORDS = {
    "penalty",
    "shutdown",
    "fraud",
    "downgrade",
    "lapse",
    "loss",
    "decline",
    "cancellation",
    "disruption",
    "legal",
    "regulator",
}


@dataclass(frozen=True)
class SentimentResult:
    label: SentimentLabel
    score: float
    positive_probability: float
    negative_probability: float
    neutral_probability: float
    model_version: str


class SentimentAnalyzer:
    def analyze(self, headline: str, body: str) -> SentimentResult:
        text = f"{headline} {body}".lower()
        tokens = re.findall(r"[a-z]+", text)
        pos = sum(token in POSITIVE_WORDS for token in tokens)
        neg = sum(token in NEGATIVE_WORDS for token in tokens)
        raw = (pos - neg) / max(pos + neg, 1)
        if raw > 0.15:
            label = SentimentLabel.POSITIVE
        elif raw < -0.15:
            label = SentimentLabel.NEGATIVE
        else:
            label = SentimentLabel.NEUTRAL
        pos_prob = max(0.05, min(0.90, 0.33 + raw * 0.45))
        neg_prob = max(0.05, min(0.90, 0.33 - raw * 0.45))
        neutral_prob = max(0.05, 1.0 - pos_prob - neg_prob)
        total = pos_prob + neg_prob + neutral_prob
        return SentimentResult(
            label=label,
            score=raw,
            positive_probability=pos_prob / total,
            negative_probability=neg_prob / total,
            neutral_probability=neutral_prob / total,
            model_version="deterministic-finance-lexicon-v1",
        )


class FinBertAnalyzer(SentimentAnalyzer):
    """Optional FinBERT adapter.

    The class imports transformers lazily, so demo mode and tests do not require
    downloading a model. If the dependency or model is unavailable, callers can
    use SentimentAnalyzer with identical output contracts.
    """

    def __init__(self, model_name: str = "ProsusAI/finbert") -> None:
        self.model_name = model_name
        try:
            from transformers import pipeline  # type: ignore[import-not-found]
        except Exception as exc:  # pragma: no cover - optional dependency path
            raise RuntimeError("FinBERT requires transformers to be installed") from exc
        pipeline_factory: Any = pipeline
        self._pipeline: Any = pipeline_factory("sentiment-analysis", model=model_name)

    def analyze(self, headline: str, body: str) -> SentimentResult:  # pragma: no cover
        raw_results = self._pipeline(f"{headline}\n{body[:2000]}", top_k=None)
        if raw_results and isinstance(raw_results[0], list):
            raw_results = raw_results[0]
        probabilities = {label.value: 0.0 for label in SentimentLabel}
        id_to_label = getattr(self._pipeline.model.config, "id2label", {})
        for result in raw_results:
            raw_label = str(result["label"])
            if raw_label.upper().startswith("LABEL_"):
                index = int(raw_label.rsplit("_", 1)[1])
                raw_label = str(id_to_label.get(index, raw_label))
            normalized = raw_label.lower()
            if normalized in probabilities:
                probabilities[normalized] = float(result["score"])
        total = sum(probabilities.values())
        if total <= 0:
            raise RuntimeError("FinBERT returned no recognized sentiment labels")
        probabilities = {name: value / total for name, value in probabilities.items()}
        label = SentimentLabel(max(probabilities, key=lambda name: probabilities[name]))
        signed = probabilities["positive"] - probabilities["negative"]
        return SentimentResult(
            label=label,
            score=signed,
            positive_probability=probabilities["positive"],
            negative_probability=probabilities["negative"],
            neutral_probability=probabilities["neutral"],
            model_version=f"finbert:{self.model_name}",
        )
