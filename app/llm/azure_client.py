"""Wrapper around Azure OpenAI for embeddings and chat completions."""
from __future__ import annotations

from typing import Any, AsyncIterator, Dict, List

from openai import AsyncAzureOpenAI
from tenacity import AsyncRetrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config.settings import get_settings
from app.utils.errors import EmbeddingError
from app.utils.logging import get_logger


logger = get_logger(__name__)


class AzureOpenAIClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncAzureOpenAI(
            api_key=settings.azure_openai.api_key,
            api_version=settings.azure_openai.api_version,
            azure_endpoint=settings.azure_openai.endpoint,
        )
        self._chat_model = settings.azure_openai.chat_deployment
        self._embed_model = settings.azure_openai.embed_deployment
        self._timeout = settings.azure_openai.request_timeout_seconds
        self._max_retries = settings.azure_openai.max_retries

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        async for attempt in AsyncRetrying(
            reraise=True,
            retry=retry_if_exception_type(Exception),
            wait=wait_exponential(multiplier=1, min=1, max=10),
            stop=stop_after_attempt(self._max_retries),
        ):
            with attempt:
                try:
                    response = await self._client.embeddings.create(
                        model=self._embed_model,
                        input=texts,
                        timeout=self._timeout,
                    )
                    return [item.embedding for item in response.data]
                except Exception as exc:  # pragma: no cover
                    logger.warning("embedding_retry", error=str(exc))
                    raise EmbeddingError(str(exc))
        raise EmbeddingError("Failed to generate embeddings")

    async def chat(
        self,
        messages: List[Dict[str, Any]],
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        response = await self._client.chat.completions.create(
            model=self._chat_model,
            messages=messages,
            temperature=temperature,
            timeout=self._timeout,
        )
        return {
            "content": response.choices[0].message.content,
            "usage": response.usage.model_dump() if response.usage else {},
        }

    async def stream_chat(
        self,
        messages: List[Dict[str, Any]],
        temperature: float = 0.2,
    ) -> AsyncIterator[str]:
        stream = await self._client.chat.completions.create(
            model=self._chat_model,
            messages=messages,
            temperature=temperature,
            stream=True,
            timeout=self._timeout,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
