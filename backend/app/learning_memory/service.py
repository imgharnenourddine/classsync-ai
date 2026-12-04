from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.checkpoints.service import normalized_concept
from app.classrooms.service import require_class, require_role
from app.core.business import forbidden, load
from app.core.errors import APIError
from app.core.events import enqueue
from app.learning_memory.models import LearningEvidence, LearningMemory
from app.sessions.models import LectureSession
from app.users.models import User, UserRole

OUTCOMES = {
    ("question", "asked"): "practicing",
    ("breakpoint", "self_reported"): "needs_review",
    ("breakpoint_resolution", "self_resolved"): "practicing",
    ("pdr", "attempted"): "practicing",
    ("pdr", "difficulty"): "needs_review",
    ("pdr", "transfer_passed"): "demonstrated",
}


def refresh_memory(db: Session, memory: LearningMemory) -> None:
    evidence = db.scalars(
        select(LearningEvidence)
        .where(
            LearningEvidence.memory_id == memory.id,
        )
        .order_by(LearningEvidence.created_at.asc(), LearningEvidence.id)
    ).all()
    status = "unknown"
    for proof in evidence:
        result = OUTCOMES[(proof.source_type, proof.outcome)]
        if (
            proof.source_type == "breakpoint_resolution"
            or result != "practicing"
            or status == "unknown"
        ):
            status = result if status != "demonstrated" or result != "practicing" else status
    memory.evidence_count = len(evidence)
    memory.last_seen = evidence[-1].created_at if evidence else None
    memory.status = status


def record_evidence(
    db: Session,
    *,
    student_id: UUID,
    class_id: UUID,
    session_id: UUID,
    concept: str,
    source_type: str,
    source_id: UUID,
    outcome: str,
    summary: str,
) -> LearningMemory:
    """Internal caller supplies an authorized, persisted activity and its assessed outcome."""
    lecture = load(db, LectureSession, session_id)
    student = load(db, User, student_id)
    require_role(student, UserRole.STUDENT)
    require_class(db, class_id, student)
    if lecture.class_id != class_id:
        raise forbidden()
    key = normalized_concept(concept)[:120]
    if (source_type, outcome) not in OUTCOMES or not key or len(summary) > 1200:
        raise APIError(422, "invalid_input", "Unsupported learning evidence.")
    db.execute(
        insert(LearningMemory)
        .values(
            student_id=student_id,
            class_id=class_id,
            concept_key=key,
        )
        .on_conflict_do_nothing(index_elements=["student_id", "class_id", "concept_key"])
    )
    memory = db.scalar(
        select(LearningMemory)
        .where(
            LearningMemory.student_id == student_id,
            LearningMemory.class_id == class_id,
            LearningMemory.concept_key == key,
        )
        .with_for_update()
    )
    evidence = db.scalar(
        insert(LearningEvidence)
        .values(
            memory_id=memory.id,
            session_id=session_id,
            source_type=source_type,
            source_id=source_id,
            outcome=outcome,
            summary=summary,
            created_at=datetime.now(UTC),
        )
        .on_conflict_do_nothing(index_elements=["memory_id", "source_type", "source_id"])
        .returning(LearningEvidence.id)
    )
    if evidence is not None:
        refresh_memory(db, memory)
        enqueue(
            db,
            session_id,
            "memory.updated",
            "user",
            {
                "concept_key": key,
                "status": memory.status,
            },
            user_id=student_id,
        )
    return memory


def remove_evidence(db: Session, source_id: UUID, source_types: tuple[str, ...]) -> None:
    memory_ids = select(LearningEvidence.memory_id).where(
        LearningEvidence.source_id == source_id,
        LearningEvidence.source_type.in_(source_types),
    )
    memories = db.scalars(
        select(LearningMemory)
        .where(LearningMemory.id.in_(memory_ids))
        .order_by(LearningMemory.id)
        .with_for_update()
    ).all()
    db.execute(
        delete(LearningEvidence).where(
            LearningEvidence.source_id == source_id,
            LearningEvidence.source_type.in_(source_types),
        )
    )
    for memory in memories:
        refresh_memory(db, memory)


def get_personal_memory(db: Session, class_id: UUID, user: User):
    require_role(user, UserRole.STUDENT)
    require_class(db, class_id, user)
    return select(LearningMemory).where(
        LearningMemory.class_id == class_id,
        LearningMemory.student_id == user.id,
    )
