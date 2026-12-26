from fastapi import APIRouter, HTTPException
router = APIRouter()


@router.get("/api/signals")
def signals():
    return {"signals": []}


@router.get("/api/signals/history")
def signal_history():
    return {"signals": []}


@router.get("/api/signals/{signal_id}")
def signal_detail(signal_id: int):
    raise HTTPException(status_code=404, detail="Signal not found")
