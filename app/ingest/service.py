"""Ingestion service orchestrating parsing, chunking, embedding, and persistence."""
from __future__ import annotations

import asyncio
import shutil
import uuid
from pathlib import Path
from typing import List

from fastapi import UploadFile

from app.config import config_manager
from app.config.settings import get_settings
from app.db.models import Chunk as ChunkModel
from app.db.models import IngestJobStatus, Source
from app.db.session import AsyncSessionMaker
from app.ingest.chunker import TokenChunker
from app.ingest.document_parser import DocumentParser
from app.ingest.file_validator import hash_file, validate_file
from app.ingest.models import ChunkPayload
from app.llm.azure_client import AzureOpenAIClient
from app.retrieval.vector_store.base import VectorRecord, VectorStore
from app.utils.errors import ParseError
from app.utils.logging import get_logger


logger = get_logger(__name__)


class IngestService:
    def __init__(self, vector_store: VectorStore, openai_client: AzureOpenAIClient) -> None:
        self._settings = get_settings()
        self._parser = DocumentParser()
        self._vector_store = vector_store
        self._openai = openai_client

    async def ingest_upload(self, file: UploadFile) -> dict:
        config = await config_manager.get_agent_config()
        job_id = await self._create_job(file.filename)
        try:
            temp_path = await self._save_temp_file(file)
            mime = validate_file(temp_path, config.allowed_file_types, config.max_file_size_mb)
            file_hash = hash_file(temp_path)

            parsed_document = await asyncio.to_thread(self._parser.parse, temp_path, mime)
            chunker = TokenChunker(config.rag.chunk_size, config.rag.chunk_overlap)
            chunk_payloads = await asyncio.to_thread(chunker.chunk_document, parsed_document)
            if not chunk_payloads:
                raise ParseError(file.filename, "Document contains no indexable text")

            embeddings = await self._embed_chunks(chunk_payloads)
            ingest_result = await self._persist(
                file_path=temp_path,
                original_name=file.filename,
                mime=mime,
                file_hash=file_hash,
                chunk_payloads=chunk_payloads,
                embeddings=embeddings,
            )

            await self._update_job(job_id, status="completed", source_id=ingest_result["source_id"], detail=ingest_result)
            return {
                "job_id": str(job_id),
                "status": "completed",
                "source_id": ingest_result["source_id"],
                "chunk_count": ingest_result["chunk_count"],
                "metadata": ingest_result["metadata"],
            }
        except Exception as exc:
            await self._update_job(job_id, status="failed", error=str(exc))
            logger.exception("ingest_failed", job_id=str(job_id))
            raise
        finally:
            if 'temp_path' in locals():
                Path(temp_path).unlink(missing_ok=True)

    async def _embed_chunks(self, chunks: List[ChunkPayload]) -> List[List[float]]:
        texts = [chunk.text for chunk in chunks]
        if not texts:
            return []
        return await self._openai.embed_texts(texts)

    async def _persist(
        self,
        file_path: str,
        original_name: str,
        mime: str,
        file_hash: str,
        chunk_payloads: List[ChunkPayload],
        embeddings: List[List[float]],
    ) -> dict:
        storage_dir = Path(self._settings.storage.local_storage_path)
        storage_dir.mkdir(parents=True, exist_ok=True)
        destination = storage_dir / f"{uuid.uuid4()}-{original_name}"
        shutil.move(file_path, destination)

        async with AsyncSessionMaker() as session:
            source = Source(
                filename=original_name,
                mime=mime,
                size=destination.stat().st_size,
                hash=file_hash,
            )
            session.add(source)
            await session.flush()
            source_id = str(source.id)

            chunk_models: list[ChunkModel] = []
            for index, payload in enumerate(chunk_payloads):
                metadata = {
                    "source_id": source_id,
                    "filename": source.filename,
                    **payload.metadata,
                }
                chunk_model = ChunkModel(
                    source_id=source.id,
                    chunk_index=index,
                    text=payload.text,
                    meta=metadata,
                )
                session.add(chunk_model)
                chunk_models.append(chunk_model)
            await session.flush()
            await session.commit()

        vector_records = []
        for chunk_model, embedding in zip(chunk_models, embeddings):
            vector_records.append(
                VectorRecord(
                    chunk_id=str(chunk_model.id),
                    vector=embedding,
                    metadata=chunk_model.meta,
                )
            )
        await self._vector_store.upsert(vector_records)

        return {
            "source_id": source_id,
            "chunk_count": len(chunk_models),
            "metadata": {
                "mime": mime,
                "hash": file_hash,
                "stored_path": str(destination),
            },
        }

    async def _create_job(self, file_name: str) -> uuid.UUID:
        async with AsyncSessionMaker() as session:
            job = IngestJobStatus(id=uuid.uuid4(), status="processing", file_name=file_name)
            session.add(job)
            await session.commit()
            return job.id

    async def _update_job(
        self,
        job_id: uuid.UUID,
        *,
        status: str,
        source_id: str | None = None,
        detail: dict | None = None,
        error: str | None = None,
    ) -> None:
        async with AsyncSessionMaker() as session:
            job = await session.get(IngestJobStatus, job_id)
            if not job:
                return
            job.status = status
            if source_id:
                job.source_id = uuid.UUID(source_id)
            job.detail = detail
            job.error = error
            await session.commit()

    async def _save_temp_file(self, file: UploadFile) -> str:
        tmp_dir = Path(self._settings.storage.local_storage_path) / "tmp"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = tmp_dir / f"upload-{uuid.uuid4()}-{file.filename}"
        contents = await file.read()
        temp_path.write_bytes(contents)
        await file.seek(0)
        return str(temp_path)
