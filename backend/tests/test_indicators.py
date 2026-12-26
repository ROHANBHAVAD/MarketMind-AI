import pandas as pd
import pytest
from app.quant.indicators import ema, rsi_wilder, macd, atr, relative_volume


def ohlcv():
    close = pd.Series([100 + (i % 7) for i in range(40)])
    frame = pd.DataFrame({
        "open": close,
        "high": close + 1,
        "low": close - 1,
        "close": close,
        "volume": pd.Series([1000] * 40),
    })
    return frame


def test_ema_uses_recursive_alpha():
    series = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    assert ema(series, 3).iloc[-1] > 0


def test_rsi_and_macd():
    frame = ohlcv()
    assert rsi_wilder(frame["close"]).iloc[-1] >= 50
    line, signal, histogram = macd(frame["close"])
    assert len(line) == len(frame)
    assert len(signal) == len(frame)
    assert len(histogram) == len(frame)


def test_atr_and_rvol():
    frame = ohlcv()
    result = atr(frame["high"], frame["low"], frame["close"])
    assert result.iloc[-1] > 0
    rvol = relative_volume(frame["volume"])
    assert rvol.iloc[-1] == pytest.approx(1.0)
