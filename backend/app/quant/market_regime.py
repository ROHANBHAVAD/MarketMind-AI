import pandas as pd
from .indicators import ema, adx


def classify_market_regime(nifty: pd.DataFrame) -> tuple[str, float, dict]:
    if nifty is None or len(nifty) < 50:
        return "SIDEWAYS", 50.0, {"reason": "Insufficient market history"}
    close = nifty["close"]
    e20 = ema(close, 20)
    e50 = ema(close, 50)
    adx_value, plus_di, minus_di = adx(nifty["high"], nifty["low"], close)
    trend = (e20.iloc[-1] - e50.iloc[-1]) / max(abs(close.iloc[-1]) * 0.01, 1e-9)
    momentum = (close.iloc[-1] / close.iloc[-20] - 1) * 100
    strength = float(adx_value.iloc[-1]) if pd.notna(adx_value.iloc[-1]) else 0
    score = max(-100, min(100, trend * 500 + momentum * 2))
    if score > 35 and strength >= 25:
        regime = "STRONG_BULLISH"
    elif score > 8:
        regime = "WEAK_BULLISH"
    elif score < -35 and strength >= 25:
        regime = "STRONG_BEARISH"
    elif score < -8:
        regime = "WEAK_BEARISH"
    else:
        regime = "SIDEWAYS"
    details = {"trend": round(trend, 4), "momentum_pct": round(momentum, 2), "adx": round(strength, 2)}
    return regime, round((score + 100) / 2, 2), details
