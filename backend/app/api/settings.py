from fastapi import APIRouter
from ..config import get_settings
router = APIRouter()


@router.get("/api/settings")
def get_settings_endpoint():
    settings = get_settings()
    return {
        "data_mode": settings.data_mode,
        "timezone": settings.timezone,
        "intraday_scan_interval_seconds": settings.intraday_scan_interval_seconds,
        "swing_scan_interval_seconds": settings.swing_scan_interval_seconds,
        "max_risk_per_trade_pct": settings.max_risk_per_trade_pct,
        "min_risk_reward": settings.min_risk_reward,
        "telegram_configured": bool(settings.telegram_bot_token and settings.telegram_chat_id),
        "angel_configured": bool(settings.angel_api_key and settings.angel_client_code),
    }


@router.post("/api/settings")
def update_settings(payload: dict):
    return {"accepted": True, "message": "Persisted settings support requires a restart in this build", "values": payload}
