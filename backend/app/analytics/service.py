import re
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.agents.provider import Provider
from app.analytics.models import ConceptSignal, DifficultyAlert
from app.checkpoints.service import normalized_concept
from app.classrooms.service import require_class, require_role
from app.core.business import forbidden, load
from app.core.errors import APIError
from app.core.events import enqueue
from app.rag.service import checked_embeddings
from app.sessions.models import LectureSession
from app.users.models import User, UserRole


class Group(BaseModel):
    concept_key: str
    label: str
    distinct_students: int
    signal_count: int
    examples: list[str]
    recommendation: str


class Analytics(BaseModel):
    session_id: UUID
    groups: list[Group]
    threshold: int
    min_group_size: int


def analytics(db: Session, session_id: UUID, threshold: int, min_group_size: int) -> Analytics:
    signal_count = func.count(ConceptSignal.id)
    distinct = func.count(func.distinct(ConceptSignal.student_id))
    rows = db.execute(
        select(
            ConceptSignal.concept_key,
            func.min(ConceptSignal.label),
            distinct,
            signal_count,
        )
        .where(ConceptSignal.session_id == session_id)
        .group_by(ConceptSignal.concept_key)
        .having(distinct >= max(threshold, min_group_size))
        .order_by(distinct.desc(), signal_count.desc(), ConceptSignal.concept_key)
    )
    groups = [
        Group(
            concept_key=key,
            label=label,
            distinct_students=students,
            signal_count=count,
            examples=[],
            recommendation=f"Reprendre le concept « {label} » à l’aide d’un exemple, puis vérifier la compréhension.",
        )
        for key, label, students, count in rows
    ]
    return Analytics(
        session_id=session_id, groups=groups, threshold=threshold, min_group_size=min_group_size
    )


def record_signal(
    db: Session,
    class_id: UUID,
    session_id: UUID,
    student_id: UUID,
    concept: str,
    evidence_id: UUID,
    kind: str,
    *,
    provider: Provider | None = None,
    threshold: int = 2,
    min_group_size: int = 3,
) -> bool:
    if kind not in {"question", "breakpoint", "pdr"}:
        raise APIError(422, "invalid_input", "Unsupported learning signal.")
    lecture = load(db, LectureSession, session_id, lock=True)
    if lecture.class_id != class_id:
        raise forbidden()
    student = load(db, User, student_id)
    require_role(student, UserRole.STUDENT)
    require_class(db, class_id, student)
    label = " ".join(concept.split())[:120]
    key = normalized_concept(label)[:120]
    # Keep teacher-facing concepts short and reject likely sentences, handles and URLs.
    if (
        not key
        or len(label.split()) > 8
        or not re.fullmatch(r"[\w .’'/-]+", label)
        or "//" in label
    ):
        return False
    if (
        db.scalar(
            select(ConceptSignal.id).where(
                ConceptSignal.kind == kind,
                ConceptSignal.evidence_id == evidence_id,
            )
        )
        is not None
    ):
        return False
    base = select(ConceptSignal).where(ConceptSignal.session_id == session_id)
    existing = db.scalar(base.where(ConceptSignal.concept_key == key).limit(1))
    vector = None
    if existing is not None:
        label, vector = existing.label, existing.embedding
    elif provider is not None:
        try:
            (vector,) = checked_embeddings(provider, [label])
        except APIError:
            pass
        if vector is not None:
            distance = ConceptSignal.embedding.cosine_distance(vector)
            match = db.scalar(
                base.where(distance <= 0.15).order_by(distance, ConceptSignal.id).limit(1)
            )
            if match is not None:
                key, label = match.concept_key, match.label
    inserted = db.scalar(
        insert(ConceptSignal)
        .values(
            class_id=class_id,
            session_id=session_id,
            student_id=student_id,
            concept_key=key,
            label=label,
            kind=kind,
            evidence_id=evidence_id,
            embedding=vector,
        )
        .on_conflict_do_nothing(index_elements=["kind", "evidence_id"])
        .returning(ConceptSignal.id)
    )
    if inserted is None:
        return False
    for group in analytics(db, session_id, threshold, min_group_size).groups:
        if group.concept_key != key:
            continue
        alert = db.scalar(
            insert(DifficultyAlert)
            .values(
                session_id=session_id,
                concept_key=key,
            )
            .on_conflict_do_nothing(index_elements=["session_id", "concept_key"])
            .returning(DifficultyAlert.id)
        )
        if alert:
            enqueue(
                db,
                session_id,
                "collective_difficulty.detected",
                "teacher",
                group.model_dump(
                    include={"concept_key", "distinct_students", "signal_count", "recommendation"},
                ),
            )
    return True
