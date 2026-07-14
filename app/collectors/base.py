"""Adapter interfaces and ingestion utilities."""

from __future__ import annotations

import hashlib
import re
import time
from abc import ABC, abstractmethod
from collections import deque
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from threading import Lock
from typing import TypeVar

from pydantic import ValidationError

from app.schemas.news import CollectedItem

T = TypeVar("T")


class CollectorError(RuntimeError):
    """Raised when a provider cannot be read safely."""


class BaseCollector(ABC):
    name: str

    @abstractmethod
    def collect(self) -> list[CollectedItem]:
        """Return validated items from the provider."""


def stable_content_hash(parts: Iterable[str]) -> str:
    hasher = hashlib.sha256()
    for part in parts:
        hasher.update(part.strip().lower().encode("utf-8"))
        hasher.update(b"\x1f")
    return hasher.hexdigest()


def retry_with_backoff(
    operation: Callable[[], T],
    *,
    attempts: int = 3,
    base_delay_seconds: float = 0.1,
    retry_exceptions: tuple[type[Exception], ...] = (CollectorError, TimeoutError),
) -> T:
    if attempts <= 0:
        raise ValueError("attempts must be positive")
    if base_delay_seconds < 0:
        raise ValueError("base_delay_seconds must be non-negative")
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return operation()
        except retry_exceptions as exc:
            last_error = exc
            if attempt < attempts - 1:
                time.sleep(base_delay_seconds * (2**attempt))
    assert last_error is not None
    raise last_error


class RateLimiter:
    def __init__(self, min_interval_seconds: float) -> None:
        if min_interval_seconds < 0:
            raise ValueError("min_interval_seconds must be non-negative")
        self.min_interval_seconds = min_interval_seconds
        self._last_call = 0.0
        self._lock = Lock()

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            remaining = self.min_interval_seconds - (now - self._last_call)
            if remaining > 0:
                time.sleep(remaining)
            self._last_call = time.monotonic()


class InMemoryDeduplicator:
    """Content-hash and near-duplicate detector for deterministic demo ingestion."""

    def __init__(self, similarity_threshold: float = 0.86, max_items: int = 10_000) -> None:
        if not 0.0 <= similarity_threshold <= 1.0:
            raise ValueError("similarity_threshold must be between 0 and 1")
        if max_items <= 0:
            raise ValueError("max_items must be positive")
        self.similarity_threshold = similarity_threshold
        self.max_items = max_items
        self._hashes: set[str] = set()
        self._order: deque[str] = deque()
        self._entries: dict[str, set[str]] = {}
        self._token_index: dict[str, set[str]] = {}
        self._lock = Lock()

    def accept(self, item: CollectedItem) -> bool:
        with self._lock:
            if item.raw_source_hash in self._hashes:
                return False
            tokens = self._tokenize(item.headline + " " + item.body)
            candidate_hashes: set[str] = set()
            for token in tokens:
                candidate_hashes.update(self._token_index.get(token, set()))
            if any(
                self._jaccard(tokens, self._entries[old_hash]) >= self.similarity_threshold
                for old_hash in candidate_hashes
            ):
                return False
            if len(self._entries) >= self.max_items:
                old_hash = self._order.popleft()
                old_tokens = self._entries.pop(old_hash)
                self._hashes.discard(old_hash)
                for token in old_tokens:
                    hashes = self._token_index[token]
                    hashes.discard(old_hash)
                    if not hashes:
                        self._token_index.pop(token)
            self._hashes.add(item.raw_source_hash)
            self._order.append(item.raw_source_hash)
            self._entries[item.raw_source_hash] = tokens
            for token in tokens:
                self._token_index.setdefault(token, set()).add(item.raw_source_hash)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hashes.clear()
            self._order.clear()
            self._entries.clear()
            self._token_index.clear()

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        return set(re.findall(r"\b\w{3,}\b", text.lower()))

    @staticmethod
    def _jaccard(left: set[str], right: set[str]) -> float:
        if not left or not right:
            return 0.0
        return len(left & right) / len(left | right)


def validate_item(raw: dict[str, object]) -> CollectedItem:
    try:
        return CollectedItem.model_validate(raw)
    except ValidationError as exc:
        raise CollectorError(f"invalid collected item: {exc}") from exc


def utc_now() -> datetime:
    return datetime.now(tz=UTC)
