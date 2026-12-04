from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class Question(UUIDTimestampMixin, Base):
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("student_id", "client_request_id", name="uq_question_retry"),
        CheckConstraint("status IN ('pending', 'answered', 'insufficient_sources', 'escalated')"),
    )

    student_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    session_id: Mapped[UUID] = mapped_column(index=True)
    text: Mapped[str] = mapped_column(Text)
    concept: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(32))
    client_request_id: Mapped[str] = mapped_column(String(128))
    checkpoint_id: Mapped[UUID | None]


class Answer(UUIDTimestampMixin, Base):
    __tablename__ = "answers"
    __table_args__ = (CheckConstraint("author_type IN ('ai', 'teacher')"),)

    question_id: Mapped[UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), index=True
    )
    author_type: Mapped[str] = mapped_column(String(16), default="ai")
    text: Mapped[str] = mapped_column(Text)
    grounding_status: Mapped[str] = mapped_column(String(32))
    citations: Mapped[list[dict]] = mapped_column(JSONB)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
