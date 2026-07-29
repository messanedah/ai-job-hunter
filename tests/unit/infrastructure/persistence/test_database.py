from __future__ import annotations

from sqlalchemy.orm import sessionmaker

from job_hunter.infrastructure.persistence.database import create_session_factory


class TestCreateSessionFactory:
    def test_returns_a_sessionmaker(self) -> None:
        factory = create_session_factory("postgresql+psycopg2://user:pass@localhost/db")

        assert isinstance(factory, sessionmaker)
