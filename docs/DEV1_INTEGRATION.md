# ClassSync AI Developer 1 integration

**Business integration update:** The shared factory now wires the production business
adapter and migration `0002_business` installs the coordinated schema. See the
[current Dev 2 integration guide](DEV2_INTEGRATION.md) for the executable setup.
The matrix below records the original Dev 1 handoff.

This branch builds on the local Dev 2 bootstrap. Dev 2's production classroom, enrollment, session, resource, answer validation and analytics models are pending upstream. The synthetic adapter and provider live in the AI tests. Production registration requires explicit business and provider implementations.

## Coverage matrix

| Scope | Code and interface | Persistence and dependencies | Status and verification |
|---|---|---|---|
| F01 audio auth, consent, formats, one producer, stop and reconnect | `websocket.router`, `WS /ws/sessions/{id}/audio` | shared JWT and Dev 2 live lecture lookup; `AudioCursor` | Implemented and tested with synthetic ownership and provider. Live API and browser capture unverified. |
| F01 partial, final, deduplication, correction, deletion and recovery | `transcription.service/router`, transcript GET/PATCH/DELETE | `TranscriptChunk`, `SourceChunk`, PostgreSQL | Implemented and tested. A failed embedding leaves the final transcript available and the index writer retries bounded batches. |
| Subscriber authentication, reauthorization, ping and audience separation | `websocket.dispatcher/router`, subscription WebSocket | shared JWT and Dev 2 membership; bounded worker queues | Implemented and tested for two members, outsider, and private dispatch. Expired credentials and membership revocation are tested; slow consumers still need coverage. |
| F02 PDF extraction, limits, retry, page provenance and versioning | `Retrieval.ingest_resource`, resource reindex | pypdf and Dev 2 protected storage/status | Implemented and tested with a synthetic PDF and failed retry. Scanned PDFs require OCR upstream, which is unimplemented. |
| F02 pgvector embeddings, lexical fusion, class scoping, source invalidation | `Retrieval.search_context`, `resolve_citation` | PostgreSQL with vector(1536), lexical GIN and class filter | Implemented and exercised on PostgreSQL with deterministic vectors. Historical transcripts are in the same class filter. |
| F02 validated answers and resource removal | ingestion and removal hooks | Dev 2 validated answer lookup and deletion lifecycle | Implemented and tested with synthetic validation. Production calls and FK decisions depend on Dev 2. |
| F03 grounding, evidence IDs, insufficient sources, private history, idempotency and signals | `qa.router/service`, responses adapter and tool callbacks | `Question`, `Answer`, scoped context and Dev 2 signal hook | Implemented and tested against real PostgreSQL and a deterministic provider. Actual Responses orchestration and prompt injection behavior need live evaluation. |
| F03 authorized tools | query, resources, retrieved source, bound checkpoint | server binds classroom, session and retrieved IDs per request | Read tools implemented. Learning memory and actual escalation depend on Dev 2. Provider can decline answers. Escalation stays a separate consented action. |
| F04 rewind | `GET /sources/{id}`, `resolve_citation` | real current source ID, timestamps/page, class membership | Implemented and tested. Unavailable and stale IDs return 404. Audio retention and playback are outside this implementation. |
| F09 automatic detection and teacher CRUD | `Detector`, `checkpoint_at`, checkpoint routes and `finalize_lecture` | `Checkpoint`, finalized sources, session-stop hook | Implemented and tested with VLAN-to-DNS transition and teacher authorization. Breakpoint `ON DELETE SET NULL` integration depends on Dev 2. |
| Production registration and migration | `register_ai` on Dev 2's existing app | Dev 2 supplies business adapter and authors migration | Blocked by dependency. AI tests use isolated disposable schemas; they do not apply a production migration. |
| Live OpenAI and organization requirement | `OpenAIProvider` | approved model IDs, credentials, network, organizer decision | Implemented adapter, live test opt-in only. The hackathon's required agent integration is unconfirmed. |
| Rate limits and integration validation | gateway, Dev 2 lifecycle and Dev 4 microphone | deployment and team coordination | Transport and data bounds implemented. Per-user gateway limits, browser audio and paid latency remain unverified. |

## Install and verify in Codex Cloud

From the project root:

```bash
/workspace/.classsync/start-db.sh
source /workspace/.classsync/activate.sh
cd backend
python -m pip install -r requirements-ai.txt
python -m pytest -q tests/ai_cases.py
python -m pytest -q
ruff check --config pyproject.toml app tests/ai_cases.py
```

Run the two pytest commands in separate Python processes. The AI suite imports the proposed model metadata and creates tables only in an isolated schema on the configured test database. The bootstrap suite checks Dev 2's current Alembic head, which predates the AI tables. The AI suite integrates the shared FastAPI app with a synthetic teacher, two students, a separate classroom, a generated PDF and a deterministic provider. No ordinary test contacts OpenAI.

Optional paid smoke: set `CLASSSYNC_LIVE_OPENAI=1` and supply protected `OPENAI_API_KEY`, `OPENAI_CHAT_MODEL`, and `OPENAI_TRANSCRIPTION_MODEL`; then run `python -m pytest -q tests/ai_cases.py -k live_openai`. Choose a transcription model that supports streamed transcription and a Responses model that supports tools and structured outputs. Keep `OPENAI_EMBEDDING_MODEL=text-embedding-3-small` and `EMBEDDING_DIMENSION=1536` with the proposed schema. The adapter uses the official Python SDK's streamed Audio Transcriptions, Embeddings and Responses interfaces. The upload window is 3 seconds. It supplies partial text while each committed window transcribes, and adds no language field when the provider omits a single language result. This uses Audio Transcriptions over HTTP. The OpenAI Realtime WebSocket protocol and the separate Agents SDK are not used. The repository requires the organizers to confirm which agent integration qualifies.

## Dev 2 integration

Call `app.agents.integration.register_ai(app, business=adapter, provider=provider)` once in the shared FastAPI factory. Pass an implementation of `app.agents.boundaries.Business` that uses the actual auth, classroom, enrollment and session services. The adapter must check class membership for members, ownership for teachers, return real live/consent state, and raise a shared APIError for failed checks. Audio checks run before each window, delta and final. Do not provide a permissive fallback. Wire protected storage, resource status updates, teacher-validated answer lookup and transactional signal operations through the same SQLAlchemy session. Resource lookup must lock the metadata row against concurrent replacement; validated answer lookup must serialize indexing against version changes. Add deletion hooks to remove index rows in the same transaction; their IDs can no longer resolve afterwards. Pass an actual provider instance configured from the shared settings.

Alembic must import the proposed models before creating the coordinated revision: `transcription.models.TranscriptChunk`, `transcription.service.AudioCursor`, `rag.models.SourceChunk`, `qa.models.{Question,Answer}`, and `checkpoints.models.Checkpoint`. Review foreign keys to sessions, classrooms, resources and validated answers once available. Personal breakpoints should use a nullable checkpoint reference with `ON DELETE SET NULL`. This branch adds no Alembic revision and does not change shared application files.

- On successful validation, call `runtime.retrieval.ingest_validated_answer(db, answer_id)`; call `remove_validated_answer` and `remove_resource` on deletion or content invalidation.
- For business events use `await runtime.events.publish_session(event)`, `publish_teacher(event)`, or `publish_user(user_id, event)` after commit. Sync REST handlers use `anyio.from_thread.run`. Member event types and payload keys are allowlisted. WebSocket delivery rechecks membership and teacher ownership.
- In the session-stop transaction call `runtime.finalize_lecture(db, session_id)`, then publish the returned events after commit. The client sends `audio.stop` before the lifecycle call to flush its last audio window.
- `app.checkpoints.service.checkpoint_at(db, session_id, timestamp_ms)` returns a checkpoint or `None`. Authorize the session first.

## Dev 3 integration

Call `runtime.retrieval.search_context(db, class_id, session_id, query, limit=6)`, `app.rag.service.resolve_citation(db, class_id, source_id)` and `checkpoint_at` after authorization. Use only the class and session IDs derived from the authenticated context. Pass structured context to PDR internally. PDR controls what evidence is exposed to the learner before reveal.

Retrieval filters by classroom in PostgreSQL before ranking. It combines exact-token full-text matches and cosine distance using weighted reciprocal rank fusion, with a current-session tie breaker. Resource indexing preserves a source ID on an unchanged retry. Changed or deleted evidence gets a new ID or becomes unavailable. Q&A checks that citations were actually returned by tools and suppresses previous answers whose evidence is gone. It cannot prove that every sentence in a generated answer follows from valid citations.

## Dev 4 integration

Refer to [REST](API_CONTRACT.md), [WebSocket](WEBSOCKET_CONTRACT.md) and the [synthetic client fixtures](../demo/fixtures/ai_events.json). The microphone sends binary signed PCM16 little-endian at 24 kHz mono, at most 32 KiB per frame. The browser must resample and encode. Authenticate with the first message within five seconds, then send `audio.start`. Read `audio.started.offset_ms` for the continuation offset and send `audio.stop` to flush the final window. While the student WebSocket is idle, reply to `{"type":"ping"}` with `{"type":"pong"}`. Partial segments may be replaced by a final segment with the same sequence. Reconnect with paginated `GET /sessions/{id}/transcript?after_seq=…` and deduplicate sequence or event IDs. A `transcript.corrected` event with `deleted:true` removes the segment. Raw audio is neither stored nor broadcast.

Use one Uvicorn worker with `--ws-max-size 32768 --ws-max-queue 8` for the MVP. The audio producer lease and dispatcher are worker-local. Deploying multiple workers requires a distributed bus and producer lease. Measure end-to-end latency with a supported live provider before the demonstration.
