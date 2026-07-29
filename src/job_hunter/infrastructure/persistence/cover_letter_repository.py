"""Implémentation PostgreSQL du port `CoverLetterRepository` (SQLAlchemy 2)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from job_hunter.application.ports.cover_letter_repository import CoverLetterRepository
from job_hunter.domain.entities.cover_letter import CoverLetter
from job_hunter.infrastructure.persistence.mappers import (
    to_cover_letter_entity,
    to_cover_letter_model,
)
from job_hunter.infrastructure.persistence.models import CoverLetterModel


class PostgresCoverLetterRepository(CoverLetterRepository):
    """Persiste des `CoverLetter` dans PostgreSQL, historique conservé par offre."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, cover_letter: CoverLetter) -> CoverLetter:
        with self._session_factory() as session:
            model = to_cover_letter_model(cover_letter)
            session.add(model)
            session.commit()
            session.refresh(model)
            return to_cover_letter_entity(model)

    def get_latest(self, job_id: int) -> CoverLetter | None:
        with self._session_factory() as session:
            model = session.execute(
                select(CoverLetterModel)
                .where(CoverLetterModel.job_id == job_id)
                .order_by(CoverLetterModel.generated_at.desc())
                .limit(1)
            ).scalar_one_or_none()
            return to_cover_letter_entity(model) if model else None
