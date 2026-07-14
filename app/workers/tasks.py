"""Synchronous task entry points.

A queue adapter is intentionally not claimed here: callers may wrap these
functions in their chosen worker system once durable job semantics exist.
"""

from __future__ import annotations

from app.services.pipeline import NewsAlphaPipeline


def run_ingestion_task() -> dict[str, int]:
    state = NewsAlphaPipeline().run_ingestion()
    return {
        "items": len(state.items),
        "events": len(state.events),
        "signals": len(state.recommendations),
    }
