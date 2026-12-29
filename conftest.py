"""Shared pytest fixtures.

The test database is a separate SQLite file in a temporary folder.
It is set before the application modules are imported, so tests never
touch the real application database (taskmanager.db).
"""

import os
import shutil
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

_TEMP_DIR = Path(tempfile.mkdtemp(prefix="taskmanager-tests-"))
_TEST_DB_PATH = _TEMP_DIR / "test_tasks.db"

os.environ["TASKMANAGER_DATABASE_URL"] = (
    f"sqlite:///{_TEST_DB_PATH.as_posix()}"
)

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Task  # noqa: E402

# Create the test tables before the first test runs.
Base.metadata.create_all(bind=engine)


@pytest.fixture(scope="session")
def client() -> Generator[TestClient, None, None]:
    """Yield one test client for the whole test session."""
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    shutil.rmtree(_TEMP_DIR, ignore_errors=True)


@pytest.fixture(autouse=True)
def clean_database() -> Generator[None, None, None]:
    """Remove all tasks before and after each test for isolation."""
    with SessionLocal() as session:
        session.execute(delete(Task))
        session.commit()
    yield
    with SessionLocal() as session:
        session.execute(delete(Task))
        session.commit()


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Yield a direct database session for persistence checks."""
    with SessionLocal() as session:
        yield session


@pytest.fixture
def sample_payload() -> dict[str, str]:
    """Return a valid task payload for tests."""
    return {
        "title": "Write project README",
        "description": "Add setup steps and test commands.",
    }
