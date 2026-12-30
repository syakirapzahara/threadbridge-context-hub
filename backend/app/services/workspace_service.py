from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.workspace import Workspace
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate


class WorkspaceService:
    def __init__(self, db: Session) -> None:
        self.repository = WorkspaceRepository(db)

    def list_workspaces(self) -> list[Workspace]:
        return self.repository.list_all()

    def get_workspace(self, workspace_id: int) -> Workspace:
        workspace = self.repository.get_by_id(workspace_id)
        if workspace is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workspace with id {workspace_id} was not found.",
            )
        return workspace

    def create_workspace(self, payload: WorkspaceCreate) -> Workspace:
        existing = self.repository.get_by_name_ci(payload.name)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Workspace '{payload.name}' already exists.",
            )
        return self.repository.create(name=payload.name, description=payload.description)

    def update_workspace(self, workspace_id: int, payload: WorkspaceUpdate) -> Workspace:
        workspace = self.get_workspace(workspace_id)

        if payload.name is not None:
            existing = self.repository.get_by_name_ci(payload.name)
            if existing is not None and existing.id != workspace.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Workspace '{payload.name}' already exists.",
                )

        return self.repository.update(
            workspace,
            name=payload.name,
            description=payload.description,
        )

    def delete_workspace(self, workspace_id: int) -> None:
        workspace = self.get_workspace(workspace_id)
        self.repository.delete(workspace)
