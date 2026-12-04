from fastapi import APIRouter, Response

from app.auth import service
from app.auth.schemas import LoginRequest, RegisterRequest, TokenResponse
from app.core.database import DbSession
from app.core.dependencies import AppSettings
from app.core.schemas import ErrorResponse
from app.users.schemas import UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=201,
    responses={403: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def register(request: RegisterRequest, db: DbSession, settings: AppSettings) -> UserRead:
    return UserRead.model_validate(service.register(db, request, settings))


@router.post("/login", response_model=TokenResponse, responses={401: {"model": ErrorResponse}})
def login(
    request: LoginRequest, response: Response, db: DbSession, settings: AppSettings
) -> TokenResponse:
    response.headers["Cache-Control"] = "no-store"
    return service.login(db, request, settings)
