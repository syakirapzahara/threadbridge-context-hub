from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.contribution import Contribution


class ContributionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_workspace(self, workspace_id: int) -> list[Contribution]:
        stmt = (
            select(Contribution)
            .where(Contribution.workspace_id == workspace_id)
            .order_by(Contribution.created_at.desc(), Contribution.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def total_raw_tokens(self, workspace_id: int) -> int:
        stmt = select(func.coalesce(func.sum(Contribution.raw_token_count), 0)).where(
            Contribution.workspace_id == workspace_id
        )
        return int(self.db.scalar(stmt) or 0)

    def create(
        self,
        *,
        workspace_id: int,
        source_platform: str,
        title: str,
        raw_content: str,
        raw_token_count: int,
        detected_format: str,
    ) -> Contribution:
        item = Contribution(
            workspace_id=workspace_id,
            source_platform=source_platform,
            title=title,
            raw_content=raw_content,
            raw_token_count=raw_token_count,
            detected_format=detected_format,
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item
