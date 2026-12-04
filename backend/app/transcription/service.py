import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Mapped, Session, mapped_column
from sqlalchemy.types import BigInteger

from app.agents.boundaries import Lecture
from app.agents.provider import Transcription
from app.core.database import Base
from app.core.errors import APIError
from app.rag.models import SourceChunk
from app.rag.service import Retrieval
from app.transcription.models import TranscriptChunk

logger = logging.getLogger(__name__)


class AudioCursor(Base):
    __tablename__ = "ai_audio_cursors"

    session_id: Mapped[UUID] = mapped_column(primary_key=True)
    next_sample: Mapped[int] = mapped_column(BigInteger, default=0)
    next_seq: Mapped[int] = mapped_column(default=0)


def claim_window(db: Session, session_id: UUID, sample_count: int) -> tuple[int, int, int]:
    db.execute(
        insert(AudioCursor)
        .values(session_id=session_id, next_sample=0, next_seq=0)
        .on_conflict_do_nothing()
    )
    cursor = db.scalar(
        select(AudioCursor).where(AudioCursor.session_id == session_id).with_for_update()
    )
    start = cursor.next_sample * 1000 // 24000
    seq = cursor.next_seq
    cursor.next_seq += 1
    cursor.next_sample += sample_count
    return seq, start, cursor.next_sample * 1000 // 24000


def ingest_final_segment(
    db: Session,
    retrieval: Retrieval,
    lecture: Lecture,
    seq: int,
    start_ms: int,
    end_ms: int,
    result: Transcription,
    *,
    index: bool = True,
) -> tuple[TranscriptChunk, bool]:
    text = result.text.strip()
    if not 0 <= start_ms <= end_ms or seq < 0 or not text or len(text) > 8000:
        raise APIError(422, "invalid_input", "Invalid finalized transcript segment.")
    values = {
        "session_id": lecture.id,
        "seq": seq,
        "start_ms": start_ms,
        "end_ms": end_ms,
        "text": text,
        "language": result.language,
        "version": 1,
    }
    chunk = db.scalar(
        insert(TranscriptChunk)
        .values(**values)
        .on_conflict_do_nothing(
            index_elements=[TranscriptChunk.session_id, TranscriptChunk.seq],
        )
        .returning(TranscriptChunk)
    )
    if chunk is None:
        existing = db.scalar(
            select(TranscriptChunk).where(
                TranscriptChunk.session_id == lecture.id,
                TranscriptChunk.seq == seq,
            )
        )
        return existing, False
    if index:
        retry_unindexed(db, retrieval, lecture, limit=4)
    return chunk, True


def retry_unindexed(db: Session, retrieval: Retrieval, lecture: Lecture, limit: int = 4) -> int:
    chunks = db.scalars(
        select(TranscriptChunk)
        .where(
            TranscriptChunk.session_id == lecture.id,
            ~select(SourceChunk.id).where(SourceChunk.transcript_id == TranscriptChunk.id).exists(),
        )
        .order_by(TranscriptChunk.seq.desc())
        .limit(min(20, max(1, limit)))
        .with_for_update(skip_locked=True)
    ).all()
    indexed = 0
    for row in chunks:
        try:
            with db.begin_nested():
                retrieval.ingest_transcript(db, lecture.class_id, row)
        except APIError:
            logger.warning("A finalized transcript is pending indexing")
            break
        indexed += 1
    return indexed
