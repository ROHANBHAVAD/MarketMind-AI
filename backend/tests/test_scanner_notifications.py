import asyncio
from types import SimpleNamespace

import pandas as pd

from app.api import scanner
from app.notifications import notification_manager


def run_scan(monkeypatch, data_mode, captured):
    async def candles(*args, **kwargs):
        return pd.DataFrame({"close": [100], "high": [101], "low": [99]})

    async def record_notification(dedupe_key, message):
        captured.append((dedupe_key, message))
        return True

    monkeypatch.setattr(
        scanner,
        "get_settings",
        lambda: SimpleNamespace(
            data_mode=data_mode,
            timezone="Asia/Kolkata",
            telegram_bot_token="configured" if data_mode == "live" else "",
            telegram_chat_id="configured" if data_mode == "live" else "",
        ),
    )
    monkeypatch.setattr(scanner, "load_universe", lambda: ["RELIANCE"])
    monkeypatch.setattr(scanner.live_market_data, "candles", candles)
    monkeypatch.setattr(
        scanner,
        "rank_stock",
        lambda *args: {"qualified": True, "score": 90, "breakdown": {}},
    )
    monkeypatch.setattr(scanner, "atr", lambda *args: pd.Series([1]))
    monkeypatch.setattr(scanner, "calculate_stop", lambda *args: 98)
    monkeypatch.setattr(scanner, "calculate_targets", lambda *args: (102, 104, 106))
    monkeypatch.setattr(scanner, "risk_reward", lambda *args: 2)
    monkeypatch.setattr(scanner, "notify", record_notification)
    return asyncio.run(scanner.scan("intraday"))


def test_live_qualified_signal_sends_deduplicated_telegram_alert(monkeypatch):
    notifications = []

    result = run_scan(monkeypatch, "live", notifications)

    assert len(result["opportunities"]) == 1
    assert len(notifications) == 1
    key, message = notifications[0]
    assert key.startswith("intraday:RELIANCE:")
    assert "Entry: ₹100" in message


def test_demo_signal_does_not_send_telegram_alert(monkeypatch):
    notifications = []

    result = run_scan(monkeypatch, "demo", notifications)

    assert len(result["opportunities"]) == 1
    assert notifications == []


def test_failed_telegram_alert_can_be_retried(monkeypatch):
    previous_attempt = SimpleNamespace(sent=False, message="failed", timestamp=None)

    class Session:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def scalar(self, query):
            return previous_attempt

        def commit(self):
            self.committed = True

    async def send_telegram(message):
        return True

    monkeypatch.setattr(notification_manager, "SessionLocal", Session)
    monkeypatch.setattr(notification_manager, "send_telegram", send_telegram)

    assert asyncio.run(notification_manager.notify("intraday:RELIANCE:2027-01-01", "retry")) is True
    assert previous_attempt.sent is True
    assert previous_attempt.message == "retry"
