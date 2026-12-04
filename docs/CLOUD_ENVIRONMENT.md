# ClassSync AI in Codex Cloud

Run these commands in the existing repository checkout. Backend setup needs Bash, Python 3.12 and either Docker or authorized PostgreSQL with pgvector. Frontend development uses Node.js 24 and pnpm. The backend scripts do not require Node.js.

## Fresh checkout

```bash
scripts/setup-cloud.sh
source scripts/activate.sh
(cd backend && alembic upgrade head)
scripts/start-backend.sh
```

Configure `JWT_SECRET` in protected environment settings before startup. It must be a random value of at least 32 bytes. The server reads the other settings from the process environment or the repository's ignored `.env`. See [.env.example](../.env.example). Export any custom database URLs or resource path before sourcing the activation script. Explicit environment values take precedence over `.env`.

The setup script installs the pinned Python dependencies into an isolated virtual environment, starts a Docker container pinned by digest, and verifies a real 1536-dimensional pgvector distance query in both databases. Database, socket, filesystem storage, and virtual environment are local to each task. The default state directory is the ignored `.classsync-cloud/` inside the checkout. For persisted state, set `CLASSSYNC_STATE_DIR` to a dedicated private directory owned by the task user. The default container uses no network or published ports. Its local roles can connect only to their own development or test database through the private socket. Do not place real classroom data in the disposable setup.

For another terminal, source `scripts/activate.sh`. If the task starts with the virtual environment but the database process is stopped, run `scripts/start-db.sh`. The scripts do not migrate the application database automatically. Review the target before running Alembic.

- Health: `curl --fail http://127.0.0.1:8000/api/v1/health`
- Swagger UI in the task: `/docs`; machine-readable API: `/openapi.json`.
- One Uvicorn worker keeps socket delivery and audio ownership in the same process.

## Without Docker

Have an authorized administrator provision development and test databases with pgvector and separate logins. The test database name must end in `_test`; its test login needs permission to create and remove disposable schemas. Export the protected `DATABASE_URL` and `TEST_DATABASE_URL` values with the `postgresql+psycopg` driver and set `CLASSSYNC_EXTERNAL_DB=1` before setup. The scripts will verify both connections without provisioning or modifying them. Run migrations only against the intended development database. Never use a shared classroom or production database for tests.

## Live provider and frontend

Business endpoints work without live AI. For the live provider, bind `OPENAI_API_KEY` securely and set the approved `OPENAI_CHAT_MODEL` and `OPENAI_TRANSCRIPTION_MODEL`. The existing adapter uses OpenAI streamed Audio Transcriptions over HTTP, Embeddings and Responses APIs. Keep the embedding model at `text-embedding-3-small` and dimension at 1536 for the current schema. Changing provider models requires a compatibility check. The team still needs organizer confirmation of the required agent integration.

Dev 4 sets `NEXT_PUBLIC_API_URL` to the backend origin plus `/api/v1` and `NEXT_PUBLIC_WS_URL` to its WebSocket origin plus `/ws`. Whitelist the exact frontend origin with `CORS_ORIGINS` and use HTTPS/WSS for remote browser access. Configure the extension with the same public base URLs and narrow host permissions. Browser and extension code should never receive the JWT signing secret, database credentials, or OpenAI API key.

Dev 3 uses the same FastAPI app, database session, settings and Alembic metadata. See the [PDR handoff](handoff/dev3/README.md) before adding routes or models.

## Tests and acceptance

```bash
scripts/verify-environment.sh
scripts/test-backend.sh
scripts/seed-demo.sh
cd backend
python export_openapi.py
PYTHONPATH=. python ../scripts/verify-contract.py --list
```

The demo script runs the synthetic networking acceptance test in a disposable PostgreSQL schema, including the audio socket, PDF ingestion, questions, permissions and report. It does not retain users or seed shared data. Browser microphone behavior and live OpenAI are separate checks. The paid smoke test remains disabled unless explicitly authorized and supplied with protected credentials.

The [integration review](BACKEND_INTEGRATION_REVIEW.md) records the earlier audit. See the [final verification record](FINAL_BACKEND_VERIFICATION.md) for the merge candidate run.
