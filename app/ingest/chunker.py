"""Chunking logic for parsed documents."""
from __future__ import annotations

from typing import Iterable, List

import tiktoken

from app.ingest.models import ChunkPayload, ParsedDocument


class TokenChunker:
    def __init__(self, chunk_size: int, chunk_overlap: int, model: str = "text-embedding-3-large") -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        self.model = model

    def chunk_document(self, document: ParsedDocument) -> List[ChunkPayload]:
        chunks: list[ChunkPayload] = []
        for section_index, section in enumerate(document.sections):
            section_chunks = self._chunk_text(section.text)
            for idx, chunk_text in enumerate(section_chunks):
                metadata = {
                    "sectionIndex": section_index,
                    **section.metadata,
                }
                chunks.append(ChunkPayload(text=chunk_text, metadata=metadata))
        return chunks

    def _chunk_text(self, text: str) -> Iterable[str]:
        tokens = self.tokenizer.encode(text)
        start = 0
        length = len(tokens)
        while start < length:
            end = min(start + self.chunk_size, length)
            chunk = tokens[start:end]
            yield self.tokenizer.decode(chunk)
            if end == length:
                break
            start = max(0, end - self.chunk_overlap)
