"""Feature assembly."""

from __future__ import annotations


def merge_features(*rows: dict[str, float]) -> dict[str, float]:
    merged: dict[str, float] = {}
    for row in rows:
        duplicates = merged.keys() & row.keys()
        if duplicates:
            names = ", ".join(sorted(duplicates))
            raise ValueError(f"duplicate feature names: {names}")
        merged.update(row)
    return merged
