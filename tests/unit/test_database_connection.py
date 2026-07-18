from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from myapp.database.connection import DatabaseConnection

pytestmark = pytest.mark.unit


class TestDatabaseConnection:
    def test_connect_lazily_creates_engine(self):
        conn = DatabaseConnection("sqlite:///:memory:")
        assert conn._engine is None

        engine = conn.connect()

        assert engine is not None
        assert conn._engine is engine
        conn.disconnect()

    def test_connect_is_idempotent(self):
        conn = DatabaseConnection("sqlite:///:memory:")
        first = conn.connect()
        second = conn.connect()
        assert first is second
        conn.disconnect()

    def test_get_session_returns_working_session(self):
        conn = DatabaseConnection("sqlite:///:memory:")
        session = conn.get_session()

        assert isinstance(session, Session)
        result = session.execute(text("SELECT 1")).scalar()
        assert result == 1

        session.close()
        conn.disconnect()

    def test_disconnect_resets_engine_and_session_factory(self):
        conn = DatabaseConnection("sqlite:///:memory:")
        conn.connect()

        conn.disconnect()

        assert conn._engine is None
        assert conn._session_factory is None

    def test_connect_after_disconnect_rebuilds_from_scratch(self):
        conn = DatabaseConnection("sqlite:///:memory:")
        first_engine = conn.connect()
        conn.disconnect()

        second_engine = conn.connect()

        assert second_engine is not first_engine
        conn.disconnect()
