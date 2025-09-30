"""Config manager backed by the database."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, List

from sqlalchemy import select, update

from app.config.defaults import (
    DEFAULT_ALLOWED_FILE_TYPES,
    DEFAULT_CONSTRAINTS,
    DEFAULT_POLICIES,
    DEFAULT_RAG_SETTINGS,
    DEFAULT_SYSTEM_PROMPT,
)
from app.db.models import Config
from app.db.session import AsyncSessionMaker
from app.utils.logging import get_logger


logger = get_logger(__name__)


@dataclass
class PolicyConfig:
    enabled: bool
    policies: list[dict[str, Any]]


@dataclass
class RagConfig:
    retrieval_top_k: int
    chunk_size: int
    chunk_overlap: int


@dataclass
class AgentConfig:
    system_prompt: str
    constraints: list[dict[str, Any]]
    rag: RagConfig
    allowed_file_types: list[str]
    max_file_size_mb: int
    safety: PolicyConfig


async def _ensure_config(session) -> Config:
    result = await session.execute(select(Config).limit(1))
    config = result.scalar_one_or_none()
    if config:
        return config

    config = Config(
        id=1,
        system_prompt=DEFAULT_SYSTEM_PROMPT,
        constraints={"rules": DEFAULT_CONSTRAINTS},
        rag=DEFAULT_RAG_SETTINGS,
        allowed_file_types=DEFAULT_ALLOWED_FILE_TYPES,
        max_file_size_mb=20,
        safety_policies_enabled=True,
        safety_policies={"policies": DEFAULT_POLICIES},
    )
    session.add(config)
    await session.flush()
    logger.info("config_initialized")
    return config


async def get_agent_config() -> AgentConfig:
    async with AsyncSessionMaker() as session:
        config = await _ensure_config(session)
        rag = config.rag or {}
        safety_policies = config.safety_policies or {}
        return AgentConfig(
            system_prompt=config.system_prompt,
            constraints=config.constraints.get("rules", []) if config.constraints else [],
            rag=RagConfig(
                retrieval_top_k=rag.get("retrieval_top_k", DEFAULT_RAG_SETTINGS["retrieval_top_k"]),
                chunk_size=rag.get("chunk_size", DEFAULT_RAG_SETTINGS["chunk_size"]),
                chunk_overlap=rag.get("chunk_overlap", DEFAULT_RAG_SETTINGS["chunk_overlap"]),
            ),
            allowed_file_types=config.allowed_file_types or DEFAULT_ALLOWED_FILE_TYPES,
            max_file_size_mb=config.max_file_size_mb,
            safety=PolicyConfig(
                enabled=config.safety_policies_enabled,
                policies=safety_policies.get("policies", DEFAULT_POLICIES),
            ),
        )


async def update_system_prompt(prompt: str) -> AgentConfig:
    async with AsyncSessionMaker() as session:
        config = await _ensure_config(session)
        config.system_prompt = prompt
        await session.commit()
        return await get_agent_config()


async def update_constraints(constraints: list[dict[str, Any]]) -> AgentConfig:
    async with AsyncSessionMaker() as session:
        config = await _ensure_config(session)
        config.constraints = {"rules": constraints}
        await session.commit()
        return await get_agent_config()


async def update_rag_settings(settings: Dict[str, Any]) -> AgentConfig:
    async with AsyncSessionMaker() as session:
        config = await _ensure_config(session)
        config.rag = settings
        await session.commit()
        return await get_agent_config()


async def update_safety_policies(enabled: bool, policies: List[dict[str, Any]]) -> AgentConfig:
    async with AsyncSessionMaker() as session:
        config = await _ensure_config(session)
        config.safety_policies_enabled = enabled
        config.safety_policies = {"policies": policies}
        await session.commit()
        return await get_agent_config()
