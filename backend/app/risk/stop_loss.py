def calculate_stop(entry: float, atr: float, direction: str, multiplier: float = 1.5) -> float:
    if atr <= 0:
        raise ValueError("ATR must be positive")
    return entry - atr * multiplier if direction.upper() == "BUY" else entry + atr * multiplier
