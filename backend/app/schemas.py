from datetime import datetime
from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str
    data_mode: str
    market_data: str
    paper_research: bool = True


class RiskRequest(BaseModel):
    capital: float = Field(gt=0)
    entry: float = Field(gt=0)
    exit_price: float = Field(gt=0)
    stop_loss: float = Field(gt=0)
    direction: str = "BUY"
    quantity: int = Field(default=0, ge=0)
    brokerage_per_order: float = 20
    brokerage_pct: float = 0
    slippage_pct: float = 0.05
    exchange_charges_pct: float = 0.035
    sebi_charges_pct: float = 0.0001
    gst_pct: float = 18
    stt_pct: float = 0.1


class BacktestRequest(BaseModel):
    strategy: str = "intraday"
    symbols: list[str] = ["RELIANCE"]
    start_date: datetime
    end_date: datetime
