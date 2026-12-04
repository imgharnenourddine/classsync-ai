from datetime import datetime
from functools import partial
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import Field
from sqlalchemy import select

from app.core.business import Input, Page, PageQuery, View, invalid_state, page
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.escalation import service
from app.escalation.models import Escalation
from app.qa.models import Answer, Question
from app.sessions.service import get_authorized
from app.users.models import UserRole

router = APIRouter(tags=["escalations"])


class Consent(Input):
    consent: bool


class TeacherAnswer(Input):
    text: str = Field(min_length=1, max_length=8000)


class EscalationRead(View):
    id: UUID
    question_id: UUID
    status: str
    consented_at: datetime
    teacher_answer_id: UUID | None
    index_status: str | None
    question: str
    answer: str | None


def serialize(db, row, question=None):
    question = question if question is not None else db.get(Question, row.question_id)
    answer = db.get(Answer, row.teacher_answer_id) if row.teacher_answer_id else None
    return EscalationRead(
        id=row.id,
        question_id=row.question_id,
        status=row.status,
        consented_at=row.consented_at,
        teacher_answer_id=row.teacher_answer_id,
        index_status=row.index_status,
        question=question.text,
        answer=answer.text if answer else None,
    )


@router.post("/questions/{id}/escalate", response_model=EscalationRead)
def escalate(id: UUID, body: Consent, db: DbSession, user: CurrentUser):
    row, question = service.create_escalation(db, id, user, consent=body.consent)
    db.commit()
    return serialize(db, row, question)


@router.get("/sessions/{id}/escalations", response_model=Page[EscalationRead])
def list_escalations(id: UUID, db: DbSession, user: CurrentUser, paging: PageQuery):
    get_authorized(db, id, user, teacher=user.role == UserRole.TEACHER)
    query = select(Escalation).join(Question).where(Question.session_id == id)
    if user.role == UserRole.STUDENT:
        query = query.where(Question.student_id == user.id)
    else:
        query = query.where(Escalation.status != "cancelled")
    return page(
        db,
        query.order_by(Escalation.created_at.desc(), Escalation.id),
        paging,
        partial(serialize, db),
    )


@router.get("/escalations/{id}", response_model=EscalationRead)
def get_escalation(id: UUID, db: DbSession, user: CurrentUser):
    row, question = service.authorized(db, id, user)
    return serialize(db, row, question)


@router.delete("/escalations/{id}", status_code=204)
def cancel_escalation(id: UUID, db: DbSession, user: CurrentUser):
    row, question = service.authorized(db, id, user, lock=True)
    if row.status == "resolved":
        raise invalid_state("Resolved escalations cannot be cancelled.")
    row.status = "cancelled"
    question.status = "insufficient_sources"
    db.commit()
    return Response(status_code=204)


@router.post("/escalations/{id}/answer", response_model=EscalationRead)
def respond(id: UUID, body: TeacherAnswer, db: DbSession, user: CurrentUser):
    row, question = service.authorized(db, id, user, teacher_only=True, lock=True)
    service.answer_escalation(db, row, question, body.text)
    db.commit()
    return serialize(db, row, question)
