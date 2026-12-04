#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/activate.sh"
cd "$classsync_repo/backend"
exec uvicorn app.main:create_app --factory --workers 1 --ws-max-size 32768 --ws-max-queue 8 "$@"
