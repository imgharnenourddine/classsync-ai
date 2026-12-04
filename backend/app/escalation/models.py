from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class Escalation(UUIDTimestampMixin, Base):
    __tablename__ = "escalations"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'resolved', 'cancelled')"),
        CheckConstraint("index_status IN ('pending', 'ready', 'failed')"),
    )

    question_id: Mapped[UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), unique=True
    )
    status: Mapped[str] = mapped_column(String(12), default="pending")
    consented_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    teacher_answer_id: Mapped[UUID | None] = mapped_column(ForeignKey("answers.id"), unique=True)
    index_status: Mapped[str | None] = mapped_column(String(12), index=True)
