from sqlalchemy import ForeignKeyConstraint, Index, func

from app.core.database import Base


def register_migration_models():
    # Import only model modules. Dev 3 will add its own shared metadata registration.
    from app.analytics.models import ConceptSignal, DifficultyAlert
    from app.breakpoints.models import Breakpoint
    from app.checkpoints.models import Checkpoint
    from app.classrooms.models import Classroom
    from app.core.events import BusinessEvent
    from app.enrollments.models import Enrollment
    from app.escalation.models import Escalation
    from app.learning_memory.models import LearningEvidence, LearningMemory
    from app.qa.models import Answer, Question
    from app.rag.models import LEXICAL_CONFIG, SourceChunk
    from app.reports.models import SessionReport
    from app.resources.models import CourseResource
    from app.sessions.models import LectureSession
    from app.transcription.models import TranscriptChunk
    from app.transcription.service import AudioCursor
    from app.users.models import User

    models = (
        User,
        Classroom,
        Enrollment,
        LectureSession,
        CourseResource,
        Checkpoint,
        TranscriptChunk,
        AudioCursor,
        SourceChunk,
        Question,
        Answer,
        Breakpoint,
        Escalation,
        ConceptSignal,
        DifficultyAlert,
        LearningEvidence,
        LearningMemory,
        SessionReport,
        BusinessEvent,
    )
    assert all(model.__table__.metadata is Base.metadata for model in models)

    # Attach cross-module relationships for Alembic without redeclaring Dev 1's tables.
    constraints = (
        (Checkpoint, ("session_id",), ("lecture_sessions.id",), "CASCADE"),
        (TranscriptChunk, ("session_id",), ("lecture_sessions.id",), "CASCADE"),
        (AudioCursor, ("session_id",), ("lecture_sessions.id",), "CASCADE"),
        (Question, ("session_id",), ("lecture_sessions.id",), "CASCADE"),
        (Question, ("checkpoint_id",), ("checkpoints.id",), "SET NULL"),
        (SourceChunk, ("class_id",), ("classrooms.id",), "CASCADE"),
        (
            SourceChunk,
            ("session_id", "class_id"),
            ("lecture_sessions.id", "lecture_sessions.class_id"),
            "CASCADE",
        ),
        (
            SourceChunk,
            ("resource_id", "class_id"),
            ("resources.id", "resources.class_id"),
            "CASCADE",
        ),
        (SourceChunk, ("validated_answer_id",), ("answers.id",), "CASCADE"),
    )
    for model, columns, targets, ondelete in constraints:
        table = model.__table__
        name = f"fk_{table.name}_{columns[0]}"
        if not any(constraint.name == name for constraint in table.constraints):
            table.append_constraint(
                ForeignKeyConstraint(columns, targets, name=name, ondelete=ondelete)
            )
    sources = SourceChunk.__table__
    if not any(index.name == "ix_source_lexical" for index in sources.indexes):
        sources.append_constraint(
            Index(
                "ix_source_lexical",
                func.to_tsvector(LEXICAL_CONFIG, sources.c.text),
                postgresql_using="gin",
            )
        )
    return Base.metadata
