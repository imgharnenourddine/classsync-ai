from dataclasses import dataclass
from typing import BinaryIO, Literal, Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.users.models import User


@dataclass(frozen=True)
class Lecture:
    id: UUID
    class_id: UUID
    live: bool
    consent: bool


@dataclass(frozen=True)
class Resource:
    id: UUID
    class_id: UUID
    version: int
    media_type: str


@dataclass(frozen=True)
class ValidatedAnswer:
    id: UUID
    class_id: UUID
    session_id: UUID
    text: str
    version: int


class Business(Protocol):
    """Dev 2 adapter. Every lookup must use the shared session and real permissions."""

    def lecture(
        self,
        db: Session,
        session_id: UUID,
        user: User,
        *,
        teacher: bool = False,
        lock: bool = False,
    ) -> Lecture:
        """Return an authorized session. With lock=True, serialize against lifecycle writes."""
        ...

    def require_class(
        self, db: Session, class_id: UUID, user: User, *, teacher: bool = False
    ) -> None: ...

    def resource(self, db: Session, resource_id: UUID, user: User) -> Resource:
        """Return authorized resource for its owning teacher; lock against concurrent changes."""
        ...

    def open_pdf(self, db: Session, resource: Resource) -> BinaryIO: ...

    def set_resource_status(
        self, db: Session, resource: Resource, status: Literal["indexing", "ready", "failed"]
    ) -> None: ...

    def validated_answer(self, db: Session, answer_id: UUID) -> ValidatedAnswer:
        """Trusted internal lookup; reject pending/non-validated, deleted and unrelated answers."""
        ...

    def record_signal(
        self,
        db: Session,
        class_id: UUID,
        session_id: UUID,
        student_id: UUID,
        concept: str,
        evidence_id: UUID,
        kind: Literal["question"],
    ) -> None: ...

    def remove_question(self, db: Session, question_id: UUID, student_id: UUID) -> None:
        """Coordinate removal of related signals and escalation before deleting a question."""
        ...
