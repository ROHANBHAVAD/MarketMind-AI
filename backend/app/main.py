import hmac
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .config import get_settings
from .database import engine, Base
from . import models  # Register SQLAlchemy models
from .api import dashboard, stocks, scanner, signals, backtesting, portfolio, settings as settings_api, risk
from .data.angel_client import AngelOneProvider
from .data.instrument_master import download_angel_master, master_file

settings = get_settings()
log = logging.getLogger("marketmind.api")
if settings.environment.lower() == "production":
    if settings.database_url.startswith("sqlite"):
        raise RuntimeError("Production requires a persistent PostgreSQL DATABASE_URL; SQLite is not safe for ephemeral hosts.")
    if not settings.marketmind_access_token:
        raise RuntimeError("Production requires MARKETMIND_ACCESS_TOKEN to protect personal API endpoints.")
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.data_mode == "live" and not master_file().exists():
        try:
            await download_angel_master()
            log.info("Downloaded Angel One instrument master at startup")
        except Exception:
            log.exception("Instrument master download failed; live stock lookups will report unavailable data")
    yield


app = FastAPI(
    title="MarketMind AI",
    description="Indian stock-market quantitative research and paper-trading intelligence platform. No order placement.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


@app.middleware("http")
async def protect_personal_api(request, call_next):
    protected_path = request.url.path.startswith("/api/") and request.url.path != "/api/health"
    if protected_path and settings.marketmind_access_token:
        provided = request.headers.get("authorization", "")
        expected = f"Bearer {settings.marketmind_access_token}"
        if not hmac.compare_digest(provided, expected):
            return JSONResponse(status_code=401, content={"detail": "Personal access token required"})
    return await call_next(request)


for router in (
    dashboard.router, stocks.router, scanner.router, signals.router,
    backtesting.router, portfolio.router, settings_api.router, risk.router,
):
    app.include_router(router)


@app.get("/api/health")
def health():
    live_ready = AngelOneProvider().configured() and master_file().exists()
    return {
        "status": "ok",
        "data_mode": settings.data_mode,
        "market_data": "DEMO DATA" if settings.data_mode == "demo" else "LIVE DATA CONFIGURED" if live_ready else "MARKET DATA UNAVAILABLE",
        "paper_research": True,
    }


@app.get("/api/market/indices")
def indices():
    return dashboard.dashboard()["indices"]


@app.get("/api/market/regime")
def regime():
    data = dashboard.dashboard()
    return {"regime": data["market_regime"], "score": data["regime_score"], "details": data["regime_details"]}


@app.websocket("/ws/dashboard")
async def websocket_dashboard(websocket: WebSocket):
    if settings.marketmind_access_token:
        await websocket.close(code=1008, reason="WebSocket is disabled for personal-token deployments")
        return
    await websocket.accept()
    try:
        while True:
            await websocket.receive_text()
            await websocket.send_json(dashboard.dashboard())
    except WebSocketDisconnect:
        return


@app.exception_handler(Exception)
async def unhandled_error(request, exc):
    log.error("Unhandled API error for %s", request.url.path, exc_info=(type(exc), exc, exc.__traceback__))
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
