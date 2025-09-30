"""Dependency injection helpers for FastAPI routes."""
from __future__ import annotations

from functools import lru_cache

from app.llm.azure_client import AzureOpenAIClient
from app.llm.conversation_service import ConversationService
from app.llm.rag_service import RAGService
from app.retrieval.vector_store.postgres import PostgresVectorStore
from app.ingest.service import IngestService


@lru_cache(maxsize=1)
def get_vector_store() -> PostgresVectorStore:
    return PostgresVectorStore()


@lru_cache(maxsize=1)
def get_openai_client() -> AzureOpenAIClient:
    return AzureOpenAIClient()


@lru_cache(maxsize=1)
def get_conversation_service() -> ConversationService:
    return ConversationService()


@lru_cache(maxsize=1)
def get_rag_service() -> RAGService:
    return RAGService(get_vector_store(), get_openai_client(), get_conversation_service())


@lru_cache(maxsize=1)
def get_ingest_service() -> IngestService:
    return IngestService(get_vector_store(), get_openai_client())
