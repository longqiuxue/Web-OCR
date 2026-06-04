from collections.abc import Callable, Generator
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def sqlite_session_override(tmp_path: Path) -> Callable[[], Generator[Session, None, None]]:
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    def override() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    return override
