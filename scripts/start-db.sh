#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
if [[ ${CLASSSYNC_EXTERNAL_DB:-0} == 1 ]]; then
    : "${DATABASE_URL:?Set the external development database URL}"
    : "${TEST_DATABASE_URL:?Set the dedicated external test database URL}"
    exit 0
fi
if ! docker info >/dev/null 2>&1; then
    echo 'Docker is unavailable. See docs/CLOUD_ENVIRONMENT.md for external PostgreSQL.' >&2
    exit 1
fi
exec 9>"$classsync_state/start-db.lock"
flock 9
image=pgvector/pgvector@sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd
mkdir -p "$classsync_state/socket"
chmod 1777 "$classsync_state/socket"
# Keep the mounted path stable if the checkout moves or changes branch.
if [[ ! -f "$classsync_state/pg_hba.conf" ]]; then
    install -m 644 "$classsync_repo/scripts/pg_hba.conf" "$classsync_state/pg_hba.conf"
fi
if docker container inspect "$classsync_container" >/dev/null 2>&1; then
    if [[ $(docker inspect --format '{{index .Config.Labels "org.classsync.bootstrap"}}' "$classsync_container") != portable-socket-v1 ]]; then
        echo "Container name $classsync_container belongs to another setup." >&2
        exit 1
    fi
    docker start "$classsync_container" >/dev/null
else
    docker run -d --name "$classsync_container" --label org.classsync.bootstrap=portable-socket-v1 \
        --network none \
        --mount "type=volume,source=$classsync_container-data,target=/var/lib/postgresql/data" \
        --mount "type=bind,source=$classsync_state/socket,target=/classsync-socket" \
        --mount "type=bind,source=$classsync_state/pg_hba.conf,target=/classsync-hba.conf,readonly" \
        -e POSTGRES_HOST_AUTH_METHOD=trust \
        "$image" -c listen_addresses= \
        -c unix_socket_directories=/var/run/postgresql,/classsync-socket \
        -c hba_file=/classsync-hba.conf >/dev/null
fi
admin() {
    docker exec -i -u postgres "$classsync_container" psql -X -v ON_ERROR_STOP=1 -U postgres "$@"
}
ready=false
for attempt in $(seq 1 60); do
    if [[ $(docker inspect --format '{{.State.Running}}' "$classsync_container") != true ]]; then
        break
    fi
    if [[ $(docker exec "$classsync_container" cat /proc/1/comm 2>/dev/null) == postgres ]] &&
        admin -d postgres -Atc 'SELECT 1' </dev/null >/dev/null 2>&1; then
        ready=true
        break
    fi
    sleep 1
done
if [[ $ready != true ]]; then
    docker logs --tail 40 "$classsync_container" >&2
    exit 1
fi
admin -d postgres <<'SQL'
SELECT 'CREATE ROLE classsync_dev LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'classsync_dev') \gexec
SELECT 'CREATE ROLE classsync_test LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'classsync_test') \gexec
SELECT 'CREATE DATABASE classsync_dev OWNER classsync_dev'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'classsync_dev') \gexec
SELECT 'CREATE DATABASE classsync_test OWNER classsync_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'classsync_test') \gexec
REVOKE CONNECT ON DATABASE classsync_dev FROM PUBLIC;
REVOKE CONNECT ON DATABASE classsync_test FROM PUBLIC;
SQL
for database in classsync_dev classsync_test; do
    admin -d "$database" -c 'CREATE EXTENSION IF NOT EXISTS vector;' </dev/null
done
