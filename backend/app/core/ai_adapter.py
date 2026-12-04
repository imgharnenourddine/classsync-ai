from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.agents.boundaries import Lecture, Resource, ValidatedAnswer
from app.agents.provider import Provider
from app.analytics.models import ConceptSignal
from app.analytics.service import record_signal
from app.classrooms.service import require_class
from app.core.business import load, not_found
from app.core.config import Settings
from app.core.errors import APIError
from app.core.events import BusinessEvent
from app.escalation.models import Escalation
from app.learning_memory.service import record_evidence, remove_evidence
from app.qa.models import Answer, Question
from app.rag.service import Retrieval
from app.resources.models import CourseResource
from app.resources.service import get_authorized as get_resource
from app.resources.storage import PrivateStorage
from app.sessions.models import LectureSession
from app.sessions.service import get_authorized as get_session
from app.users.models import User


class ProviderUnavailable:
    """The configured application can serve business routes with AI features unavailable."""

    @staticmethod
    def unavailable():
        raise APIError(503, "service_unavailable", "The AI provider is unavailable.")

    def embed(self, items):
        return self.unavailable()

    def ask(self, question, lookup):
        return self.unavailable()

    def concept(self, transcript):
        return self.unavailable()

    async def transcribe(self, pcm, on_delta):
        return self.unavailable()


class BusinessAdapter:
    def __init__(self, storage: PrivateStorage, settings: Settings, provider: Provider):
        self.storage = storage
        self.settings = settings
        self.provider = provider

    def lecture(
        self, db: Session, session_id: UUID, user: User, *, teacher=False, lock=False
    ) -> Lecture:
        row = get_session(db, session_id, user, teacher=teacher, lock=lock)
        return Lecture(
            row.id,
            row.class_id,
            row.status == "live" and row.archived_at is None,
            row.consent_recorded_at is not None,
        )

    def require_class(self, db: Session, class_id: UUID, user: User, *, teacher=False) -> None:
        require_class(db, class_id, user, teacher=teacher)

    def resource(self, db: Session, resource_id: UUID, user: User) -> Resource:
        row = get_resource(db, resource_id, user, teacher=True, lock=True)
        return Resource(row.id, row.class_id, row.version, row.mime_type)

    def open_pdf(self, db: Session, resource: Resource):
        row = load(db, CourseResource, resource.id)
        return self.storage.open(row.storage_key)

    def set_resource_status(self, db: Session, resource: Resource, status) -> None:
        row = load(db, CourseResource, resource.id)
        row.status = status

    def validated_answer(self, db: Session, answer_id: UUID) -> ValidatedAnswer:
        pair = db.execute(
            select(Answer, LectureSession)
            .join(
                Escalation,
                Escalation.teacher_answer_id == Answer.id,
            )
            .join(Question, Question.id == Answer.question_id)
            .join(
                LectureSession,
                LectureSession.id == Question.session_id,
            )
            .where(
                Answer.id == answer_id,
                Escalation.status == "resolved",
                Answer.author_type == "teacher",
                Answer.validated_at.is_not(None),
                Escalation.question_id == Question.id,
            )
            .with_for_update(of=Escalation)
        ).one_or_none()
        if pair is None:
            raise not_found()
        answer, lecture = pair
        return ValidatedAnswer(answer.id, lecture.class_id, lecture.id, answer.text, 1)

    def record_signal(
        self,
        db: Session,
        class_id: UUID,
        session_id: UUID,
        student_id: UUID,
        concept: str,
        evidence_id: UUID,
        kind: str,
    ) -> None:
        record_signal(
            db,
            class_id,
            session_id,
            student_id,
            concept,
            evidence_id,
            kind,
            provider=self.provider,
            threshold=self.settings.analytics_threshold,
            min_group_size=self.settings.group_size,
        )
        if kind == "question" and concept:
            record_evidence(
                db,
                student_id=student_id,
                class_id=class_id,
                session_id=session_id,
                concept=concept,
                source_type="question",
                source_id=evidence_id,
                outcome="asked",
                summary="Student asked a question about this concept.",
            )

    def remove_question(self, db: Session, question_id: UUID, student_id: UUID) -> None:
        question = db.scalar(
            select(Question)
            .where(
                Question.id == question_id,
                Question.student_id == student_id,
            )
            .with_for_update()
        )
        if question is None:
            raise not_found()
        escalation = db.scalar(
            select(Escalation)
            .where(
                Escalation.question_id == question_id,
            )
            .with_for_update()
        )
        if escalation is not None:
            if escalation.teacher_answer_id:
                Retrieval.remove_validated_answer(db, escalation.teacher_answer_id)
            db.execute(
                delete(BusinessEvent).where(
                    BusinessEvent.session_id == question.session_id,
                    BusinessEvent.payload["escalation_id"].as_string() == str(escalation.id),
                )
            )
            db.delete(escalation)
            db.flush()
        db.execute(
            delete(ConceptSignal).where(
                ConceptSignal.kind == "question",
                ConceptSignal.evidence_id == question_id,
            )
        )
        remove_evidence(db, question_id, ("question",))
