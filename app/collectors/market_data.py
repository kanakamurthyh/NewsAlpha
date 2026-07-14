"""Market-data adapter abstractions and deterministic demo data."""

from __future__ import annotations

import hashlib
import math
import random
from abc import ABC, abstractmethod
from datetime import UTC, datetime, timedelta

from app.config import Settings
from app.schemas.market import Candle, MarketSnapshot


class MarketDataProvider(ABC):
    @abstractmethod
    def intraday_candles(self, ticker: str) -> list[Candle]:
        """Return intraday OHLCV candles sorted by timestamp."""

    @abstractmethod
    def snapshot(self, ticker: str) -> MarketSnapshot:
        """Return the latest market snapshot for confirmation."""


class DemoMarketDataProvider(MarketDataProvider):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _rng_for(self, ticker: str) -> random.Random:
        material = f"{self.settings.deterministic_seed}:{ticker.upper()}".encode()
        seed = int.from_bytes(hashlib.sha256(material).digest()[:8], "big")
        return random.Random(seed)  # noqa: S311 - deterministic synthetic data, not security

    def intraday_candles(self, ticker: str) -> list[Candle]:
        ticker = ticker.upper()
        rng = self._rng_for(ticker)
        start = datetime(2026, 7, 12, 3, 45, tzinfo=UTC)
        base = {
            "RELIANCE": 2900.0,
            "HDFCBANK": 1650.0,
            "INFY": 1500.0,
            "TATAMOTORS": 980.0,
            "NIFTY": 24500.0,
            "NIFTYENERGY": 36000.0,
            "NIFTYBANK": 52000.0,
            "NIFTYIT": 34000.0,
            "NIFTYAUTO": 24000.0,
        }.get(ticker, 1000.0)
        drift = {
            "RELIANCE": 0.0018,
            "HDFCBANK": -0.0011,
            "INFY": 0.0002,
            "TATAMOTORS": -0.0020,
        }.get(ticker, 0.0003)
        candles: list[Candle] = []
        cumulative_pv = 0.0
        cumulative_volume = 0.0
        price = base
        for i in range(24):
            timestamp = start + timedelta(minutes=5 * i)
            shock = math.sin(i / 4) * 0.0004 + rng.uniform(-0.0006, 0.0006)
            price *= 1 + drift + shock
            volume = float(80_000 + i * 4_500)
            if ticker == "RELIANCE" and i >= 5:
                volume *= 2.2
            if ticker == "HDFCBANK" and i >= 5:
                volume *= 1.8
            high = price * 1.0015
            low = price * 0.9985
            close = price
            typical = (high + low + close) / 3
            cumulative_pv += typical * volume
            cumulative_volume += volume
            candles.append(
                Candle(
                    ticker=ticker,
                    timestamp=timestamp,
                    open=price * 0.999,
                    high=high,
                    low=low,
                    close=close,
                    volume=volume,
                    vwap=cumulative_pv / cumulative_volume,
                )
            )
        return candles

    def snapshot(self, ticker: str) -> MarketSnapshot:
        ticker = ticker.upper()
        candles = self.intraday_candles(ticker)
        last = candles[-1]
        first = candles[0]
        prev_vwap = candles[-4].vwap or last.vwap or last.close
        vwap = last.vwap or last.close
        sector = self._sector_ticker(ticker)
        benchmark_return = self._return("NIFTY")
        sector_return = self._return(sector)
        stock_return = (last.close - first.open) / first.open
        spread = {"INFY": None, "HDFCBANK": 18.0, "RELIANCE": 12.0, "TATAMOTORS": 28.0}.get(
            ticker, 20.0
        )
        return MarketSnapshot(
            ticker=ticker,
            timestamp=last.timestamp,
            price=last.close,
            vwap=vwap,
            vwap_slope=(vwap - prev_vwap) / prev_vwap,
            relative_volume=self._relative_volume(ticker, candles),
            stock_return=stock_return,
            benchmark_return=benchmark_return,
            sector_return=sector_return,
            beta=1.0,
            bid_ask_spread_bps=spread,
            realised_volatility=self._realised_volatility(candles),
            atr_percentile=0.55 if ticker != "TATAMOTORS" else 0.92,
            peer_median_return=sector_return * 0.8,
        )

    def _return(self, ticker: str) -> float:
        candles = self.intraday_candles(ticker)
        return (candles[-1].close - candles[0].open) / candles[0].open

    @staticmethod
    def _relative_volume(ticker: str, candles: list[Candle]) -> float:
        current = candles[-1].volume
        same_interval_median = float(110_000 + len(candles) * 2_500)
        if ticker == "INFY":
            same_interval_median *= 1.7
        return current / same_interval_median

    @staticmethod
    def _realised_volatility(candles: list[Candle]) -> float:
        returns = [
            (candles[i].close - candles[i - 1].close) / candles[i - 1].close
            for i in range(1, len(candles))
        ]
        if not returns:
            return 0.0
        mean = sum(returns) / len(returns)
        variance = sum((ret - mean) ** 2 for ret in returns) / len(returns)
        return math.sqrt(variance)

    @staticmethod
    def _sector_ticker(ticker: str) -> str:
        return {
            "RELIANCE": "NIFTYENERGY",
            "HDFCBANK": "NIFTYBANK",
            "INFY": "NIFTYIT",
            "TATAMOTORS": "NIFTYAUTO",
        }.get(ticker, "NIFTY")
