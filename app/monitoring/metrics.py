"""Simple in-process metrics for demo mode."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from threading import Lock


@dataclass
class MetricsRegistry:
    counters: Counter[str] = field(default_factory=Counter)
    _lock: Lock = field(default_factory=Lock, init=False, repr=False)

    def increment(self, name: str, amount: int = 1) -> None:
        if not name:
            raise ValueError("metric name is required")
        if amount < 0:
            raise ValueError("counter increments must be non-negative")
        with self._lock:
            self.counters[name] += amount

    def snapshot(self) -> dict[str, int]:
        with self._lock:
            return dict(self.counters)
