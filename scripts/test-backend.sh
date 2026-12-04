#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/activate.sh"
cd "$classsync_repo/backend"
python -m pytest -q --tb=short
python -m pytest -q --tb=short tests/ai_cases.py
