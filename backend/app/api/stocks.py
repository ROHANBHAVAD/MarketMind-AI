from fastapi import APIRouter, HTTPException, Query
from ..config import get_settings
from ..data.historical_data import synthetic_ohlcv
from ..data.instrument_master import load_universe
from ..quant.indicators import ema, rsi_wilder, macd, atr
from ..services.live_market_data import live_market_data

router = APIRouter()


@router.get("/api/stocks")
def stocks(limit: int = Query(default=100, ge=1, le=500)):
    if get_settings().data_mode != "demo":
        return {"mode": get_settings().data_mode, "stocks": [], "warning": "MARKET DATA UNAVAILABLE."}
    return {"mode": get_settings().data_mode, "stocks": [{"symbol": symbol, "eligible": True} for symbol in load_universe()[:limit]]}


@router.get("/api/stocks/{symbol}")
async def stock_detail(symbol: str):
    if get_settings().data_mode != "demo":
        try:
            frame = await live_market_data.candles(symbol.upper(), "1D", 120)
        except (RuntimeError, ValueError, OSError) as exc:
            raise HTTPException(status_code=503, detail=f"MARKET DATA UNAVAILABLE: {exc}") from exc
    else:
        frame = synthetic_ohlcv(symbol.upper(), 120)
    return {
        "symbol": symbol.upper(), "mode": get_settings().data_mode,
        "latest": round(frame.close.iloc[-1], 2),
        "trend": "Synthetic analysis" if get_settings().data_mode == "demo" else "Live data not connected",
        "candles": frame.tail(120).to_dict(orient="records"),
    }


@router.get("/api/stocks/{symbol}/indicators")
async def stock_indicators(symbol: str):
    if get_settings().data_mode != "demo":
        try:
            frame = await live_market_data.candles(symbol.upper(), "1D", 120)
        except (RuntimeError, ValueError, OSError) as exc:
            raise HTTPException(status_code=503, detail=f"MARKET DATA UNAVAILABLE: {exc}") from exc
    else:
        frame = synthetic_ohlcv(symbol.upper(), 120)
    close = frame["close"]
    line, signal, histogram = macd(close)
    return {
        "symbol": symbol.upper(),
        "ema9": round(ema(close, 9).iloc[-1], 2),
        "ema20": round(ema(close, 20).iloc[-1], 2),
        "ema50": round(ema(close, 50).iloc[-1], 2),
        "ema100": round(ema(close, 100).iloc[-1], 2) if len(close) >= 100 else None,
        "ema200": round(ema(close, 200).iloc[-1], 2) if len(close) >= 200 else None,
        "rsi14": round(rsi_wilder(close).iloc[-1], 2) if rsi_wilder(close).notna().iloc[-1] else None,
        "macd": round(line.iloc[-1], 4),
        "macd_signal": round(signal.iloc[-1], 4),
        "macd_histogram": round(histogram.iloc[-1], 4),
        "atr14": round(atr(frame["high"], frame["low"], close).iloc[-1], 4),
    }
