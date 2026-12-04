#!/usr/bin/env bash
# Sourced by the project scripts. Keep local state separate from the checkout files.
classsync_repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
classsync_state="${CLASSSYNC_STATE_DIR:-$classsync_repo/.classsync-cloud}"
mkdir -p -m 700 "$classsync_state"
classsync_state="$(cd "$classsync_state" && pwd -P)"
if [[ $(stat -c '%a' "$classsync_state") != 700 ]]; then
    printf 'ClassSync state directory must be private (mode 700): %s\n' "$classsync_state" >&2
    return 1
fi
classsync_suffix=$(printf '%s' "$classsync_state" | sha256sum | cut -c1-12)
classsync_container="classsync-postgres-$classsync_suffix"
