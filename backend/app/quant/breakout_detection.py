import pandas as pd


def swing_breakout(frame: pd.DataFrame, lookback: int = 20) -> bool:
    if len(frame) < lookback + 2:
        return False
    prior = frame.iloc[-lookback-1:-1]
    current = frame.iloc[-1]
    return bool(current["close"] > prior["high"].max())


def volume_confirmed_breakout(frame: pd.DataFrame, lookback: int = 20) -> bool:
    if len(frame) < lookback + 2:
        return False
    average = frame["volume"].iloc[-lookback-1:-1].mean()
    return bool(swing_breakout(frame, lookback) and average > 0 and frame["volume"].iloc[-1] >= average * 1.5)
