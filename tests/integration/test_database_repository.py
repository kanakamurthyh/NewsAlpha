from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.database.models import ArticleOrm, Base, EventOrm, RecommendationOrm
from app.database.repositories import SqlAlchemyRepository
from app.services.pipeline import NewsAlphaPipeline


def test_sqlalchemy_repository_is_idempotent() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    try:
        Base.metadata.create_all(engine)

        @contextmanager
        def session_factory() -> Iterator[Session]:
            with Session(engine) as session:
                try:
                    yield session
                    session.commit()
                except Exception:
                    session.rollback()
                    raise

        repository = SqlAlchemyRepository(session_factory)
        pipeline = NewsAlphaPipeline(repository=repository)
        assert len(pipeline.run_demo_ingestion().recommendations) == 4
        assert len(pipeline.run_demo_ingestion().recommendations) == 4
        assert len(repository.list_recommendations()) == 4

        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(ArticleOrm)) == 4
            assert session.scalar(select(func.count()).select_from(EventOrm)) == 4
            assert session.scalar(select(func.count()).select_from(RecommendationOrm)) == 4
    finally:
        engine.dispose()
