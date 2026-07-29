"""Configuration SQLAlchemy 2 : base déclarative et factory de session.

Un seul `sessionmaker` est créé par processus (via `create_session_factory`), injecté ensuite
dans les repositories — jamais de session/engine global implicite, pour rester testable et pour
permettre plusieurs configurations (prod, tests d'intégration) dans le même processus si besoin.
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Base déclarative commune à tous les modèles ORM de l'agent."""


def create_session_factory(database_url: str) -> sessionmaker[Session]:
    """Crée un engine SQLAlchemy et retourne son `sessionmaker`."""
    engine = create_engine(database_url, pool_pre_ping=True, future=True)
    return sessionmaker(bind=engine, expire_on_commit=False)
