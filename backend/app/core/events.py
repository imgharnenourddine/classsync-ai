from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Identity, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUIDTimestampMixin


class BusinessEvent(UUIDTimestampMixin, Base):
    __tablename__ = "business_events"
    __table_args__ = (
        UniqueConstraint("sequence", name="uq_business_events_sequence"),
        CheckConstraint(
            "(audience IN ('member', 'teacher') AND user_id IS NULL) OR "
            "(audience = 'user' AND user_id IS NOT NULL)"
        ),
    )

    session_id: Mapped[UUID] = mapped_column(ForeignKey("lecture_sessions.id", ondelete="CASCADE"))
    sequence: Mapped[int] = mapped_column(BigInteger, Identity(always=True))
    type: Mapped[str] = mapped_column(Text)
    audience: Mapped[str] = mapped_column(Text)
    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    payload: Mapped[dict] = mapped_column(JSONB)


def enqueue(
    db, session_id: UUID, type: str, audience: str, payload: dict, *, user_id: UUID | None = None
):
    db.add(
        BusinessEvent(
            session_id=session_id, type=type, audience=audience, payload=payload, user_id=user_id
        )
    )
