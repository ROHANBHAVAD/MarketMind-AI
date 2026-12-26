def risk_reward(entry: float, stop_loss: float, target: float) -> float:
    risk = abs(entry - stop_loss)
    reward = abs(target - entry)
    return round(reward / risk, 2) if risk > 0 else 0
