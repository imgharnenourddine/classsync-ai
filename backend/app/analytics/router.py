from uuid import UUID

from fastapi import APIRouter

from app.analytics.service import Analytics, analytics
from app.core.database import DbSession
from app.core.dependencies import AppSettings, CurrentUser
from app.sessions.service import get_authorized

router = APIRouter(tags=["analytics"])


@router.get("/sessions/{id}/analytics", response_model=Analytics)
def session_analytics(id: UUID, db: DbSession, user: CurrentUser, settings: AppSettings):
    get_authorized(db, id, user, teacher=True)
    return analytics(db, id, settings.analytics_threshold, settings.group_size)
