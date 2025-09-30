import uuid

import pytest

from app.config import config_manager
from app.llm.rag_service import ChatRequest, RAGService
from app.retrieval.vector_store.base import SearchResult


class StubVectorStore:
    async def upsert(self, records):
        self.records = list(records)

    async def search(self, query, top_k):
        return [
            SearchResult(
                chunk_id="chunk-1",
                score=0.9,
                text="Important context",
                metadata={"source_id": "src-1", "filename": "file.pdf", "page": 1},
            )
        ]

    async def delete_source(self, source_id: str):
        return None


class StubAzureClient:
    async def embed_texts(self, texts):
        return [[0.1, 0.2, 0.3]]

    async def chat(self, messages, temperature=0.2, stream=False):
        assert messages[-1]["content"].startswith("Hello")
        return {"content": "Response", "usage": {"tokens": 10}}


class StubConversationService:
    def __init__(self):
        self.saved = []

    async def get_or_create_conversation(self, session_id):
        return uuid.uuid4()

    async def save_messages(self, conversation_id, messages):
        self.saved.extend(messages)

    async def fetch_history(self, conversation_id):
        return []


class DummyPolicy:
    def __init__(self):
        self.enabled = False
        self.policies = []


class DummyRag:
    def __init__(self):
        self.retrieval_top_k = 2
        self.chunk_size = 100
        self.chunk_overlap = 10


class DummyConfig:
    def __init__(self):
        self.system_prompt = "System"
        self.constraints = []
        self.rag = DummyRag()
        self.allowed_file_types = []
        self.max_file_size_mb = 10
        self.safety = DummyPolicy()


@pytest.mark.asyncio
async def test_rag_service_builds_sources(monkeypatch):
    async def fake_get_agent_config():
        return DummyConfig()

    monkeypatch.setattr(config_manager, "get_agent_config", fake_get_agent_config)
    service = RAGService(StubVectorStore(), StubAzureClient(), StubConversationService())
    request = ChatRequest(messages=[{"role": "user", "content": "Hello"}], session_id=None)
    result = await service.chat(request, stream=False)
    assert result.sources[0].filename == "file.pdf"
    assert "Sources:" in result.content
