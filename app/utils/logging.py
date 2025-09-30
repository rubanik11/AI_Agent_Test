"""Logging utilities for structured logging across the service."""
from __future__ import annotations

import logging
import sys
from typing import Any

import structlog


def configure_logging(level: int = logging.INFO) -> None:
    """Configure structlog for JSON output with correlation support."""
    timestamper = structlog.processors.TimeStamper(fmt="iso")

    pre_chain: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        timestamper,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
        force=True,
    )

    structlog.configure(
        processors=pre_chain
        + [
            structlog.processors.EventRenamer("message"),
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None, **binds: Any) -> structlog.stdlib.BoundLogger:
    """Return a bound logger with optional static context variables."""
    logger = structlog.get_logger(name)
    if binds:
        logger = logger.bind(**binds)
    return logger
