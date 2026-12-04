from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import select

from app.agents.integration import AI
from app.classrooms.service import require_class
from app.core.business import Input, Page, PageQuery, Patch, View, invalid_state, page
from app.core.database import DbSession
from app.core.dependencies import AppSettings, CurrentUser
from app.core.errors import APIError
from app.core.events import enqueue
from app.reports.service import generate_report
from app.sessions.models import LectureSession
from app.sessions.service import get_authorized

router = APIRouter(tags=["sessions"])


class LectureCreate(Input):
    title: str = Field(min_length=1, max_length=160)


class LectureChange(Patch):
    title: str | None = Field(default=None, min_length=1, max_length=160)


class StartLecture(Input):
    consent_confirmed: bool


class LectureRead(View):
    id: UUID
    class_id: UUID
    title: str
    status: str
    started_at: datetime | None
    ended_at: datetime | None
    consent_recorded_at: datetime | None
    archived_at: datetime | None
    audio_retained: bool


@router.post("/classes/{id}/sessions", status_code=201, response_model=LectureRead)
def create_lecture(id: UUID, body: LectureCreate, db: DbSession, user: CurrentUser):
    require_class(db, id, user, teacher=True, active=True, lock=True)
    row = LectureSession(class_id=id, title=body.title)
    db.add(row)
    db.commit()
    return row


@router.get("/classes/{id}/sessions", response_model=Page[LectureRead])
def list_lectures(id: UUID, db: DbSession, user: CurrentUser, paging: PageQuery):
    require_class(db, id, user)
    query = (
        select(LectureSession)
        .where(LectureSession.class_id == id)
        .order_by(
            LectureSession.created_at.desc(),
            LectureSession.id,
        )
    )
    return page(db, query, paging, LectureRead.model_validate)


@router.get("/sessions/{id}", response_model=LectureRead)
def read_lecture(id: UUID, db: DbSession, user: CurrentUser):
    return get_authorized(db, id, user)


@router.patch("/sessions/{id}", response_model=LectureRead)
def edit_lecture(id: UUID, body: LectureChange, db: DbSession, user: CurrentUser):
    row = get_authorized(db, id, user, teacher=True, lock=True)
    if row.status != "draft" or row.archived_at is not None:
        raise invalid_state("Only active drafts may be edited.")
    require_class(db, row.class_id, user, teacher=True, active=True)
    row.title = body.title
    db.commit()
    return row


@router.delete("/sessions/{id}", status_code=204)
def archive_lecture(id: UUID, db: DbSession, user: CurrentUser):
    row = get_authorized(db, id, user, teacher=True, lock=True)
    if row.status == "live":
        raise invalid_state("Stop the lecture before archiving it.")
    if row.archived_at is None:
        row.archived_at = datetime.now(UTC)
        db.commit()
    return Response(status_code=204)


@router.post("/sessions/{id}/start", response_model=LectureRead)
def start_lecture(id: UUID, body: StartLecture, db: DbSession, user: CurrentUser):
    row = get_authorized(db, id, user, teacher=True, lock=True)
    require_class(db, row.class_id, user, teacher=True, active=True, lock=True)
    if not body.consent_confirmed:
        raise APIError(422, "invalid_input", "Consent is required to start a lecture.")
    if row.status == "live":
        return row
    if row.status != "draft" or row.archived_at is not None:
        raise invalid_state("This lecture cannot start.")
    if (
        db.scalar(
            select(LectureSession.id).where(
                LectureSession.class_id == row.class_id,
                LectureSession.status == "live",
            )
        )
        is not None
    ):
        raise invalid_state("Another lecture in this classroom is already live.")
    row.status = "live"
    row.started_at = row.consent_recorded_at = datetime.now(UTC)
    enqueue(
        db,
        row.id,
        "session.started",
        "member",
        {"status": row.status, "started_at": row.started_at.isoformat()},
    )
    db.commit()
    return row


@router.post("/sessions/{id}/stop", response_model=LectureRead)
def stop_lecture(id: UUID, db: DbSession, user: CurrentUser, ai: AI, settings: AppSettings):
    row = get_authorized(db, id, user, teacher=True, lock=True)
    if row.status == "completed":
        return row
    if row.status != "live":
        raise invalid_state("Only live lectures may be stopped.")
    row.status = "completed"
    row.ended_at = datetime.now(UTC)
    for event in ai.finalize_lecture(db, row.id):
        enqueue(db, row.id, event.type, "member", event.data)
    enqueue(
        db,
        row.id,
        "session.ended",
        "member",
        {"status": row.status, "ended_at": row.ended_at.isoformat()},
    )
    generate_report(db, row, settings)
    db.commit()
    return row
