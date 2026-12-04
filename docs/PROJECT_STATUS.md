# ClassSync AI project status

The integrated Dev 1 and Dev 2 backend landed in [PR #1](https://github.com/imgharnenourddine/classsync-ai/pull/1) at `7a39c6e`. The shared FastAPI app implements authentication, classroom enrollment, private PDF uploads, lecture lifecycle, audio and transcript WebSockets, hybrid search, cited Q&A and rewind, checkpoints, personal breakpoints and learning memory, consented escalation, analytics, and reports. The runtime contract contains 60 REST operations. Alembic head is `0003_event_sequence`.

## Verified

The final backend run passed **39 tests** (31 backend and 8 AI). The paid OpenAI smoke test was skipped. PostgreSQL 17.12 and pgvector 0.8.7 were exercised against disposable data, including migrations and 1536-dimensional vector queries. The networking demo used synthetic PCM and PDF data, deterministic AI and synthetic PDR evidence. See the [verification record](FINAL_BACKEND_VERIFICATION.md) for exact checks.

The [backend CI workflow](../.github/workflows/backend.yml) runs those existing suites on isolated PostgreSQL with pgvector. Live OpenAI is disabled in CI.

## Pending and limitations

Dev 3 still owns the PDR engine, routes and migration. Dev 4 still owns the web UI, Chrome extension and browser capture. Live OpenAI behavior and browser microphone capture remain unverified. Live provider testing requires approved models and protected credentials. The backend runs one worker for WebSocket state, and deployment needs persistent private PDF storage.

## Start and handoff

Use the [Cloud setup guide](CLOUD_ENVIRONMENT.md) and the repository-owned scripts. Developers can start from their synchronized feature branches.

- [Dev 1: AI and live audio](handoff/dev1/README.md)
- [Dev 2: Business backend and database](handoff/dev2/README.md)
- [Dev 3: PDR engine](handoff/dev3/README.md)
- [Dev 4: Web, extension and browser capture](handoff/dev4/README.md)
