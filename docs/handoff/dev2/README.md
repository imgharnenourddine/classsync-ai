# Developer 2 — Business backend and database

## Delivered

Authentication, roles and membership, private resources, lecture lifecycle, breakpoints, collective analytics, escalation, private learning memory and reports share one FastAPI application and one PostgreSQL session strategy. Alembic 0001–0003 includes the Dev 1 models and ordered outbox sequence.

## Continue from main

1. Bootstrap using [Cloud setup](../../CLOUD_ENVIRONMENT.md); run the full tests and synthetic demo before modifying migrations.
2. Review Dev 3 model registration in app/core/model_registry.py and coordinate the next revision. Keep existing revisions and use the shared Base.
3. Preserve real authorization in Dev 1's business adapter, private event audiences, and class-scoped retrieval. Require the current enrollment and teacher ownership for protected changes.
4. Deployment must supply persistent private PDF storage and use one worker. Attendance is unavailable and report counts distinguish it from zero.

See [business integration and endpoints](../../DEV2_INTEGRATION.md).
