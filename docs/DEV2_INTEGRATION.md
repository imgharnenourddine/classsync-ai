# Developer 2 business backend

The [backend integration review](BACKEND_INTEGRATION_REVIEW.md) covers migration
`0003_event_sequence`, updated API schemas and the latest networking test through the
audio WebSocket.

The shared FastAPI application now registers Dev 1's routes with database-backed membership, private storage, analytics and answer validation. PostgreSQL migrations include Dev 1 and Dev 2 models on the same metadata. The production application uses the configured OpenAI provider. A missing provider returns an explicit service error for AI operations while classroom, authentication and other independent operations remain available.

## Coverage

| Requirements | Models and interfaces | Verification and dependencies |
|---|---|---|
| Auth, profile and retention | User, /auth, /users/me; Argon2id, JWT, local login throttle and limited profile edits | Implemented and tested. Teachers with retained classrooms require administrative deletion. The throttle is per worker and should be supplemented at the gateway. |
| Classes and enrollment | Classroom, Enrollment; /classes, join and revoke; shared member and teacher guards | Implemented and tested with two classrooms. Archived classes preserve history. Voluntary departures may rejoin; teacher revocations block the current join code. |
| Private PDFs | CourseResource, /resources, background scheduler and Dev 1 indexing/deletion | Implemented and tested with PDF signature and upload limits, protected download and vector removal. Runs in one worker using private filesystem storage. |
| Lecture lifecycle | LectureSession, /sessions, explicit consent, one live lecture per class and lifecycle events | Implemented and tested. Clients send audio.stop and await its acknowledgement before session stop to flush the last audio window. Access checks then reject new audio for the completed session. |
| F10 breakpoints | Breakpoint, /breakpoints, checkpoint lookup and private events | Implemented and tested for owner checks, timestamp, resolution and deletion. Checkpoint deletion leaves the marker with a null checkpoint reference. |
| F05 analytics | ConceptSignal, DifficultyAlert, /analytics and record_signal | Implemented and tested for semantic grouping using synthetic vectors, repeat evidence, distinct learners, cohort minimum and teacher-only delivery. Live embedding quality is unverified. |
| F06 escalation | Escalation, Dev 1 Question and Answer, consent and teacher response | Implemented and tested, including cancel, retry, private access and validated answer retrieval. The answer response reports index_status separately. Retry failed indexing by submitting the identical existing response. |
| F07 learning memory | LearningMemory, LearningEvidence, record_evidence and /memory | Implemented and tested for private access, dedupe, memory edits, reset and supplied transfer evidence. The live Dev 3 engine has yet to submit outcomes. |
| Collective reports | SessionReport, /report and automatic generation on stop | Implemented and tested. Attendance is null because attendance tracking is unavailable. PDR outcome groups appear only above the privacy floor. |
| Shared migration and contract | Alembic 0002_business, PostgreSQL constraints, generated OpenAPI | Implemented and tested in a disposable PostgreSQL schema, including downgrade and schema consistency. Dev 3 PDR tables await Dev 3. |
| Production integration | Dev 1 adapter, actual shared WebSocket dispatcher, durable event queue | Implemented and tested with deterministic AI. Paid OpenAI and browser capture remain unverified. Organizer confirmation of the agent requirement remains pending. |
| Deferred policies | Dedicated teacher verification, protected audio storage and attendance capture | Not implemented. Teacher self-registration is limited to explicit demo mode. Audio remains disabled. |

## Start in Codex Cloud

Use the existing checkout. In a Bash shell:

```bash
/workspace/.classsync/start-db.sh
source /workspace/.classsync/activate.sh
cd /workspace/classsync-ai/backend
python -m pip install -r requirements-ai.txt
alembic upgrade head
uvicorn app.main:create_app --factory --workers 1 --ws-max-size 32768 --ws-max-queue 8
```

Provide `JWT_SECRET` through protected environment settings before starting. For live AI, also provide `OPENAI_API_KEY`, `OPENAI_CHAT_MODEL`, and `OPENAI_TRANSCRIPTION_MODEL`. The configured embedding dimension must be 1536. The private PDF folder defaults to the ignored `.classsync-storage` directory. Set `RESOURCE_STORAGE_PATH` to a private persistent absolute path for deployment. Use exact `CORS_ORIGINS`. For a synthetic exercise set `DEMO_MODE=true`. The analytics threshold defaults to two distinct students and the minimum cohort defaults to two in demo and three otherwise. Set `ANALYTICS_THRESHOLD` and `ANALYTICS_MIN_GROUP_SIZE` for deployment.

The single worker scans committed rows. It processes one indexing item per tick and reclaims PDF indexing claims older than five minutes. A separate loop delivers committed events to connected WebSocket clients. Clients use REST after reconnect to recover state. PDF upload is asynchronous and reports pending, indexing, ready or failed. Use Dev 1's teacher reindex endpoint for failed PDFs. Store the database and PDF folder together for backup and restore.

## Reproduce the synthetic networking demonstration

From `backend/` with a dedicated `TEST_DATABASE_URL`:

```bash
python -m pytest -q
python -m pytest -q tests/ai_cases.py
python -m pytest -q tests/test_business.py -k networking_demo
ruff check --config pyproject.toml app tests export_openapi.py ../database/migrations
```

The networking test loads [synthetic seed data](../database/seeds/networking.json), generates a PDF and accounts, and exercises the actual application routes with a deterministic AI provider. It persists transcript and checkpoint fixtures through the shared database. It demonstrates consent, indexing, private learning evidence and an aggregate report. The PDR result is explicitly a synthetic submission to the integration interface. It does not represent the Dev 3 engine running.

## Pull request verification

- Main pytest suite on PostgreSQL and pgvector: 25 passed, including the seven business scenarios.
- Dev 1 suite: 8 passed, 1 skipped. The paid OpenAI smoke requires opt-in credentials.
- Empty-schema Alembic upgrade, downgrade and metadata comparison passed.
- Live Uvicorn returned HTTP 200 for health and teacher login, and HTTP 201 for teacher registration and classroom creation on a disposable PostgreSQL schema.
- The generated REST schema matched `/openapi.json`. The full endpoint list is in [the generated contract](../contracts/openapi.yaml).

## Shared interfaces and contracts

- `app.core.dependencies.require_user`, `require_class_member` and `require_teacher` enforce real account and classroom permissions. Use `app.core.database.get_db` and its synchronous session type.
- `app.sessions.service.get_live(db, id, user, teacher=False)` and `app.resources.service.get_authorized(db, id, user, teacher=False)` preserve membership checks. The Dev 1 adapter is wired into the shared application factory.
- Dev 3 calls `app.learning_memory.service.record_evidence(db, student_id=..., class_id=..., session_id=..., concept=..., source_type="pdr", source_id=..., outcome=..., summary=...)` within its transaction. Allowed PDR outcomes are attempted, difficulty and transfer_passed. It can call `app.analytics.service.record_signal` for PDR difficulties with the same scope and a stable evidence ID. Only trusted backend services submit outcomes. Link actual PDR persistence in the next coordinated revision.
- Dev 4 should use [the generated OpenAPI](../contracts/openapi.yaml), [REST behavior](API_CONTRACT.md), and [WebSocket contract](WEBSOCKET_CONTRACT.md). The schema paths include `/api/v1`. The earlier PDR draft is preserved as a [separate planned contract](../contracts/schemas/pdr-planned.yaml). Regenerate the shipped schema with `python export_openapi.py` from `backend/`.
- Dev 2 migration `0002_business` adds the coordinated tables after `0001_bootstrap`. It does not add PDR tables. The developer test suite upgrades and downgrades a disposable schema and checks Alembic against current metadata. Apply forward migrations before launching the app.
