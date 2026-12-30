from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.memory_item import MemoryItem
    from app.models.workspace import Workspace


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Contribution(Base):
    __tablename__ = "contributions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_platform: Mapped[str] = mapped_column(String(40), nullable=False, default="manual")
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    raw_content: Mapped[str] = mapped_column(Text, nullable=False)
    raw_token_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    detected_format: Mapped[str] = mapped_column(String(32), nullable=False, default="text")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    workspace: Mapped["Workspace"] = relationship(back_populates="contributions")
    memories: Mapped[list["MemoryItem"]] = relationship(back_populates="contribution")
