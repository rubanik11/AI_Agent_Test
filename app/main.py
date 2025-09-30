"""FastAPI application entrypoint."""
from __future__ import annotations

from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.api.routes import health
from app.config.settings import AppSettings, get_settings
from app.db.session import init_db
from app.utils.errors import AgentError, ErrorResponse
from app.utils.logging import configure_logging, get_logger


configure_logging()
logger = get_logger(__name__)
settings = get_settings()

app = FastAPI(title="AI Document Agent", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.security.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def verify_api_key(x_api_key: Optional[str] = Header(default=None)):
    api_keys = settings.security.api_keys
    if api_keys and x_api_key not in api_keys:
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.on_event("startup")
async def on_startup():
    logger.info("app_startup", environment=settings.environment)
    await init_db()


@app.exception_handler(AgentError)
async def agent_error_handler(request: Request, exc: AgentError):
    correlation_id = request.headers.get("X-Correlation-ID", "unknown")
    error = ErrorResponse(code=exc.code, message=str(exc), correlation_id=correlation_id, details=exc.details)
    return JSONResponse(status_code=400, content=error.__dict__)


app.include_router(health.router)
app.include_router(api_router, dependencies=[Depends(verify_api_key)])
