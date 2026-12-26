import pandas as pd
from .indicators import ema, rsi_wilder, macd


def early_bullish_reversal(frame: pd.DataFrame) -> bool:
    if len(frame) < 30:
        return False
    close = frame["close"]
    rsi = rsi_wilder(close)
    macd_line, signal, histogram = macd(close)
    higher_low = close.iloc[-1] > close.iloc[-3] and close.iloc[-3] > close.iloc[-5]
    return bool(higher_low and rsi.iloc[-1] > rsi.iloc[-2] and macd_line.iloc[-1] > signal.iloc[-1])
