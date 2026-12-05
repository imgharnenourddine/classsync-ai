import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import event, func, literal, select, union_all
from sqlalchemy.dialects.postgresql import aggregate_order_by
from starlette.concurrency import run_in_threadpool

from app.analytics.models import ConceptSignal
from app.breakpoints.models import Breakpoint
from app.classrooms.models import Classroom
from app.classrooms.service import visible_classes
from app.core.dependencies import require_user_from_token
from app.core.errors import APIError
from app.enrollments.models import Enrollment
from app.escalation.models import Escalation
from app.learning_memory.models import LearningMemory
from app.qa.models import Question
from app.reports.models import SessionReport
from app.resources.models import CourseResource
from app.sessions.models import LectureSession
from app.users.models import UserRole
from app.websocket.router import first_token, socket_controls

router = APIRouter()
HEARTBEAT = 5.0


class WorkspaceChanges:
    """Wake connected workspaces after a transaction commits."""

    def __init__(self, factory):
        self.changed = asyncio.Event()
        self.loop = None
        event.listen(factory, "after_flush", self.record_flush)
        event.listen(factory, "do_orm_execute", self.record_statement)
        event.listen(factory, "after_commit", self.committed)

    def record_flush(self, session, _):
        session.info["workspace_changed"] = True

    def record_statement(self, state):
        if state.is_insert or state.is_update or state.is_delete:
            state.session.info["workspace_changed"] = True

    def committed(self, session):
        if not session.in_nested_transaction() and session.info.pop("workspace_changed", False):
            if self.loop and not self.loop.is_closed():
                self.loop.call_soon_threadsafe(self.wake)

    def wake(self):
        previous = self.changed
        self.changed = asyncio.Event()
        previous.set()


def version(scope, model, condition):
    entries = func.concat(model.id, "@", model.updated_at)
    revision = func.md5(func.string_agg(entries, aggregate_order_by(literal(","), model.id)))
    return select(literal(scope), revision).where(condition)


def workspace_snapshot(ws: WebSocket, token: str) -> dict:
    """Compare committed revisions only for records the authenticated user may read."""
    with ws.app.state.session_factory() as db:
        user = require_user_from_token(token, db, ws.app.state.settings)
        classes = visible_classes(user).with_only_columns(Classroom.id)
        sessions = select(LectureSession.id).where(LectureSession.class_id.in_(classes))
        revisions = [
            version("classes", Classroom, Classroom.id.in_(classes)),
            version("lectures", LectureSession, LectureSession.class_id.in_(classes)),
            version("materials", CourseResource, CourseResource.class_id.in_(classes)),
        ]
        analytics = ()
        if user.role == UserRole.TEACHER:
            settings = ws.app.state.settings
            distinct = func.count(func.distinct(ConceptSignal.student_id))
            analytics = tuple(
                db.execute(
                    select(
                        ConceptSignal.session_id,
                        ConceptSignal.concept_key,
                        func.min(ConceptSignal.label),
                        distinct,
                        func.count(ConceptSignal.id),
                    )
                    .where(ConceptSignal.session_id.in_(sessions))
                    .group_by(ConceptSignal.session_id, ConceptSignal.concept_key)
                    .having(distinct >= max(settings.analytics_threshold, settings.group_size))
                    .order_by(ConceptSignal.session_id, ConceptSignal.concept_key)
                )
            )
            consented = select(Question.id).where(Question.session_id.in_(sessions))
            revisions.extend(
                [
                    version("enrollments", Enrollment, Enrollment.class_id.in_(classes)),
                    version(
                        "escalations",
                        Escalation,
                        Escalation.question_id.in_(consented) & (Escalation.status != "cancelled"),
                    ),
                    version("reports", SessionReport, SessionReport.session_id.in_(sessions)),
                ]
            )
        else:
            own_questions = (Question.student_id == user.id) & Question.session_id.in_(sessions)
            revisions.extend(
                [
                    version("questions", Question, own_questions),
                    version(
                        "escalations",
                        Escalation,
                        Escalation.question_id.in_(select(Question.id).where(own_questions)),
                    ),
                    version(
                        "breakpoints",
                        Breakpoint,
                        (Breakpoint.student_id == user.id) & Breakpoint.session_id.in_(sessions),
                    ),
                    version(
                        "memory",
                        LearningMemory,
                        (LearningMemory.student_id == user.id)
                        & LearningMemory.class_id.in_(classes),
                    ),
                ]
            )
        # Include the class IDs so a membership swap can't hide behind equal counts or timestamps.
        class_ids = frozenset(db.scalars(classes))
        return {
            "profile": user.updated_at,
            "membership": class_ids,
            "analytics": analytics,
            **{
                scope: revision for scope, revision in db.execute(union_all(*revisions))
            },
        }


async def publish_revisions(ws: WebSocket, token: str):
    changes = ws.app.state.workspace_changes
    signal = changes.changed
    previous = await run_in_threadpool(workspace_snapshot, ws, token)
    await ws.send_json({"type": "workspace.ready"})
    while True:
        try:
            await asyncio.wait_for(signal.wait(), timeout=HEARTBEAT)
        except TimeoutError:
            pass
        signal = changes.changed
        current = await run_in_threadpool(workspace_snapshot, ws, token)
        changed = [scope for scope, revision in current.items() if previous.get(scope) != revision]
        if changed:
            await asyncio.wait_for(
                ws.send_json({"type": "workspace.changed", "scopes": changed}), timeout=HEARTBEAT
            )
        previous = current


@router.websocket("/ws/workspace")
async def workspace(ws: WebSocket):
    await ws.accept()
    tasks = []
    try:
        token = await first_token(ws)
        tasks = [
            asyncio.create_task(publish_revisions(ws, token)),
            asyncio.create_task(socket_controls(ws)),
        ]
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    except WebSocketDisconnect:
        pass
    except TimeoutError:
        await ws.close(4408)
    except APIError as error:
        await ws.close({401: 4401, 403: 4403, 422: 4400}.get(error.status_code, 1011))
    finally:
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
