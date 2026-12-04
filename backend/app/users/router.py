from fastapi import APIRouter, Response

from app.core.dependencies import CurrentUser
from app.core.schemas import ErrorResponse
from app.users.schemas import UserRead

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead, responses={401: {"model": ErrorResponse}})
def current_user(user: CurrentUser, response: Response) -> UserRead:
    response.headers["Cache-Control"] = "no-store"
    return UserRead.model_validate(user)
