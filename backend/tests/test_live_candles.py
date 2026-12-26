import pandas as pd
from app.services.live_market_data import completed_candles


def test_incomplete_intraday_candle_is_removed():
    now = pd.Timestamp("2026-12-26 10:07", tz="Asia/Kolkata")
    frame = pd.DataFrame({
        "timestamp": pd.to_datetime([
            "2026-12-26 10:00+05:30",
            "2026-12-26 10:05+05:30",
        ]),
        "close": [100, 101],
    })
    result = completed_candles(frame, "5m", now)
    assert result["close"].tolist() == [100]


def test_daily_candle_during_session_is_not_used():
    now = pd.Timestamp("2026-12-26 14:00", tz="Asia/Kolkata")
    frame = pd.DataFrame({
        "timestamp": pd.to_datetime([
            "2026-12-25 00:00+05:30",
            "2026-12-26 00:00+05:30",
        ]),
        "close": [100, 101],
    })
    result = completed_candles(frame, "1D", now)
    assert result["close"].tolist() == [100]
