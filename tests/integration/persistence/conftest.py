"""Fixtures partagées pour les tests d'intégration de la couche persistence.

Nécessite une base PostgreSQL démarrée (`docker compose up -d`, voir `docker-compose.yml` à la
racine) et éventuellement la variable d'environnement `DATABASE_URL` (sinon, valeur par défaut
alignée sur `docker-compose.yml`). Les tests ne suppriment jamais le schéma géré par Alembic —
seules les lignes sont vidées entre les tests (voir `montreal-open-data-pipeline`, régression
similaire déjà rencontrée sur ce point).
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from job_hunter.infrastructure.persistence import models  # noqa: F401 - enregistre les modèles
from job_hunter.infrastructure.persistence.database import Base
from job_hunter.infrastructure.persistence.models import JobModel

DEFAULT_TEST_DATABASE_URL = "postgresql+psycopg2://job_hunter:job_hunter@localhost:5432/job_hunter"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    database_url = os.environ.get("DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
    engine = create_engine(database_url, future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture(autouse=True)
def _clean_tables(engine: Engine) -> Iterator[None]:
    """Vide `jobs` avant chaque test (le `CASCADE` des FK vide scores/applications/lettres)."""
    yield
    with engine.begin() as connection:
        connection.execute(JobModel.__table__.delete())
