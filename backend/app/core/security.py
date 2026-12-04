from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings

_algorithm = "HS256"
_issuer = "classsync-ai"
_audience = "classsync-api"
_password_hasher = PasswordHasher()
_dummy_hash = _password_hasher.hash(token_urlsafe())


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        valid = _password_hasher.verify(password_hash or _dummy_hash, password)
    except (VerificationError, InvalidHashError):
        return False
    return valid and password_hash is not None


def _signing_key(settings: Settings) -> str:
    if settings.jwt_secret is None:
        raise RuntimeError("Set JWT_SECRET in the environment before starting the API.")
    return settings.jwt_secret.get_secret_value()


def create_access_token(user_id: UUID, settings: Settings) -> tuple[str, int]:
    now = datetime.now(UTC)
    expires_in = settings.jwt_access_minutes * 60
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "iss": _issuer,
        "aud": _audience,
    }
    return jwt.encode(payload, _signing_key(settings), algorithm=_algorithm), expires_in


def decode_access_token(token: str, settings: Settings) -> UUID:
    claims = jwt.decode(
        token,
        _signing_key(settings),
        algorithms=[_algorithm],
        issuer=_issuer,
        audience=_audience,
        options={"require": ["sub", "iat", "exp", "iss", "aud"]},
    )
    return UUID(claims["sub"])
