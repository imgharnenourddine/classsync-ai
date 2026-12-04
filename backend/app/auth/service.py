from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.schemas import LoginRequest, RegisterRequest, TokenResponse
from app.core.config import Settings
from app.core.errors import APIError, unauthorized
from app.core.security import create_access_token, hash_password, verify_password
from app.users import repository
from app.users.models import User, UserRole
from app.users.schemas import UserRead


def register(db: Session, request: RegisterRequest, settings: Settings) -> User:
    if request.role == UserRole.TEACHER and not settings.demo_mode:
        raise APIError(
            403, "forbidden", "Teacher self-registration is only available in demo mode."
        )
    user = User(
        email=request.email,
        password_hash=hash_password(request.password.get_secret_value()),
        display_name=request.display_name,
        role=request.role,
    )
    try:
        repository.add(db, user)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if getattr(getattr(error.orig, "diag", None), "constraint_name", None) == "uq_users_email":
            raise APIError(409, "conflict", "Email is already registered.") from None
        raise
    return user


def login(db: Session, request: LoginRequest, settings: Settings) -> TokenResponse:
    user = repository.get_by_email(db, request.email)
    password_matches = verify_password(
        request.password.get_secret_value(), user.password_hash if user else None
    )
    if user is None or not password_matches:
        raise unauthorized()
    token, expires_in = create_access_token(user.id, settings)
    return TokenResponse(
        access_token=token, expires_in=expires_in, user=UserRead.model_validate(user)
    )
