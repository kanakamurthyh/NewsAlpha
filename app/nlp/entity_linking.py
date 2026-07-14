"""Security master and deterministic entity linking."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from app.schemas.events import EntityLink
from app.schemas.news import Security


class SecurityMaster:
    def __init__(self, securities: list[Security]) -> None:
        tickers = [security.ticker for security in securities]
        if len(tickers) != len(set(tickers)):
            raise ValueError("security master contains duplicate tickers")
        self.securities = [security for security in securities if security.active]
        self._by_ticker = {security.ticker: security for security in self.securities}

    @classmethod
    def demo(cls) -> SecurityMaster:
        return cls(
            [
                Security(
                    ticker="RELIANCE",
                    company_name="Reliance Industries Limited",
                    aliases=["Reliance", "RIL", "Reliance Industries"],
                    sector="Energy",
                    industry="Integrated Oil and Gas",
                    benchmark_index="NIFTY",
                    sector_index="NIFTYENERGY",
                ),
                Security(
                    ticker="HDFCBANK",
                    company_name="HDFC Bank Limited",
                    aliases=["HDFC Bank", "HDFC"],
                    sector="Financial Services",
                    industry="Private Sector Bank",
                    benchmark_index="NIFTY",
                    sector_index="NIFTYBANK",
                ),
                Security(
                    ticker="INFY",
                    company_name="Infosys Limited",
                    aliases=["Infosys", "Infy"],
                    sector="Information Technology",
                    industry="IT Services",
                    benchmark_index="NIFTY",
                    sector_index="NIFTYIT",
                ),
                Security(
                    ticker="TATAMOTORS",
                    company_name="Tata Motors Limited",
                    aliases=["Tata Motors", "TML"],
                    sector="Automobile",
                    industry="Passenger and Commercial Vehicles",
                    benchmark_index="NIFTY",
                    sector_index="NIFTYAUTO",
                ),
            ]
        )

    def link(self, text: str, candidate_tickers: list[str] | None = None) -> list[EntityLink]:
        text_lower = text.lower()
        candidates = {ticker.strip().upper() for ticker in candidate_tickers or []}
        links: list[EntityLink] = []
        for security in self.securities:
            if candidates and security.ticker not in candidates:
                continue
            names = [security.ticker, security.company_name, *security.aliases]
            best_text = ""
            best_score = 0.0
            for name in names:
                name_lower = name.lower()
                if re.search(rf"(?<!\w){re.escape(name_lower)}(?!\w)", text_lower):
                    score = 0.99 if name == security.ticker else 0.94
                else:
                    score = SequenceMatcher(None, name_lower, text_lower).ratio() * 0.75
                if score > best_score:
                    best_text = name
                    best_score = score
            if best_score >= 0.45:
                links.append(
                    EntityLink(
                        ticker=security.ticker,
                        canonical_name=security.company_name,
                        matched_text=best_text,
                        confidence=min(best_score, 1.0),
                        exchange=security.exchange,
                        sector=security.sector,
                    )
                )
        return sorted(links, key=lambda link: link.confidence, reverse=True)

    def get(self, ticker: str) -> Security | None:
        return self._by_ticker.get(ticker.strip().upper())
