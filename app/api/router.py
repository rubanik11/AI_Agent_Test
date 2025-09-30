"""Assemble FastAPI routers."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import chat, config, ingest


api_router = APIRouter()
api_router.include_router(config.router)
api_router.include_router(ingest.router)
api_router.include_router(chat.router)
