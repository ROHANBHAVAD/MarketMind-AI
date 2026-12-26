from fastapi import APIRouter
import pandas as pd
from ..data.historical_data import synthetic_ohlcv
from ..backtest.engine import run_backtest
from ..config import get_settings

router = APIRouter()


@router.get("/api/backtesting/results")
def results():
    return {"results": []}


@router.post("/api/backtesting/run")
def run(payload: dict):
    if get_settings().data_mode != "demo":
        return {"error": "MARKET DATA UNAVAILABLE.", "warning": "Historical live candle data is not connected."}
    symbol = payload.get("symbol", "RELIANCE")
    frame = synthetic_ohlcv(symbol, 120)
    try:
        metrics = run_backtest(frame)
    except ValueError as error:
        return {"error": str(error)}
    return {"symbol": symbol, "mode": "DEMO DATA", "metrics": metrics,
            "warning": "Synthetic demo backtest. It is not evidence of live strategy performance."}
