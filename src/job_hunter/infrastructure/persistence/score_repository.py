"""Implémentation PostgreSQL du port `ScoreRepository` (SQLAlchemy 2)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from job_hunter.application.ports.score_repository import ScoreRepository
from job_hunter.domain.entities.score import JobScore
from job_hunter.infrastructure.persistence.mappers import to_score_entity, to_score_model
from job_hunter.infrastructure.persistence.models import ScoreModel


class PostgresScoreRepository(ScoreRepository):
    """Persiste des `JobScore` dans PostgreSQL, historique conservé par offre."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, score: JobScore) -> JobScore:
        with self._session_factory() as session:
            model = to_score_model(score)
            session.add(model)
            session.commit()
            session.refresh(model)
            return to_score_entity(model)

    def get_latest(self, job_id: int) -> JobScore | None:
        with self._session_factory() as session:
            model = session.execute(
                select(ScoreModel)
                .where(ScoreModel.job_id == job_id)
                .order_by(ScoreModel.analyzed_at.desc())
                .limit(1)
            ).scalar_one_or_none()
            return to_score_entity(model) if model else None
