from collections.abc import Iterator
from datetime import datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends
from sqlalchemy import DateTime, create_engine, func, text
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from starlette.requests import HTTPConnection


class Base(DeclarativeBase):
    pass


class UUIDTimestampMixin:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


def make_engine(url: URL) -> Engine:
    options = f"{url.query.get('options', '')} -c timezone=UTC".strip()
    return create_engine(
        url, pool_pre_ping=True, hide_parameters=True, connect_args={"options": options}
    )


def get_db(connection: HTTPConnection) -> Iterator[Session]:
    with connection.app.state.session_factory() as session:
        yield session


DbSession = Annotated[Session, Depends(get_db)]


def database_ready(db: Session) -> bool:
    return bool(
        db.scalar(
            text(
                "SELECT to_regclass('users') IS NOT NULL "
                "AND to_regclass('lecture_sessions') IS NOT NULL "
                "AND to_regclass('source_chunks') IS NOT NULL "
                "AND EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')"
            )
        )
    )
