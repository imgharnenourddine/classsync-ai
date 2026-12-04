from datetime import UTC, datetime
from secrets import token_urlsafe
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import select

from app.classrooms.models import Classroom
from app.classrooms.service import require_class, require_role, visible_classes
from app.core.business import Input, Page, PageQuery, Patch, View, invalid_state, page
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.sessions.models import LectureSession
from app.users.models import User, UserRole

router = APIRouter(prefix="/classes", tags=["classrooms"])


class ClassCreate(Input):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=4000)


class ClassUpdate(Patch):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=4000)


class ClassRead(View):
    id: UUID
    teacher_id: UUID
    name: str
    description: str
    join_code: str | None
    archived_at: datetime | None


def class_read(row: Classroom, user: User) -> ClassRead:
    return ClassRead(
        id=row.id,
        teacher_id=row.teacher_id,
        name=row.name,
        description=row.description,
        join_code=row.join_code if row.teacher_id == user.id else None,
        archived_at=row.archived_at,
    )


@router.post("", status_code=201, response_model=ClassRead)
def create_class(body: ClassCreate, db: DbSession, user: CurrentUser):
    require_role(user, UserRole.TEACHER)
    row = Classroom(teacher_id=user.id, join_code=token_urlsafe(12), **body.model_dump())
    db.add(row)
    db.commit()
    return class_read(row, user)


@router.get("", response_model=Page[ClassRead])
def list_classes(db: DbSession, user: CurrentUser, paging: PageQuery):
    query = visible_classes(user).order_by(Classroom.created_at.desc(), Classroom.id)
    return page(db, query, paging, lambda row: class_read(row, user))


@router.get("/{id}", response_model=ClassRead)
def get_class(id: UUID, db: DbSession, user: CurrentUser):
    return class_read(require_class(db, id, user), user)


@router.patch("/{id}", response_model=ClassRead)
def edit_class(id: UUID, body: ClassUpdate, db: DbSession, user: CurrentUser):
    row = require_class(db, id, user, teacher=True, active=True, lock=True)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    return class_read(row, user)


@router.delete("/{id}", status_code=204)
def archive_class(id: UUID, db: DbSession, user: CurrentUser):
    row = require_class(db, id, user, teacher=True, lock=True)
    if (
        db.scalar(
            select(LectureSession.id).where(
                LectureSession.class_id == id,
                LectureSession.status == "live",
            )
        )
        is not None
    ):
        raise invalid_state("Stop the live lecture before archiving the classroom.")
    if row.archived_at is None:
        row.archived_at = datetime.now(UTC)
        db.commit()
    return Response(status_code=204)
