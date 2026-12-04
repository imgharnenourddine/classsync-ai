# Developer 3 — PDR engine

The backend provides authorization, evidence, signals and a planned PDR contract. PDR engine code, routes and tables remain your deliverables.

## Start

1. Update your branch from main and use [Cloud setup](../../CLOUD_ENVIRONMENT.md). Run scripts/test-backend.sh.
2. Read [your responsibilities](../../team/DEVELOPER_3.md), the existing [PDR protocol](../../../backend/app/pdr/README.md) and the [planned OpenAPI schema](../../../contracts/schemas/pdr-planned.yaml). Current runtime OpenAPI excludes these planned operations.
3. Put the engine under backend/app/pdr. Register the router in the existing application factory with the /api/v1 prefix. Use CurrentUser, DbSession, require_class_member and require_teacher. Resolve class and student IDs from the authenticated lecture context.
4. Use the current AI runtime's scoped retrieval, then enforce state transitions before allowing a hint, reveal or transfer. Do not expose the target answer or hidden context early. Test for prompt injection, stale state and cross-class access.
5. Within your own transaction call app.learning_memory.service.record_evidence for PDR outcomes and app.analytics.service.record_signal for difficulties. Use stable evidence IDs and shared authorized class, session and learner IDs. The demo exercises these hooks with synthetic evidence.
6. Define models using app.core.database.Base and coordinate Alembic registration and the next revision with Dev 2. Add PDR operations to runtime OpenAPI only after the routes are implemented and tested.
