import io
import math
import re
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from pypdf import PdfReader
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.agents.boundaries import Business
from app.agents.provider import Provider, upstream_error
from app.core.errors import APIError
from app.rag.models import DIMENSION, LEXICAL_CONFIG, SourceChunk
from app.transcription.models import TranscriptChunk
from app.users.models import User

PDF_LIMIT = 5 * 1024 * 1024


class Citation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source_id: UUID
    source_type: Literal["transcript", "resource", "validated_answer"]
    excerpt: str
    page: int | None
    start_ms: int | None
    end_ms: int | None


class Source(Citation):
    session_id: UUID | None
    resource_id: UUID | None
    validated_answer_id: UUID | None
    audio_available: bool = False


def source_ref(row: SourceChunk) -> Source:
    return Source(
        source_id=row.id,
        source_type=row.source_type,
        excerpt=row.text,
        page=row.page,
        start_ms=row.start_ms,
        end_ms=row.end_ms,
        session_id=row.session_id,
        resource_id=row.resource_id,
        validated_answer_id=row.validated_answer_id,
    )


def extract_pdf(document: bytes) -> list[tuple[int, str]]:
    if len(document) > PDF_LIMIT:
        raise APIError(413, "invalid_input", "PDF exceeds the indexing size limit.")
    if not document.startswith(b"%PDF-"):
        raise APIError(422, "invalid_input", "Expected a PDF document.")
    try:
        reader = PdfReader(io.BytesIO(document))
        if reader.is_encrypted or len(reader.pages) > 100:
            raise ValueError
        pages = []
        total = 0
        for number, page in enumerate(reader.pages, start=1):
            contents = page.get_contents()
            if contents is not None and len(contents.get_data()) > 2_000_000:
                raise ValueError
            text = " ".join((page.extract_text() or "").split())
            total += len(text)
            if total > 200_000:
                raise ValueError
            if text:
                pages.append((number, text))
        if pages:
            return pages
    except Exception:
        raise APIError(
            422, "invalid_input", "PDF is malformed, encrypted, or exceeds extraction limits."
        ) from None
    raise APIError(422, "invalid_input", "PDF contains no extractable text.")


def split_text(text: str) -> list[str]:
    """Page-local word windows approximate 400–700 tokens for ordinary course prose."""
    words = text.split()
    result = []
    for start in range(0, len(words), 320):
        block = " ".join(words[start : start + 370])
        result.extend(block[i : i + 4000] for i in range(0, len(block), 4000))
        if start + 370 >= len(words):
            break
    return result


def checked_embeddings(provider: Provider, texts: list[str]) -> list[list[float]]:
    vectors = provider.embed(texts)
    if len(vectors) != len(texts) or any(
        len(vector) != DIMENSION or not all(math.isfinite(x) for x in vector) or not any(vector)
        for vector in vectors
    ):
        raise upstream_error()
    return vectors


@dataclass
class Retrieval:
    provider: Provider
    business: Business

    def ingest_resource(self, db: Session, resource_id: UUID, user: User) -> None:
        resource = self.business.resource(db, resource_id, user)
        self.business.set_resource_status(db, resource, "indexing")
        try:
            with db.begin_nested():
                if resource.media_type.split(";")[0].strip().lower() != "application/pdf":
                    raise APIError(422, "invalid_input", "Only PDF indexing is supported.")
                with self.business.open_pdf(db, resource) as document:
                    pages = extract_pdf(document.read(PDF_LIMIT + 1))
                chunks = [
                    (page, ordinal, chunk)
                    for page, content in pages
                    for ordinal, chunk in enumerate(split_text(content))
                ]
                prior = db.scalars(
                    select(SourceChunk)
                    .where(
                        SourceChunk.resource_id == resource.id,
                    )
                    .order_by(SourceChunk.page, SourceChunk.position)
                ).all()
                if [(row.page, row.position, row.text) for row in prior] == chunks and all(
                    row.version == resource.version and row.class_id == resource.class_id
                    for row in prior
                ):
                    self.business.set_resource_status(db, resource, "ready")
                    return
                vectors = checked_embeddings(self.provider, [chunk for _, _, chunk in chunks])
                self.remove_resource(db, resource.id)
                db.add_all(
                    SourceChunk(
                        class_id=resource.class_id,
                        resource_id=resource.id,
                        source_type="resource",
                        page=page,
                        position=ordinal,
                        text=chunk,
                        embedding=vector,
                        version=resource.version,
                    )
                    for (page, ordinal, chunk), vector in zip(chunks, vectors, strict=True)
                )
        except APIError:
            self.remove_resource(db, resource.id)
            self.business.set_resource_status(db, resource, "failed")
            db.commit()
            raise
        self.business.set_resource_status(db, resource, "ready")

    def ingest_transcript(self, db: Session, class_id: UUID, chunk: TranscriptChunk) -> None:
        (vector,) = checked_embeddings(self.provider, [chunk.text])
        db.execute(delete(SourceChunk).where(SourceChunk.transcript_id == chunk.id))
        db.add(
            SourceChunk(
                class_id=class_id,
                session_id=chunk.session_id,
                transcript_id=chunk.id,
                source_type="transcript",
                text=chunk.text,
                start_ms=chunk.start_ms,
                end_ms=chunk.end_ms,
                embedding=vector,
                version=chunk.version,
            )
        )

    def ingest_validated_answer(self, db: Session, answer_id: UUID) -> None:
        answer = self.business.validated_answer(db, answer_id)
        chunks = split_text(answer.text)
        if not chunks:
            raise APIError(422, "invalid_input", "The validated answer has no indexable text.")
        prior = db.scalars(
            select(SourceChunk)
            .where(
                SourceChunk.validated_answer_id == answer.id,
            )
            .order_by(SourceChunk.position)
        ).all()
        if [row.text for row in prior] == chunks and all(
            row.version == answer.version
            and row.class_id == answer.class_id
            and row.session_id == answer.session_id
            for row in prior
        ):
            return
        vectors = checked_embeddings(self.provider, chunks)
        self.remove_validated_answer(db, answer_id)
        db.add_all(
            SourceChunk(
                class_id=answer.class_id,
                session_id=answer.session_id,
                validated_answer_id=answer.id,
                source_type="validated_answer",
                text=chunk,
                position=position,
                embedding=vector,
                version=answer.version,
            )
            for position, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True))
        )

    @staticmethod
    def remove_resource(db: Session, resource_id: UUID) -> None:
        db.execute(delete(SourceChunk).where(SourceChunk.resource_id == resource_id))

    @staticmethod
    def remove_validated_answer(db: Session, answer_id: UUID) -> None:
        db.execute(delete(SourceChunk).where(SourceChunk.validated_answer_id == answer_id))

    def search_context(
        self,
        db: Session,
        class_id: UUID,
        session_id: UUID,
        query: str,
        limit: int = 6,
        *,
        source_type: str | None = None,
        only_session: bool = False,
    ) -> list[Source]:
        """Trusted internal caller supplies an already authorized class/session."""
        limit = min(20, max(1, limit))
        query = query.strip()[:2000]
        if not query:
            return []
        base = select(SourceChunk).where(SourceChunk.class_id == class_id)
        if source_type:
            base = base.where(SourceChunk.source_type == source_type)
        if only_session:
            base = base.where(SourceChunk.session_id == session_id)
        if db.scalar(base.with_only_columns(SourceChunk.id).limit(1)) is None:
            return []
        (vector,) = checked_embeddings(self.provider, [query])
        candidate_limit = max(12, 3 * limit)
        preference = (SourceChunk.session_id == session_id).desc().nulls_last()
        semantic = db.scalars(
            base.order_by(
                SourceChunk.embedding.cosine_distance(vector), preference, SourceChunk.id
            ).limit(candidate_limit)
        ).all()
        terms = list(dict.fromkeys(re.findall(r"\w+", query, flags=re.UNICODE)))[:24]
        lexemes = " | ".join(terms)
        fts_query = func.to_tsquery(LEXICAL_CONFIG, lexemes)
        fts_document = func.to_tsvector(LEXICAL_CONFIG, SourceChunk.text)
        compounds = re.findall(r"\w+(?:[/.-]\w+)+", query.casefold())[:6]
        exact = [func.strpos(func.lower(SourceChunk.text), term) > 0 for term in compounds]
        matches = or_(fts_document.op("@@")(fts_query), *exact)
        lexical = db.scalars(
            base.where(matches)
            .order_by(
                *(item.desc() for item in exact),
                func.ts_rank_cd(fts_document, fts_query).desc(),
                preference,
                SourceChunk.id,
            )
            .limit(candidate_limit)
        ).all()
        ranked: dict[UUID, tuple[float, SourceChunk]] = {}
        for candidates, weight in ((semantic, 1.0), (lexical, 1.15)):
            for rank, row in enumerate(candidates, 1):
                score = ranked.get(row.id, (0.0, row))[0]
                ranked[row.id] = (score + weight / (60 + rank), row)
        refs = []
        seen = set()
        for _, row in sorted(ranked.values(), key=lambda item: -item[0]):
            key = (row.resource_id, row.session_id, row.text)
            if key not in seen:
                refs.append(source_ref(row))
                seen.add(key)
            if len(refs) == limit:
                break
        return refs


def resolve_citation(db: Session, class_id: UUID, source_id: UUID) -> Source | None:
    """Scope all resolution to the already authorized classroom."""
    row = db.scalar(
        select(SourceChunk).where(
            SourceChunk.id == source_id,
            SourceChunk.class_id == class_id,
        )
    )
    return source_ref(row) if row else None
