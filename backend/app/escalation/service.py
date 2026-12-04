from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.classrooms.service import require_role
from app.core.business import forbidden, invalid_state, not_found
from app.core.events import enqueue
from app.escalation.models import Escalation
from app.qa.models import Answer, Question
from app.sessions.service import get_authorized
from app.users.models import User, UserRole


def authorized(
    db: Session,
    id: UUID,
    user: User,
    *,
    teacher_only=False,
    lock=False,
) -> tuple[Escalation, Question]:
    query = (
        select(Escalation, Question)
        .join(Question, Question.id == Escalation.question_id)
        .where(Escalation.id == id)
    )
    if lock:
        query = query.with_for_update(of=(Question, Escalation))
    pair = db.execute(query).one_or_none()
    if pair is None:
        raise not_found()
    escalation, question = pair
    if user.role == UserRole.TEACHER:
        get_authorized(db, question.session_id, user, teacher=True)
        if escalation.status == "cancelled":
            raise not_found()
    else:
        if teacher_only or question.student_id != user.id:
            raise not_found()
        get_authorized(db, question.session_id, user)
    return escalation, question


def create_escalation(
    db: Session, question_id: UUID, student: User, *, consent: bool
) -> tuple[Escalation, Question]:
    require_role(student, UserRole.STUDENT)
    if not consent:
        raise forbidden()
    question = db.scalar(
        select(Question)
        .where(
            Question.id == question_id,
            Question.student_id == student.id,
        )
        .with_for_update()
    )
    if question is None:
        raise not_found()
    get_authorized(db, question.session_id, student)
    row = db.scalar(
        select(Escalation).where(Escalation.question_id == question.id).with_for_update()
    )
    if row is not None and row.status in {"pending", "resolved"}:
        return row, question
    if question.status != "insufficient_sources":
        raise invalid_state("Only questions with insufficient sources can be escalated.")
    if row is None:
        row = Escalation(question_id=question.id, status="pending", consented_at=datetime.now(UTC))
        db.add(row)
    else:
        row.status = "pending"
        row.consented_at = datetime.now(UTC)
    question.status = "escalated"
    db.flush()
    enqueue(
        db,
        question.session_id,
        "escalation.created",
        "teacher",
        {
            "escalation_id": str(row.id),
            "question": "Une clarification a été demandée avec consentement.",
            "concept": question.concept,
        },
    )
    return row, question


def answer_escalation(db: Session, row: Escalation, question: Question, text: str) -> None:
    if row.status == "resolved":
        existing = db.get(Answer, row.teacher_answer_id)
        if existing.text != text:
            raise invalid_state("This escalation already has a teacher response.")
        if row.index_status == "failed":
            row.index_status = "pending"
        return
    if row.status != "pending":
        raise invalid_state("Only pending escalations can be answered.")
    answer = Answer(
        question_id=question.id,
        text=text,
        author_type="teacher",
        grounding_status="validated",
        validated_at=datetime.now(UTC),
        citations=[],
    )
    db.add(answer)
    db.flush()
    row.teacher_answer_id = answer.id
    row.status = "resolved"
    row.index_status = "pending"
    payload = {"escalation_id": str(row.id), "question_id": str(question.id)}
    enqueue(db, question.session_id, "escalation.resolved", "teacher", payload)
    enqueue(
        db, question.session_id, "escalation.resolved", "user", payload, user_id=question.student_id
    )
