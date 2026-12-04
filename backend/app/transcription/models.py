from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class TranscriptChunk(UUIDTimestampMixin, Base):
    __tablename__ = "transcript_chunks"
    __table_args__ = (
        UniqueConstraint("session_id", "seq", name="uq_transcript_session_seq"),
        CheckConstraint("seq >= 0 AND start_ms >= 0 AND end_ms >= start_ms"),
    )

    session_id: Mapped[UUID] = mapped_column(index=True)
    seq: Mapped[int]
    start_ms: Mapped[int] = mapped_column(BigInteger)
    end_ms: Mapped[int] = mapped_column(BigInteger)
    text: Mapped[str] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(32))
    version: Mapped[int] = mapped_column(default=1)
