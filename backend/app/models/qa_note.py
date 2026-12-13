"""QA notes — lightweight in-app feedback capture (Sprint 26.6).

Free-text observations logged while testing/using CreatorLab, optionally
tagged to an episode or a creator. Deliberately separate from CreatorMemory:
these are operator notes about the product, not fiction canon.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base

QA_TARGET_TYPES = ("general", "episode", "creator")
QA_STATUSES = ("open", "done")


class QaNote(Base):
    __tablename__ = "qa_notes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    target_type: Mapped[str] = mapped_column(
        String(16), default="general", index=True
    )
    episode_id: Mapped[int | None] = mapped_column(
        ForeignKey("episodes.id"), nullable=True, index=True
    )
    creator_id: Mapped[int | None] = mapped_column(
        ForeignKey("creators.id"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(16), default="open", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
