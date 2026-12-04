from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.agents.provider import Provider
from app.analytics.models import ConceptSignal
from app.analytics.service import record_signal
from app.breakpoints.models import Breakpoint
from app.checkpoints.models import Checkpoint
from app.checkpoints.service import checkpoint_at
from app.core.business import invalid_state, not_found
from app.core.errors import APIError
from app.core.events import enqueue
from app.learning_memory.service import record_evidence, remove_evidence
from app.sessions.models import LectureSession
from app.sessions.service import get_authorized
from app.users.models import User


def find_owned(
    db: Session, id: UUID, user: User, *, lock=False
) -> tuple[Breakpoint, LectureSession]:
    query = select(Breakpoint).where(Breakpoint.id == id, Breakpoint.student_id == user.id)
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise not_found()
    return row, get_authorized(db, row.session_id, user)


def select_checkpoint(db: Session, lecture: LectureSession, timestamp_ms: int, id: UUID | None):
    if lecture.started_at is None:
        raise invalid_state("This lecture has not started.")
    elapsed = max(
        0,
        int(((lecture.ended_at or datetime.now(UTC)) - lecture.started_at).total_seconds() * 1000),
    )
    if timestamp_ms > elapsed:
        raise APIError(422, "invalid_input", "Breakpoint timestamp exceeds lecture duration.")
    if id is None:
        return checkpoint_at(db, lecture.id, timestamp_ms)
    row = db.scalar(
        select(Checkpoint).where(
            Checkpoint.id == id,
            Checkpoint.session_id == lecture.id,
            Checkpoint.start_ms <= timestamp_ms,
            Checkpoint.end_ms >= timestamp_ms,
        )
    )
    if row is None:
        raise APIError(
            422, "invalid_input", "Checkpoint does not cover this timestamp in this lecture."
        )
    return row


def publish_change(db: Session, row: Breakpoint) -> None:
    enqueue(
        db,
        row.session_id,
        "breakpoint.updated",
        "user",
        {
            "id": str(row.id),
            "status": row.status,
        },
        user_id=row.student_id,
    )


def report_difficulty(
    db: Session,
    row: Breakpoint,
    lecture: LectureSession,
    checkpoint: Checkpoint | None,
    *,
    provider: Provider | None,
    threshold: int,
    min_group_size: int,
) -> None:
    if checkpoint is None or row.reason != "not_understood":
        return
    record_signal(
        db,
        lecture.class_id,
        lecture.id,
        row.student_id,
        checkpoint.concept,
        row.id,
        "breakpoint",
        provider=provider,
        threshold=threshold,
        min_group_size=min_group_size,
    )
    record_evidence(
        db,
        student_id=row.student_id,
        class_id=lecture.class_id,
        session_id=lecture.id,
        concept=checkpoint.concept,
        source_type="breakpoint",
        source_id=row.id,
        outcome="self_reported",
        summary="Student flagged this concept for review.",
    )


def resolve(db: Session, row: Breakpoint, lecture: LectureSession) -> None:
    if row.status == "resolved":
        return
    row.status = "resolved"
    checkpoint = db.get(Checkpoint, row.checkpoint_id) if row.checkpoint_id else None
    if checkpoint is not None and row.reason == "not_understood":
        record_evidence(
            db,
            student_id=row.student_id,
            class_id=lecture.class_id,
            session_id=lecture.id,
            concept=checkpoint.concept,
            source_type="breakpoint_resolution",
            source_id=row.id,
            outcome="self_resolved",
            summary="Student marked the difficulty as resolved.",
        )
    publish_change(db, row)


def remove(db: Session, row: Breakpoint) -> None:
    db.execute(
        delete(ConceptSignal).where(
            ConceptSignal.kind == "breakpoint",
            ConceptSignal.evidence_id == row.id,
        )
    )
    remove_evidence(db, row.id, ("breakpoint", "breakpoint_resolution"))
    db.delete(row)
