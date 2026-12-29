"""Database engine, session factory and table setup."""

import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DEFAULT_DATABASE_URL = "sqlite:///./taskmanager.db"

DATABASE_URL = os.getenv("TASKMANAGER_DATABASE_URL", DEFAULT_DATABASE_URL)

# SQLite needs this setting when sessions are used from different threads.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""


def create_tables() -> None:
    """Create database tables if they do not exist yet."""
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and close it safely after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
