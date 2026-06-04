from collections.abc import Generator
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings
from app import models as models


SQLITE_URL_PREFIX = "sqlite:///"


def _ensure_sqlite_parent(database_url: str) -> None:
    if not database_url.startswith(SQLITE_URL_PREFIX):
        return

    raw_path = database_url.removeprefix(SQLITE_URL_PREFIX)
    if raw_path in {"", ":memory:"}:
        return

    Path(raw_path).parent.mkdir(parents=True, exist_ok=True)


settings = get_settings()
_ensure_sqlite_parent(settings.database_url)
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
