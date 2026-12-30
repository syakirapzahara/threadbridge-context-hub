from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.export_service import ExportService

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["Export"])


@router.get("/export")
def export_workspace(
    workspace_id: int,
    export_format: str = Query(default="md", alias="format"),
    db: Session = Depends(get_db),
) -> Response:
    content, media_type, filename = ExportService(db).export_workspace(
        workspace_id, export_format
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
