from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, Index, String, Text, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class Checkpoint(UUIDTimestampMixin, Base):
    __tablename__ = "checkpoints"
    __table_args__ = (
        CheckConstraint("start_ms >= 0 AND end_ms >= start_ms"),
        CheckConstraint("status IN ('draft', 'final')"),
        Index(
            "uq_checkpoint_automatic_draft",
            "session_id",
            unique=True,
            postgresql_where=text("status = 'draft' AND generated_by = 'automatic'"),
        ),
    )

    session_id: Mapped[UUID] = mapped_column(index=True)
    concept: Mapped[str] = mapped_column(String(120))
    summary: Mapped[str] = mapped_column(Text)
    start_ms: Mapped[int] = mapped_column(BigInteger)
    end_ms: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(16))
    generated_by: Mapped[str] = mapped_column(String(16))
    source_chunk_ids: Mapped[list[UUID]] = mapped_column(ARRAY(PG_UUID(as_uuid=True)))
