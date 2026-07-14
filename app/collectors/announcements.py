"""Official corporate-announcement adapters."""

from __future__ import annotations

from datetime import UTC, datetime

from app.collectors.base import BaseCollector, stable_content_hash
from app.schemas.common import SourceReliability
from app.schemas.news import CollectedItem


class DemoAnnouncementCollector(BaseCollector):
    name = "demo_exchange_announcements"

    def collect(self) -> list[CollectedItem]:
        headline = "Tata Motors announces temporary plant shutdown for maintenance"
        body = (
            "Tata Motors informed the exchange of a temporary plant shutdown for planned "
            "maintenance. The company expects production to resume next week."
        )
        publication_ts = datetime(2026, 7, 12, 4, 0, tzinfo=UTC)
        raw_hash = stable_content_hash([headline, body])
        return [
            CollectedItem(
                source=self.name,
                source_reliability=SourceReliability.OFFICIAL_EXCHANGE,
                document_id="DEMO-NSE-ANN-001",
                headline=headline,
                body=body,
                publication_ts=publication_ts,
                ingestion_ts=datetime(2026, 7, 12, 4, 20, tzinfo=UTC),
                exchange_ts=publication_ts,
                author_or_org="Demo NSE corporate filings",
                language="en",
                related_tickers=["TATAMOTORS"],
                raw_source_hash=raw_hash,
                processing_status="collected",
                is_demo=True,
                item_type="announcement",
            )
        ]
