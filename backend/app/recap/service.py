from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.agents.provider import Provider
from app.rag.models import SourceChunk
from app.rag.service import Citation, source_ref
from app.sessions.models import LectureSession

SOURCE_LIMIT = 12
PROMPT = (
    "Write a short end-of-lecture study recap based on the returned transcript passages. "
    "Use the main language of the transcript. Summarize the central ideas and useful examples "
    "in chronological order. Return no answer if the transcript does not support a useful recap. "
    "Only cite IDs from the provided evidence. Do not add timestamps yourself."
)


class Recap(BaseModel):
    status: Literal["ready", "insufficient_sources"]
    summary: str
    citations: list[Citation]


def insufficient() -> Recap:
    return Recap(status="insufficient_sources", summary="", citations=[])


def summarize(db: Session, lecture: LectureSession, provider: Provider) -> Recap:
    # Select one real passage per chronological bucket to cover the lecture with bounded input.
    buckets = (
        select(
            SourceChunk.id,
            func.ntile(SOURCE_LIMIT)
            .over(order_by=[SourceChunk.start_ms, SourceChunk.id])
            .label("bucket"),
        )
        .where(
            SourceChunk.session_id == lecture.id,
            SourceChunk.class_id == lecture.class_id,
            SourceChunk.source_type == "transcript",
        )
        .subquery()
    )
    sampled = (
        select(buckets.c.id)
        .ext(distinct_on(buckets.c.bucket))
        .order_by(buckets.c.bucket, buckets.c.id)
    )
    rows = db.scalars(
        select(SourceChunk)
        .where(SourceChunk.id.in_(sampled))
        .order_by(SourceChunk.start_ms, SourceChunk.id)
    ).all()
    evidence = {str(row.id): source_ref(row) for row in rows}
    if not evidence:
        return insufficient()

    exposed = set()

    def lookup(name: str, value: str) -> list[dict]:
        if name == "search_context":
            refs = list(evidence.values())
        elif name == "get_source" and value in exposed:
            refs = [evidence[value]]
        else:
            return []
        exposed.update(str(ref.source_id) for ref in refs)
        return [ref.model_dump(mode="json") | {"excerpt": ref.excerpt[:650]} for ref in refs]

    decision = provider.ask(PROMPT, lookup)
    ids = list(dict.fromkeys(decision.source_ids))
    if not decision.answer.strip() or not ids or not set(ids) <= exposed:
        return insufficient()

    # A transcript correction can replace its source while the provider is running.
    active = set(
        db.scalars(
            select(SourceChunk.id).where(SourceChunk.id.in_([UUID(source) for source in ids]))
        )
    )
    if active != {UUID(source) for source in ids}:
        return insufficient()
    return Recap(
        status="ready",
        summary=decision.answer.strip(),
        citations=[Citation.model_validate(evidence[source]) for source in ids],
    )
