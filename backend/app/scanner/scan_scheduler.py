import asyncio
from ..config import get_settings


async def run_scheduler(scanner_callback):
    settings = get_settings()
    while True:
        await scanner_callback()
        await asyncio.sleep(settings.intraday_scan_interval_seconds)
