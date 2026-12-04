import os
from collections.abc import Iterator
from pathlib import Path
from secrets import token_urlsafe
from uuid import uuid4

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.engine import URL

from app.core.config import Settings, parse_database_url
from app.core.database import make_engine
from app.main import create_app


@pytest.fixture(scope="session")
def test_url() -> URL:
    raw = os.getenv("TEST_DATABASE_URL")
    if not raw:
        pytest.skip("Set TEST_DATABASE_URL to a dedicated PostgreSQL test database")
    url = parse_database_url(raw)
    dev = os.getenv("DATABASE_URL")
    if not url.database.endswith("_test") or (
        dev and url.database == parse_database_url(dev).database
    ):
        pytest.fail("TEST_DATABASE_URL must target a separate database named *_test")
    return url


@pytest.fixture(scope="session")
def test_schema_url(test_url: URL) -> Iterator[URL]:
    schema = f"bootstrap_{uuid4().hex}"
    admin_engine = make_engine(test_url)
    try:
        with admin_engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        yield test_url.set(query={**test_url.query, "options": f"-c search_path={schema},public"})
    finally:
        try:
            with admin_engine.begin() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        finally:
            admin_engine.dispose()


@pytest.fixture
def settings(test_schema_url: URL) -> Settings:
    return Settings(
        _env_file=None,
        database_url=test_schema_url.render_as_string(hide_password=False),
        jwt_secret=token_urlsafe(48),
        demo_mode=False,
    )


@pytest.fixture(scope="session")
def migrated_db(test_schema_url: URL) -> Iterator[None]:
    from alembic import command

    ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    config = Config(str(ini))
    engine = make_engine(test_schema_url)
    try:
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        yield
    finally:
        engine.dispose()


@pytest.fixture
def client(settings: Settings, migrated_db: None) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def credentials() -> dict[str, str]:
    return {
        "email": f"student-{uuid4().hex}@example.com",
        "password": token_urlsafe(18),
        "display_name": "Test Student",
        "role": "student",
    }


@pytest.fixture
def registered(client: TestClient, credentials: dict[str, str]) -> dict:
    response = client.post("/api/v1/auth/register", json=credentials)
    assert response.status_code == 201
    return response.json()
