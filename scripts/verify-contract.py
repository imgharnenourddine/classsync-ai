"""Compare the actual FastAPI schema and the documented implemented REST operations."""

import argparse
import re
from pathlib import Path
from secrets import token_urlsafe

import yaml

from app.core.config import Settings
from app.core.model_registry import register_migration_models
from app.main import create_app

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="Print the verified endpoint inventory")
    args = parser.parse_args()
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://localhost/classsync_contract",
        jwt_secret=token_urlsafe(48),
    )
    schema = create_app(settings, start_workers=False).openapi()
    expected = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())
    if schema != expected:
        raise SystemExit(
            "Runtime OpenAPI differs. Inspect the change and run backend/export_openapi.py."
        )

    documented = {}
    rows = re.findall(
        r"^\| ([A-Z/]+) (/[^ |]+) \| ([1234]) \|",
        (ROOT / "docs/API_CONTRACT.md").read_text(),
        re.M,
    )
    for methods, path, owner in rows:
        if owner != "3":  # Draft PDR operations have a separate contract.
            documented.update(
                {(verb.lower(), "/api/v1" + path): owner for verb in methods.split("/")}
            )
    actual = {
        (verb, path): details
        for path, entry in schema["paths"].items()
        for verb, details in entry.items()
        if verb in {"get", "post", "patch", "delete"}
    }
    missing = documented.keys() - actual.keys()
    extra = actual.keys() - documented.keys()
    if missing or extra:
        raise SystemExit(
            f"REST contract mismatch. Missing: {sorted(missing)}. Extra: {sorted(extra)}."
        )
    public = {
        ("get", "/api/v1/health"),
        ("post", "/api/v1/auth/login"),
        ("post", "/api/v1/auth/register"),
    }
    if {route for route, operation in actual.items() if not operation.get("security")} != public:
        raise SystemExit("Runtime OpenAPI disagrees with the public endpoint policy.")

    print(
        f"{len(actual)} REST operations across {len(schema['paths'])} paths; {len(register_migration_models().tables)} shared tables."
    )
    if args.list:
        for verb, path in sorted(actual, key=lambda route: (route[1], route[0])):
            codes = ", ".join(actual[verb, path]["responses"])
            print(f"{verb.upper():<6} {path:<45} Dev {documented[verb, path]}  HTTP {codes}")


if __name__ == "__main__":
    main()
