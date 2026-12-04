import asyncio
import json
import logging
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from app.agents.integration import get_ai
from app.checkpoints.service import CheckpointRead
from app.core.dependencies import require_user_from_token
from app.core.errors import APIError
from app.transcription.router import TranscriptRead
from app.transcription.service import (
    AudioCursor,
    claim_window,
    ingest_final_segment,
    retry_unindexed,
)
from app.users.models import UserRole
from app.websocket.dispatcher import Event

router = APIRouter()
logger = logging.getLogger(__name__)
MAX_FRAME = 32768
WINDOW_BYTES = 144000
MIN_BYTES = 4800
CONTROL_BYTES = 8192


def read_control(message: dict) -> dict:
    text = message.get("text")
    if text is None or len(text) > CONTROL_BYTES:
        raise APIError(422, "invalid_input", "Invalid WebSocket control frame.")
    try:
        result = json.loads(text)
        if isinstance(result, dict):
            return result
    except ValueError:
        pass
    raise APIError(422, "invalid_input", "Invalid WebSocket control frame.")


async def receive(ws: WebSocket) -> dict:
    message = await ws.receive()
    if message["type"] == "websocket.disconnect":
        raise WebSocketDisconnect(message.get("code", 1000))
    return message


async def first_token(ws: WebSocket) -> str:
    message = read_control(await asyncio.wait_for(receive(ws), timeout=5))
    token = message.get("token")
    if message.get("type") != "auth" or not isinstance(token, str):
        raise APIError(401, "unauthorized", "Expected an authentication message.")
    return token


def authorize(ws: WebSocket, session_id: UUID, token: str, *, teacher=False, audio=False):
    with ws.app.state.session_factory() as db:
        return authorize_session(ws, db, session_id, token, teacher=teacher, audio=audio)


def authorize_session(ws, db, session_id, token, *, teacher=False, audio=False, lock=False):
    user = require_user_from_token(token, db, ws.app.state.settings)
    if teacher and user.role != UserRole.TEACHER:
        raise APIError(403, "forbidden", "Teacher access is required.")
    lecture = get_ai(ws).business.lecture(db, session_id, user, teacher=teacher, lock=lock)
    if audio and (not lecture.live or not lecture.consent):
        raise APIError(403, "forbidden", "Audio capture requires a live session and consent.")
    return user.id, lecture


async def error_close(ws: WebSocket, session_id: UUID, error: APIError) -> None:
    code = {401: 4401, 403: 4403, 404: 4404, 409: 4409, 413: 1009, 422: 4400}.get(
        error.status_code, 1011
    )
    await ws.send_json(
        Event(
            type="error",
            session_id=session_id,
            data={"code": error.code, "message": error.detail},
        ).model_dump(mode="json")
    )
    await ws.close(code)


async def events_to_socket(ws: WebSocket, session_id: UUID, token: str, subscription):
    while True:
        # Recheck access on heartbeat even if the session is silent.
        try:
            audience, event = await asyncio.wait_for(subscription.queue.get(), timeout=5)
        except TimeoutError:
            await run_in_threadpool(authorize, ws, session_id, token)
            await ws.send_json({"type": "ping"})
            continue
        await run_in_threadpool(authorize, ws, session_id, token)
        if audience == "teacher":
            try:
                await run_in_threadpool(authorize, ws, session_id, token, teacher=True)
            except APIError as error:
                if error.status_code in {403, 404}:
                    continue
                raise
        await asyncio.wait_for(ws.send_json(event.model_dump(mode="json")), timeout=5)


async def socket_controls(ws: WebSocket):
    while True:
        control = read_control(await asyncio.wait_for(receive(ws), timeout=25))
        if control.get("type") == "ping":
            await ws.send_json({"type": "pong"})
        elif control.get("type") != "pong":
            raise APIError(422, "invalid_input", "Expected ping or pong.")


@router.websocket("/ws/sessions/{session_id}")
async def subscribe(ws: WebSocket, session_id: UUID):
    ai = get_ai(ws)
    subscription = None
    tasks = []
    await ws.accept()
    try:
        token = await first_token(ws)
        user_id, _ = await run_in_threadpool(authorize, ws, session_id, token)
        teacher = False
        try:
            await run_in_threadpool(authorize, ws, session_id, token, teacher=True)
            teacher = True
        except APIError as error:
            if error.status_code not in {403, 404}:
                raise
        subscription = ai.events.subscribe(session_id, user_id, teacher=teacher)
        tasks = [
            asyncio.create_task(events_to_socket(ws, session_id, token, subscription)),
            asyncio.create_task(socket_controls(ws)),
            asyncio.create_task(subscription.stale.wait()),
        ]
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
        await ws.close(1013)
    except WebSocketDisconnect:
        pass
    except TimeoutError:
        await ws.close(4408)
    except APIError as error:
        await error_close(ws, session_id, error)
    finally:
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if subscription is not None:
            ai.events.unsubscribe(session_id, subscription)


def offset(ws, session_id):
    with ws.app.state.session_factory() as db:
        cursor = db.get(AudioCursor, session_id)
        return cursor.next_sample * 1000 // 24000 if cursor else 0


def reserve(ws, session_id, token, samples):
    with ws.app.state.session_factory.begin() as db:
        _, lecture = authorize_session(
            ws, db, session_id, token, teacher=True, audio=True, lock=True
        )
        return lecture, claim_window(db, session_id, samples)


def persist(ws, ai, session_id, token, seq, start, end, result):
    with ws.app.state.session_factory.begin() as db:
        _, lecture = authorize_session(
            ws, db, session_id, token, teacher=True, audio=True, lock=True
        )
        row, created = ingest_final_segment(
            db, ai.retrieval, lecture, seq, start, end, result, index=False
        )
        return TranscriptRead.model_validate(row).model_dump(mode="json"), created


def update_checkpoints(ws, ai, lecture, token, seq):
    with ws.app.state.session_factory.begin() as db:
        retry_unindexed(db, ai.retrieval, lecture)
    with ws.app.state.session_factory.begin() as db:

        def ensure_live():
            authorize_session(ws, db, lecture.id, token, teacher=True, audio=True, lock=True)

        return [
            Event(
                type=key,
                session_id=lecture.id,
                data=CheckpointRead.model_validate(row).model_dump(mode="json"),
            )
            for key, row in ai.detector.observe(db, lecture, seq, before_write=ensure_live)
        ]


async def audio_window(ws, ai, session_id, token, pcm):
    lecture, (seq, start, end) = await run_in_threadpool(
        reserve, ws, session_id, token, len(pcm) // 2
    )
    if len(pcm) < MIN_BYTES:
        return
    partial = ""

    async def on_delta(delta: str):
        nonlocal partial
        await run_in_threadpool(authorize, ws, session_id, token, teacher=True, audio=True)
        partial = (partial + delta)[:8000]
        await ai.events.publish_session(
            Event(
                type="transcript.partial",
                session_id=session_id,
                data={"seq": seq, "text": partial, "start_ms": start},
            )
        )

    result = await ai.provider.transcribe(pcm, on_delta)
    if not result.text.strip():
        return
    payload, created = await run_in_threadpool(
        persist, ws, ai, session_id, token, seq, start, end, result
    )
    if created:
        await ai.events.publish_session(
            Event(type="transcript.final", session_id=session_id, data=payload)
        )
        try:
            checkpoint_events = await run_in_threadpool(
                update_checkpoints, ws, ai, lecture, token, seq
            )
        except APIError:
            logger.warning("Automatic checkpoint generation failed")
        else:
            for event in checkpoint_events:
                await ai.events.publish_session(event)


@router.websocket("/ws/sessions/{session_id}/audio")
async def audio(ws: WebSocket, session_id: UUID):
    await ws.accept()
    ai = get_ai(ws)
    claimed = False
    try:
        token = await first_token(ws)
        await run_in_threadpool(authorize, ws, session_id, token, teacher=True, audio=True)
        if session_id in ai.events.producers:
            raise APIError(409, "conflict", "The lecture already has an audio producer.")
        ai.events.producers.add(session_id)
        claimed = True
        start = read_control(await asyncio.wait_for(receive(ws), timeout=5))
        if any(
            type(start.get(key)) is not type(value) or start[key] != value
            for key, value in {
                "type": "audio.start",
                "format": "pcm_s16le",
                "sample_rate": 24000,
                "channels": 1,
            }.items()
        ):
            raise APIError(422, "invalid_input", "Expected PCM16 little-endian, mono, 24000 Hz.")
        await ws.send_json(
            {"type": "audio.started", "offset_ms": await run_in_threadpool(offset, ws, session_id)}
        )
        buffer = bytearray()
        while True:
            message = await asyncio.wait_for(receive(ws), timeout=15)
            data = message.get("bytes")
            if data is None:
                if read_control(message).get("type") != "audio.stop":
                    raise APIError(422, "invalid_input", "Expected an audio frame or audio.stop.")
                if buffer:
                    await audio_window(ws, ai, session_id, token, bytes(buffer))
                await ws.close(1000)
                return
            if len(data) > MAX_FRAME:
                raise APIError(413, "invalid_input", "Audio frame exceeds the size limit.")
            if not data or len(data) % 2:
                raise APIError(
                    422, "invalid_input", "Audio frames must contain complete PCM16 samples."
                )
            buffer.extend(data)
            if len(buffer) >= WINDOW_BYTES:
                await audio_window(ws, ai, session_id, token, bytes(buffer[:WINDOW_BYTES]))
                del buffer[:WINDOW_BYTES]
    except WebSocketDisconnect:
        pass
    except TimeoutError:
        await ws.close(4408)
    except APIError as error:
        await error_close(ws, session_id, error)
    finally:
        if claimed:
            ai.events.producers.discard(session_id)
            ai.detector.pending.pop(session_id, None)
