from uuid import UUID

from sqlalchemy.orm import Session

from app.classrooms.service import require_class
from app.core.business import invalid_state, load
from app.sessions.models import LectureSession
from app.users.models import User


def get_authorized(
    db: Session, id: UUID, user: User, *, teacher=False, lock=False
) -> LectureSession:
    row = load(db, LectureSession, id, lock=lock)
    require_class(db, row.class_id, user, teacher=teacher)
    return row


def get_live(db: Session, id: UUID, user: User, *, teacher=False) -> LectureSession:
    row = get_authorized(db, id, user, teacher=teacher)
    if row.status != "live" or row.archived_at is not None:
        raise invalid_state("Lecture is not live.")
    return row
