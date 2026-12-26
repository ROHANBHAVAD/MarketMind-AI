import pandas as pd
from ..quant.indicators import ema, rsi_wilder, macd, atr, relative_volume, adx
from ..quant.relative_strength import relative_strength
from ..quant.breakout_detection import volume_confirmed_breakout

WEIGHTS = {
    "trend": 0.20,
    "momentum": 0.18,
    "volume": 0.15,
    "relative_strength": 0.15,
    "breakout": 0.12,
    "market_alignment": 0.12,
    "liquidity": 0.08,
}


def _scale(value: float, low: float, high: float) -> float:
    if high <= low:
        return 50.0
    return max(0.0, min(100.0, (value - low) / (high - low) * 100))


def rank_stock(symbol: str, frame: pd.DataFrame, benchmark: pd.DataFrame | None = None,
               regime: str = "SIDEWAYS") -> dict:
    if frame is None or len(frame) < 50:
        return {"symbol": symbol, "score": 0, "breakdown": {}, "qualified": False,
                "reason": "INSUFFICIENT HISTORICAL DATA"}
    close = frame["close"]
    e20, e50 = ema(close, 20), ema(close, 50)
    rsi = rsi_wilder(close)
    macd_line, macd_signal, _ = macd(close)
    atr14 = atr(frame["high"], frame["low"], close)
    rvol = relative_volume(frame["volume"])
    adx_value, plus_di, minus_di = adx(frame["high"], frame["low"], close)
    if not all(pd.notna(series.iloc[-1]) for series in (e20, e50, rsi, atr14, rvol)):
        return {"symbol": symbol, "score": 0, "breakdown": {}, "qualified": False,
                "reason": "Indicators not ready"}
    trend = _scale((e20.iloc[-1] - e50.iloc[-1]) / max(atr14.iloc[-1], 1e-9), -1.5, 1.5)
    momentum = _scale(rsi.iloc[-1], 30, 70)
    volume_score = _scale(float(rvol.iloc[-1]), 0.5, 2.5)
    if benchmark is not None and len(benchmark) >= 20:
        rs = relative_strength(close, benchmark["close"])
        rs_score = _scale(rs["RS_20"], -5, 5)
    else:
        rs_score = 50
    breakout = 100 if volume_confirmed_breakout(frame) else 35
    alignment = {
        "STRONG_BULLISH": 95, "WEAK_BULLISH": 75, "SIDEWAYS": 55,
        "WEAK_BEARISH": 35, "STRONG_BEARISH": 15,
    }.get(regime, 50)
    liquidity = _scale(float(frame["volume"].tail(20).mean()), 10000, 1000000)
    breakdown = {
        "trend": round(trend, 2), "momentum": round(momentum, 2),
        "volume": round(volume_score, 2), "relative_strength": round(rs_score, 2),
        "breakout": breakout, "market_alignment": alignment,
        "liquidity": round(liquidity, 2),
    }
    score = sum(breakdown[name] * WEIGHTS[name] for name in WEIGHTS)
    return {"symbol": symbol, "score": round(score, 2), "breakdown": breakdown,
            "qualified": score >= 72 and liquidity >= 30,
            "reason": "Combined evidence meets baseline threshold" if score >= 72 else "High-quality threshold not met"}
