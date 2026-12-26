import asyncio
import pandas as pd
from ..data.angel_client import AngelOneProvider
from ..data.data_validator import is_data_sufficient
from ..data.historical_data import validate_ohlcv
from ..data.market_cache import MarketCache


def completed_candles(frame: pd.DataFrame, interval: str, now: pd.Timestamp | None = None) -> pd.DataFrame:
    durations = {
        "1m": pd.Timedelta(minutes=1),
        "5m": pd.Timedelta(minutes=5),
        "15m": pd.Timedelta(minutes=15),
        "30m": pd.Timedelta(minutes=30),
        "1h": pd.Timedelta(hours=1),
        "1D": pd.Timedelta(days=1),
    }
    duration = durations.get(interval)
    if duration is None or frame.empty:
        return frame
    current_time = now or pd.Timestamp.now(tz="Asia/Kolkata")
    timestamps = pd.to_datetime(frame["timestamp"])
    return frame.loc[timestamps + duration <= current_time].copy()


class LiveMarketData:
    def __init__(self):
        self.provider = AngelOneProvider()
        self.cache = MarketCache(max_items=300)
        self._request_gate = asyncio.Semaphore(1)

    async def candles(self, symbol: str, interval: str, limit: int = 120):
        key = f"candles:{symbol.upper()}:{interval}:{limit}"
        cached = self.cache.get(key, ttl_seconds=300 if interval in ("1m", "5m", "15m", "30m", "1h") else 3600)
        if cached is not None:
            return cached.copy()
        async with self._request_gate:
            rows = await self.provider.historical(symbol.upper(), interval, limit)
        frame = completed_candles(validate_ohlcv(rows), interval)
        if not is_data_sufficient(frame, minimum_rows=min(limit, 50)):
            raise RuntimeError(f"Insufficient or stale market data for {symbol} ({interval})")
        self.cache.set(key, frame)
        return frame.copy()


live_market_data = LiveMarketData()
