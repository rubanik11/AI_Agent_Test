"""Ingestion API routes."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api import deps
from app.api.schemas import DeleteSourceResponseSchema, IngestResponseSchema, IngestStatusResponseSchema
from app.db.models import IngestJobStatus, Source
from app.db.session import AsyncSessionMaker
from app.utils.errors import AgentError


router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("", response_model=IngestResponseSchema)
async def ingest_document(
    file: UploadFile = File(...),
    service=Depends(deps.get_ingest_service),
):
    try:
        result = await service.ingest_upload(file)
        return IngestResponseSchema(**result)
    except AgentError as err:
        raise HTTPException(status_code=400, detail={"code": err.code, "message": str(err)}) from err


@router.get("/status", response_model=IngestStatusResponseSchema)
async def ingest_status(id: UUID):
    async with AsyncSessionMaker() as session:
        job = await session.get(IngestJobStatus, id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return IngestStatusResponseSchema(
            job_id=str(job.id),
            status=job.status,
            source_id=str(job.source_id) if job.source_id else None,
            error=job.error,
            detail=job.detail,
        )


@router.delete("/source", response_model=DeleteSourceResponseSchema)
async def delete_source(id: UUID, vector_store=Depends(deps.get_vector_store)):
    async with AsyncSessionMaker() as session:
        source = await session.get(Source, id)
        if not source:
            raise HTTPException(status_code=404, detail="Source not found")
        source.is_deleted = True
        await session.commit()
    await vector_store.delete_source(str(id))
    return DeleteSourceResponseSchema(source_id=str(id), status="deleted")
