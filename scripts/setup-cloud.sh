#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
"${CLASSSYNC_PYTHON:-python3}" -c 'import sys; assert sys.version_info[:2] == (3, 12), "ClassSync requires Python 3.12"'
"${CLASSSYNC_PYTHON:-python3}" -m venv "$classsync_state/venv"
PIP_CACHE_DIR="$classsync_state/pip-cache" "$classsync_state/venv/bin/python" -m pip \
    --disable-pip-version-check install --only-binary=:all: -r "$classsync_repo/backend/requirements-ai.txt"
"$classsync_repo/scripts/start-db.sh"
"$classsync_repo/scripts/verify-environment.sh"
