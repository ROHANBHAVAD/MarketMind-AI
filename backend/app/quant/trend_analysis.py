import pandas as pd


def trend_label(frame: pd.DataFrame) -> str:
    close = frame["close"]
    ema20 = close.ewm(span=20, adjust=False).mean().iloc[-1]
    ema50 = close.ewm(span=50, adjust=False).mean().iloc[-1]
    ema200 = close.ewm(span=200, adjust=False).mean().iloc[-1]
    price = close.iloc[-1]
    if price > ema20 > ema50 > ema200:
        return "ESTABLISHED_BULLISH"
    if price < ema20 < ema50 < ema200:
        return "ESTABLISHED_BEARISH"
    if price > ema50:
        return "WEAK_BULLISH"
    if price < ema50:
        return "WEAK_BEARISH"
    return "SIDEWAYS"
