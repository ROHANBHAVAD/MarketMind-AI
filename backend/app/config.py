from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MarketMind AI"
    environment: str = "development"
    data_mode: str = "demo"
    database_url: str = "sqlite:///./marketmind.db"
    cors_origins: str = "http://localhost:5173"
    timezone: str = "Asia/Kolkata"
    marketmind_access_token: str = ""
    instrument_master_path: Path = Path(__file__).resolve().parents[1] / "config" / "angel_scrip_master.json"
    angel_api_key: str = ""
    angel_client_code: str = ""
    angel_password: str = ""
    angel_totp_secret: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    intraday_scan_interval_seconds: int = 300
    swing_scan_interval_seconds: int = 3600
    max_concurrent_signals: int = 10
    max_risk_per_trade_pct: float = 0.5
    max_daily_risk_pct: float = 1.5
    min_risk_reward: float = 1.5
    model_config = SettingsConfigDict(env_file=Path(__file__).resolve().parents[1] / ".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.database_url.startswith("postgres://"):
            return self.database_url.replace("postgres://", "postgresql+psycopg://", 1)
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
