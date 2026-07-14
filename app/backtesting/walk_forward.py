"""Purged time-series split helpers."""

from __future__ import annotations

from collections.abc import Iterator


def purged_walk_forward_indices(
    n_samples: int,
    *,
    train_size: int,
    test_size: int,
    embargo: int = 0,
) -> Iterator[tuple[list[int], list[int]]]:
    if n_samples < 0:
        raise ValueError("n_samples must be non-negative")
    if train_size <= 0 or test_size <= 0:
        raise ValueError("train_size and test_size must be positive")
    if embargo < 0:
        raise ValueError("embargo must be non-negative")
    start = 0
    while start + train_size + embargo + test_size <= n_samples:
        train = list(range(start, start + train_size))
        test_start = start + train_size + embargo
        test = list(range(test_start, test_start + test_size))
        yield train, test
        start += test_size
