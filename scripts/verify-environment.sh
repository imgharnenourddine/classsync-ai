#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/activate.sh"
cd "$classsync_repo/backend"
python -V
python -m pip --disable-pip-version-check --no-cache-dir check
for tool in node npm pnpm; do
    if command -v "$tool" >/dev/null; then
        printf '%s ' "$tool"
        "$tool" --version
    fi
done
python - <<'PY'
import os
from importlib.metadata import version

from sqlalchemy import text

from app.core.config import parse_database_url
from app.core.database import make_engine

dev = parse_database_url(os.environ["DATABASE_URL"])
test = parse_database_url(os.environ["TEST_DATABASE_URL"])
if not test.database.endswith("_test") or dev.database == test.database:
    raise SystemExit("Configure a separate database named *_test.")

vector = "[1," + ",".join(["0"] * 1535) + "]"
for variable, url in (("DATABASE_URL", dev), ("TEST_DATABASE_URL", test)):
    engine = make_engine(url)
    try:
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT current_database()")) == url.database
            pgversion = connection.scalar(text("SHOW server_version"))
            pgvector = connection.scalar(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'"))
            assert pgvector
            assert connection.scalar(
                text("SELECT CAST(:v AS vector(1536)) <-> CAST(:v AS vector(1536))"), {"v": vector}
            ) == 0
            print(f"{variable}: PostgreSQL {pgversion}, pgvector {pgvector}, vector(1536) verified")
    finally:
        engine.dispose()
print(f"OpenAI Python SDK {version('openai')}")
PY
