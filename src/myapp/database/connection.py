from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


class InMemoryConnection:
    """Placeholder connection object. This app has no real datastore -
    repositories hold state in-process. Kept as a seam so a real DB
    (SQLAlchemy session, etc.) could be swapped in without changing callers.
    """

    def __init__(self, dsn: str = "memory://local") -> None:
        self.dsn = dsn
        self.is_connected = True

    def close(self) -> None:
        self.is_connected = False


class DatabaseConnection:
    """Illustrative real-SQLAlchemy engine/session manager - kept isolated,
    not wired into `UserRepository`/`ProductRepository` (which stay on
    `InMemoryConnection`). Demonstrates the technique: lazy engine creation,
    `pool_pre_ping` health-checking, and a clean `disconnect()` that fully
    resets state so a subsequent `connect()` rebuilds from scratch.
    """

    def __init__(self, database_url: str, echo: bool = False) -> None:
        self.database_url = database_url
        self.echo = echo
        self._engine: Engine | None = None
        self._session_factory: sessionmaker | None = None

    def connect(self) -> Engine:
        if not self._engine:
            self._engine = create_engine(self.database_url, echo=self.echo, pool_pre_ping=True)
            self._session_factory = sessionmaker(bind=self._engine)
        return self._engine

    def get_session(self) -> Session:
        if not self._session_factory:
            self.connect()
        assert self._session_factory is not None
        return self._session_factory()

    def disconnect(self) -> None:
        if self._engine:
            self._engine.dispose()
            self._engine = None
            self._session_factory = None
