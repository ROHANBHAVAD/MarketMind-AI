import aiohttp
from ..config import get_settings


async def send_telegram(message: str) -> bool:
    settings = get_settings()
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return False
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json={"chat_id": settings.telegram_chat_id, "text": message}) as response:
            return response.status == 200
