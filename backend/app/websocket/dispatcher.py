import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Event(BaseModel):
    type: str
    event_id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    data: dict


_checkpoint_fields = {
    "id",
    "session_id",
    "concept",
    "summary",
    "start_ms",
    "end_ms",
    "status",
    "generated_by",
    "source_chunk_ids",
}
MEMBER_FIELDS = {
    "session.started": {"status", "started_at"},
    "session.ended": {"status", "ended_at"},
    "transcript.partial": {"seq", "text", "start_ms"},
    "transcript.final": {
        "id",
        "session_id",
        "seq",
        "start_ms",
        "end_ms",
        "text",
        "language",
        "version",
        "created_at",
        "updated_at",
    },
    "transcript.corrected": {"id", "seq", "text", "version", "deleted"},
    "checkpoint.created": _checkpoint_fields,
    "checkpoint.updated": _checkpoint_fields,
    "checkpoint.deleted": {"id"},
}
TEACHER_EVENTS = {
    "collective_difficulty.detected",
    "escalation.created",
    "escalation.resolved",
    "report.ready",
}
USER_EVENTS = {
    "escalation.resolved",
    "question.answered",
    "breakpoint.updated",
    "memory.updated",
    "error",
}
Audience = Literal["member", "teacher", "user"]


@dataclass(eq=False)
class Subscription:
    user_id: UUID
    teacher: bool = False
    queue: asyncio.Queue[tuple[Audience, Event]] = field(default_factory=lambda: asyncio.Queue(32))
    stale: asyncio.Event = field(default_factory=asyncio.Event)


class Dispatcher:
    """Single event-loop dispatcher with bounded per-client queues."""

    def __init__(self):
        self.subscribers: dict[UUID, set[Subscription]] = {}
        self.producers: set[UUID] = set()

    def subscribe(self, session_id: UUID, user_id: UUID, *, teacher: bool = False) -> Subscription:
        sub = Subscription(user_id, teacher)
        self.subscribers.setdefault(session_id, set()).add(sub)
        return sub

    def unsubscribe(self, session_id: UUID, sub: Subscription) -> None:
        subscribers = self.subscribers.get(session_id)
        if subscribers:
            subscribers.discard(sub)
            if not subscribers:
                self.subscribers.pop(session_id, None)

    def _publish(
        self,
        audience: Audience,
        allowed: set[str],
        event: Event,
        user_id: UUID | None = None,
    ) -> None:
        if event.type not in allowed:
            raise ValueError(f"Event type {event.type} is not allowed for audience {audience}")
        for sub in self.subscribers.get(event.session_id, ()):
            if (
                sub.stale.is_set()
                or (audience == "teacher" and not sub.teacher)
                or (user_id is not None and sub.user_id != user_id)
            ):
                continue
            try:
                sub.queue.put_nowait((audience, event))
            except asyncio.QueueFull:
                sub.stale.set()

    async def publish_session(self, event: Event) -> None:
        fields = MEMBER_FIELDS.get(event.type)
        if fields is None or not event.data.keys() <= fields:
            raise ValueError("Invalid session event type or payload")
        self._publish("member", set(MEMBER_FIELDS), event)

    async def publish_teacher(self, event: Event) -> None:
        self._publish("teacher", TEACHER_EVENTS, event)

    async def publish_user(self, user_id: UUID, event: Event) -> None:
        self._publish("user", USER_EVENTS, event, user_id)
