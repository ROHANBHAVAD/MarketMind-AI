import math


def position_size(capital: float, entry: float, stop_loss: float, max_risk_pct: float = 0.5) -> int:
    risk_per_share = abs(entry - stop_loss)
    if capital <= 0 or entry <= 0 or risk_per_share <= 0:
        return 0
    risk_budget = capital * max_risk_pct / 100
    quantity = math.floor(risk_budget / risk_per_share)
    affordable = math.floor(capital / entry)
    return max(0, min(quantity, affordable))
