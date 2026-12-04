from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.analytics.service import analytics
from app.checkpoints.models import Checkpoint
from app.core.config import Settings
from app.core.events import enqueue
from app.escalation.models import Escalation
from app.learning_memory.models import LearningEvidence, LearningMemory
from app.qa.models import Question
from app.reports.models import SessionReport
from app.sessions.models import LectureSession
from app.transcription.models import TranscriptChunk


def generate_report(db: Session, lecture: LectureSession, settings: Settings) -> SessionReport:
    """Caller holds the lecture row lock and verifies teacher ownership."""

    def count(model):
        return db.scalar(
            select(func.count()).select_from(model).where(model.session_id == lecture.id)
        )

    groups = analytics(db, lecture.id, settings.analytics_threshold, settings.group_size).groups
    escalation_states = dict(
        db.execute(
            select(Escalation.status, func.count(Escalation.id))
            .join(
                Question,
                Question.id == Escalation.question_id,
            )
            .where(Question.session_id == lecture.id)
            .group_by(Escalation.status)
        ).all()
    )
    concepts = list(
        dict.fromkeys(
            db.scalars(
                select(Checkpoint.concept)
                .where(
                    Checkpoint.session_id == lecture.id,
                    Checkpoint.status == "final",
                )
                .order_by(Checkpoint.start_ms, Checkpoint.id)
                .limit(30)
            )
        )
    )
    participants = func.count(func.distinct(LearningMemory.student_id))
    pdr_outcomes = dict(
        db.execute(
            select(LearningEvidence.outcome, participants)
            .join(LearningMemory, LearningMemory.id == LearningEvidence.memory_id)
            .where(LearningEvidence.session_id == lecture.id, LearningEvidence.source_type == "pdr")
            .group_by(LearningEvidence.outcome)
            .having(participants >= settings.group_size)
        ).all()
    )
    row = db.scalar(select(SessionReport).where(SessionReport.session_id == lecture.id))
    if row is None:
        row = SessionReport(session_id=lecture.id, status="ready")
    row.generated_at = datetime.now(UTC)
    row.aggregate_json = {
        "lecture": {
            "title": lecture.title,
            "status": lecture.status,
            "started_at": lecture.started_at.isoformat() if lecture.started_at else None,
            "ended_at": lecture.ended_at.isoformat() if lecture.ended_at else None,
        },
        "participating_students": None,
        "transcript_segments": count(TranscriptChunk),
        "checkpoints": count(Checkpoint),
        "question_count": count(Question),
        "discussed_concepts": concepts,
        "collective_difficulties": [group.model_dump() for group in groups],
        "escalations": {
            status: escalation_states.get(status, 0)
            for status in ("pending", "resolved", "cancelled")
        },
        "unresolved_questions": db.scalar(
            select(func.count(Question.id))
            .outerjoin(
                Escalation,
                Escalation.question_id == Question.id,
            )
            .where(
                Question.session_id == lecture.id,
                (Question.status == "insufficient_sources") | (Escalation.status == "pending"),
            )
        ),
        "pdr_outcomes": pdr_outcomes or None,
        "recommendations": [group.recommendation for group in groups],
    }
    db.add(row)
    db.flush()
    enqueue(db, lecture.id, "report.ready", "teacher", {"report_id": str(row.id)})
    return row
