from uuid import UUID

from sqlalchemy.orm import Session

from app.classrooms.service import require_class
from app.core.business import load
from app.resources.models import CourseResource
from app.users.models import User


def get_authorized(
    db: Session, id: UUID, user: User, *, teacher=False, lock=False
) -> CourseResource:
    row = load(db, CourseResource, id, lock=lock)
    require_class(db, row.class_id, user, teacher=teacher)
    return row
