import asyncio
import logging
from datetime import datetime
from datetime import timedelta
from zoneinfo import ZoneInfo
from typing import Protocol
import pyotp
from ..config import get_settings

log = logging.getLogger("marketmind.angel")


class DataProvider(Protocol):
    async def historical(self, symbol: str, interval: str, limit: int) -> list[dict]: ...
    async def quote(self, symbol: str) -> dict: ...


class AngelOneProvider:
    BASE_URL = "https://apiconnect.angelone.in/rest/secure/angelbroking"

    def __init__(self):
        self.settings = get_settings()
        self.jwt: str | None = None
        self._lock = asyncio.Lock()

    def configured(self) -> bool:
        return bool(
            self.settings.angel_api_key
            and self.settings.angel_client_code
            and self.settings.angel_password
            and self.settings.angel_totp_secret
        )

    async def authenticate(self):
        if not self.configured():
            raise RuntimeError("Angel One credentials are not configured")
        totp = pyotp.TOTP(self.settings.angel_totp_secret).now() if self.settings.angel_totp_secret else ""
        try:
            from SmartApi import SmartConnect
        except Exception as exc:
            raise RuntimeError(f"SmartAPI dependencies/import failed: {exc}") from exc

        smart = await asyncio.to_thread(
            lambda: SmartConnect(api_key=self.settings.angel_api_key)
        )
        session = await asyncio.to_thread(
            smart.generateSession,
            self.settings.angel_client_code,
            self.settings.angel_password,
            totp,
        )
        if not session or not session.get("status"):
            raise RuntimeError(f"Angel One authentication failed: {session}")
        self.jwt = session["data"]["jwtToken"]
        self._smart = smart

    async def _ensure_session(self):
        if self.jwt:
            return
        async with self._lock:
            if not self.jwt:
                await self.authenticate()

    async def _authenticated_call(self, method_name: str, *args):
        await self._ensure_session()
        response = await asyncio.to_thread(getattr(self._smart, method_name), *args)
        if isinstance(response, dict) and not response.get("status"):
            message = str(response.get("message", "")).lower()
            if "token" in message or "session" in message or "auth" in message:
                self.jwt = None
                async with self._lock:
                    if not self.jwt:
                        await self.authenticate()
                response = await asyncio.to_thread(getattr(self._smart, method_name), *args)
        return response

    async def historical(self, symbol: str, interval: str, limit: int) -> list[dict]:
        await self._ensure_session()
        if not hasattr(self, "_smart"):
            raise RuntimeError("Angel One session is unavailable")
        from .instrument_master import resolve_nse_token
        token = resolve_nse_token(symbol)
        interval_map = {"1m": "ONE_MINUTE", "5m": "FIVE_MINUTE", "15m": "FIFTEEN_MINUTE",
                        "30m": "THIRTY_MINUTE", "1h": "ONE_HOUR", "1D": "ONE_DAY"}
        params = {
            "exchange": "NSE",
            "symboltoken": token,
            "interval": interval_map.get(interval, "ONE_DAY"),
            "fromdate": (datetime.now(ZoneInfo("Asia/Kolkata")) - timedelta(days=5 if interval in ("1m", "5m", "15m", "30m", "1h") else 120)).strftime("%Y-%m-%d %H:%M"),
            "todate": datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M"),
        }
        response = await self._authenticated_call("getCandleData", params)
        if not response or not response.get("status"):
            raise RuntimeError(f"Angel One historical data failed: {response}")
        rows = []
        for candle in response.get("data", [])[-limit:]:
            timestamp, open_price, high, low, close, volume = candle
            rows.append({"timestamp": timestamp, "open": open_price, "high": high,
                         "low": low, "close": close, "volume": volume})
        return rows

    async def quote(self, symbol: str) -> dict:
        await self._ensure_session()
        if not hasattr(self, "_smart"):
            raise RuntimeError("Angel One session is unavailable")
        from .instrument_master import resolve_nse_token
        token = resolve_nse_token(symbol)
        response = await self._authenticated_call(
            "getMarketData",
            "FULL",
            {"exchangeTokens": {"NSE": [token]}},
        )
        if not response or not response.get("status"):
            raise RuntimeError(f"Angel One quote failed: {response}")
        fetched = response.get("data", {}).get("fetched", [])
        if not fetched:
            raise RuntimeError(f"Angel One returned no quote for {symbol}")
        quote = fetched[0]
        price = quote.get("ltp")
        if price is None:
            raise RuntimeError(f"Angel One quote for {symbol} has no LTP")
        return {"symbol": symbol, "price": float(price), "timestamp": datetime.utcnow(), "source": "angel"}
