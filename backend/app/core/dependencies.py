from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import DbSession
from app.core.errors import APIError, unauthorized
from app.core.security import decode_access_token
from app.users import repository
from app.users.models import User

_bearer = HTTPBearer(auto_error=False)
AppSettings = Annotated[Settings, Depends(get_settings)]


def require_user_from_token(token: str, db: Session, settings: Settings) -> User:
    try:
        user_id = decode_access_token(token, settings)
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized() from None
    user = repository.get_by_id(db, user_id)
    if user is None:
        raise unauthorized()
    return user


def require_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: DbSession,
    settings: AppSettings,
) -> User:
    if credentials is None:
        raise unauthorized()
    return require_user_from_token(credentials.credentials, db, settings)


CurrentUser = Annotated[User, Depends(require_user)]


def require_class_member(class_id: UUID, user: CurrentUser, db: DbSession) -> User:
    # Replace this denial with an ownership or active enrollment query when those models land.
    raise APIError(403, "forbidden", "Class access could not be verified.")


def require_teacher(class_id: UUID, user: CurrentUser, db: DbSession) -> User:
    # A teacher role cannot establish ownership. This gate stays closed until it can query it.
    raise APIError(403, "forbidden", "Class ownership could not be verified.")
