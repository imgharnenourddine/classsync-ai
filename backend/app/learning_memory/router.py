from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import delete, select

from app.classrooms.service import require_class
from app.core.business import Page, PageQuery, Patch, View, not_found, page
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.learning_memory.models import LearningEvidence, LearningMemory
from app.learning_memory.service import get_personal_memory, refresh_memory

router = APIRouter(tags=["memory"])


class MemoryRead(View):
    id: UUID
    student_id: UUID
    class_id: UUID
    concept_key: str
    status: str
    evidence_count: int
    last_seen: datetime | None
    note: str | None
    preference: str | None


class MemoryEdit(Patch):
    note: str | None = Field(
        default=None, max_length=1200, json_schema_extra={"nullable_update": True}
    )
    preference: str | None = Field(
        default=None, max_length=250, json_schema_extra={"nullable_update": True}
    )
    reset: bool = False


def owned_memory(db, id, user, *, lock=False):
    query = select(LearningMemory).where(
        LearningMemory.id == id, LearningMemory.student_id == user.id
    )
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise not_found()
    require_class(db, row.class_id, user)
    return row


@router.get("/classes/{id}/memory", response_model=Page[MemoryRead])
def list_memory(id: UUID, db: DbSession, user: CurrentUser, paging: PageQuery):
    query = get_personal_memory(db, id, user).order_by(LearningMemory.concept_key)
    return page(db, query, paging, MemoryRead.model_validate)


@router.get("/memory/{id}", response_model=MemoryRead)
def read_memory(id: UUID, db: DbSession, user: CurrentUser):
    return owned_memory(db, id, user)


@router.patch("/memory/{id}", response_model=MemoryRead)
def edit_memory(id: UUID, body: MemoryEdit, db: DbSession, user: CurrentUser):
    row = owned_memory(db, id, user, lock=True)
    if body.reset:
        db.execute(delete(LearningEvidence).where(LearningEvidence.memory_id == row.id))
        refresh_memory(db, row)
    for field, value in body.model_dump(exclude_unset=True, exclude={"reset"}).items():
        setattr(row, field, value)
    db.commit()
    return row


@router.delete("/memory/{id}", status_code=204)
def delete_memory(id: UUID, db: DbSession, user: CurrentUser):
    row = owned_memory(db, id, user, lock=True)
    db.delete(row)
    db.commit()
    return Response(status_code=204)
