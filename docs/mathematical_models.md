# Mathematical Models

Indicators include Wilder RSI/ATR/ADX, EMA, MACD, ROC, OBV, VWAP, historical volatility and Bollinger width. Signal ranking uses configurable weights for trend, momentum, volume, relative strength, breakout, market alignment and liquidity.

Entry and exit estimates use ATR plus configurable multipliers. Position size is:

`floor(maximum allowed risk / absolute(entry - stop loss))`

The result is also capped by available capital. A score is not a probability. Probability estimates require sufficient chronological setup samples and a calibrated model.
