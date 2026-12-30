from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.workspace import Workspace


class WorkspaceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_all(self) -> list[Workspace]:
        stmt = select(Workspace).order_by(Workspace.updated_at.desc(), Workspace.id.desc())
        return list(self.db.scalars(stmt).all())

    def get_by_id(self, workspace_id: int) -> Workspace | None:
        return self.db.get(Workspace, workspace_id)

    def get_by_name_ci(self, name: str) -> Workspace | None:
        stmt = select(Workspace).where(func.lower(Workspace.name) == name.lower())
        return self.db.scalar(stmt)

    def create(self, name: str, description: str) -> Workspace:
        workspace = Workspace(name=name, description=description)
        self.db.add(workspace)
        self.db.commit()
        self.db.refresh(workspace)
        return workspace

    def update(self, workspace: Workspace, *, name: str | None = None, description: str | None = None) -> Workspace:
        if name is not None:
            workspace.name = name
        if description is not None:
            workspace.description = description
        self.db.commit()
        self.db.refresh(workspace)
        return workspace

    def delete(self, workspace: Workspace) -> None:
        self.db.delete(workspace)
        self.db.commit()
