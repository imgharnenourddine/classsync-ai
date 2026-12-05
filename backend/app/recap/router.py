from uuid import UUID

from fastapi import APIRouter, Request

from app.agents.integration import AI
from app.core.business import invalid_state
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.core.schemas import ErrorResponse
from app.recap.service import Recap, summarize
from app.sessions.service import get_authorized

router = APIRouter(tags=["recap"])


@router.post(
    "/sessions/{id}/recap",
    response_model=Recap,
    responses={409: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
)
def summarize_lecture(id: UUID, db: DbSession, user: CurrentUser, ai: AI, request: Request):
    lecture = get_authorized(db, id, user)
    if lecture.status != "completed":
        raise invalid_state("The lecture must end before a recap can be generated.")
    request.app.state.ask_throttle.check(str(user.id))
    result = summarize(db, lecture, ai.provider)
    get_authorized(db, id, user)
    return result
