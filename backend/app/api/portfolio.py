from fastapi import APIRouter
router = APIRouter()


@router.get("/api/performance")
def performance():
    return {"intraday": {}, "swing": {}, "notice": "No live signal outcomes recorded"}
