from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import select

from app.classrooms.models import Classroom
from app.classrooms.service import require_class, require_role
from app.core.business import Input, Page, PageQuery, View, forbidden, not_found, page
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.enrollments.models import Enrollment
from app.users.models import UserRole

router = APIRouter(prefix="/classes", tags=["enrollments"])


class Join(Input):
    join_code: str = Field(min_length=8, max_length=32)


class EnrollmentRead(View):
    id: UUID
    class_id: UUID
    student_id: UUID
    status: str


@router.post("/join", response_model=EnrollmentRead)
def join_class(body: Join, db: DbSession, user: CurrentUser):
    require_role(user, UserRole.STUDENT)
    classroom = db.scalar(
        select(Classroom)
        .where(
            Classroom.join_code == body.join_code,
            Classroom.archived_at.is_(None),
        )
        .with_for_update()
    )
    if classroom is None:
        raise not_found()
    row = db.scalar(
        select(Enrollment)
        .where(
            Enrollment.class_id == classroom.id,
            Enrollment.student_id == user.id,
        )
        .with_for_update()
    )
    if row is None:
        row = Enrollment(class_id=classroom.id, student_id=user.id, status="active")
        db.add(row)
    elif row.status == "revoked":
        raise forbidden()
    else:
        row.status = "active"
    db.commit()
    return row


@router.get("/{id}/enrollments", response_model=Page[EnrollmentRead])
def list_students(id: UUID, db: DbSession, user: CurrentUser, paging: PageQuery):
    require_class(db, id, user, teacher=True)
    query = (
        select(Enrollment)
        .where(Enrollment.class_id == id)
        .order_by(Enrollment.created_at, Enrollment.id)
    )
    return page(db, query, paging, EnrollmentRead.model_validate)


@router.delete("/{id}/enrollments/{enrollment_id}", status_code=204)
def remove_student(id: UUID, enrollment_id: UUID, db: DbSession, user: CurrentUser):
    row = db.scalar(
        select(Enrollment)
        .where(
            Enrollment.id == enrollment_id,
            Enrollment.class_id == id,
        )
        .with_for_update()
    )
    if row is None:
        raise not_found()
    if user.role == UserRole.TEACHER:
        require_class(db, id, user, teacher=True)
        row.status = "revoked"
    elif row.student_id == user.id:
        if row.status == "active":
            row.status = "left"
    else:
        raise forbidden()
    db.commit()
    return Response(status_code=204)
