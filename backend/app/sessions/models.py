from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class LectureSession(UUIDTimestampMixin, Base):
    __tablename__ = "lecture_sessions"
    __table_args__ = (
        UniqueConstraint("id", "class_id"),
        CheckConstraint("status IN ('draft', 'live', 'completed')"),
        CheckConstraint(
            "(status = 'draft' AND started_at IS NULL AND ended_at IS NULL AND consent_recorded_at IS NULL) "
            "OR (status = 'live' AND started_at IS NOT NULL AND ended_at IS NULL AND consent_recorded_at IS NOT NULL) "
            "OR (status = 'completed' AND started_at IS NOT NULL AND ended_at >= started_at "
            "AND ended_at IS NOT NULL AND consent_recorded_at IS NOT NULL)",
        ),
        Index(
            "uq_live_lecture_per_class",
            "class_id",
            unique=True,
            postgresql_where=text("status = 'live'"),
        ),
    )

    class_id: Mapped[UUID] = mapped_column(ForeignKey("classrooms.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(12), default="draft")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consent_recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    audio_retained: Mapped[bool] = mapped_column(default=False)
