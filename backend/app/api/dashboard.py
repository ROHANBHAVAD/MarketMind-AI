from fastapi import APIRouter
from ..config import get_settings
from ..data.historical_data import synthetic_ohlcv
from ..data.instrument_master import load_universe
from ..data.instrument_master import master_file
from ..data.angel_client import AngelOneProvider
from ..quant.market_regime import classify_market_regime

router = APIRouter()


@router.get("/api/dashboard")
def dashboard():
    settings = get_settings()
    if settings.data_mode != "demo":
        provider_ready = AngelOneProvider().configured() and master_file().exists()
        return {
            "data_mode": settings.data_mode,
            "market_data": "LIVE DATA CONFIGURED; INDEX FEED NOT CONNECTED" if provider_ready else "MARKET DATA UNAVAILABLE.",
            "paper_research": True,
            "indices": {},
            "market_regime": "SIDEWAYS",
            "regime_score": 50.0,
            "regime_details": {"reason": "Live market data unavailable"},
            "advance_decline": {"advances": 0, "declines": 0, "ratio": None},
            "stocks_analysed": 0,
            "qualified_signals": 0,
            "top_intraday": [],
            "top_swing": [],
            "recent_notifications": [],
            "warning": "Equity candles are available on stock/scanner endpoints; NIFTY index quotes are not configured." if provider_ready else "MARKET DATA UNAVAILABLE. Configure Angel One credentials and download the instrument master.",
        }
    nifty = synthetic_ohlcv("NIFTY50", 120)
    bank = synthetic_ohlcv("NIFTYBANK", 120)
    nifty500 = synthetic_ohlcv("NIFTY500", 120)
    regime, score, details = classify_market_regime(nifty)
    return {
        "data_mode": settings.data_mode,
        "market_data": "DEMO DATA" if settings.data_mode == "demo" else "LIVE / NOT CONNECTED",
        "paper_research": True,
        "indices": {
            "NIFTY 50": {"last": round(nifty.close.iloc[-1], 2), "change_pct": round((nifty.close.iloc[-1]/nifty.close.iloc[-2]-1)*100, 2)},
            "NIFTY BANK": {"last": round(bank.close.iloc[-1], 2), "change_pct": round((bank.close.iloc[-1]/bank.close.iloc[-2]-1)*100, 2)},
            "NIFTY 500": {"last": round(nifty500.close.iloc[-1], 2), "change_pct": round((nifty500.close.iloc[-1]/nifty500.close.iloc[-2]-1)*100, 2)},
        },
        "market_regime": regime,
        "regime_score": score,
        "regime_details": details,
        "advance_decline": {"advances": 0, "declines": 0, "ratio": None},
        "stocks_analysed": len(load_universe()),
        "qualified_signals": 0,
        "top_intraday": [],
        "top_swing": [],
        "recent_notifications": [],
        "warning": "MARKET DATA UNAVAILABLE." if settings.data_mode != "demo" else None,
    }
