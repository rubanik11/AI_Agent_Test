"""Postgres + pgvector implementation of the vector store."""
from __future__ import annotations

from typing import Iterable, List

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert

from app.db.models import Chunk, Embedding, Source
from app.db.session import AsyncSessionMaker
from app.retrieval.vector_store.base import SearchResult, VectorRecord, VectorStore


class PostgresVectorStore(VectorStore):
    def __init__(self) -> None:
        self._session_factory = AsyncSessionMaker

    async def upsert(self, records: Iterable[VectorRecord]) -> None:
        records_list = list(records)
        if not records_list:
            return
        async with self._session_factory() as session:
            for record in records_list:
                stmt = insert(Embedding).values(
                    chunk_id=record.chunk_id,
                    vector=record.vector,
                )
                stmt = stmt.on_conflict_do_update(
                    index_elements=[Embedding.chunk_id],
                    set_={"vector": stmt.excluded.vector},
                )
                await session.execute(stmt)
            await session.commit()

    async def search(self, query: list[float], top_k: int) -> List[SearchResult]:
        async with self._session_factory() as session:
            distance = Embedding.vector.l2_distance(query)
            stmt = (
                select(
                    Chunk.id,
                    Chunk.text,
                    Chunk.meta,
                    distance.label("distance"),
                )
                .join(Chunk, Chunk.id == Embedding.chunk_id)
                .join(Source, Source.id == Chunk.source_id)
                .where(Source.is_deleted.is_(False))
                .order_by(distance)
                .limit(top_k)
            )
            result = await session.execute(stmt)
            rows = result.all()
            search_results: list[SearchResult] = []
            for row in rows:
                score = 1 / (1 + row.distance) if row.distance is not None else 0.0
                search_results.append(
                    SearchResult(
                        chunk_id=str(row.id),
                        score=score,
                        text=row.text,
                        metadata=row.meta,
                    )
                )
            return search_results

    async def delete_source(self, source_id: str) -> None:
        async with self._session_factory() as session:
            chunk_ids_stmt = select(Chunk.id).where(Chunk.source_id == source_id)
            chunk_rows = (await session.execute(chunk_ids_stmt)).scalars().all()
            if chunk_rows:
                await session.execute(delete(Embedding).where(Embedding.chunk_id.in_(chunk_rows)))
            await session.execute(update(Source).where(Source.id == source_id).values(is_deleted=True))
            await session.commit()
