"""Vector store abstraction."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Protocol


@dataclass
class VectorRecord:
    chunk_id: str
    vector: list[float]
    metadata: dict


@dataclass
class SearchResult:
    chunk_id: str
    score: float
    text: str
    metadata: dict


class VectorStore(Protocol):
    async def upsert(self, records: Iterable[VectorRecord]) -> None:
        ...

    async def search(self, query: list[float], top_k: int) -> List[SearchResult]:
        ...

    async def delete_source(self, source_id: str) -> None:
        ...
