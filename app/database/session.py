"""Database session factory."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from typing import Any

from app.config import get_settings


@lru_cache(maxsize=1)
def get_engine() -> Any:
    try:
        from sqlalchemy import create_engine
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise RuntimeError("SQLAlchemy is required for database sessions") from exc
    return create_engine(get_settings().database_url, pool_pre_ping=True)


@contextmanager
def session_scope() -> Iterator[Any]:
    try:
        from sqlalchemy.orm import Session
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise RuntimeError("SQLAlchemy is required for database sessions") from exc
    engine = get_engine()
    with Session(engine) as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
