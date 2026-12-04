from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session
from starlette.requests import HTTPConnection

from app.agents.boundaries import Business
from app.agents.provider import Provider
from app.checkpoints.service import CheckpointRead, Detector
from app.rag.service import Retrieval
from app.websocket.dispatcher import Dispatcher, Event


@dataclass
class AIRuntime:
    business: Business
    provider: Provider
    retrieval: Retrieval
    detector: Detector
    events: Dispatcher

    def finalize_lecture(self, db: Session, session_id: UUID) -> list[Event]:
        """Dev 2 calls in the lecture-stop transaction; publish returned events after commit."""
        return [
            Event(
                type="checkpoint.updated",
                session_id=session_id,
                data=CheckpointRead.model_validate(row).model_dump(mode="json"),
            )
            for row in self.detector.finalize(db, session_id)
        ]


def get_ai(connection: HTTPConnection) -> AIRuntime:
    return connection.app.state.ai


AI = Annotated[AIRuntime, Depends(get_ai)]


def register_ai(app: FastAPI, *, business: Business, provider: Provider) -> AIRuntime:
    """Dev 2 calls once on the existing app after wiring the business adapter."""
    from app.checkpoints.router import router as checkpoints
    from app.qa.router import router as qa
    from app.rag.router import router as rag
    from app.rewind.router import router as rewind
    from app.transcription.router import router as transcript
    from app.websocket.router import router as sockets

    if hasattr(app.state, "ai"):
        raise RuntimeError("AI routes are already registered")
    runtime = AIRuntime(
        business, provider, Retrieval(provider, business), Detector(provider), Dispatcher()
    )
    app.state.ai = runtime
    for router in (checkpoints, qa, rag, rewind, transcript):
        app.include_router(router, prefix="/api/v1")
    app.include_router(sockets)
    return runtime
