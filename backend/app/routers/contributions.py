from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.contribution import (
    ContributionIngestRequest,
    ContributionResponse,
    IngestResultResponse,
)
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/workspaces/{workspace_id}/contributions", tags=["Ingestion"])


@router.get("", response_model=list[ContributionResponse])
def list_contributions(
    workspace_id: int,
    db: Session = Depends(get_db),
) -> list[ContributionResponse]:
    return IngestionService(db).list_contributions(workspace_id)


@router.post("/ingest", response_model=IngestResultResponse, status_code=status.HTTP_201_CREATED)
def ingest_chat_text(
    workspace_id: int,
    payload: ContributionIngestRequest,
    db: Session = Depends(get_db),
) -> IngestResultResponse:
    return IngestionService(db).ingest_text(workspace_id, payload)


@router.post("/upload", response_model=IngestResultResponse, status_code=status.HTTP_201_CREATED)
async def upload_chat_file(
    workspace_id: int,
    file: UploadFile = File(...),
    source_platform: str = Form("chatgpt"),
    title: str | None = Form(None),
    db: Session = Depends(get_db),
) -> IngestResultResponse:
    file_bytes = await file.read()
    return IngestionService(db).ingest_upload(
        workspace_id,
        filename=file.filename or "upload.txt",
        file_bytes=file_bytes,
        source_platform=source_platform,
        title=title,
    )
