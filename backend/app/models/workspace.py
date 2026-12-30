from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.chat_message import ChatMessage
    from app.models.contribution import Contribution
    from app.models.handoff_pack import HandoffPack
    from app.models.memory_item import MemoryItem


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    contributions: Mapped[list["Contribution"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    memories: Mapped[list["MemoryItem"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    handoff_packs: Mapped[list["HandoffPack"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
