"""Implémentation PostgreSQL du port `JobRepository` (SQLAlchemy 2)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from job_hunter.application.dto import JobSummary
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import ApplicationStatus, JobSource
from job_hunter.infrastructure.persistence.mappers import (
    to_application_entity,
    to_cover_letter_entity,
    to_job_entity,
    to_job_model,
    to_score_entity,
)
from job_hunter.infrastructure.persistence.models import JobModel


class PostgresJobRepository(JobRepository):
    """Persiste des `Job` et assemble les vues consolidées (`JobSummary`) pour la consultation.

    Le volume attendu (recherche d'emploi personnelle : dizaines à quelques centaines d'offres)
    ne justifie pas une requête SQL agrégée pour les filtres de `list_summaries` : les lignes sont
    chargées une fois puis filtrées en mémoire, ce qui garde le mapping simple et lisible.
    """

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, job: Job) -> Job:
        with self._session_factory() as session:
            model = to_job_model(job)
            session.add(model)
            session.commit()
            session.refresh(model)
            return to_job_entity(model)

    def get(self, job_id: int) -> Job | None:
        with self._session_factory() as session:
            model = session.get(JobModel, job_id)
            return to_job_entity(model) if model else None

    def find_by_source(self, source: JobSource, external_id: str) -> Job | None:
        with self._session_factory() as session:
            model = session.execute(
                select(JobModel).where(
                    JobModel.source == source.value, JobModel.external_id == external_id
                )
            ).scalar_one_or_none()
            return to_job_entity(model) if model else None

    def get_summary(self, job_id: int) -> JobSummary | None:
        with self._session_factory() as session:
            model = session.get(JobModel, job_id)
            if model is None:
                return None
            return self._to_summary(model)

    def list_summaries(
        self,
        status: ApplicationStatus | None = None,
        min_score: int | None = None,
        source: JobSource | None = None,
    ) -> list[JobSummary]:
        with self._session_factory() as session:
            stmt = select(JobModel)
            if source is not None:
                stmt = stmt.where(JobModel.source == source.value)
            models = session.execute(stmt.order_by(JobModel.created_at.desc())).scalars().all()
            summaries = [self._to_summary(model) for model in models]

        if status is not None:
            summaries = [s for s in summaries if s.application and s.application.status == status]
        if min_score is not None:
            summaries = [
                s for s in summaries if s.latest_score and s.latest_score.fit_score >= min_score
            ]
        return summaries

    @staticmethod
    def _to_summary(model: JobModel) -> JobSummary:
        latest_score_model = max(model.scores, key=lambda s: s.analyzed_at, default=None)
        latest_letter_model = max(model.cover_letters, key=lambda c: c.generated_at, default=None)
        return JobSummary(
            job=to_job_entity(model),
            latest_score=to_score_entity(latest_score_model) if latest_score_model else None,
            application=(
                to_application_entity(model.application) if model.application is not None else None
            ),
            cover_letter=(
                to_cover_letter_entity(latest_letter_model) if latest_letter_model else None
            ),
        )
