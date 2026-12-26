from .stock_ranker import rank_stock


def scan_intraday(frames: dict, benchmark=None, regime="SIDEWAYS") -> list[dict]:
    return [rank_stock(symbol, frame, benchmark, regime) for symbol, frame in frames.items()]
