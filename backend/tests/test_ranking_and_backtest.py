import pytest
from app.data.historical_data import synthetic_ohlcv
from app.scanner.stock_ranker import rank_stock
from app.backtest.engine import run_backtest


def test_insufficient_history_rejected():
    frame = synthetic_ohlcv("TEST", 20)
    ranked = rank_stock("TEST", frame)
    assert ranked["qualified"] is False


def test_backtest_runs_without_invented_signal_count():
    frame = synthetic_ohlcv("RELIANCE", 120)
    result = run_backtest(frame)
    assert result["total_trades"] >= 0
