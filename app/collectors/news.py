"""Permitted-news collection adapters."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TypedDict

from app.collectors.base import BaseCollector, stable_content_hash
from app.schemas.common import SourceReliability
from app.schemas.news import CollectedItem


class DemoNewsRow(TypedDict):
    headline: str
    body: str
    publication_ts: datetime
    related_tickers: list[str]
    author_or_org: str


class DemoNewsCollector(BaseCollector):
    name = "demo_permitted_news"

    def collect(self) -> list[CollectedItem]:
        ingestion_ts = datetime(2026, 7, 12, 4, 45, tzinfo=UTC)
        rows: list[DemoNewsRow] = [
            {
                "headline": "Reliance Industries wins large green energy equipment order",
                "body": (
                    "Reliance Industries said it received a large order for green energy "
                    "equipment. The company did not disclose the contract value, but said "
                    "execution will begin this quarter."
                ),
                "publication_ts": datetime(2026, 7, 12, 4, 5, tzinfo=UTC),
                "related_tickers": ["RELIANCE"],
                "author_or_org": "Demo permitted feed",
            },
            {
                "headline": "HDFC Bank faces regulator penalty over reporting lapse",
                "body": (
                    "The regulator imposed a penalty on HDFC Bank for a reporting lapse. "
                    "The bank said the matter is operational and not expected to affect customers."
                ),
                "publication_ts": datetime(2026, 7, 12, 4, 8, tzinfo=UTC),
                "related_tickers": ["HDFCBANK"],
                "author_or_org": "Demo permitted feed",
            },
            {
                "headline": "Infosys launches AI services platform for global enterprises",
                "body": (
                    "Infosys announced a product launch for an AI services platform. "
                    "Management did not provide revenue guidance or customer commitments."
                ),
                "publication_ts": datetime(2026, 7, 12, 3, 50, tzinfo=UTC),
                "related_tickers": ["INFY"],
                "author_or_org": "Demo permitted feed",
            },
        ]
        items: list[CollectedItem] = []
        for idx, row in enumerate(rows, start=1):
            raw_hash = stable_content_hash([row["headline"], row["body"]])
            items.append(
                CollectedItem(
                    source=self.name,
                    source_reliability=SourceReliability.DEMO_SYNTHETIC,
                    original_url=f"https://demo.newsalpha.local/news/{idx}",
                    headline=row["headline"],
                    body=row["body"],
                    publication_ts=row["publication_ts"],
                    ingestion_ts=ingestion_ts,
                    exchange_ts=None,
                    author_or_org=row["author_or_org"],
                    language="en",
                    related_tickers=row["related_tickers"],
                    raw_source_hash=raw_hash,
                    processing_status="collected",
                    is_demo=True,
                )
            )
        return items
