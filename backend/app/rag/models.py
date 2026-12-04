from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    func,
    literal_column,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin

DIMENSION = 1536
LEXICAL_CONFIG = literal_column("'simple'::regconfig")


class SourceChunk(UUIDTimestampMixin, Base):
    __tablename__ = "source_chunks"
    __table_args__ = (
        CheckConstraint(
            "(source_type = 'transcript' AND transcript_id IS NOT NULL AND resource_id IS NULL "
            "AND validated_answer_id IS NULL AND session_id IS NOT NULL AND page IS NULL "
            "AND start_ms IS NOT NULL AND end_ms IS NOT NULL AND start_ms >= 0 AND end_ms >= start_ms) OR "
            "(source_type = 'resource' AND resource_id IS NOT NULL AND transcript_id IS NULL "
            "AND validated_answer_id IS NULL AND page IS NOT NULL AND page > 0 "
            "AND start_ms IS NULL AND end_ms IS NULL AND session_id IS NULL) OR "
            "(source_type = 'validated_answer' AND validated_answer_id IS NOT NULL "
            "AND resource_id IS NULL AND transcript_id IS NULL AND session_id IS NOT NULL "
            "AND page IS NULL AND start_ms IS NULL AND end_ms IS NULL)",
            name="ck_source_origin",
        ),
        Index("ix_source_class_session", "class_id", "session_id"),
        UniqueConstraint("transcript_id"),
        UniqueConstraint("resource_id", "page", "position"),
        UniqueConstraint("validated_answer_id", "position"),
    )

    class_id: Mapped[UUID]
    session_id: Mapped[UUID | None]
    resource_id: Mapped[UUID | None] = mapped_column(index=True)
    transcript_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("transcript_chunks.id", ondelete="CASCADE")
    )
    validated_answer_id: Mapped[UUID | None] = mapped_column(index=True)
    source_type: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    page: Mapped[int | None]
    start_ms: Mapped[int | None] = mapped_column(BigInteger)
    end_ms: Mapped[int | None] = mapped_column(BigInteger)
    position: Mapped[int] = mapped_column(default=0)
    embedding: Mapped[list[float]] = mapped_column(Vector(DIMENSION))
    version: Mapped[int]


Index(
    "ix_source_lexical",
    func.to_tsvector(LEXICAL_CONFIG, SourceChunk.text),
    postgresql_using="gin",
)
