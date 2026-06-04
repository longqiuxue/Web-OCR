from collections.abc import Generator
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from app import models as models
from app.config import get_settings


SQLITE_URL_PREFIX = "sqlite:///"


def _ensure_sqlite_parent(database_url: str) -> None:
    if not database_url.startswith(SQLITE_URL_PREFIX):
        return

    raw_path = database_url.removeprefix(SQLITE_URL_PREFIX)
    if raw_path in {"", ":memory:"}:
        return

    Path(raw_path).parent.mkdir(parents=True, exist_ok=True)


def _is_sqlite_url(database_url: str) -> bool:
    return database_url.startswith(SQLITE_URL_PREFIX)


def _enable_sqlite_foreign_keys(db_engine: Engine) -> None:
    @event.listens_for(db_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app_engine(database_url: str) -> Engine:
    connect_args = {"check_same_thread": False} if _is_sqlite_url(database_url) else {}
    db_engine = create_engine(database_url, connect_args=connect_args)
    if _is_sqlite_url(database_url):
        _enable_sqlite_foreign_keys(db_engine)
    return db_engine


settings = get_settings()
_ensure_sqlite_parent(settings.database_url)
engine = create_app_engine(settings.database_url)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
