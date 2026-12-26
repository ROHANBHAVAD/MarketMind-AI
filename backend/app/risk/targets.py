def calculate_targets(entry: float, atr: float, direction: str,
                      multipliers: tuple[float, float, float] = (1.5, 2.5, 4.0)) -> tuple[float, float, float]:
    sign = 1 if direction.upper() == "BUY" else -1
    return tuple(round(entry + sign * atr * multiplier, 2) for multiplier in multipliers)
