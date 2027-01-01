import logging
from datetime import datetime
from zoneinfo import ZoneInfo
from aiohttp import ClientError
from fastapi import APIRouter
from sqlalchemy.exc import SQLAlchemyError
from ..config import get_settings
from ..data.historical_data import synthetic_ohlcv
from ..data.instrument_master import load_universe
from ..notifications.notification_manager import notify
from ..quant.indicators import atr
from ..scanner.stock_ranker import rank_stock
from ..risk.stop_loss import calculate_stop
from ..risk.targets import calculate_targets
from ..risk.risk_reward import risk_reward
from ..services.live_market_data import live_market_data

router = APIRouter()
log = logging.getLogger("marketmind.scanner")


async def scan(strategy: str):
    settings = get_settings()
    results = []
    unavailable_symbols = []
    demo_mode = settings.data_mode == "demo"
    benchmark = synthetic_ohlcv("NIFTY50", 120) if demo_mode else None
    regime = "SIDEWAYS"
    for symbol in load_universe():
        try:
            frame = synthetic_ohlcv(symbol, 120) if demo_mode else await live_market_data.candles(symbol, "5m" if strategy == "intraday" else "1D", 120)
        except (RuntimeError, ValueError, OSError) as exc:
            log.warning("Market data unavailable for %s (%s scan): %s", symbol, strategy, exc)
            unavailable_symbols.append(symbol)
            continue
        ranked = rank_stock(symbol, frame, benchmark, regime)
        if ranked["qualified"]:
            close = frame["close"].iloc[-1]
            atr14 = atr(frame["high"], frame["low"], frame["close"]).iloc[-1]
            stop = calculate_stop(close, atr14, "BUY")
            targets = calculate_targets(close, atr14, "BUY")
            results.append({
                "symbol": symbol, "direction": "BUY", "strategy": strategy,
                "entry": round(close, 2), "entry_range": [round(close*0.998, 2), round(close*1.002, 2)],
                "stop_loss": round(stop, 2), "targets": list(targets),
                "risk_reward": risk_reward(close, stop, targets[1]),
                "score": ranked["score"], "score_breakdown": ranked["breakdown"],
                "market_regime": regime, "timeframe": "5 minutes" if strategy == "intraday" else "daily",
                "status": "ACTIVE", "demo": demo_mode,
                "probability": None,
                "probability_notice": "INSUFFICIENT DATA FOR RELIABLE PROBABILITY ESTIMATION.",
            })
    results.sort(key=lambda item: item["score"], reverse=True)
    top_results = results[:10]
    if not demo_mode and settings.telegram_bot_token and settings.telegram_chat_id:
        scan_date = datetime.now(ZoneInfo(settings.timezone)).date().isoformat()
        for signal in top_results:
            dedupe_key = f"{strategy}:{signal['symbol']}:{scan_date}"
            message = (
                f"MarketMind AI {strategy} signal: {signal['symbol']} {signal['direction']}\n"
                f"Entry: ₹{signal['entry']} | Stop loss: ₹{signal['stop_loss']} | "
                f"Score: {signal['score']}\n"
                "Research alert only; not financial advice or an instruction to trade."
            )
            try:
                sent = await notify(dedupe_key, message)
                if not sent:
                    log.warning("Telegram alert was not sent for %s (%s scan)", signal["symbol"], strategy)
            except (ClientError, SQLAlchemyError, TimeoutError):
                log.exception("Telegram alert failed for %s (%s scan)", signal["symbol"], strategy)
    if not results:
        if demo_mode:
            message = "NO HIGH-QUALITY OPPORTUNITY FOUND."
        elif len(unavailable_symbols) == len(load_universe()):
            message = "MARKET DATA UNAVAILABLE."
        else:
            message = "NO HIGH-QUALITY OPPORTUNITY FOUND."
        return {"opportunities": [], "message": message, "demo": demo_mode, "data_failures": len(unavailable_symbols)}
    return {"opportunities": top_results, "message": None, "demo": demo_mode, "data_failures": len(unavailable_symbols)}


@router.get("/api/scanner/intraday")
async def intraday():
    return await scan("intraday")


@router.get("/api/scanner/swing")
async def swing():
    return await scan("swing")
