from uuid import UUID

from fastapi import APIRouter

from app.agents.integration import AI
from app.core.database import DbSession
from app.core.dependencies import CurrentUser

router = APIRouter(tags=["resources"])


@router.post("/resources/{id}/reindex")
def reindex_resource(id: UUID, db: DbSession, user: CurrentUser, ai: AI):
    ai.retrieval.ingest_resource(db, id, user)
    db.commit()
    return {"id": id, "status": "ready"}
