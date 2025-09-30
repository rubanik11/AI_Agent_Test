"""Config management routes."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.schemas import (
    ConfigResponseSchema,
    UpdateConstraintsSchema,
    UpdateRagSchema,
    UpdateSafetySchema,
    UpdateSystemPromptSchema,
)
from app.config import config_manager


router = APIRouter(prefix="/config", tags=["config"])


@router.get("", response_model=ConfigResponseSchema)
async def get_config() -> ConfigResponseSchema:
    config = await config_manager.get_agent_config()
    return ConfigResponseSchema(
        system_prompt=config.system_prompt,
        constraints=config.constraints,
        rag={
            "retrieval_top_k": config.rag.retrieval_top_k,
            "chunk_size": config.rag.chunk_size,
            "chunk_overlap": config.rag.chunk_overlap,
        },
        allowed_file_types=config.allowed_file_types,
        max_file_size_mb=config.max_file_size_mb,
        safety={
            "enabled": config.safety.enabled,
            "policies": config.safety.policies,
        },
    )


@router.put("/system-prompt", response_model=ConfigResponseSchema)
async def update_system_prompt(payload: UpdateSystemPromptSchema) -> ConfigResponseSchema:
    await config_manager.update_system_prompt(payload.system_prompt)
    return await get_config()


@router.put("/constraints", response_model=ConfigResponseSchema)
async def update_constraints(payload: UpdateConstraintsSchema) -> ConfigResponseSchema:
    await config_manager.update_constraints(payload.constraints)
    return await get_config()


@router.put("/rag", response_model=ConfigResponseSchema)
async def update_rag(payload: UpdateRagSchema) -> ConfigResponseSchema:
    settings = {
        "retrieval_top_k": payload.retrieval_top_k,
        "chunk_size": payload.chunk_size,
        "chunk_overlap": payload.chunk_overlap,
    }
    await config_manager.update_rag_settings(settings)
    return await get_config()


@router.put("/safety", response_model=ConfigResponseSchema)
async def update_safety(payload: UpdateSafetySchema) -> ConfigResponseSchema:
    await config_manager.update_safety_policies(payload.enabled, payload.policies)
    return await get_config()
