import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.analytics.service import analytics
from app.classrooms.models import Classroom
from app.core.errors import APIError
from app.core.events import BusinessEvent
from app.escalation.models import Escalation
from app.resources.models import CourseResource
from app.users.models import User
from app.websocket.dispatcher import Event

logger = logging.getLogger(__name__)


def process_index_jobs(app) -> bool:
    """Take at most one PDF or validated answer per iteration under a row lock."""
    runtime = app.state.ai
    with app.state.session_factory() as db:
        answer = db.scalar(
            select(Escalation)
            .where(
                Escalation.index_status == "pending",
                Escalation.status == "resolved",
            )
            .order_by(Escalation.created_at, Escalation.id)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if answer is not None:
            try:
                with db.begin_nested():
                    runtime.retrieval.ingest_validated_answer(db, answer.teacher_answer_id)
            except APIError:
                answer.index_status = "failed"
            else:
                answer.index_status = "ready"
            db.commit()
            return True
        row = db.scalar(
            select(CourseResource)
            .where(
                (CourseResource.status == "pending")
                | (
                    (CourseResource.status == "indexing")
                    & (CourseResource.updated_at < datetime.now(UTC) - timedelta(minutes=5))
                )
            )
            .order_by(
                CourseResource.created_at,
                CourseResource.id,
            )
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if row is not None:
            resource_id = row.id
            row.status = "indexing"
            row.updated_at = datetime.now(UTC)
            db.commit()
            row = db.get(CourseResource, resource_id, with_for_update=True, populate_existing=True)
            if row is None or row.status != "indexing":
                return True
            classroom = db.get(Classroom, row.class_id)
            teacher = db.get(User, classroom.teacher_id)
            try:
                runtime.retrieval.ingest_resource(db, row.id, teacher)
            except APIError:
                row.status = "failed"
            db.commit()
            return True
    return False


def pending_events(app):
    with app.state.session_factory() as db:
        settings = app.state.settings
        rows = db.scalars(
            select(BusinessEvent)
            .order_by(
                BusinessEvent.created_at,
                BusinessEvent.id,
            )
            .limit(32)
        ).all()
        results = []
        for row in rows:
            payload = row.payload
            if row.type == "collective_difficulty.detected":
                groups = analytics(
                    db, row.session_id, settings.analytics_threshold, settings.group_size
                ).groups
                group = next(
                    (item for item in groups if item.concept_key == payload["concept_key"]), None
                )
                payload = (
                    group.model_dump(
                        include={
                            "concept_key",
                            "distinct_students",
                            "signal_count",
                            "recommendation",
                        }
                    )
                    if group
                    else None
                )
            event = (
                Event(
                    type=row.type,
                    event_id=row.id,
                    occurred_at=row.created_at,
                    session_id=row.session_id,
                    data=payload,
                )
                if payload is not None
                else None
            )
            results.append((row.id, row.audience, row.user_id, event))
        return results


def mark_delivered(app, event_id):
    with app.state.session_factory.begin() as db:
        row = db.get(BusinessEvent, event_id)
        if row:
            db.delete(row)


async def dispatch_pending(app) -> None:
    events = app.state.ai.events
    for event_id, audience, user_id, event in await run_in_threadpool(pending_events, app):
        if event is not None:
            if audience == "member":
                await events.publish_session(event)
            elif audience == "teacher":
                await events.publish_teacher(event)
            else:
                await events.publish_user(user_id, event)
        await run_in_threadpool(mark_delivered, app, event_id)


async def run_jobs(app, stop: asyncio.Event) -> None:
    # Keep event delivery responsive even during a slow indexing call.
    async def worker(operation, label):
        while not stop.is_set():
            try:
                await operation()
            except Exception:
                logger.warning("Business %s cycle failed", label)
            try:
                await asyncio.wait_for(stop.wait(), timeout=0.75)
            except TimeoutError:
                pass

    async def index():
        await run_in_threadpool(process_index_jobs, app)

    async def deliver():
        await dispatch_pending(app)

    await asyncio.gather(worker(index, "indexing"), worker(deliver, "event delivery"))
