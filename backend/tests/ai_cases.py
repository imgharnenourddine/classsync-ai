"""AI model proposals are loaded only in this suite; run it separately from Alembic's bootstrap checks."""

from dataclasses import replace
from io import BytesIO
from secrets import token_urlsafe
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from sqlalchemy import func, select

from app.agents.boundaries import Lecture, Resource, ValidatedAnswer
from app.agents.provider import AskDecision, ConceptDecision, Transcription, upstream_error
from app.checkpoints.models import Checkpoint
from app.checkpoints.service import checkpoint_at
from app.core.database import Base, make_engine
from app.core.errors import APIError
from app.main import create_app
from app.qa.models import Question
from app.rag.models import SourceChunk
from app.rag.service import extract_pdf, resolve_citation
from app.transcription.models import TranscriptChunk
from app.transcription.service import ingest_final_segment
from app.websocket.dispatcher import Dispatcher, Event


class SyntheticProvider:
    """Deterministic and test-only."""

    calls = 0
    invalid_cite = False
    fail = False
    invalid_dimensions = False

    def embed(self, items):
        if self.invalid_dimensions:
            return [[1.0] for _ in items]
        return [[1.0, *([0.0] * 1535)] for _ in items]

    def ask(self, question, lookup):
        self.calls += 1
        if self.fail:
            raise upstream_error()
        sources = lookup("search_context", question)
        if "VLAN" not in question:
            return AskDecision(answer="", source_ids=[], concept="")
        ids = [row["source_id"] for row in sources if "VLAN" in row["excerpt"]]
        return AskDecision(
            answer="Un VLAN sépare les domaines de diffusion.",
            source_ids=[str(uuid4())] if self.invalid_cite else ids,
            concept="VLAN",
        )

    def concept(self, transcript):
        concept = "DNS" if "DNS" in transcript else "VLAN"
        return ConceptDecision(concept=concept, summary=f"Cours de {concept}")

    async def transcribe(self, pcm, on_delta):
        await on_delta("Le VLAN")
        return Transcription("Le VLAN isole les domaines de diffusion.", "fr")


def pdf_document():
    writer = PdfWriter()
    page = writer.add_blank_page(width=540, height=720)
    page[NameObject("/Resources")] = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject(
                {
                    NameObject("/F1"): DictionaryObject(
                        {
                            NameObject("/Type"): NameObject("/Font"),
                            NameObject("/Subtype"): NameObject("/Type1"),
                            NameObject("/BaseFont"): NameObject("/Helvetica"),
                        }
                    )
                }
            ),
        }
    )
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 40 300 Td (VLAN uses trunks. DNS resolves names.) Tj ET")
    page.replace_contents(stream)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


class SyntheticBusiness:
    """Only the test owns these users, resources, and memberships."""

    def __init__(self):
        self.class_id = uuid4()
        self.outside_class = uuid4()
        self.current = Lecture(uuid4(), self.class_id, live=True, consent=True)
        self.other = Lecture(uuid4(), self.outside_class, live=True, consent=True)
        self.material = Resource(uuid4(), self.class_id, 1, "application/pdf")
        self.members = set()
        self.owner = None
        self.stranger = None
        self.status = None
        self.pdf = pdf_document()
        self.signals = []

    def lecture(self, db, session_id, user, *, teacher=False, lock=False):
        lecture = {self.current.id: self.current, self.other.id: self.other}.get(session_id)
        if not lecture:
            raise APIError(404, "not_found", "Lecture unavailable")
        self.require_class(db, lecture.class_id, user, teacher=teacher)
        return lecture

    def require_class(self, db, class_id, user, *, teacher=False):
        if (
            class_id == self.class_id
            and user.id in self.members
            and not teacher
            or class_id == self.class_id
            and user.id == self.owner
            or class_id == self.outside_class
            and user.id == self.stranger
            and not teacher
        ):
            return
        raise APIError(403, "forbidden", "No classroom access")

    def resource(self, db, resource_id, user):
        if resource_id != self.material.id:
            raise APIError(404, "not_found", "Resource unavailable")
        self.require_class(db, self.class_id, user, teacher=True)
        return self.material

    def open_pdf(self, db, resource):
        return BytesIO(self.pdf)

    def set_resource_status(self, db, resource, status):
        self.status = status

    def validated_answer(self, db, answer_id):
        return ValidatedAnswer(
            answer_id, self.class_id, self.current.id, "VLAN validated by teacher.", 1
        )

    def record_signal(self, db, class_id, session_id, student_id, concept, evidence_id, kind):
        self.signals.append((student_id, evidence_id, concept))

    def remove_question(self, db, question_id, student_id):
        self.signals = [item for item in self.signals if item[:2] != (student_id, question_id)]


@pytest.fixture(scope="session")
def ai_tables(test_schema_url):
    engine = make_engine(test_schema_url)
    Base.metadata.create_all(engine)
    engine.dispose()


def register(client, role):
    email = f"{uuid4().hex}@example.com"
    password = token_urlsafe(24)
    user = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "role": role,
            "display_name": "Synthetic",
        },
    )
    assert user.status_code == 201, user.text
    token = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert token.status_code == 200
    return user.json()["id"], token.json()["access_token"]


@pytest.fixture
def scenario(settings, ai_tables):
    from uuid import UUID

    business = SyntheticBusiness()
    provider = SyntheticProvider()
    app = create_app(
        settings.model_copy(update={"demo_mode": True}),
        provider=provider,
        business_adapter=business,
        start_workers=False,
    )
    ai = app.state.ai
    with TestClient(app) as client:
        teacher, teacher_token = register(client, "teacher")
        student, student_token = register(client, "student")
        peer, peer_token = register(client, "student")
        stranger, stranger_token = register(client, "student")
        business.owner = UUID(teacher)
        business.members = {UUID(student), UUID(peer)}
        business.stranger = UUID(stranger)
        yield client, ai, teacher_token, student_token, peer_token, stranger_token


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def auth(ws, token):
    ws.send_json({"type": "auth", "token": token})


def start_audio(ws):
    ws.send_json(
        {"type": "audio.start", "format": "pcm_s16le", "sample_rate": 24000, "channels": 1}
    )
    return ws.receive_json()


def audio_test_frame(ws):
    ws.send_bytes(b"\x00\x00" * 2400)
    ws.send_json({"type": "audio.stop"})
    assert ws.receive() == {"type": "websocket.close", "code": 1000, "reason": ""}


def test_audio_transport_reconnect_and_correct(scenario):
    client, ai, teacher, student, peer, stranger = scenario
    session = ai.business.current.id
    path = f"/ws/sessions/{session}"
    with client.websocket_connect(path) as first, client.websocket_connect(path) as second:
        auth(first, student)
        auth(second, peer)
        # Ensure both subscriptions completed before sending lecture events.
        for ws in (first, second):
            ws.send_json({"type": "ping"})
            assert ws.receive_json() == {"type": "pong"}
        with client.websocket_connect(path + "/audio") as audio:
            auth(audio, teacher)
            assert start_audio(audio)["offset_ms"] == 0
            audio_test_frame(audio)
        events = []
        for ws in (first, second):
            assert ws.receive_json()["type"] == "transcript.partial"
            events.append(ws.receive_json())
        assert events[0] == events[1]
        assert events[0]["type"] == "transcript.final"
    with client.websocket_connect(path + "/audio") as audio:
        auth(audio, teacher)
        assert start_audio(audio)["offset_ms"] == 100
        audio_test_frame(audio)
    response = client.get(f"/api/v1/sessions/{session}/transcript", headers=headers(student))
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [(item["seq"], item["start_ms"], item["end_ms"]) for item in items] == [
        (0, 0, 100),
        (1, 100, 200),
    ]
    assert all(item["language"] == "fr" for item in items)
    assert (
        client.get(
            f"/api/v1/sessions/{session}/transcript?after_seq=0", headers=headers(student)
        ).json()["total"]
        == 1
    )
    assert (
        client.get(f"/api/v1/sessions/{session}/transcript", headers=headers(stranger)).status_code
        == 403
    )
    with client.app.state.session_factory() as db:
        previous = db.scalar(
            select(SourceChunk).where(
                SourceChunk.transcript_id == TranscriptChunk.id,
                TranscriptChunk.seq == 0,
                TranscriptChunk.session_id == session,
            )
        )
        source_id = previous.id
    api = f"/api/v1/transcript/{items[0]['id']}"
    assert (
        client.patch(api, json={"text": "Un VLAN corrigé."}, headers=headers(student)).status_code
        == 403
    )
    revised = client.patch(api, json={"text": "Un VLAN corrigé."}, headers=headers(teacher))
    assert revised.status_code == 200, revised.text
    assert revised.json()["version"] == 2
    assert client.get(f"/api/v1/sources/{source_id}", headers=headers(student)).status_code == 404
    assert client.delete(api, headers=headers(teacher)).status_code == 204


def test_audio_denies_invalid_controls_and_duplicate(scenario):
    client, ai, teacher, student, _, stranger = scenario
    path = f"/ws/sessions/{ai.business.current.id}"
    with client.websocket_connect(path) as subscriber:
        auth(subscriber, stranger)
        assert subscriber.receive_json()["type"] == "error"
    with client.websocket_connect(path + "/audio") as audio:
        auth(audio, student)
        assert audio.receive_json()["data"]["code"] == "forbidden"
    with client.websocket_connect(path + "/audio") as audio:
        auth(audio, teacher)
        audio.send_json({"type": "audio.start", "format": "mp3"})
        assert audio.receive_json()["data"]["code"] == "invalid_input"
    with client.websocket_connect(path + "/audio") as first:
        auth(first, teacher)
        assert start_audio(first)["type"] == "audio.started"
        with client.websocket_connect(path + "/audio") as second:
            auth(second, teacher)
            assert second.receive_json()["data"]["code"] == "conflict"
        first.send_json({"type": "audio.stop"})
        assert first.receive()["code"] == 1000
    ai.business.current = replace(ai.business.current, live=False)
    with client.websocket_connect(path + "/audio") as audio:
        auth(audio, teacher)
        assert audio.receive_json()["data"]["code"] == "forbidden"


def test_pdf_rag_qa_isolation_retry_and_source(scenario):
    client, ai, teacher, student, peer, stranger = scenario
    lecture = ai.business.current
    assert extract_pdf(pdf_document())[0] == (1, "VLAN uses trunks. DNS resolves names.")
    endpoint = f"/api/v1/resources/{ai.business.material.id}/reindex"
    assert client.post(endpoint, headers=headers(student)).status_code == 403
    ai.business.pdf = b"malformed"
    assert client.post(endpoint, headers=headers(teacher)).status_code == 422
    assert ai.business.status == "failed"
    ai.business.pdf = pdf_document()
    assert client.post(endpoint, headers=headers(teacher)).status_code == 200
    assert client.post(endpoint, headers=headers(teacher)).status_code == 200
    with client.app.state.session_factory.begin() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(SourceChunk)
                .where(SourceChunk.class_id == lecture.class_id)
            )
            == 1
        )
        ingest_final_segment(
            db, ai.retrieval, lecture, 0, 0, 3000, Transcription("VLAN sépare le broadcast.", "fr")
        )
        _, created = ingest_final_segment(
            db, ai.retrieval, lecture, 0, 0, 3000, Transcription("Duplicate", "en")
        )
        assert not created
        ai.retrieval.ingest_validated_answer(db, uuid4())
        ai.retrieval.ingest_validated_answer(db, uuid4())
        assert (
            ai.retrieval.search_context(db, ai.business.outside_class, ai.business.other.id, "VLAN")
            == []
        )
        results = ai.retrieval.search_context(db, lecture.class_id, lecture.id, "DNS", limit=1)
        assert results[0].page == 1
    path = f"/api/v1/sessions/{lecture.id}/ask"
    input_data = {"question": "Pourquoi utiliser un VLAN ?", "client_request_id": "demo-1"}
    answer = client.post(path, json=input_data, headers=headers(student))
    assert answer.status_code == 200, answer.text
    assert answer.json()["status"] == "answered"
    assert {"transcript", "resource", "validated_answer"} <= {
        item["source_type"] for item in answer.json()["answer"]["citations"]
    }
    assert client.post(path, json=input_data, headers=headers(student)).json() == answer.json()
    assert ai.provider.calls == 1 and len(ai.business.signals) == 1
    assert (
        client.post(
            path, json={**input_data, "question": "Conflict"}, headers=headers(student)
        ).status_code
        == 409
    )
    assert client.post(path, json=input_data, headers=headers(stranger)).status_code == 403
    question_path = f"/api/v1/questions/{answer.json()['question_id']}"
    assert client.get(question_path, headers=headers(peer)).status_code == 404
    assert client.get(question_path, headers=headers(student)).status_code == 200
    citation = next(
        item for item in answer.json()["answer"]["citations"] if item["source_type"] == "resource"
    )
    rewind = f"/api/v1/sources/{citation['source_id']}"
    assert client.get(rewind, headers=headers(student)).json()["audio_available"] is False
    assert client.get(rewind, headers=headers(stranger)).status_code == 404
    with client.app.state.session_factory.begin() as db:
        ai.retrieval.remove_resource(db, ai.business.material.id)
    assert client.get(rewind, headers=headers(student)).status_code == 404
    assert (
        client.get(question_path, headers=headers(student)).json()["status"]
        == "insufficient_sources"
    )
    assert client.delete(question_path, headers=headers(student)).status_code == 204


def test_qa_rejects_nonretrieved_citations_and_handles_provider_failure(scenario):
    client, ai, teacher, student, _, _ = scenario
    session = ai.business.current.id
    assert (
        client.post(
            f"/api/v1/resources/{ai.business.material.id}/reindex", headers=headers(teacher)
        ).status_code
        == 200
    )
    path = f"/api/v1/sessions/{session}/ask"
    ai.provider.invalid_cite = True
    body = {"question": "Explique VLAN", "client_request_id": "forged"}
    result = client.post(path, json=body, headers=headers(student)).json()
    assert result["status"] == "insufficient_sources"
    assert result["can_escalate"] and result["answer"]["citations"] == []
    ai.provider.fail = True
    result = client.post(
        path, json={**body, "client_request_id": "upstream"}, headers=headers(student)
    )
    assert result.status_code == 502
    with client.app.state.session_factory() as db:
        assert (
            db.scalar(
                select(Question).where(
                    Question.session_id == session, Question.client_request_id == "upstream"
                )
            )
            is None
        )


def test_checkpoint_detection_transition_finalize_and_crud(scenario):
    client, ai, teacher, student, _, _ = scenario
    lecture = ai.business.current
    with client.app.state.session_factory.begin() as db:
        for seq in range(12):
            concept = "VLAN" if seq < 6 else "DNS"
            ingest_final_segment(
                db, ai.retrieval, lecture, seq, seq * 3000, (seq + 1) * 3000, Transcription(concept)
            )
            ai.detector.observe(db, lecture, seq)
        rows = db.scalars(
            select(Checkpoint)
            .where(Checkpoint.session_id == lecture.id)
            .order_by(Checkpoint.start_ms)
        ).all()
        assert [item.concept for item in rows] == ["VLAN", "DNS"]
        assert rows[1].start_ms == 18000
        assert rows[0].status == "final" and rows[1].status == "draft"
        assert rows[0].source_chunk_ids and checkpoint_at(db, lecture.id, 3000).concept == "VLAN"
        ai.detector.finalize(db, lecture.id)
        row = rows[1].id
    path = f"/api/v1/checkpoints/{row}"
    body = {"summary": "DNS maps names to records"}
    assert client.patch(path, headers=headers(student), json=body).status_code == 403
    assert client.patch(path, headers=headers(teacher), json=body).json()["status"] == "final"
    assert client.delete(path, headers=headers(teacher)).status_code == 204


def test_embedding_failure_preserves_final_and_later_recovers(scenario):
    client, ai, _, _, _, _ = scenario
    lecture = ai.business.current
    with client.app.state.session_factory.begin() as db:
        ai.provider.invalid_dimensions = True
        row, created = ingest_final_segment(
            db, ai.retrieval, lecture, 0, 0, 3000, Transcription("VLAN.")
        )
        assert created and row.id
        first = row.id
        assert not db.scalar(select(SourceChunk).where(SourceChunk.transcript_id == first))
        ai.provider.invalid_dimensions = False
        ingest_final_segment(db, ai.retrieval, lecture, 1, 3000, 6000, Transcription("DNS."))
        source = db.scalar(select(SourceChunk).where(SourceChunk.transcript_id == first))
        assert resolve_citation(db, lecture.class_id, source.id).start_ms == 0


def test_dispatcher_filters_private_events():
    import asyncio

    async def exercise():
        dispatcher = Dispatcher()
        session, student, other = uuid4(), uuid4(), uuid4()
        first = dispatcher.subscribe(session, student)
        second = dispatcher.subscribe(session, other)
        event = Event(type="question.answered", session_id=session, data={"status": "answered"})
        with pytest.raises(ValueError):
            await dispatcher.publish_session(event)
        await dispatcher.publish_user(student, event)
        assert first.queue.get_nowait()[1] == event
        assert second.queue.empty()
        teacher = dispatcher.subscribe(session, uuid4(), teacher=True)
        report = Event(type="report.ready", session_id=session, data={"report_id": str(uuid4())})
        await dispatcher.publish_teacher(report)
        assert teacher.queue.get_nowait()[1] == report
        assert first.queue.empty() and second.queue.empty()
        with pytest.raises(ValueError):
            await dispatcher.publish_session(
                Event(type="session.started", session_id=session, data={"question": "private"})
            )

    asyncio.run(exercise())


def test_websocket_revocation_and_expired_credentials(scenario):
    from datetime import UTC, datetime, timedelta

    import jwt

    client, ai, _, student, _, _ = scenario
    session_id = ai.business.current.id
    path = f"/ws/sessions/{session_id}"
    settings = client.app.state.settings
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": str(next(iter(ai.business.members))),
            "iss": "classsync-ai",
            "aud": "classsync-api",
            "iat": now - timedelta(minutes=2),
            "exp": now - timedelta(minutes=1),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    with client.websocket_connect(path) as ws:
        auth(ws, expired)
        assert ws.receive_json()["data"]["code"] == "unauthorized"
        assert ws.receive()["code"] == 4401
    with client.websocket_connect(path) as ws:
        auth(ws, student)
        ws.send_json({"type": "ping"})
        assert ws.receive_json()["type"] == "pong"
        ai.business.members.clear()
        client.portal.call(
            ai.events.publish_session,
            Event(
                type="session.ended",
                session_id=session_id,
                data={"status": "completed"},
            ),
        )
        assert ws.receive_json()["data"]["code"] == "forbidden"
        assert ws.receive()["code"] == 4403


def test_live_openai_adapter():
    import asyncio
    import os

    from app.agents.provider import OpenAIProvider

    if os.getenv("CLASSSYNC_LIVE_OPENAI") != "1":
        pytest.skip("Paid provider verification is opt-in")
    names = ("OPENAI_API_KEY", "OPENAI_CHAT_MODEL", "OPENAI_TRANSCRIPTION_MODEL")
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        pytest.fail("Missing required environment variable names: " + ", ".join(missing))
    provider = OpenAIProvider(
        api_key=os.environ[names[0]],
        chat_model=os.environ[names[1]],
        transcription_model=os.environ[names[2]],
        embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
    )

    async def discard(_):
        pass

    async def audio():
        try:
            return await provider.transcribe(bytes(48000), discard)
        finally:
            await provider.async_client.close()

    try:
        assert len(provider.embed(["Synthetic VLAN context"])[0]) == 1536
        assert provider.concept("A VLAN separates a broadcast domain.").concept
        assert isinstance(asyncio.run(audio()).text, str)
        source_id = str(uuid4())
        tool_calls = []

        def lookup(name, value):
            tool_calls.append((name, value))
            if name in {"search_context", "search_resources"} or (
                name == "get_source" and value == source_id
            ):
                return [
                    {
                        "source_id": source_id,
                        "source_type": "resource",
                        "excerpt": "Un VLAN sépare les domaines de diffusion Ethernet.",
                        "page": 1,
                    }
                ]
            return []

        answer = provider.ask("Que sépare un VLAN ?", lookup)
        assert tool_calls and tool_calls[0][0] == "search_context"
        assert answer.answer and answer.source_ids
        assert set(answer.source_ids) == {source_id}
    finally:
        provider.client.close()
