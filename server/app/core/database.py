"""SQLite engine, session factory and table creation."""

from collections.abc import Iterator
from sqlite3 import Connection as SQLiteConnection
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from server.app.core.config import settings

engine = create_engine(
    f"sqlite:///{settings.database_path}",
    # FastAPI runs synchronous endpoints in a thread pool.
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _enable_foreign_keys(dbapi_connection, _connection_record) -> None:
    # SQLite ignores foreign key constraints unless enabled per connection.
    if isinstance(dbapi_connection, SQLiteConnection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """FastAPI dependency that provides one session per request."""
    with SessionLocal() as db:
        yield db


DbSession = Annotated[Session, Depends(get_db)]


def init_db() -> None:
    """Create all tables that do not exist yet."""
    from server.app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
