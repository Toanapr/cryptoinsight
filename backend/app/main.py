"""FastAPI application entry point: `uvicorn app.main:app`."""

from fastapi import FastAPI

from app.api.health import router as health_router
from app.api.ws import router as ws_router

app = FastAPI(title="Crypto Strategy Lab API", version="0.1.0")
app.include_router(health_router)
app.include_router(ws_router)
