from alembic import context
from sqlalchemy.engine import Connection

from app.core.config import Settings, parse_database_url
from app.core.database import Base, make_engine
from app.users.models import User


def migrate(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


def run() -> None:
    connection = context.config.attributes.get("connection")
    if connection is not None:
        migrate(connection)
        return

    url = parse_database_url(Settings().database_url.get_secret_value())
    if context.is_offline_mode():
        context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = make_engine(url)
    try:
        with engine.connect() as connection:
            migrate(connection)
    finally:
        engine.dispose()


# Import the model before accessing metadata so Alembic can discover it.
assert User.__table__.metadata is Base.metadata
run()
