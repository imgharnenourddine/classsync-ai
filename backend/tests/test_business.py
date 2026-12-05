import json
import time
from pathlib import Path
from uuid import UUID, uuid4

import pytest
import yaml
from ai_cases import SyntheticProvider, auth, pdf_document, register, start_audio
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.agents.provider import Transcription
from app.analytics.service import record_signal
from app.core.jobs import dispatch_pending, pending_events, process_index_jobs
from app.learning_memory.service import record_evidence
from app.main import create_app
from app.rag.models import SourceChunk

ROOT = Path(__file__).resolve().parents[2]
SEED = json.loads((ROOT / "database" / "seeds" / "networking.json").read_text())


def check(response, status=200):
    assert response.status_code == status, response.text
    return response.json() if status != 204 else None


@pytest.fixture
def demo(settings, migrated_db, tmp_path):
    provider = SyntheticProvider()
    app = create_app(
        settings.model_copy(update={"demo_mode": True, "resource_storage_path": tmp_path}),
        provider=provider,
        start_workers=False,
    )
    with TestClient(app) as client:
        teacher, outsider_teacher, s1, s2, s3 = (
            register(client, role)
            for role in ("teacher", "teacher", "student", "student", "student")
        )

        def call(method, path, actor=teacher, **kwargs):
            return client.request(
                method, "/api/v1" + path, headers={"Authorization": f"Bearer {actor[1]}"}, **kwargs
            )

        first = check(call("POST", "/classes", json={"name": SEED["classroom"]}), 201)
        outside = check(
            call("POST", "/classes", outsider_teacher, json={"name": "Réseaux hors groupe"}), 201
        )
        for student in (s1, s2):
            check(call("POST", "/classes/join", student, json={"join_code": first["join_code"]}))
        check(call("POST", "/classes/join", s3, json={"join_code": outside["join_code"]}))
        yield client, call, first, outside, (teacher, outsider_teacher, s1, s2, s3)


def draft(call, class_id, title=SEED["lecture"]):
    return check(call("POST", f"/classes/{class_id}/sessions", json={"title": title}), 201)


def start(call, session_id):
    return check(call("POST", f"/sessions/{session_id}/start", json={"consent_confirmed": True}))


def test_classroom_enrollment_and_account_lifecycle(demo):
    _, call, classroom, other, (teacher, foreign, student, _, stranger) = demo
    class_id = classroom["id"]
    student_view = check(call("GET", f"/classes/{class_id}", student))
    assert student_view["join_code"] is None
    assert check(call("GET", "/classes", student))["items"] == [student_view]
    assert call("GET", f"/classes/{class_id}", stranger).status_code == 403
    assert call("PATCH", f"/classes/{class_id}", foreign, json={"name": "No"}).status_code == 403
    assert call("POST", "/classes", student, json={"name": "No"}).status_code == 403
    assert (
        call("POST", "/classes/join", student, json={"join_code": "invalid-code"}).status_code
        == 404
    )
    assert classroom["join_code"] != other["join_code"]
    changed = check(call("PATCH", f"/classes/{class_id}", json={"name": "Réseaux et protocoles"}))
    assert changed["name"] == "Réseaux et protocoles"
    a = check(call("POST", "/classes/join", student, json={"join_code": classroom["join_code"]}))
    b = check(call("POST", "/classes/join", student, json={"join_code": classroom["join_code"]}))
    assert a == b
    assert check(call("GET", f"/classes/{class_id}/enrollments"))["total"] == 2
    assert call("GET", f"/classes/{class_id}/enrollments", student).status_code == 403
    assert call("DELETE", f"/classes/{class_id}/enrollments/{a['id']}", stranger).status_code == 403
    check(call("DELETE", f"/classes/{class_id}/enrollments/{a['id']}", student), 204)
    check(call("POST", "/classes/join", student, json={"join_code": classroom["join_code"]}))
    check(call("DELETE", f"/classes/{class_id}/enrollments/{a['id']}"), 204)
    assert (
        call(
            "POST", "/classes/join", student, json={"join_code": classroom["join_code"]}
        ).status_code
        == 403
    )
    assert call("GET", f"/classes/{class_id}", student).status_code == 403
    assert call("PATCH", "/users/me", student, json={"role": "teacher"}).status_code == 422
    assert (
        check(call("PATCH", "/users/me", student, json={"display_name": "Private name"}))[
            "display_name"
        ]
        == "Private name"
    )
    assert call("DELETE", "/users/me", teacher).status_code == 409
    check(call("DELETE", "/users/me", student), 204)
    assert call("GET", "/users/me", student).status_code == 401
    check(call("DELETE", f"/classes/{class_id}"), 204)
    assert check(call("GET", f"/classes/{class_id}"))["archived_at"]
    assert (
        call(
            "POST", "/classes/join", stranger, json={"join_code": classroom["join_code"]}
        ).status_code
        == 404
    )


def test_lecture_lifecycle_and_history(demo):
    _, call, classroom, _, (_, _, s1, _, s3) = demo
    class_id = classroom["id"]
    lecture = draft(call, class_id)
    id = lecture["id"]
    second = draft(call, class_id, "Second lecture")["id"]
    assert lecture["status"] == "draft"
    assert check(call("PATCH", f"/sessions/{id}", json={"title": "Updated"}))["title"] == "Updated"
    assert call("PATCH", f"/sessions/{id}", json={"status": "live"}).status_code == 422
    assert call("POST", f"/sessions/{id}/stop").status_code == 409
    assert (
        call("POST", f"/sessions/{id}/start", s1, json={"consent_confirmed": True}).status_code
        == 403
    )
    assert (
        call("POST", f"/sessions/{id}/start", json={"consent_confirmed": False}).status_code == 422
    )
    live = start(call, id)
    assert live["status"] == "live" and live["consent_recorded_at"] and not live["audio_retained"]
    assert start(call, id)["started_at"] == live["started_at"]
    assert (
        call("POST", f"/sessions/{second}/start", json={"consent_confirmed": True}).status_code
        == 409
    )
    assert call("DELETE", f"/classes/{class_id}").status_code == 409
    assert call("GET", f"/sessions/{id}", s3).status_code == 403
    done = check(call("POST", f"/sessions/{id}/stop"))
    assert done["status"] == "completed" and done["ended_at"]
    assert check(call("POST", f"/sessions/{id}/stop"))["ended_at"] == done["ended_at"]
    assert (
        call("POST", f"/sessions/{id}/start", json={"consent_confirmed": True}).status_code == 409
    )
    check(call("DELETE", f"/sessions/{id}"), 204)
    assert check(call("GET", f"/sessions/{id}", s1))["status"] == "completed"
    assert check(call("GET", f"/classes/{class_id}/sessions", s1))["total"] == 2


def test_upload_download_and_index_cleanup(demo):
    client, call, classroom, _, (_, _, s1, _, stranger) = demo
    endpoint = f"/classes/{classroom['id']}/resources"

    def upload(filename, content, media, **kwargs):
        return call(
            "POST",
            endpoint,
            files={"file": (filename, content, media)},
            data={"title": "VLAN"},
            **kwargs,
        )

    assert upload("bad.pdf", b"not a PDF", "application/pdf").status_code == 422
    assert upload("bad.txt", b"bad", "text/plain").status_code == 422
    assert (
        upload("large.pdf", b"%PDF-" + bytes(5 * 1024 * 1024), "application/pdf").status_code == 413
    )
    assert upload("test.pdf", pdf_document(), "application/pdf", actor=s1).status_code == 403
    row = check(upload("../../lecture.pdf", pdf_document(), "application/pdf"), 201)
    path = f"/resources/{row['id']}"
    assert row["status"] == "pending" and row["filename"] == "lecture.pdf"
    assert "storage_key" not in row
    assert call("GET", path + "/download", stranger).status_code == 403
    download = call("GET", path + "/download", s1)
    assert download.status_code == 200 and download.content.startswith(b"%PDF")
    assert "attachment" in download.headers["content-disposition"]
    assert process_index_jobs(client.app)
    assert check(call("GET", path, s1))["status"] == "ready"
    assert check(call("PATCH", path, json={"title": "Réseaux"}))["title"] == "Réseaux"
    with client.app.state.session_factory() as db:
        source = db.scalar(select(SourceChunk).where(SourceChunk.resource_id == UUID(row["id"])))
        source_id = source.id
    assert check(call("GET", f"/sources/{source_id}", s1))["page"] == 1
    check(call("DELETE", path), 204)
    assert call("GET", f"/sources/{source_id}", s1).status_code == 404
    assert call("GET", path + "/download", s1).status_code == 404


def test_networking_demo_q_and_a_escalation_learning_and_reports(demo):
    client, call, classroom, _, (teacher, outsider_teacher, s1, s2, s3) = demo
    class_id = classroom["id"]
    session_id = draft(call, class_id)["id"]
    app = client.app
    upload = check(
        call(
            "POST",
            f"/classes/{class_id}/resources",
            files={"file": ("synthetic.pdf", pdf_document(), "application/pdf")},
            data={"title": "VLAN et DNS"},
        ),
        201,
    )
    assert upload["status"] == "pending"
    assert process_index_jobs(app)
    assert check(call("GET", f"/resources/{upload['id']}", s1))["status"] == "ready"

    start(call, session_id)
    uid = UUID(session_id)
    path = f"/ws/sessions/{session_id}"
    with client.websocket_connect(path) as first, client.websocket_connect(path) as second:
        for socket, student in ((first, s1), (second, s2)):
            auth(socket, student[1])
            socket.send_json({"type": "ping"})
            assert socket.receive_json() == {"type": "pong"}
        with client.websocket_connect(path + "/audio") as audio:
            auth(audio, teacher[1])
            assert start_audio(audio) == {"type": "audio.started", "offset_ms": 0}
            for _ in range(3):
                for _ in range(5):
                    audio.send_bytes(bytes(28800))
            audio.send_json({"type": "audio.stop"})
            assert audio.receive()["code"] == 1000
        events = []
        for socket in (first, second):
            delivered = [socket.receive_json() for _ in range(7)]
            assert [item["type"] for item in delivered] == [
                "transcript.partial",
                "transcript.final",
                "transcript.partial",
                "transcript.final",
                "transcript.partial",
                "transcript.final",
                "checkpoint.created",
            ]
            assert [
                item["data"]["seq"] for item in delivered if item["type"] == "transcript.final"
            ] == [0, 1, 2]
            events.append(delivered)
            socket.send_json({"type": "unsupported-control"})
            assert socket.receive_json()["type"] == "error"
            assert socket.receive()["code"] == 4400
        assert events[0] == events[1]
    transcript = check(call("GET", f"/sessions/{session_id}/transcript", s1))
    assert transcript["total"] == 3
    assert [(item["start_ms"], item["end_ms"]) for item in transcript["items"]] == [
        (0, 3000),
        (3000, 6000),
        (6000, 9000),
    ]
    checkpoints = check(call("GET", f"/sessions/{session_id}/checkpoints", s1))
    assert checkpoints["total"] == 1 and checkpoints["items"][0]["generated_by"] == "automatic"
    marker_path = f"/sessions/{session_id}/breakpoints"
    assert (
        call(
            "POST", marker_path, s1, json={"timestamp_ms": 999999, "reason": "not_understood"}
        ).status_code
        == 422
    )
    marker = check(
        call(
            "POST",
            marker_path,
            s1,
            json={
                "timestamp_ms": 0,
                "reason": "not_understood",
                "checkpoint_id": checkpoints["items"][0]["id"],
                "note": SEED["private_note"],
            },
        ),
        201,
    )
    assert marker["checkpoint_id"] == checkpoints["items"][0]["id"]
    assert call("GET", f"/breakpoints/{marker['id']}", s2).status_code == 404
    assert call("GET", marker_path, teacher).json()["total"] == 0
    assert call("GET", f"/breakpoints/{marker['id']}", teacher).status_code == 404

    def ask(student, question, key):
        return check(
            call(
                "POST",
                f"/sessions/{session_id}/ask",
                student,
                json={
                    "question": question,
                    "client_request_id": key,
                },
            )
        )

    grounded = ask(s1, SEED["student_question"], "question-a")
    assert grounded["status"] == "answered" and grounded["answer"]["citations"]
    citations = grounded["answer"]["citations"]
    assert {"resource", "transcript"} <= {item["source_type"] for item in citations}
    citation = next(item for item in citations if item["source_type"] == "transcript")
    rewind = check(call("GET", f"/sources/{citation['source_id']}", s1))
    assert (rewind["excerpt"], rewind["start_ms"], rewind["end_ms"]) == (
        citation["excerpt"],
        citation["start_ms"],
        citation["end_ms"],
    )
    assert call("GET", f"/sources/{citation['source_id']}", s3).status_code == 404
    assert ask(s1, SEED["student_question"], "question-a") == grounded
    dashboard = f"/sessions/{session_id}/analytics"
    assert check(call("GET", dashboard))["groups"] == []
    assert ask(s2, "Comment fonctionne un VLAN ?", "question-b")["status"] == "answered"
    group = check(call("GET", dashboard))["groups"][0]
    assert (
        group["distinct_students"] == 2 and group["signal_count"] == 3 and group["examples"] == []
    )
    assert call("GET", dashboard, s1).status_code == 403
    assert call("GET", dashboard, outsider_teacher).status_code == 403

    unsupported = ask(s1, SEED["unsupported_question"], "private-unsourced")
    assert unsupported["status"] == "insufficient_sources"
    escalation_path = f"/questions/{unsupported['question_id']}/escalate"
    assert call("POST", escalation_path, s1, json={"consent": False}).status_code == 403
    assert call("POST", escalation_path, s2, json={"consent": True}).status_code == 404
    escalated = check(call("POST", escalation_path, s1, json={"consent": True}))
    detail = f"/escalations/{escalated['id']}"
    assert check(call("POST", escalation_path, s1, json={"consent": True}))["id"] == escalated["id"]
    assert call("GET", detail, outsider_teacher).status_code == 403
    assert call("GET", detail, s2).status_code == 404
    check(call("DELETE", detail, s1), 204)
    assert call("GET", detail).status_code == 404
    check(call("POST", escalation_path, s1, json={"consent": True}))
    answer = {"text": SEED["teacher_answer"]}
    assert call("POST", detail + "/answer", s1, json=answer).status_code == 404
    responded = check(call("POST", detail + "/answer", json=answer))
    assert responded["status"] == "resolved" and responded["index_status"] == "pending"
    app.state.ai.provider.invalid_dimensions = True
    assert process_index_jobs(app)
    assert check(call("GET", detail, s1))["index_status"] == "failed"
    app.state.ai.provider.invalid_dimensions = False
    check(call("POST", detail + "/answer", json=answer))
    assert process_index_jobs(app)
    assert check(call("GET", detail, s1))["index_status"] == "ready"
    assert any(
        item["source_type"] == "validated_answer"
        for item in ask(s2, "Quels VLAN seront utilisés ?", "question-tp")["answer"]["citations"]
    )
    assert call("DELETE", detail, s1).status_code == 409

    evidence_id = uuid4()
    with app.state.session_factory.begin() as db:
        for student, source_id in ((s1, evidence_id), (s2, uuid4())):
            args = dict(
                student_id=UUID(student[0]),
                class_id=UUID(class_id),
                session_id=uid,
                concept="VLAN",
                source_type="pdr",
                source_id=source_id,
                outcome="transfer_passed",
                summary="Synthetic assessment submitted by the Dev 3 interface.",
            )
            memory = record_evidence(db, **args)
            previous = memory.evidence_count
            assert record_evidence(db, **args).evidence_count == previous
        record_signal(
            db, UUID(class_id), uid, UUID(s1[0]), "DHCP", uuid4(), "pdr", min_group_size=2
        )
    assert len(check(call("GET", dashboard))["groups"]) == 1
    memory = check(call("GET", f"/classes/{class_id}/memory", s1))["items"][0]
    memory_path = f"/memory/{memory['id']}"
    assert memory["status"] == "demonstrated"
    assert call("GET", memory_path, s2).status_code == 404
    assert call("GET", memory_path, teacher).status_code == 404
    assert call("PATCH", memory_path, s1, json={"status": "demonstrated"}).status_code == 422
    assert check(call("PATCH", memory_path, s1, json={"note": "Revise"}))["note"] == "Revise"
    assert check(call("POST", f"/breakpoints/{marker['id']}/resolve", s1))["status"] == "resolved"

    # Drain older events so the teacher observes exactly this stop sequence.
    for _ in range(10):
        if not pending_events(app):
            break
        client.portal.call(dispatch_pending, app)
    assert not pending_events(app)
    with client.websocket_connect(path) as instructor:
        auth(instructor, teacher[1])
        instructor.send_json({"type": "ping"})
        assert instructor.receive_json() == {"type": "pong"}
        check(call("POST", f"/sessions/{session_id}/stop"))
        client.portal.call(dispatch_pending, app)
        assert [instructor.receive_json()["type"] for _ in range(3)] == [
            "checkpoint.updated",
            "session.ended",
            "report.ready",
        ]
        instructor.send_json({"type": "unsupported-control"})
        assert instructor.receive_json()["type"] == "error"
        assert instructor.receive()["code"] == 4400
    history = check(call("GET", f"/sessions/{session_id}/questions", s1))
    own_ids = {item["question_id"] for item in history["items"]}
    assert {grounded["question_id"], unsupported["question_id"]} <= own_ids
    outsider_history = call("GET", f"/sessions/{session_id}/questions", s3)
    assert outsider_history.status_code == 403
    assert check(call("GET", f"/memory/{memory['id']}", s1))["status"] == "demonstrated"
    assert check(call("GET", f"/checkpoints/{marker['checkpoint_id']}", s1))["status"] == "final"
    report_path = f"/sessions/{session_id}/report"
    report = check(call("GET", report_path))
    aggregate = report["aggregate_json"]
    assert aggregate["transcript_segments"] == 3 and aggregate["checkpoints"] == 1
    assert aggregate["escalations"]["resolved"] == 1
    assert aggregate["participating_students"] is None
    assert aggregate["pdr_outcomes"] == {"transfer_passed": 2}
    assert SEED["private_note"] not in str(aggregate) and "vendredi" not in str(aggregate)
    assert call("GET", report_path, s1).status_code == 403
    assert check(call("POST", report_path + "/generate"))["id"] == report["id"]
    assert check(call("GET", f"/sessions/{session_id}/transcript", s1))["total"] == 3
    check(call("DELETE", f"/checkpoints/{marker['checkpoint_id']}"), 204)
    assert check(call("GET", f"/breakpoints/{marker['id']}", s1))["checkpoint_id"] is None
    check(call("DELETE", f"/breakpoints/{marker['id']}", s1), 204)
    assert check(call("PATCH", memory_path, s1, json={"reset": True}))["evidence_count"] == 0
    check(call("DELETE", memory_path, s1), 204)
    check(call("DELETE", report_path), 204)
    assert call("GET", report_path).status_code == 404


def test_real_permissions_and_teacher_only_events(demo):
    client, call, classroom, _, (teacher, _, s1, s2, stranger) = demo
    session = draft(call, classroom["id"])["id"]
    start(call, session)
    path = f"/ws/sessions/{session}"
    with client.websocket_connect(path) as denied:
        denied.send_json({"type": "auth", "token": stranger[1]})
        assert denied.receive_json()["data"]["code"] == "forbidden"
        assert denied.receive()["code"] == 4403
    with client.websocket_connect(path) as instructor, client.websocket_connect(path) as student:
        for ws, actor in ((instructor, teacher), (student, s1)):
            ws.send_json({"type": "auth", "token": actor[1]})
            ws.send_json({"type": "ping"})
            assert ws.receive_json() == {"type": "pong"}
        ua = UUID(session)
        ca = UUID(classroom["id"])
        with client.app.state.session_factory.begin() as db:
            for actor in (s1, s2):
                record_signal(db, ca, ua, UUID(actor[0]), "VLAN", uuid4(), "pdr", min_group_size=2)
        client.portal.call(dispatch_pending, client.app)
        assert instructor.receive_json()["type"] == "session.started"
        assert instructor.receive_json()["type"] == "collective_difficulty.detected"
        assert student.receive_json()["type"] == "session.started"
        student.send_json({"type": "ping"})
        assert student.receive_json() == {"type": "pong"}
        enrollments = check(call("GET", f"/classes/{classroom['id']}/enrollments"))["items"]
        enrollment = next(row for row in enrollments if row["student_id"] == s1[0])
        check(call("DELETE", f"/classes/{classroom['id']}/enrollments/{enrollment['id']}"), 204)
        assert call("GET", f"/sessions/{session}", s1).status_code == 403
        check(call("POST", f"/sessions/{session}/stop"))
        client.portal.call(dispatch_pending, client.app)
        assert student.receive_json()["data"]["code"] == "forbidden"
        assert student.receive()["code"] == 4403
        assert instructor.receive_json()["type"] == "session.ended"
        assert instructor.receive_json()["type"] == "report.ready"
        instructor.send_json({"type": "unsupported-control"})
        assert instructor.receive_json()["data"]["code"] == "invalid_input"
        assert instructor.receive()["code"] == 4400


def test_background_indexing_and_contract(demo):
    client, call, classroom, _, (_, _, learner, _, _) = demo
    document = check(
        call(
            "POST",
            f"/classes/{classroom['id']}/resources",
            files={"file": ("synthetic.pdf", pdf_document(), "application/pdf")},
            data={"title": "Networking"},
        ),
        201,
    )
    assert document["status"] == "pending"
    working = create_app(client.app.state.settings, provider=SyntheticProvider())
    with TestClient(working) as running:
        for _ in range(30):
            result = check(
                running.get(
                    f"/api/v1/resources/{document['id']}",
                    headers={"Authorization": f"Bearer {learner[1]}"},
                )
            )
            if result["status"] == "ready":
                break
            time.sleep(0.1)
        assert result["status"] == "ready"
        static = yaml.safe_load((ROOT / "contracts" / "openapi.yaml").read_text())
        assert check(running.get("/openapi.json")) == static


def test_semantic_grouping_and_minimum_group_size(demo):
    client, call, classroom, _, (_, _, s1, s2, _) = demo
    id = draft(call, classroom["id"])["id"]
    start(call, id)

    class RelatedLabels(SyntheticProvider):
        def embed(self, items):
            return [([0.0, 1.0] if item == "DNS" else [1.0, 0.0]) + [0.0] * 1534 for item in items]

    provider = RelatedLabels()
    with client.app.state.session_factory.begin() as db:
        for name, student in (("VLAN", s1), ("Broadcast segmentation", s2), ("DNS", s2)):
            record_signal(
                db,
                UUID(classroom["id"]),
                UUID(id),
                UUID(student[0]),
                name,
                uuid4(),
                "pdr",
                provider=provider,
                min_group_size=2,
            )
    aggregate = check(call("GET", f"/sessions/{id}/analytics"))
    assert len(aggregate["groups"]) == 1
    assert aggregate["groups"][0]["concept_key"] == "vlan"
    assert aggregate["groups"][0]["distinct_students"] == 2

    from app.analytics.service import analytics

    with client.app.state.session_factory() as db:
        assert analytics(db, UUID(id), threshold=2, min_group_size=3).groups == []


def test_question_rate_limit_is_private_and_precedes_provider(demo):
    client, call, classroom, _, (_, _, s1, s2, _) = demo
    session = draft(call, classroom["id"])["id"]
    path = f"/sessions/{session}/ask"
    body = {"client_request_id": "rate", "question": "What is VLAN?"}
    for _ in range(12):
        client.app.state.ask_throttle.check(s1[0])
    response = call("POST", path, s1, json=body)
    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"
    assert response.json()["error"]["code"] == "rate_limit"
    assert client.app.state.ai.provider.calls == 0
    assert check(call("POST", path, s2, json=body))["status"] == "insufficient_sources"


def test_audio_writes_require_live_session_in_the_writing_transaction(demo):
    from types import SimpleNamespace

    from app.core.errors import APIError
    from app.websocket.router import persist, reserve

    client, call, classroom, _, (teacher, _, s1, _, _) = demo
    session = draft(call, classroom["id"])["id"]
    start(call, session)
    ws = SimpleNamespace(app=client.app)
    _, (seq, start_ms, end_ms) = reserve(ws, UUID(session), teacher[1], 24000)
    check(call("POST", f"/sessions/{session}/stop"))
    with pytest.raises(APIError, match="Audio capture requires") as error:
        persist(
            ws,
            client.app.state.ai,
            UUID(session),
            teacher[1],
            seq,
            start_ms,
            end_ms,
            Transcription("Late result."),
        )
    assert error.value.status_code == 403
    assert check(call("GET", f"/sessions/{session}/transcript", s1))["total"] == 0
    assert (
        check(call("GET", f"/sessions/{session}/report"))["aggregate_json"]["transcript_segments"]
        == 0
    )


def test_audio_rejects_noninteger_format_fields_and_oversized_frames(demo):
    client, call, classroom, _, (teacher, _, _, _, _) = demo
    session_id = draft(call, classroom["id"])["id"]
    start(call, session_id)
    path = f"/ws/sessions/{session_id}/audio"
    with client.websocket_connect(path) as audio:
        auth(audio, teacher[1])
        audio.send_json(
            {"type": "audio.start", "format": "pcm_s16le", "sample_rate": 24000, "channels": True}
        )
        assert audio.receive_json()["data"]["code"] == "invalid_input"
        assert audio.receive()["code"] == 4400
    with client.websocket_connect(path) as audio:
        auth(audio, teacher[1])
        assert start_audio(audio)["offset_ms"] == 0
        audio.send_bytes(bytes(32770))
        assert audio.receive_json()["data"]["code"] == "invalid_input"
        assert audio.receive()["code"] == 1009
    assert check(call("GET", f"/sessions/{session_id}/transcript"))["total"] == 0


def test_historical_transcript_keeps_class_scope_and_exact_dhcp_ranking(demo):
    from app.transcription.service import ingest_final_segment
    from app.users.models import User

    client, call, classroom, outside, (teacher, outside_teacher, student, _, outsider) = demo
    history = draft(call, classroom["id"])["id"]
    start(call, history)
    other = draft(
        lambda method, path, **kw: call(method, path, outside_teacher, **kw), outside["id"]
    )["id"]
    check(
        call("POST", f"/sessions/{other}/start", outside_teacher, json={"consent_confirmed": True})
    )
    ai = client.app.state.ai
    with client.app.state.session_factory.begin() as db:
        for session_id, owner, segment in (
            (history, teacher, "DHCP attribue une adresse."),
            (other, outside_teacher, "DHCP identifiant de cours privé."),
        ):
            actor = db.get(User, UUID(owner[0]))
            lecture = ai.business.lecture(db, UUID(session_id), actor, teacher=True)
            ingest_final_segment(db, ai.retrieval, lecture, 0, 0, 3000, Transcription(segment))
    check(call("POST", f"/sessions/{history}/stop"))
    current = draft(call, classroom["id"])["id"]
    start(call, current)
    with client.app.state.session_factory.begin() as db:
        actor = db.get(User, UUID(teacher[0]))
        lecture = ai.business.lecture(db, UUID(current), actor, teacher=True)
        ingest_final_segment(
            db, ai.retrieval, lecture, 0, 0, 3000, Transcription("DNS résout les noms.")
        )
        found = ai.retrieval.search_context(db, UUID(classroom["id"]), UUID(current), "DHCP")
        assert found[0].session_id == UUID(history)
        assert all(source.session_id != UUID(other) for source in found)
        source_id = found[0].source_id
    assert (
        check(call("GET", f"/sources/{source_id}", student))["excerpt"]
        == "DHCP attribue une adresse."
    )
    assert call("GET", f"/sources/{source_id}", outsider).status_code == 404


def test_checkpoint_classification_cannot_write_after_stop(demo):
    from types import SimpleNamespace

    from app.core.errors import APIError
    from app.transcription.service import ingest_final_segment
    from app.users.models import User
    from app.websocket.router import update_checkpoints

    client, call, classroom, _, (teacher, _, student, _, _) = demo
    session_id = draft(call, classroom["id"])["id"]
    start(call, session_id)
    ai = client.app.state.ai
    with client.app.state.session_factory.begin() as db:
        actor = db.get(User, UUID(teacher[0]))
        lecture = ai.business.lecture(db, UUID(session_id), actor, teacher=True)
        for seq in range(3):
            ingest_final_segment(
                db, ai.retrieval, lecture, seq, seq * 3000, (seq + 1) * 3000, Transcription("VLAN.")
            )
    check(call("POST", f"/sessions/{session_id}/stop"))
    with pytest.raises(APIError, match="Audio capture requires"):
        update_checkpoints(SimpleNamespace(app=client.app), ai, lecture, teacher[1], 2)
    assert check(call("GET", f"/sessions/{session_id}/checkpoints", student))["total"] == 0


def test_workspace_updates_follow_membership_and_keep_breakpoints_private(demo):
    client, call, classroom, _, (teacher, _, student, peer, outsider) = demo
    with client.websocket_connect("/ws/workspace") as member_feed:
        member_feed.send_json({"type": "auth", "token": student[1]})
        assert member_feed.receive_json() == {"type": "workspace.ready"}

        lecture = draft(call, classroom["id"])
        assert member_feed.receive_json() == {"type": "workspace.changed", "scopes": ["lectures"]}

        with client.websocket_connect("/ws/workspace") as peer_feed:
            peer_feed.send_json({"type": "auth", "token": peer[1]})
            assert peer_feed.receive_json() == {"type": "workspace.ready"}
            with client.websocket_connect("/ws/workspace") as outsider_feed:
                outsider_feed.send_json({"type": "auth", "token": outsider[1]})
                assert outsider_feed.receive_json() == {"type": "workspace.ready"}

                start(call, lecture["id"])
                assert member_feed.receive_json()["scopes"] == ["lectures"]
                assert peer_feed.receive_json()["scopes"] == ["lectures"]
                check(
                    call(
                        "POST",
                        f"/sessions/{lecture['id']}/breakpoints",
                        student,
                        json={"timestamp_ms": 0, "reason": "not_understood"},
                    ),
                    201,
                )
                assert member_feed.receive_json()["scopes"] == ["breakpoints"]
                for feed in (peer_feed, outsider_feed):
                    feed.send_json({"type": "ping"})
                    assert feed.receive_json() == {"type": "pong"}

                check(
                    call(
                        "POST",
                        f"/classes/{classroom['id']}/resources",
                        teacher,
                        files={"file": ("synthetic.pdf", pdf_document(), "application/pdf")},
                        data={"title": "Synthetic handout"},
                    ),
                    201,
                )
                assert member_feed.receive_json()["scopes"] == ["materials"]
                assert peer_feed.receive_json()["scopes"] == ["materials"]
                outsider_feed.send_json({"type": "ping"})
                assert outsider_feed.receive_json() == {"type": "pong"}


def test_completed_lecture_recap_is_grounded_and_class_scoped(demo, monkeypatch):
    from app.agents.provider import AskDecision

    client, call, classroom, _, (teacher, _, student, _, outsider) = demo
    lecture_id = draft(call, classroom["id"])["id"]
    path = f"/sessions/{lecture_id}"
    assert call("POST", f"{path}/recap", student).status_code == 409
    assert call("POST", f"{path}/recap", outsider).status_code == 403

    start(call, lecture_id)
    with client.websocket_connect(f"/ws{path}/audio") as audio:
        auth(audio, teacher[1])
        assert start_audio(audio) == {"type": "audio.started", "offset_ms": 0}
        for _ in range(5):
            audio.send_bytes(bytes(28800))
        audio.send_json({"type": "audio.stop"})
        assert audio.receive()["code"] == 1000
    check(call("POST", f"{path}/stop"))

    def grounded(question, lookup):
        passages = lookup("search_context", question)
        assert len(passages) == 1
        assert passages[0]["session_id"] == lecture_id
        assert lookup("search_resources", question) == []
        return AskDecision(
            answer="A synthetic study recap.", source_ids=[passages[0]["source_id"]], concept="VLAN"
        )

    provider = client.app.state.ai.provider
    monkeypatch.setattr(provider, "ask", grounded)
    recap = check(call("POST", f"{path}/recap", student))
    assert recap["status"] == "ready"
    citation = recap["citations"][0]
    assert citation["start_ms"] == 0
    assert citation["end_ms"] == 3000
    assert (
        check(call("GET", f"/sources/{citation['source_id']}", student))["session_id"] == lecture_id
    )
    assert call("POST", f"{path}/recap", outsider).status_code == 403

    monkeypatch.setattr(
        provider,
        "ask",
        lambda *_: AskDecision(
            answer="Unsupported claim", source_ids=[str(uuid4())], concept="VLAN"
        ),
    )
    assert check(call("POST", f"{path}/recap", student)) == {
        "status": "insufficient_sources",
        "summary": "",
        "citations": [],
    }

    empty_id = draft(call, classroom["id"])["id"]
    start(call, empty_id)
    check(call("POST", f"/sessions/{empty_id}/stop"))
    assert (
        check(call("POST", f"/sessions/{empty_id}/recap", student))["status"]
        == "insufficient_sources"
    )


def test_transcript_chat_preserves_private_followups_and_live_lecture_scope(demo, monkeypatch):
    from app.agents.provider import AskDecision

    client, call, classroom, _, (teacher, _, student, peer, outsider) = demo
    first = draft(call, classroom["id"])["id"]
    second = draft(call, classroom["id"], "Second lecture")["id"]
    for lecture_id in (first, second):
        start(call, lecture_id)
        with client.websocket_connect(f"/ws/sessions/{lecture_id}/audio") as audio:
            auth(audio, teacher[1])
            start_audio(audio)
            for _ in range(5):
                audio.send_bytes(bytes(28800))
            audio.send_json({"type": "audio.stop"})
            assert audio.receive()["code"] == 1000
        if lecture_id == first:
            check(call("POST", f"/sessions/{lecture_id}/stop"))

    received = []

    def answer(prompt, lookup):
        message = json.loads(prompt)
        received.append(message)
        evidence = lookup("search_context", message["current_question"])
        assert evidence and all(row["session_id"] == second for row in evidence)
        assert lookup("search_resources", "slides") == []
        return AskDecision(
            answer="VLAN uses separate broadcast domains.",
            source_ids=[evidence[0]["source_id"]],
            concept="VLAN",
        )

    monkeypatch.setattr(client.app.state.ai.provider, "ask", answer)
    path = f"/sessions/{second}/chat"

    def chat(actor, text, key):
        return call("POST", path, actor, json={"question": text, "client_request_id": key})

    assert chat(outsider, "What is VLAN?", "outsider-question").status_code == 403
    check(chat(student, "What is VLAN?", "initial-chat"))
    check(chat(peer, "Peer-only question", "peer-chat"))
    followup = check(chat(student, "Why is that important?", "followup-chat"))
    assert check(chat(student, "Why is that important?", "followup-chat")) == followup
    assert len(received) == 3
    assert received[-1] == {
        "current_question": "Why is that important?",
        "recent_questions": ["What is VLAN?"],
    }
    assert followup["status"] == "answered"
    source_id = followup["answer"]["citations"][0]["source_id"]
    assert check(call("GET", f"/sources/{source_id}", student))["session_id"] == second
    assert call("GET", f"/questions/{followup['question_id']}", peer).status_code == 404
