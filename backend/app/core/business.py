from typing import Annotated
from uuid import UUID

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import APIError


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Patch(Input):
    @model_validator(mode="after")
    def check_patch(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update.")
        for field in self.model_fields_set:
            if getattr(self, field) is None and not type(self).model_fields[
                field
            ].json_schema_extra == {"nullable_update": True}:
                raise ValueError("This field cannot be null.")
        return self


class View(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Pagination(BaseModel):
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


PageQuery = Annotated[Pagination, Query()]


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int


def page(db: Session, query, pagination: Pagination, serialize):
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    rows = db.scalars(query.limit(pagination.limit).offset(pagination.offset))
    return Page(items=[serialize(row) for row in rows], total=total, **pagination.model_dump())


def not_found() -> APIError:
    return APIError(404, "not_found", "Resource unavailable.")


def forbidden() -> APIError:
    return APIError(403, "forbidden", "Access denied.")


def invalid_state(message: str) -> APIError:
    return APIError(409, "invalid_state", message)


def load(db: Session, model, id: UUID, *, lock=False):
    row = db.get(model, id, with_for_update=lock)
    if row is None:
        raise not_found()
    return row
