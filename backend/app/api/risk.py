from fastapi import APIRouter
from ..schemas import RiskRequest
from ..services.risk_service import calculate_risk
router = APIRouter()


@router.get("/api/risk/calculate")
def calculate_get():
    return {"message": "POST a JSON risk calculation to this endpoint"}


@router.post("/api/risk/calculate")
def calculate(payload: RiskRequest):
    return calculate_risk(payload)
