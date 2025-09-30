"""Healthcheck route."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter

from app.utils.logging import get_logger


router = APIRouter(tags=["health"])
logger = get_logger(__name__)


@router.get("/health")
async def health():
    logger.info("health_check")
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat() + "Z"}
