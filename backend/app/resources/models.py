from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class CourseResource(UUIDTimestampMixin, Base):
    __tablename__ = "resources"
    __table_args__ = (
        UniqueConstraint("id", "class_id"),
        CheckConstraint("status IN ('pending', 'indexing', 'ready', 'failed')"),
        CheckConstraint("size_bytes > 0 AND size_bytes <= 5242880"),
    )

    class_id: Mapped[UUID] = mapped_column(ForeignKey("classrooms.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    filename: Mapped[str] = mapped_column(String(180))
    mime_type: Mapped[str] = mapped_column(String(40))
    storage_key: Mapped[UUID] = mapped_column(unique=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(12), default="pending", index=True)
    version: Mapped[int] = mapped_column(default=1)
