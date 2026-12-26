import pandas as pd
from typing import Iterable


def validate_ohlcv(rows: Iterable[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(list(rows))
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    if frame.empty:
        return pd.DataFrame(columns=sorted(required))
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing OHLCV fields: {sorted(missing)}")
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_convert("Asia/Kolkata")
    frame = frame.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    numeric = ["open", "high", "low", "close", "volume"]
    frame[numeric] = frame[numeric].apply(pd.to_numeric, errors="coerce")
    frame = frame.dropna(subset=numeric)
    frame = frame[(frame["high"] >= frame[["open", "close", "low"]].max(axis=1)) &
                  (frame["low"] <= frame[["open", "close", "high"]].min(axis=1))]
    frame = frame[(frame["volume"] >= 0)]
    return frame


def synthetic_ohlcv(symbol: str, periods: int = 120, timeframe: str = "1D") -> pd.DataFrame:
    if symbol == "":
        raise ValueError("Symbol is required")
    import numpy as np
    rng = np.random.default_rng(abs(hash(symbol)) % (2**32))
    close = 1000 + np.cumsum(rng.normal(0.12, 1.2, periods))
    close = np.maximum(close, 1)
    open_price = close + rng.normal(0, 0.6, periods)
    high = np.maximum(open_price, close) + rng.uniform(0.2, 2.0, periods)
    low = np.minimum(open_price, close) - rng.uniform(0.2, 2.0, periods)
    volume = rng.lognormal(14, 0.25, periods)
    index = pd.date_range(end=pd.Timestamp.now(tz="Asia/Kolkata").normalize(), periods=periods, freq="1D")
    return pd.DataFrame({"timestamp": index, "open": open_price, "high": high, "low": low, "close": close, "volume": volume})
