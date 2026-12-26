import pandas as pd


def relative_strength(stock_close: pd.Series, benchmark_close: pd.Series, periods: tuple[int, ...] = (5, 20, 60)):
    result = {}
    for period in periods:
        stock_return = stock_close.iloc[-1] / stock_close.iloc[-period] - 1
        benchmark_return = benchmark_close.iloc[-1] / benchmark_close.iloc[-period] - 1
        result[f"RS_{period}"] = (stock_return - benchmark_return) * 100
    return result
