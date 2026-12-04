from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class LearningMemory(UUIDTimestampMixin, Base):
    __tablename__ = "learning_memory"
    __table_args__ = (
        UniqueConstraint("student_id", "class_id", "concept_key"),
        CheckConstraint("status IN ('unknown', 'practicing', 'needs_review', 'demonstrated')"),
    )

    student_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    class_id: Mapped[UUID] = mapped_column(ForeignKey("classrooms.id"), index=True)
    concept_key: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(16), default="unknown")
    evidence_count: Mapped[int] = mapped_column(default=0)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)
    preference: Mapped[str | None] = mapped_column(Text)


class LearningEvidence(UUIDTimestampMixin, Base):
    __tablename__ = "learning_evidence"
    __table_args__ = (UniqueConstraint("memory_id", "source_type", "source_id"),)

    memory_id: Mapped[UUID] = mapped_column(
        ForeignKey("learning_memory.id", ondelete="CASCADE"), index=True
    )
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("lecture_sessions.id", ondelete="CASCADE"), index=True
    )
    source_type: Mapped[str] = mapped_column(String(30))
    source_id: Mapped[UUID] = mapped_column(index=True)
    outcome: Mapped[str] = mapped_column(String(32))
    summary: Mapped[str] = mapped_column(Text)
