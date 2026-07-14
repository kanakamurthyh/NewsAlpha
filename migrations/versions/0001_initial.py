"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-12
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "securities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker", sa.String(length=32), nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("exchange", sa.String(length=32), nullable=False),
        sa.Column("sector", sa.String(length=128), nullable=False),
        sa.Column("industry", sa.String(length=128), nullable=False),
        sa.Column("benchmark_index", sa.String(length=64), nullable=False),
        sa.Column("sector_index", sa.String(length=64), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_securities_ticker", "securities", ["ticker"], unique=True)
    op.create_table(
        "articles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(length=128), nullable=False),
        sa.Column("source_reliability", sa.String(length=64), nullable=False),
        sa.Column("original_url", sa.Text(), nullable=True),
        sa.Column("headline", sa.String(length=500), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("publication_ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingestion_ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("exchange_ts", sa.DateTime(timezone=True), nullable=True),
        sa.Column("raw_source_hash", sa.String(length=128), nullable=False),
        sa.Column("primary_ticker", sa.String(length=32), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.UniqueConstraint("raw_source_hash", name="uq_articles_raw_source_hash"),
    )
    op.create_index("ix_articles_pub_ticker", "articles", ["publication_ts", "primary_ticker"])
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("article_id", sa.Integer(), sa.ForeignKey("articles.id"), nullable=False),
        sa.Column("ticker", sa.String(length=32), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("impact_direction", sa.String(length=32), nullable=False),
        sa.Column("impact_magnitude", sa.Float(), nullable=False),
        sa.Column("entity_confidence", sa.Float(), nullable=False),
        sa.Column("model_version", sa.String(length=128), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("events")
    op.drop_table("articles")
    op.drop_table("securities")
