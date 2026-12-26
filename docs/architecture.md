# Architecture

MarketMind AI separates provider, data validation, quantitative calculation, strategy, risk, persistence, presentation and notifications.

- Live demo mode is explicit.
- Synthetic data is used only in demo mode.
- Live mode does not silently fall back to demo prices.
- Strategies consume completed validated OHLCV candles.
- Signals are ranked by transparent normalized components.
- Historical probability is separate from the 0-100 ranking score.
- The background worker is separate from the HTTP API.
- No order-placement code or API endpoint exists.
