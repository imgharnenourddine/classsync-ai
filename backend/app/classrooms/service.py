from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.classrooms.models import Classroom
from app.core.business import forbidden, invalid_state, load
from app.enrollments.models import Enrollment
from app.users.models import User, UserRole


def require_role(user: User, role: UserRole) -> None:
    if user.role != role:
        raise forbidden()


def require_class(
    db: Session,
    class_id: UUID,
    user: User,
    *,
    teacher=False,
    active=False,
    lock=False,
) -> Classroom:
    classroom = load(db, Classroom, class_id, lock=lock)
    owner = user.role == UserRole.TEACHER and classroom.teacher_id == user.id
    if not owner and (
        teacher
        or user.role != UserRole.STUDENT
        or db.scalar(
            select(Enrollment.id).where(
                Enrollment.class_id == class_id,
                Enrollment.student_id == user.id,
                Enrollment.status == "active",
            )
        )
        is None
    ):
        raise forbidden()
    if active and classroom.archived_at is not None:
        raise invalid_state("Classroom is archived.")
    return classroom


def visible_classes(user: User):
    query = select(Classroom)
    if user.role == UserRole.TEACHER:
        return query.where(Classroom.teacher_id == user.id)
    return query.join(Enrollment, Enrollment.class_id == Classroom.id).where(
        Enrollment.student_id == user.id,
        Enrollment.status == "active",
    )
