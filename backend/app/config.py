import os
import secrets
from pathlib import Path

from sqlalchemy import URL, create_engine, event


def database_url():
    if override := os.getenv("FORUM_DATABASE_URL"):
        return override
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "forum"),
        password=os.getenv("POSTGRES_PASSWORD", "forum-local-db"),
        host=os.getenv("POSTGRES_HOST", "localhost"),
        database=os.getenv("POSTGRES_DB", "forum"),
    )


def database_engine():
    engine = create_engine(database_url(), pool_pre_ping=True)
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys = ON")
    return engine


def session_secret(data_dir: Path):
    if secret := os.getenv("FORUM_SECRET_KEY"):
        return secret
    path = data_dir / "session-key"
    try:
        with path.open("x", encoding="ascii") as file:
            file.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    return path.read_text(encoding="ascii")
