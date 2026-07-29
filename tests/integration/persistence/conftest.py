"""Fixtures partagées pour les tests d'intégration de la couche persistence.

Nécessite une base PostgreSQL démarrée (`docker compose up -d`, voir `docker-compose.yml` à la
racine) et une base **dédiée aux tests**, séparée de celle utilisée pour l'usage réel du CLI
(voir `.env.example` / README : `createdb job_hunter_test`). Les tests ne suppriment jamais le
schéma géré par Alembic, mais `_clean_tables` vide la table `jobs` (et, par CASCADE,
`scores`/`applications`/`cover_letters`) après **chaque** test — pointer `DATABASE_URL` sur la
base réelle détruirait silencieusement les offres et candidatures suivies. C'est exactement ce
qui est arrivé une première fois sur ce projet (le défaut pointait par erreur vers la même base
que le CLI) : le garde-fou ci-dessous empêche que ça se reproduise.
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

DEFAULT_TEST_DATABASE_URL = (
    "postgresql+psycopg2://job_hunter:job_hunter@localhost:5432/job_hunter_test"
)
# Nom de la base utilisée pour l'usage réel (CLI/dashboard) — jamais une cible valide pour les
# tests d'intégration, qui vident leurs tables après chaque test (voir _clean_tables ci-dessous).
_REAL_DATABASE_NAME = "job_hunter"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    database_url = os.environ.get("DATABASE_URL", DEFAULT_TEST_DATABASE_URL)
    if database_url.rsplit("/", 1)[-1] == _REAL_DATABASE_NAME:
        raise RuntimeError(
            f"DATABASE_URL pointe vers '{_REAL_DATABASE_NAME}' (la base de l'usage réel) : les "
            "tests d'intégration vident leurs tables après chaque test et détruiraient tes "
            "offres/candidatures suivies. Utilise une base séparée (ex : 'job_hunter_test', "
            "voir .env.example) pour lancer les tests."
        )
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
