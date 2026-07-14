from __future__ import annotations

import pytest
from sqlalchemy import text

from app.config import get_settings
from app.database.session import get_engine, session_scope


def test_session_scope_commits_with_configured_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    with monkeypatch.context() as scoped:
        scoped.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
        get_settings.cache_clear()
        get_engine.cache_clear()
        with session_scope() as session:
            assert session.scalar(text("SELECT 1")) == 1
        get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()
