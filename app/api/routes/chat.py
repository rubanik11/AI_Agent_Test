"""Chat endpoint implementing RAG flow."""
from __future__ import annotations

from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.api import deps
from app.api.schemas import ChatRequestSchema, ChatResponseSchema, SourceSchema
from app.llm.rag_service import ChatRequest
from app.utils.errors import AgentError


router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponseSchema)
async def chat(
    payload: ChatRequestSchema,
    stream: bool = Query(False, description="Return a streaming response"),
    rag_service=Depends(deps.get_rag_service),
):
    chat_request = ChatRequest(
        messages=[msg.model_dump() for msg in payload.messages],
        session_id=payload.session_id,
        constraints_override=payload.constraints_override,
        system_prompt_override=payload.system_prompt_override,
        top_k=payload.top_k,
        temperature=payload.temperature,
    )

    try:
        if stream:
            generator = await rag_service.chat(chat_request, stream=True)

            async def streamer() -> AsyncIterator[bytes]:
                async for chunk in generator:  # type: ignore[async-for]
                    yield chunk.encode("utf-8")

            return StreamingResponse(streamer(), media_type="text/plain")

        result = await rag_service.chat(chat_request, stream=False)
        assert not isinstance(result, AsyncIterator)
        sources = [SourceSchema(**src.__dict__) for src in result.sources]
        return ChatResponseSchema(content=result.content, sources=sources, usage=result.usage)
    except AgentError as err:
        raise HTTPException(status_code=400, detail={"code": err.code, "message": str(err)}) from err
