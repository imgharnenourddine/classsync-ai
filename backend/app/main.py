import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker

from app.agents.integration import register_ai
from app.agents.provider import OpenAIProvider, Provider
from app.analytics.router import router as analytics_router
from app.auth.router import router as auth_router
from app.breakpoints.router import router as breakpoints_router
from app.classrooms.router import router as classrooms_router
from app.core.ai_adapter import BusinessAdapter, ProviderUnavailable
from app.core.body_limit import BodyLimit
from app.core.config import Settings, parse_database_url
from app.core.database import DbSession, database_ready, make_engine
from app.core.errors import database_unavailable, install_error_handlers
from app.core.jobs import run_jobs
from app.core.limits import MinuteThrottle
from app.core.schemas import ErrorResponse, HealthResponse
from app.enrollments.router import router as enrollments_router
from app.escalation.router import router as escalation_router
from app.learning_memory.router import router as memory_router
from app.rag.models import DIMENSION
from app.recap.router import router as recap_router
from app.reports.router import router as reports_router
from app.resources.router import router as resources_router
from app.resources.storage import PrivateStorage
from app.sessions.router import router as sessions_router
from app.users.router import router as users_router
from app.websocket.workspace import WorkspaceChanges
from app.websocket.workspace import router as workspace_router


def configured_provider(settings: Settings) -> Provider:
    if settings.embedding_dimension != DIMENSION:
        raise RuntimeError("The embedding dimension must match the migrated vector columns.")
    if (
        settings.openai_api_key
        and settings.openai_chat_model
        and settings.openai_transcription_model
    ):
        return OpenAIProvider(
            api_key=settings.openai_api_key.get_secret_value(),
            chat_model=settings.openai_chat_model,
            transcription_model=settings.openai_transcription_model,
            embedding_model=settings.openai_embedding_model,
            dimension=settings.embedding_dimension,
        )
    return ProviderUnavailable()


def create_app(
    settings: Settings | None = None,
    *,
    provider: Provider | None = None,
    business_adapter=None,
    start_workers=True,
) -> FastAPI:
    settings = Settings() if settings is None else settings
    if settings.jwt_secret is None:
        raise RuntimeError("Set JWT_SECRET in the environment before starting the API.")
    engine = make_engine(parse_database_url(settings.database_url.get_secret_value()))
    storage = PrivateStorage(settings.resource_storage_path)
    owns_provider = provider is None
    provider = configured_provider(settings) if owns_provider else provider
    business_adapter = (
        BusinessAdapter(storage, settings, provider)
        if business_adapter is None
        else business_adapter
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.workspace_changes.loop = asyncio.get_running_loop()
        stop = asyncio.Event()
        worker = asyncio.create_task(run_jobs(app, stop)) if start_workers else None
        try:
            yield
        finally:
            stop.set()
            if worker is not None:
                await worker
            if owns_provider and isinstance(provider, OpenAIProvider):
                provider.client.close()
                await provider.async_client.close()
            engine.dispose()

    app = FastAPI(
        title="ClassSync AI",
        version="0.1.0",
        lifespan=lifespan,
        responses={422: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    )
    app.state.settings = settings
    app.state.session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    app.state.workspace_changes = WorkspaceChanges(app.state.session_factory)
    app.state.resource_storage = storage
    app.state.auth_throttle = MinuteThrottle(30)
    app.state.ask_throttle = MinuteThrottle(12)
    install_error_handlers(app)
    app.add_middleware(BodyLimit)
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

    for router in (
        auth_router,
        users_router,
        enrollments_router,
        classrooms_router,
        sessions_router,
        resources_router,
        breakpoints_router,
        analytics_router,
        escalation_router,
        memory_router,
        reports_router,
        recap_router,
    ):
        api.include_router(router)
    app.include_router(api)
    register_ai(app, business=business_adapter, provider=provider)
    app.include_router(workspace_router)
    return app
