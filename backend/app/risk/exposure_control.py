def exposure_allowed(capital: float, position_value: float, maximum_exposure_pct: float = 30) -> bool:
    return capital > 0 and position_value / capital <= maximum_exposure_pct / 100
