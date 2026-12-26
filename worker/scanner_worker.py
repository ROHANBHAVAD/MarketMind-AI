import asyncio
import logging
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "backend"))

from app.config import get_settings
from app.data.historical_data import synthetic_ohlcv
from app.data.instrument_master import load_universe
from app.scanner.stock_ranker import rank_stock

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("marketmind.worker")


async def scan_once():
    settings = get_settings()
    if settings.data_mode == "live":
        log.error("MARKET DATA UNAVAILABLE: Angel One historical/live candle integration is not connected")
        return
    universe = load_universe()
    benchmark = synthetic_ohlcv("NIFTY50", 120)
    qualified = []
    for symbol in universe:
        frame = synthetic_ohlcv(symbol, 120)
        ranked = rank_stock(symbol, frame, benchmark)
        if ranked["qualified"]:
            qualified.append(ranked)
    log.info("Scanned %d stocks; qualified=%d", len(universe), len(qualified))


async def main():
    settings = get_settings()
    log.info("Starting scanner worker in %s mode", settings.data_mode.upper())
    while True:
        await scan_once()
        await asyncio.sleep(settings.intraday_scan_interval_seconds)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Scanner worker stopped")
