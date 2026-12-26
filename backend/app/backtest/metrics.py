import numpy as np


def calculate_metrics(trades: list[dict]) -> dict:
    if not trades:
        return {
            "total_trades": 0, "winning_trades": 0, "losing_trades": 0, "win_rate": 0,
            "gross_profit": 0, "gross_loss": 0, "net_profit": 0, "profit_factor": 0,
            "maximum_drawdown": 0, "average_winning_trade": 0, "average_losing_trade": 0,
            "expectancy": 0, "sharpe_ratio": 0, "sortino_ratio": 0, "average_holding_period": 0,
        }
    pnls = np.array([trade["pnl"] for trade in trades], dtype=float)
    wins = pnls[pnls > 0]
    losses = pnls[pnls < 0]
    gross_profit = float(wins.sum())
    gross_loss = float(losses.sum())
    equity = np.cumsum(pnls)
    peaks = np.maximum.accumulate(equity)
    drawdowns = peaks - equity
    win_rate = len(wins) / len(pnls)
    average_return = float(pnls.mean())
    std = float(pnls.std(ddof=1)) if len(pnls) > 1 else 0
    downside = pnls[pnls < 0]
    downside_std = float(downside.std(ddof=1)) if len(downside) > 1 else 0
    average_win = float(wins.mean()) if len(wins) else 0
    average_loss = abs(float(losses.mean())) if len(losses) else 0
    expectancy = win_rate * average_win - (1 - win_rate) * average_loss
    return {
        "total_trades": len(trades), "winning_trades": len(wins), "losing_trades": len(losses),
        "win_rate": round(win_rate * 100, 2), "gross_profit": round(gross_profit, 2),
        "gross_loss": round(gross_loss, 2), "net_profit": round(float(pnls.sum()), 2),
        "profit_factor": round(gross_profit / abs(gross_loss), 2) if gross_loss else 0,
        "maximum_drawdown": round(float(drawdowns.max()), 2),
        "average_winning_trade": round(average_win, 2),
        "average_losing_trade": round(-average_loss, 2),
        "expectancy": round(expectancy, 2),
        "sharpe_ratio": round(average_return / std, 2) if std else 0,
        "sortino_ratio": round(average_return / downside_std, 2) if downside_std else 0,
        "average_holding_period": round(float(np.mean([trade.get("holding_period", 1) for trade in trades])), 2),
    }
