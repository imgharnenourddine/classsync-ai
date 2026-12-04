#!/usr/bin/env bash
set -euo pipefail
# Run the synthetic fixture in pytest's disposable schema; never seed a shared classroom.
source "$(dirname "${BASH_SOURCE[0]}")/activate.sh"
cd "$classsync_repo/backend"
exec python -m pytest -q --tb=short tests/test_business.py -k networking_demo
