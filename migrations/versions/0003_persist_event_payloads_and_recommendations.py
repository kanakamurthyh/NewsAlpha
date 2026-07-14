"""persist complete event payloads and recommendations

Revision ID: 0003_persist_signals
Revises: 0002_add_query_indexes
Create Date: 2026-07-14
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003_persist_signals"
down_revision = "0002_add_query_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "events",
        sa.Column(
            "payload_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.create_unique_constraint(
        "uq_events_article_ticker_type_model",
        "events",
        ["article_id", "ticker", "event_type", "model_version"],
    )
    op.create_table(
        "recommendations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("signal_id", sa.String(length=64), nullable=False),
        sa.Column("ticker", sa.String(length=32), nullable=False),
        sa.Column("recommendation", sa.String(length=32), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "payload_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
    )
    op.create_index("ix_recommendations_signal_id", "recommendations", ["signal_id"], unique=True)
    op.create_index("ix_recommendations_ticker", "recommendations", ["ticker"])
    op.create_index("ix_recommendations_recommendation", "recommendations", ["recommendation"])
    op.create_index("ix_recommendations_generated_at", "recommendations", ["generated_at"])


def downgrade() -> None:
    op.drop_table("recommendations")
    op.drop_constraint("uq_events_article_ticker_type_model", "events", type_="unique")
    op.drop_column("events", "payload_json")
