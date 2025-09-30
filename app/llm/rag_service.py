"""Retrieval-augmented generation orchestration."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, AsyncIterator, Dict, List, Optional

from app.config import config_manager
from app.llm.azure_client import AzureOpenAIClient
from app.llm.conversation_service import ConversationService
from app.policies.enforcer import PolicyEnforcer
from app.retrieval.vector_store.base import SearchResult, VectorStore


@dataclass
class ChatRequest:
    messages: List[Dict[str, str]]
    session_id: Optional[str]
    constraints_override: Optional[List[dict[str, Any]]] = None
    system_prompt_override: Optional[str] = None
    top_k: Optional[int] = None
    temperature: float = 0.2


@dataclass
class SourceAttribution:
    source_id: str
    filename: str
    location: str


@dataclass
class ChatResponse:
    content: str
    sources: List[SourceAttribution]
    usage: Dict[str, Any]


class RAGService:
    def __init__(
        self,
        vector_store: VectorStore,
        openai_client: AzureOpenAIClient,
        conversation_service: ConversationService,
    ) -> None:
        self._vector_store = vector_store
        self._openai = openai_client
        self._conversations = conversation_service

    async def chat(self, request: ChatRequest, stream: bool = False) -> ChatResponse | AsyncIterator[str]:
        config = await config_manager.get_agent_config()
        rules = request.constraints_override or config.constraints
        enforcer = PolicyEnforcer(rules)

        system_prompt = request.system_prompt_override or config.system_prompt
        system_prompt = system_prompt.strip() + "\nSafety addendum: Adhere to corporate privacy and cite sources."

        user_messages = [msg for msg in request.messages if msg["role"] == "user"]
        if not user_messages:
            raise ValueError("chat request must include a user message")
        latest_user_message = user_messages[-1]["content"]
        sanitized_input = enforcer.apply_input(latest_user_message)

        top_k = request.top_k or config.rag.retrieval_top_k
        top_k = enforcer.apply_retrieval(top_k)

        query_embedding = (await self._openai.embed_texts([sanitized_input]))[0]
        search_results = await self._vector_store.search(query_embedding, top_k=top_k)
        context_message, sources = self._build_context(search_results)

        messages = self._build_messages(
            system_prompt=system_prompt,
            context=context_message,
            history=request.messages,
            sanitized_user=sanitized_input,
        )

        conversation_id = await self._conversations.get_or_create_conversation(request.session_id)
        await self._conversations.save_messages(
            conversation_id,
            [("user", sanitized_input)],
        )

        if stream:
            return self._stream_response(messages, enforcer, sources, conversation_id, request.temperature)

        result = await self._openai.chat(messages, temperature=request.temperature)
        content = result["content"]
        content = enforcer.apply_output(content)
        await self._conversations.save_messages(conversation_id, [("assistant", content)])
        content_with_sources = self._append_sources(content, sources)
        return ChatResponse(content=content_with_sources, sources=sources, usage=result.get("usage", {}))

    async def _stream_response(
        self,
        messages: List[Dict[str, Any]],
        enforcer: PolicyEnforcer,
        sources: List[SourceAttribution],
        conversation_id: uuid.UUID,
        temperature: float,
    ) -> AsyncIterator[str]:
        stream = self._openai.stream_chat(messages, temperature=temperature)
        output_buffer: List[str] = []
        async for chunk in stream:
            output_buffer.append(chunk)
            yield chunk
        content = "".join(output_buffer)
        content = enforcer.apply_output(content)
        await self._conversations.save_messages(conversation_id, [("assistant", content)])
        yield self._format_sources(sources)

    def _build_context(self, search_results: List[SearchResult]) -> tuple[str, List[SourceAttribution]]:
        if not search_results:
            return "", []
        context_parts = []
        sources: list[SourceAttribution] = []
        for idx, result in enumerate(search_results, start=1):
            metadata = result.metadata or {}
            source_id = str(metadata.get("source_id", "unknown"))
            filename = metadata.get("filename", "unknown")
            location_bits = []
            if page := metadata.get("page"):
                location_bits.append(f"page {page}")
            if slide := metadata.get("slide"):
                location_bits.append(f"slide {slide}")
            if sheet := metadata.get("sheet"):
                location_bits.append(f"sheet {sheet}")
            if heading := metadata.get("heading"):
                location_bits.append(f"heading {heading}")
            location = ", ".join(location_bits) if location_bits else "section"
            context_parts.append(
                f"[Source {idx}] {result.text}\nMetadata: file={filename}, {location}, chunkId={result.chunk_id}"
            )
            sources.append(
                SourceAttribution(
                    source_id=source_id,
                    filename=filename,
                    location=location,
                )
            )
        context_message = "\n\n".join(context_parts)
        return context_message, sources

    def _build_messages(
        self,
        system_prompt: str,
        context: str,
        history: List[Dict[str, str]],
        sanitized_user: str,
    ) -> List[Dict[str, Any]]:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {
                "role": "system",
                "name": "context",
                "content": (context or "No relevant context found. Answer based on general knowledge."),
            },
            {
                "role": "system",
                "name": "developer",
                "content": (
                    "Always cite sources using format `[filename, location]`. "
                    "If context is insufficient, ask for clarification."
                ),
            },
        ]
        history_messages = history[:-1] if history and history[-1]["role"] == "user" else history
        for message in history_messages:
            if message["role"] == "system":
                continue
            messages.append(message)
        messages.append({"role": "user", "content": sanitized_user})
        return messages

    def _append_sources(self, content: str, sources: List[SourceAttribution]) -> str:
        return content + "\n\n" + self._format_sources(sources)

    def _format_sources(self, sources: List[SourceAttribution]) -> str:
        if not sources:
            return "Sources: none"
        unique = {(src.source_id, src.location): src for src in sources}.values()
        formatted = ", ".join(f"{src.filename} ({src.location})" for src in unique)
        return f"Sources: {formatted}"
