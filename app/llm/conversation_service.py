"""Persistence helper for storing conversation history."""
from __future__ import annotations

import uuid
from typing import Iterable, List

from sqlalchemy import select

from app.db.models import Conversation, Message
from app.db.session import AsyncSessionMaker


class ConversationService:
    async def get_or_create_conversation(self, session_id: str | None) -> uuid.UUID:
        if session_id:
            try:
                conversation_id = uuid.UUID(session_id)
            except ValueError:
                conversation_id = uuid.uuid4()
        else:
            conversation_id = uuid.uuid4()

        async with AsyncSessionMaker() as session:
            result = await session.execute(select(Conversation).where(Conversation.id == conversation_id))
            conversation = result.scalar_one_or_none()
            if conversation is None:
                conversation = Conversation(id=conversation_id)
                session.add(conversation)
                await session.commit()
        return conversation_id

    async def save_messages(
        self,
        conversation_id: uuid.UUID,
        messages: Iterable[tuple[str, str]],
    ) -> None:
        async with AsyncSessionMaker() as session:
            for role, content in messages:
                session.add(Message(conversation_id=conversation_id, role=role, content=content))
            await session.commit()

    async def fetch_history(self, conversation_id: uuid.UUID) -> List[Message]:
        async with AsyncSessionMaker() as session:
            result = await session.execute(
                select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at)
            )
            return list(result.scalars())
