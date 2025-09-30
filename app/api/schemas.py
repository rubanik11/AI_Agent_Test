"""Pydantic schemas for API payloads."""
from __future__ import annotations

from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field


class MessageSchema(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str


class ChatRequestSchema(BaseModel):
    messages: List[MessageSchema]
    session_id: Optional[str] = Field(default=None, alias="session_id")
    constraints_override: Optional[List[dict[str, Any]]] = None
    system_prompt_override: Optional[str] = None
    top_k: Optional[int] = None
    temperature: float = 0.2


class SourceSchema(BaseModel):
    source_id: str
    filename: str
    location: str


class ChatResponseSchema(BaseModel):
    content: str
    sources: List[SourceSchema]
    usage: dict[str, Any] | None = None


class ConfigResponseSchema(BaseModel):
    system_prompt: str
    constraints: list[dict[str, Any]]
    rag: dict[str, Any]
    allowed_file_types: list[str]
    max_file_size_mb: int
    safety: dict[str, Any]


class UpdateSystemPromptSchema(BaseModel):
    system_prompt: str


class UpdateConstraintsSchema(BaseModel):
    constraints: list[dict[str, Any]]


class UpdateRagSchema(BaseModel):
    retrieval_top_k: int
    chunk_size: int
    chunk_overlap: int


class UpdateSafetySchema(BaseModel):
    enabled: bool
    policies: list[dict[str, Any]]


class IngestResponseSchema(BaseModel):
    job_id: str
    status: str
    source_id: str | None
    chunk_count: int
    metadata: dict[str, Any]


class IngestStatusResponseSchema(BaseModel):
    job_id: str
    status: str
    source_id: str | None
    error: str | None
    detail: dict[str, Any] | None


class DeleteSourceResponseSchema(BaseModel):
    source_id: str
    status: str
