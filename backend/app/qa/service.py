import hashlib
import json
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.boundaries import Lecture
from app.checkpoints.models import Checkpoint
from app.checkpoints.service import normalized_concept
from app.core.errors import APIError
from app.qa.models import Answer, Question
from app.rag.models import SourceChunk
from app.rag.service import Citation, Retrieval, Source
from app.users.models import User


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=2000)
    client_request_id: str = Field(min_length=1, max_length=128)
    checkpoint_id: UUID | None = None


class AnswerBody(BaseModel):
    text: str
    citations: list[Citation]


class AskResult(BaseModel):
    question_id: UUID
    status: Literal["answered", "insufficient_sources"]
    answer: AnswerBody
    can_escalate: bool


class QuestionRead(AskResult):
    question: str


def question_result(db: Session, question: Question) -> AskResult:
    answer = db.scalar(
        select(Answer).where(
            Answer.question_id == question.id,
            Answer.author_type == "ai",
        )
    )
    ids = [UUID(citation["source_id"]) for citation in answer.citations]
    active = (
        set(db.scalars(select(SourceChunk.id).where(SourceChunk.id.in_(ids)))) if ids else set()
    )
    if active != set(ids):
        return AskResult(
            question_id=question.id,
            status="insufficient_sources",
            can_escalate=False,
            answer=AnswerBody(
                text="Une source a été modifiée. Posez à nouveau votre question.", citations=[]
            ),
        )
    return AskResult(
        question_id=question.id,
        status=answer.grounding_status,
        can_escalate=question.status == "insufficient_sources",
        answer=AnswerBody(text=answer.text, citations=answer.citations),
    )


def ask(
    db: Session,
    retrieval: Retrieval,
    lecture: Lecture,
    student: User,
    request: AskRequest,
    *,
    transcript_chat: bool = False,
) -> tuple[AskResult, bool]:
    request_key = request.client_request_id
    if transcript_chat:
        request_key = "transcript:" + hashlib.sha256(request_key.encode()).hexdigest()
    # Serialize the same user/request across workers before calling the provider.
    key = hashlib.sha256(f"{student.id}:{request_key}".encode()).digest()[:8]
    db.execute(select(func.pg_advisory_xact_lock(int.from_bytes(key, "big", signed=True))))
    existing = db.scalar(
        select(Question).where(
            Question.student_id == student.id,
            Question.client_request_id == request_key,
        )
    )
    if existing:
        if (existing.session_id, existing.text, existing.checkpoint_id) != (
            lecture.id,
            request.question,
            request.checkpoint_id,
        ):
            raise APIError(409, "conflict", "Request ID was already used for a different question.")
        return question_result(db, existing), False
    checkpoint = None
    if request.checkpoint_id:
        checkpoint = db.scalar(
            select(Checkpoint).where(
                Checkpoint.id == request.checkpoint_id,
                Checkpoint.session_id == lecture.id,
            )
        )
        if checkpoint is None:
            raise APIError(404, "not_found", "Checkpoint does not exist in this session.")

    question_prompt = request.question
    seed = request.question
    if transcript_chat:
        prior = db.scalars(
            select(Question.text)
            .where(Question.session_id == lecture.id, Question.student_id == student.id)
            .order_by(Question.created_at.desc(), Question.id.desc())
            .limit(3)
        ).all()
        recent = [text[:250] for text in reversed(prior)]
        if recent:
            seed = f"{request.question[:1450]} {recent[-1]}"
        question_prompt = json.dumps(
            {"current_question": request.question, "recent_questions": recent}, ensure_ascii=False
        )

    def search(query: str, source_type: str | None = None) -> list[Source]:
        return retrieval.search_context(
            db,
            lecture.class_id,
            lecture.id,
            query,
            source_type="transcript" if transcript_chat else source_type,
            only_session=transcript_chat,
        )

    initial = search(seed)
    retrieved: dict[str, Source] = {}
    first_search = True

    def lookup(name: str, value: str) -> list[dict]:
        nonlocal first_search
        if name == "get_checkpoint":
            return (
                [{"concept": checkpoint.concept, "summary": checkpoint.summary}]
                if checkpoint
                else []
            )
        if name == "get_source":
            references = [retrieved[value]] if value in retrieved else []
        elif name == "search_context":
            references = (
                initial
                if (transcript_chat and first_search) or value == request.question
                else search(value)
            )
            first_search = False
        elif name == "search_resources" and not transcript_chat:
            references = search(value, "resource")
        else:
            references = []
        retrieved.update((str(ref.source_id), ref) for ref in references)
        return [ref.model_dump(mode="json") | {"excerpt": ref.excerpt[:1200]} for ref in references]

    decision = retrieval.provider.ask(question_prompt, lookup) if initial else None
    cited = list(dict.fromkeys(decision.source_ids)) if decision else []
    supported = bool(cited and decision.answer.strip() and all(item in retrieved for item in cited))
    text = (
        decision.answer.strip()
        if supported
        else "Les sources disponibles ne permettent pas de répondre à cette question."
    )
    status = "answered" if supported else "insufficient_sources"
    citations = (
        [Citation(**retrieved[item].model_dump()).model_dump(mode="json") for item in cited]
        if supported
        else []
    )
    concept = normalized_concept(decision.concept) if supported else None
    question = Question(
        student_id=student.id,
        session_id=lecture.id,
        text=request.question,
        concept=concept,
        status=status,
        client_request_id=request_key,
        checkpoint_id=request.checkpoint_id,
    )
    db.add(question)
    db.flush()
    db.add(Answer(question_id=question.id, text=text, grounding_status=status, citations=citations))
    if concept:
        retrieval.business.record_signal(
            db, lecture.class_id, lecture.id, student.id, concept, question.id, "question"
        )
    db.flush()
    return question_result(db, question), True
