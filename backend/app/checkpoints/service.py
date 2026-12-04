from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.boundaries import Lecture
from app.agents.provider import Provider
from app.checkpoints.models import Checkpoint
from app.core.errors import APIError
from app.rag.models import SourceChunk
from app.transcription.models import TranscriptChunk


class CheckpointFields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    concept: str = Field(min_length=1, max_length=120)
    summary: str = Field(min_length=1, max_length=1200)
    start_ms: int = Field(ge=0)
    end_ms: int = Field(ge=0)
    source_chunk_ids: list[UUID] = Field(max_length=64)

    @model_validator(mode="after")
    def validate_interval(self):
        if self.start_ms > self.end_ms or len(set(self.source_chunk_ids)) != len(
            self.source_chunk_ids
        ):
            raise ValueError("Invalid checkpoint interval or duplicate source IDs")
        return self


class CheckpointEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concept: str | None = None
    summary: str | None = None
    start_ms: int | None = None
    end_ms: int | None = None
    source_chunk_ids: list[UUID] | None = None


class CheckpointRead(CheckpointFields):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    status: str
    generated_by: str


def checkpoint_at(db: Session, session_id: UUID, timestamp_ms: int) -> Checkpoint | None:
    return db.scalar(
        select(Checkpoint)
        .where(
            Checkpoint.session_id == session_id,
            Checkpoint.start_ms <= timestamp_ms,
            Checkpoint.end_ms >= timestamp_ms,
        )
        .order_by(Checkpoint.start_ms.desc(), Checkpoint.id)
        .limit(1)
    )


def validate_sources(db: Session, lecture: Lecture, fields: CheckpointFields) -> None:
    if not fields.source_chunk_ids:
        return
    ids = set(
        db.scalars(
            select(SourceChunk.id).where(
                SourceChunk.class_id == lecture.class_id,
                SourceChunk.session_id == lecture.id,
                SourceChunk.id.in_(fields.source_chunk_ids),
            )
        )
    )
    if ids != set(fields.source_chunk_ids):
        raise APIError(422, "invalid_input", "Checkpoint references an unavailable session source.")


def normalized_concept(concept: str) -> str:
    return " ".join(concept.casefold().split())


@dataclass
class Candidate:
    name: str
    start_ms: int
    source_ids: list[UUID]


@dataclass
class Detector:
    provider: Provider
    window_size: int = 3
    min_ms: int = 4500
    pending: dict[UUID, Candidate] = field(default_factory=dict)

    def observe(
        self,
        db: Session,
        lecture: Lecture,
        seq: int,
        *,
        before_write: Callable[[], None] | None = None,
    ) -> list[tuple[str, Checkpoint]]:
        if (seq + 1) % self.window_size:
            return []
        pairs = db.execute(
            select(TranscriptChunk, SourceChunk.id)
            .join(
                SourceChunk,
                SourceChunk.transcript_id == TranscriptChunk.id,
            )
            .where(
                TranscriptChunk.session_id == lecture.id,
                TranscriptChunk.seq <= seq,
                SourceChunk.class_id == lecture.class_id,
            )
            .order_by(TranscriptChunk.seq.desc())
            .limit(self.window_size)
        ).all()[::-1]
        expected = list(range(seq - self.window_size + 1, seq + 1))
        if [chunk.seq for chunk, _ in pairs] != expected:
            self.pending.pop(lecture.id, None)
            return []
        start = pairs[0][0].start_ms
        end = pairs[-1][0].end_ms
        if end - start < self.min_ms:
            self.pending.pop(lecture.id, None)
            return []
        decision = self.provider.concept("\n".join(chunk.text for chunk, _ in pairs)[-5000:])
        name = normalized_concept(decision.concept)
        if not name:
            self.pending.pop(lecture.id, None)
            return []
        if before_write is not None:
            before_write()
        ids = [source_id for _, source_id in pairs]
        active = db.scalar(
            select(Checkpoint)
            .where(
                Checkpoint.session_id == lecture.id,
                Checkpoint.status == "draft",
                Checkpoint.generated_by == "automatic",
            )
            .with_for_update()
        )
        events = []
        if active and normalized_concept(active.concept) == name:
            self.pending.pop(lecture.id, None)
            active.end_ms = max(active.end_ms, end)
            active.source_chunk_ids = list(dict.fromkeys([*active.source_chunk_ids, *ids]))[-64:]
            return [("checkpoint.updated", active)]
        if active:
            candidate = self.pending.get(lecture.id)
            if candidate is None or candidate.name != name:
                self.pending[lecture.id] = Candidate(name, start, ids)
                return []
            start = candidate.start_ms
            ids = list(dict.fromkeys([*candidate.source_ids, *ids]))[-64:]
            self.pending.pop(lecture.id, None)
            active.status = "final"
            db.flush()
            events.append(("checkpoint.updated", active))
        checkpoint = Checkpoint(
            session_id=lecture.id,
            concept=decision.concept.strip(),
            summary=decision.summary.strip() or decision.concept.strip(),
            start_ms=start,
            end_ms=end,
            status="draft",
            generated_by="automatic",
            source_chunk_ids=ids,
        )
        db.add(checkpoint)
        db.flush()
        return [*events, ("checkpoint.created", checkpoint)]

    def finalize(self, db: Session, session_id: UUID) -> list[Checkpoint]:
        self.pending.pop(session_id, None)
        active = db.scalars(
            select(Checkpoint)
            .where(
                Checkpoint.session_id == session_id,
                Checkpoint.status == "draft",
                Checkpoint.generated_by == "automatic",
            )
            .with_for_update()
        ).all()
        for row in active:
            row.status = "final"
        return list(active)
