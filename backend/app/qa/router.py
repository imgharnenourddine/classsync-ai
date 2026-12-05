from uuid import UUID

from anyio.from_thread import run
from fastapi import APIRouter, Query, Request, Response
from sqlalchemy import func, select

from app.agents.integration import AI
from app.core.business import Page
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.core.errors import APIError
from app.core.schemas import ErrorResponse
from app.qa.models import Question
from app.qa.service import AskRequest, AskResult, QuestionRead, ask, question_result
from app.users.models import UserRole
from app.websocket.dispatcher import Event

router = APIRouter(tags=["questions"])


@router.post(
    "/sessions/{id}/ask", response_model=AskResult, responses={429: {"model": ErrorResponse}}
)
def ask_question(
    id: UUID, request: AskRequest, db: DbSession, user: CurrentUser, ai: AI, transport: Request
):
    return submit_question(id, request, db, user, ai, transport)


@router.post(
    "/sessions/{id}/chat", response_model=AskResult, responses={429: {"model": ErrorResponse}}
)
def chat_with_transcript(
    id: UUID, request: AskRequest, db: DbSession, user: CurrentUser, ai: AI, transport: Request
):
    return submit_question(id, request, db, user, ai, transport, transcript_chat=True)


def submit_question(id, request, db, user, ai, transport, *, transcript_chat=False):
    if user.role != UserRole.STUDENT:
        raise APIError(403, "forbidden", "Only students can ask a private question.")
    lecture = ai.business.lecture(db, id, user)
    transport.app.state.ask_throttle.check(str(user.id))
    result, is_new = ask(db, ai.retrieval, lecture, user, request, transcript_chat=transcript_chat)
    ai.business.lecture(db, id, user)
    db.commit()
    if is_new:
        run(
            ai.events.publish_user,
            user.id,
            Event(
                type="question.answered",
                session_id=id,
                data={"question_id": str(result.question_id), "status": result.status},
            ),
        )
    return result


@router.get("/sessions/{id}/questions", response_model=Page[QuestionRead])
def list_questions(
    id: UUID,
    db: DbSession,
    user: CurrentUser,
    ai: AI,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    ai.business.lecture(db, id, user)
    query = select(Question).where(Question.student_id == user.id, Question.session_id == id)
    rows = db.scalars(
        query.order_by(Question.created_at.desc(), Question.id).limit(limit).offset(offset)
    )
    return {
        "items": [
            {"question": row.text, **question_result(db, row).model_dump(mode="json")}
            for row in rows
        ],
        "total": db.scalar(query.with_only_columns(func.count())),
        "limit": limit,
        "offset": offset,
    }


def owned_question(db, id, user, ai, *, lock=False):
    query = select(Question).where(Question.id == id, Question.student_id == user.id)
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise APIError(404, "not_found", "Question is unavailable.")
    ai.business.lecture(db, row.session_id, user)
    return row


@router.get("/questions/{id}", response_model=QuestionRead)
def get_question(id: UUID, db: DbSession, user: CurrentUser, ai: AI):
    row = owned_question(db, id, user, ai)
    return {"question": row.text, **question_result(db, row).model_dump(mode="json")}


@router.delete("/questions/{id}", status_code=204)
def delete_question(id: UUID, db: DbSession, user: CurrentUser, ai: AI):
    row = owned_question(db, id, user, ai, lock=True)
    ai.business.remove_question(db, row.id, user.id)
    db.delete(row)
    db.commit()
    return Response(status_code=204)
