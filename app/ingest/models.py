"""Models used during document ingestion."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ParsedDocumentSection:
    text: str
    metadata: dict[str, Any]


@dataclass
class ParsedDocument:
    source_name: str
    mime_type: str
    sections: list[ParsedDocumentSection]


@dataclass
class ChunkPayload:
    text: str
    metadata: dict[str, Any]


@dataclass
class IngestResult:
    source_id: str
    chunks: list[ChunkPayload]
    metadata: dict[str, Any]
