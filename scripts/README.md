# Developer scripts

Run setup-cloud.sh from a fresh checkout, then use start-db.sh, start-backend.sh and test-backend.sh. activate.sh is sourced from Bash. seed-demo.sh deliberately runs the synthetic networking fixture in the dedicated test database. It does not seed or retain data in the development database. verify-contract.py checks the executable FastAPI schema against the artifact and documented operations.

See [Cloud environment](../docs/CLOUD_ENVIRONMENT.md) for commands, protected configuration, and the external database alternative.
