import pandas as pd
from dataclasses import dataclass
from .metrics import calculate_metrics


@dataclass
class BacktestConfig:
    stop_atr_multiplier: float = 1.5
    target_atr_multiplier: float = 2.5
    slippage_pct: float = 0.05
    costs_pct: float = 0.15


def run_backtest(frame: pd.DataFrame, config: BacktestConfig | None = None) -> dict:
    if frame is None or len(frame) < 30:
        raise ValueError("Insufficient candle history for backtesting")
    config = config or BacktestConfig()
    trades = []
    for i in range(30, len(frame)):
        window = frame.iloc[:i]
        current = frame.iloc[i]
        ema20 = window["close"].ewm(span=20, adjust=False).mean().iloc[-1]
        ema50 = window["close"].ewm(span=50, adjust=False).mean().iloc[-1]
        if current["close"] <= ema20 or ema20 <= ema50:
            continue
        atr = (window["high"].iloc[-14:] - window["low"].iloc[-14:]).mean()
        entry = current["close"] * (1 + config.slippage_pct / 100)
        stop = entry - atr * config.stop_atr_multiplier
        target = entry + atr * config.target_atr_multiplier
        exit_price = None
        pnl = None
        for _, candle in frame.iloc[i+1:i+11].iterrows():
            if candle["low"] <= stop:
                exit_price = stop
                break
            if candle["high"] >= target:
                exit_price = target
                break
        if exit_price is not None:
            gross = exit_price - entry
            costs = entry * config.costs_pct / 100
            pnl = gross - costs
            holding_period = len(frame.iloc[i+1:i+11])
            trades.append({"pnl": pnl, "holding_period": holding_period})
    return calculate_metrics(trades)
