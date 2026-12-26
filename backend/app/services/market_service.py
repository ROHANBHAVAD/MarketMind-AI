from ..data.historical_data import synthetic_ohlcv
from ..data.instrument_master import load_universe


def demo_universe() -> list[str]:
    return load_universe()


def demo_candles(symbol: str, periods: int = 120):
    return synthetic_ohlcv(symbol, periods)
