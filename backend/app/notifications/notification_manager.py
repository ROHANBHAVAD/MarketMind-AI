from datetime import datetime
from sqlalchemy import select
from ..database import SessionLocal
from ..models import NotificationHistory
from .telegram import send_telegram


async def notify(dedupe_key: str, message: str, channel: str = "telegram") -> bool:
    with SessionLocal() as db:
        existing = db.scalar(select(NotificationHistory).where(NotificationHistory.dedupe_key == dedupe_key))
        if existing and existing.sent:
            return False
        sent = await send_telegram(message) if channel == "telegram" else True
        if existing:
            existing.message = message
            existing.sent = sent
            existing.timestamp = datetime.utcnow()
        else:
            db.add(NotificationHistory(dedupe_key=dedupe_key, channel=channel, message=message, sent=sent,
                                       timestamp=datetime.utcnow()))
        db.commit()
        return sent
