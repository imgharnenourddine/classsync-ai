from uuid import UUID

from fastapi import APIRouter

from app.agents.integration import AI
from app.core.database import DbSession
from app.core.dependencies import CurrentUser
from app.core.errors import APIError
from app.rag.models import SourceChunk
from app.rag.service import Source, source_ref

router = APIRouter(tags=["sources"])


@router.get("/sources/{id}", response_model=Source)
def rewind(id: UUID, db: DbSession, user: CurrentUser, ai: AI) -> Source:
    row = db.get(SourceChunk, id)
    if row is not None:
        try:
            ai.business.require_class(db, row.class_id, user)
        except APIError as error:
            if error.status_code not in {403, 404}:
                raise
        else:
            return source_ref(row)
    raise APIError(404, "not_found", "Source is unavailable or out of date.")
