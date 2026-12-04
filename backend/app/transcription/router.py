from datetime import datetime
from uuid import UUID

from anyio.from_thread import run
from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import any_, func, select

from app.agents.integration import AI
from app.checkpoints.models import Checkpoint
from app.core.business import Page
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.core.errors import APIError
from app.rag.models import SourceChunk
from app.transcription.models import TranscriptChunk
from app.websocket.dispatcher import Event

router = APIRouter(tags=["transcript"])


class TranscriptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    session_id: UUID
    seq: int
    start_ms: int
    end_ms: int
    text: str
    language: str | None
    version: int
    created_at: datetime
    updated_at: datetime


class Correction(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=8000)


@router.get("/sessions/{id}/transcript", response_model=Page[TranscriptRead])
def list_transcript(
    id: UUID,
    db: DbSession,
    user: CurrentUser,
    ai: AI,
    after_seq: int = Query(-1, ge=-1),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    ai.business.lecture(db, id, user)
    query = select(TranscriptChunk).where(
        TranscriptChunk.session_id == id, TranscriptChunk.seq > after_seq
    )
    rows = db.scalars(query.order_by(TranscriptChunk.seq).limit(limit).offset(offset))
    total = db.scalar(query.with_only_columns(func.count()))
    return {
        "items": [TranscriptRead.model_validate(row) for row in rows],
        "limit": limit,
        "offset": offset,
        "total": total,
    }


def get_transcript_for_update(db, id, user, ai):
    row = db.scalar(select(TranscriptChunk).where(TranscriptChunk.id == id).with_for_update())
    if row is None:
        raise APIError(404, "not_found", "Transcript segment is unavailable.")
    lecture = ai.business.lecture(db, row.session_id, user, teacher=True)
    return row, lecture


def invalidate_checkpoint_sources(db, row, ai) -> list[Event]:
    source_id = db.scalar(select(SourceChunk.id).where(SourceChunk.transcript_id == row.id))
    if source_id is None:
        return []
    checkpoints = db.scalars(
        select(Checkpoint)
        .where(
            Checkpoint.session_id == row.session_id,
            source_id == any_(Checkpoint.source_chunk_ids),
        )
        .with_for_update()
    ).all()
    from app.checkpoints.service import CheckpointRead

    for checkpoint in checkpoints:
        checkpoint.source_chunk_ids = [id for id in checkpoint.source_chunk_ids if id != source_id]
    return [
        Event(
            type="checkpoint.updated",
            session_id=row.session_id,
            data=CheckpointRead.model_validate(item).model_dump(mode="json"),
        )
        for item in checkpoints
    ]


@router.patch("/transcript/{id}", response_model=TranscriptRead)
def correct_transcript(id: UUID, correction: Correction, db: DbSession, user: CurrentUser, ai: AI):
    row, lecture = get_transcript_for_update(db, id, user, ai)
    if row.text != correction.text:
        events = invalidate_checkpoint_sources(db, row, ai)
        row.text = correction.text
        row.version += 1
        ai.retrieval.ingest_transcript(db, lecture.class_id, row)
        db.commit()
        for event in events:
            run(ai.events.publish_session, event)
        run(
            ai.events.publish_session,
            Event(
                type="transcript.corrected",
                session_id=row.session_id,
                data={"id": str(row.id), "seq": row.seq, "text": row.text, "version": row.version},
            ),
        )
    return TranscriptRead.model_validate(row)


@router.delete("/transcript/{id}", status_code=204)
def delete_transcript(id: UUID, db: DbSession, user: CurrentUser, ai: AI):
    row, _ = get_transcript_for_update(db, id, user, ai)
    events = invalidate_checkpoint_sources(db, row, ai)
    event = Event(
        type="transcript.corrected",
        session_id=row.session_id,
        data={
            "id": str(row.id),
            "seq": row.seq,
            "text": "",
            "version": row.version + 1,
            "deleted": True,
        },
    )
    db.delete(row)
    db.commit()
    for updated in events:
        run(ai.events.publish_session, updated)
    run(ai.events.publish_session, event)
    return Response(status_code=204)
