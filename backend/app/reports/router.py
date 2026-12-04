from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy import select

from app.analytics.service import Group
from app.core.business import View, not_found
from app.core.database import DbSession
from app.core.dependencies import AppSettings, CurrentUser
from app.reports.models import SessionReport
from app.reports.service import generate_report
from app.sessions.service import get_authorized

router = APIRouter(tags=["reports"])


class LectureSummary(BaseModel):
    title: str
    status: str
    started_at: datetime | None
    ended_at: datetime | None


class EscalationCounts(BaseModel):
    pending: int
    resolved: int
    cancelled: int


class ReportAggregate(BaseModel):
    lecture: LectureSummary
    participating_students: int | None
    transcript_segments: int
    checkpoints: int
    question_count: int
    discussed_concepts: list[str]
    collective_difficulties: list[Group]
    escalations: EscalationCounts
    unresolved_questions: int
    pdr_outcomes: dict[str, int] | None
    recommendations: list[str]


class ReportRead(View):
    id: UUID
    session_id: UUID
    status: str
    aggregate_json: ReportAggregate
    generated_at: datetime


@router.get("/sessions/{id}/report", response_model=ReportRead)
def read_report(id: UUID, db: DbSession, user: CurrentUser):
    get_authorized(db, id, user, teacher=True)
    row = db.scalar(select(SessionReport).where(SessionReport.session_id == id))
    if row is None:
        raise not_found()
    return row


@router.post("/sessions/{id}/report/generate", response_model=ReportRead)
def regenerate_report(id: UUID, db: DbSession, user: CurrentUser, settings: AppSettings):
    lecture = get_authorized(db, id, user, teacher=True, lock=True)
    row = generate_report(db, lecture, settings)
    db.commit()
    return row


@router.delete("/sessions/{id}/report", status_code=204)
def delete_report(id: UUID, db: DbSession, user: CurrentUser):
    get_authorized(db, id, user, teacher=True, lock=True)
    row = db.scalar(select(SessionReport).where(SessionReport.session_id == id))
    if row is not None:
        db.delete(row)
        db.commit()
    return Response(status_code=204)
