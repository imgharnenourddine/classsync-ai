from datetime import UTC, datetime, timedelta
from pathlib import Path
from secrets import token_urlsafe
from uuid import UUID, uuid4

import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.core.database import get_db, make_engine
from app.core.dependencies import require_class_member, require_teacher
from app.core.errors import APIError
from app.main import create_app
from app.users.models import User, UserRole


def test_startup_and_openapi():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://localhost/bootstrap",
        jwt_secret=token_urlsafe(48),
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schemas = response.json()["components"]["schemas"]
        assert "/api/v1/health" in response.json()["paths"]
        assert "password_hash" not in schemas["UserRead"]["properties"]


def test_startup_requires_jwt_secret():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://localhost/bootstrap",
        jwt_secret=None,
    )
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        create_app(settings)


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_reports_database_failure():
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://localhost/bootstrap",
        jwt_secret=token_urlsafe(48),
    )
    app = create_app(settings)

    def unavailable():
        raise OperationalError("SELECT 1", {}, RuntimeError("private database detail"))

    app.dependency_overrides[get_db] = unavailable
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_unavailable"
    assert "private database detail" not in response.text


def test_registration(registered, credentials, client):
    assert registered["email"] == credentials["email"]
    assert registered["role"] == "student"
    assert registered["display_name"] == credentials["display_name"]
    user_id = UUID(registered["id"])
    for field in ("created_at", "updated_at"):
        assert datetime.fromisoformat(registered[field]).utcoffset() == timedelta(0)
    assert "password" not in registered and "password_hash" not in registered
    with client.app.state.session_factory() as db:
        stored = db.get(User, user_id)
        assert stored.password_hash.startswith("$argon2id$")
        assert stored.password_hash != credentials["password"]


def test_duplicate_email(client, registered, credentials):
    response = client.post(
        "/api/v1/auth/register", json={**credentials, "email": registered["email"].upper()}
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_teacher_registration_is_demo_only(client, settings, credentials):
    teacher = {**credentials, "role": "teacher"}
    assert client.post("/api/v1/auth/register", json=teacher).status_code == 403
    with TestClient(create_app(settings.model_copy(update={"demo_mode": True}))) as demo:
        response = demo.post("/api/v1/auth/register", json=teacher)
        assert response.status_code == 201
        assert response.json()["role"] == "teacher"


def test_login_and_current_user(client, registered, credentials):
    response = client.post(
        "/api/v1/auth/login", json={key: credentials[key] for key in ("email", "password")}
    )
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    token = response.json()
    assert token["user"] == registered
    assert token["token_type"] == "bearer"
    assert token["expires_in"] == 1800
    me = client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {token['access_token']}"}
    )
    assert me.status_code == 200
    assert me.json() == registered


def test_wrong_password(client, registered):
    response = client.post(
        "/api/v1/auth/login", json={"email": registered["email"], "password": token_urlsafe(18)}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


@pytest.mark.parametrize(
    "kind", ["missing", "malformed", "expired", "wrong_signature", "unknown_user"]
)
def test_rejects_invalid_tokens(client, settings, registered, kind):
    now = datetime.now(UTC)
    expired = kind == "expired"
    claims = {
        "sub": str(uuid4()) if kind == "unknown_user" else registered["id"],
        "iss": "classsync-ai",
        "aud": "classsync-api",
        "iat": now - timedelta(minutes=2),
        "exp": now + timedelta(minutes=-1 if expired else 1),
    }
    key = token_urlsafe(48) if kind == "wrong_signature" else settings.jwt_secret.get_secret_value()
    token = "malformed" if kind == "malformed" else jwt.encode(claims, key, algorithm="HS256")
    headers = {} if kind == "missing" else {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/users/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "unauthorized"


def test_validation_does_not_echo_password(client, credentials):
    marker = token_urlsafe(8)
    response = client.post(
        "/api/v1/auth/register", json={**credentials, "password": marker, "role": "admin"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_input"
    assert marker not in response.text


def test_login_rate_limit(client, credentials):
    for _ in range(30):
        client.app.state.auth_throttle.check("testclient")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": credentials["email"], "password": credentials["password"]},
    )
    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"
    assert response.json()["error"]["code"] == "rate_limit"


@pytest.mark.parametrize("authorize", [require_class_member, require_teacher])
def test_class_guards_deny_unknown_class(authorize, client):
    with client.app.state.session_factory() as db, pytest.raises(APIError) as error:
        authorize(uuid4(), User(role=UserRole.TEACHER), db)
    assert error.value.status_code == 404


def test_migration_and_vector(test_url: URL):
    # A separate random schema permits downgrade testing without touching other tests.
    schema = f"migration_{uuid4().hex}"
    admin_engine = make_engine(test_url)
    url = test_url.set(query={**test_url.query, "options": f"-c search_path={schema},public"})
    engine = make_engine(url)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    try:
        with admin_engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "0002_business")
        user_id, class_id, lecture_id, event_id = [uuid4() for _ in range(4)]
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO users (id,email,password_hash,display_name,role) "
                    "VALUES (:id,'migration-fixture@example.com','unused-fixture-hash','Synthetic','teacher')"
                ),
                {"id": user_id},
            )
            connection.execute(
                text(
                    "INSERT INTO classrooms (id,teacher_id,name,description,join_code) "
                    "VALUES (:id,:teacher,'Synthetic','', 'migration-fixture')"
                ),
                {"id": class_id, "teacher": user_id},
            )
            connection.execute(
                text(
                    "INSERT INTO lecture_sessions (id,class_id,title,status,audio_retained) "
                    "VALUES (:id,:class_id,'Synthetic','draft',false)"
                ),
                {"id": lecture_id, "class_id": class_id},
            )
            connection.execute(
                text(
                    "INSERT INTO business_events (id,session_id,type,audience,payload) "
                    "VALUES (:id,:lecture,'session.started','member','{}')"
                ),
                {"id": event_id, "lecture": lecture_id},
            )
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        with engine.connect() as connection:
            assert inspect(connection).has_table("users", schema=schema)
            vector = "[1," + ",".join(["0"] * 1535) + "]"
            assert (
                connection.scalar(
                    text("SELECT CAST(:v AS vector(1536)) <-> CAST(:v AS vector(1536))"),
                    {"v": vector},
                )
                == 0
            )
            assert (
                connection.scalar(
                    text("SELECT sequence FROM business_events WHERE id = :id"), {"id": event_id}
                )
                > 0
            )
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.check(config)
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.downgrade(config, "base")
        with engine.connect() as connection:
            assert not inspect(connection).has_table("users", schema=schema)
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.check(config)
    finally:
        engine.dispose()
        try:
            with admin_engine.begin() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        finally:
            admin_engine.dispose()
