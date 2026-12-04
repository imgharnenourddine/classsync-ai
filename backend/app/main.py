from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker

from app.auth.router import router as auth_router
from app.core.config import Settings, parse_database_url
from app.core.database import DbSession, database_ready, make_engine
from app.core.errors import database_unavailable, install_error_handlers
from app.core.schemas import ErrorResponse, HealthResponse
from app.users.router import router as users_router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = Settings() if settings is None else settings
    if settings.jwt_secret is None:
        raise RuntimeError("Set JWT_SECRET in the environment before starting the API.")
    engine = make_engine(parse_database_url(settings.database_url.get_secret_value()))

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="ClassSync AI",
        version="0.1.0",
        lifespan=lifespan,
        responses={422: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    )
    app.state.settings = settings
    app.state.session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    install_error_handlers(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    api = APIRouter(prefix="/api/v1")

    @api.get("/health", response_model=HealthResponse, tags=["health"])
    def health(db: DbSession) -> HealthResponse:
        if not database_ready(db):
            raise database_unavailable()
        return HealthResponse()

    api.include_router(auth_router)
    api.include_router(users_router)
    app.include_router(api)
    return app
