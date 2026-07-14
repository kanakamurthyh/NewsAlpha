"""add query indexes declared by ORM models

Revision ID: 0002_add_query_indexes
Revises: 0001_initial
Create Date: 2026-07-14
"""

from __future__ import annotations

from alembic import op

revision = "0002_add_query_indexes"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_articles_source", "articles", ["source"])
    op.create_index("ix_articles_publication_ts", "articles", ["publication_ts"])
    op.create_index("ix_articles_primary_ticker", "articles", ["primary_ticker"])
    op.create_index("ix_events_article_id", "events", ["article_id"])
    op.create_index("ix_events_ticker", "events", ["ticker"])
    op.create_index("ix_events_event_type", "events", ["event_type"])


def downgrade() -> None:
    op.drop_index("ix_events_event_type", table_name="events")
    op.drop_index("ix_events_ticker", table_name="events")
    op.drop_index("ix_events_article_id", table_name="events")
    op.drop_index("ix_articles_primary_ticker", table_name="articles")
    op.drop_index("ix_articles_publication_ts", table_name="articles")
    op.drop_index("ix_articles_source", table_name="articles")
