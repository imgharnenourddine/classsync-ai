from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin
from app.rag.models import DIMENSION


class ConceptSignal(UUIDTimestampMixin, Base):
    __tablename__ = "concept_signals"
    __table_args__ = (
        UniqueConstraint("kind", "evidence_id"),
        CheckConstraint("kind IN ('question', 'breakpoint', 'pdr')"),
    )

    class_id: Mapped[UUID] = mapped_column(ForeignKey("classrooms.id"), index=True)
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("lecture_sessions.id", ondelete="CASCADE"), index=True
    )
    student_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    concept_key: Mapped[str] = mapped_column(String(120))
    label: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(16))
    evidence_id: Mapped[UUID]
    embedding: Mapped[list[float] | None] = mapped_column(Vector(DIMENSION))


class DifficultyAlert(UUIDTimestampMixin, Base):
    __tablename__ = "difficulty_alerts"
    __table_args__ = (UniqueConstraint("session_id", "concept_key"),)

    session_id: Mapped[UUID] = mapped_column(ForeignKey("lecture_sessions.id", ondelete="CASCADE"))
    concept_key: Mapped[str] = mapped_column(String(120))
