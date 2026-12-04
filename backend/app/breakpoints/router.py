from uuid import UUID

from fastapi import APIRouter, Query, Response
from pydantic import Field
from sqlalchemy import select

from app.agents.integration import AI
from app.breakpoints import service
from app.breakpoints.models import Breakpoint
from app.classrooms.service import require_role
from app.core.business import Input, Page, PageQuery, Patch, View, invalid_state, page
from app.core.database import DbSession
from app.core.dependencies import AppSettings, CurrentUser
from app.sessions.service import get_authorized
from app.users.models import UserRole

router = APIRouter(tags=["breakpoints"])


class BreakpointCreate(Input):
    timestamp_ms: int = Field(ge=0, le=86400000)
    checkpoint_id: UUID | None = None
    reason: str = Field(min_length=1, max_length=120)
    note: str | None = Field(default=None, max_length=1200)


class BreakpointEdit(Patch):
    note: str | None = Field(
        default=None, max_length=1200, json_schema_extra={"nullable_update": True}
    )
    status: str | None = Field(default=None, pattern="^(pending|resolved)$")


class BreakpointRead(View):
    id: UUID
    student_id: UUID
    session_id: UUID
    checkpoint_id: UUID | None
    timestamp_ms: int
    reason: str
    note: str | None
    status: str


@router.post("/sessions/{id}/breakpoints", status_code=201, response_model=BreakpointRead)
def create_marker(
    id: UUID,
    body: BreakpointCreate,
    db: DbSession,
    user: CurrentUser,
    ai: AI,
    settings: AppSettings,
):
    require_role(user, UserRole.STUDENT)
    lecture = get_authorized(db, id, user, lock=True)
    if lecture.archived_at is not None:
        raise invalid_state("This lecture is archived.")
    checkpoint = service.select_checkpoint(db, lecture, body.timestamp_ms, body.checkpoint_id)
    row = Breakpoint(
        student_id=user.id,
        session_id=id,
        checkpoint_id=checkpoint.id if checkpoint else None,
        timestamp_ms=body.timestamp_ms,
        reason=body.reason,
        note=body.note,
    )
    db.add(row)
    db.flush()
    service.report_difficulty(
        db,
        row,
        lecture,
        checkpoint,
        provider=ai.provider,
        threshold=settings.analytics_threshold,
        min_group_size=settings.group_size,
    )
    service.publish_change(db, row)
    db.commit()
    return row


@router.get("/sessions/{id}/breakpoints", response_model=Page[BreakpointRead])
def list_markers(
    id: UUID,
    db: DbSession,
    user: CurrentUser,
    paging: PageQuery,
    status: str | None = Query(None, pattern="^(pending|resolved)$"),
):
    get_authorized(db, id, user)
    query = select(Breakpoint).where(Breakpoint.session_id == id, Breakpoint.student_id == user.id)
    if status is not None:
        query = query.where(Breakpoint.status == status)
    return page(
        db,
        query.order_by(Breakpoint.timestamp_ms, Breakpoint.id),
        paging,
        BreakpointRead.model_validate,
    )


@router.get("/breakpoints/{id}", response_model=BreakpointRead)
def get_marker(id: UUID, db: DbSession, user: CurrentUser):
    row, _ = service.find_owned(db, id, user)
    return row


@router.patch("/breakpoints/{id}", response_model=BreakpointRead)
def update_marker(id: UUID, body: BreakpointEdit, db: DbSession, user: CurrentUser):
    row, lecture = service.find_owned(db, id, user, lock=True)
    if "note" in body.model_fields_set:
        row.note = body.note
    if body.status == "resolved" and row.status != "resolved":
        service.resolve(db, row, lecture)
    else:
        if body.status == "pending" and row.status != "pending":
            service.remove_evidence(db, row.id, ("breakpoint_resolution",))
            row.status = "pending"
        service.publish_change(db, row)
    db.commit()
    return row


@router.post("/breakpoints/{id}/resolve", response_model=BreakpointRead)
def resolve_marker(id: UUID, db: DbSession, user: CurrentUser):
    row, lecture = service.find_owned(db, id, user, lock=True)
    service.resolve(db, row, lecture)
    db.commit()
    return row


@router.delete("/breakpoints/{id}", status_code=204)
def delete_marker(id: UUID, db: DbSession, user: CurrentUser):
    row, _ = service.find_owned(db, id, user, lock=True)
    service.remove(db, row)
    db.commit()
    return Response(status_code=204)
