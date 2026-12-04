from uuid import UUID

from anyio.from_thread import run
from fastapi import APIRouter, Query, Response
from pydantic import ValidationError
from sqlalchemy import func, select

from app.agents.integration import AI
from app.checkpoints.models import Checkpoint
from app.checkpoints.service import (
    CheckpointEdit,
    CheckpointFields,
    CheckpointRead,
    validate_sources,
)
from app.core.business import Page
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.core.errors import APIError
from app.websocket.dispatcher import Event

router = APIRouter(tags=["checkpoints"])


def published(row, ai, event_type):
    data = (
        {"id": str(row.id)}
        if event_type == "checkpoint.deleted"
        else CheckpointRead.model_validate(row).model_dump(mode="json")
    )
    run(ai.events.publish_session, Event(type=event_type, session_id=row.session_id, data=data))


def authorized(db, id, user, ai, *, teacher=False):
    query = select(Checkpoint).where(Checkpoint.id == id)
    row = db.scalar(query.with_for_update() if teacher else query)
    if row is None:
        raise APIError(404, "not_found", "Checkpoint is unavailable.")
    return row, ai.business.lecture(db, row.session_id, user, teacher=teacher)


@router.get("/sessions/{id}/checkpoints", response_model=Page[CheckpointRead])
def list_checkpoints(
    id: UUID,
    db: DbSession,
    user: CurrentUser,
    ai: AI,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    ai.business.lecture(db, id, user)
    query = select(Checkpoint).where(Checkpoint.session_id == id)
    rows = db.scalars(
        query.order_by(Checkpoint.start_ms, Checkpoint.id).limit(limit).offset(offset)
    )
    return {
        "items": [CheckpointRead.model_validate(row) for row in rows],
        "total": db.scalar(query.with_only_columns(func.count())),
        "limit": limit,
        "offset": offset,
    }


@router.post("/sessions/{id}/checkpoints", status_code=201, response_model=CheckpointRead)
def create_checkpoint(id: UUID, body: CheckpointFields, db: DbSession, user: CurrentUser, ai: AI):
    lecture = ai.business.lecture(db, id, user, teacher=True)
    validate_sources(db, lecture, body)
    row = Checkpoint(session_id=id, status="final", generated_by="teacher", **body.model_dump())
    db.add(row)
    db.commit()
    published(row, ai, "checkpoint.created")
    return row


@router.get("/checkpoints/{id}", response_model=CheckpointRead)
def get_checkpoint(id: UUID, db: DbSession, user: CurrentUser, ai: AI):
    row, _ = authorized(db, id, user, ai)
    return row


@router.patch("/checkpoints/{id}", response_model=CheckpointRead)
def update_checkpoint(id: UUID, body: CheckpointEdit, db: DbSession, user: CurrentUser, ai: AI):
    row, lecture = authorized(db, id, user, ai, teacher=True)
    values = {field: getattr(row, field) for field in CheckpointFields.model_fields}
    values.update(body.model_dump(exclude_unset=True))
    try:
        fields = CheckpointFields.model_validate(values)
    except ValidationError:
        raise APIError(422, "invalid_input", "Invalid checkpoint update.") from None
    validate_sources(db, lecture, fields)
    for key, value in fields.model_dump().items():
        setattr(row, key, value)
    row.status = "final"
    db.commit()
    published(row, ai, "checkpoint.updated")
    return row


@router.delete("/checkpoints/{id}", status_code=204)
def delete_checkpoint(id: UUID, db: DbSession, user: CurrentUser, ai: AI):
    row, _ = authorized(db, id, user, ai, teacher=True)
    db.delete(row)
    db.commit()
    published(row, ai, "checkpoint.deleted")
    return Response(status_code=204)
