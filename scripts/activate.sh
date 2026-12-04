#!/usr/bin/env bash
# Source from Bash after setup-cloud.sh. Protected values remain in environment settings.
source "$(dirname "${BASH_SOURCE[0]}")/common.sh" || return
source "$classsync_state/venv/bin/activate" || return
if [[ ${CLASSSYNC_EXTERNAL_DB:-0} == 1 ]]; then
    if [[ -z ${DATABASE_URL:-} || -z ${TEST_DATABASE_URL:-} ]]; then
        printf 'Set DATABASE_URL and TEST_DATABASE_URL for external PostgreSQL.\n' >&2
        return 1
    fi
else
    socket_path=$(python -c 'import sys; from urllib.parse import quote; print(quote(sys.argv[1], safe="/"))' "$classsync_state/socket")
    export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://classsync_dev@/classsync_dev?host=$socket_path}"
    export TEST_DATABASE_URL="${TEST_DATABASE_URL:-postgresql+psycopg://classsync_test@/classsync_test?host=$socket_path}"
fi
export RESOURCE_STORAGE_PATH="${RESOURCE_STORAGE_PATH:-$classsync_state/resources}"
