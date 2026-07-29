"""Implémentation PostgreSQL du port `ApplicationRepository` (SQLAlchemy 2)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from job_hunter.application.ports.application_repository import ApplicationRepository
from job_hunter.domain.entities.application import Application
from job_hunter.domain.enums import ApplicationStatus
from job_hunter.infrastructure.persistence.mappers import to_application_entity
from job_hunter.infrastructure.persistence.models import ApplicationModel


class PostgresApplicationRepository(ApplicationRepository):
    """Persiste des `Application` dans PostgreSQL, une ligne par offre."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def create_default(self, job_id: int) -> Application:
        with self._session_factory() as session:
            model = ApplicationModel(job_id=job_id, status=ApplicationStatus.TO_APPLY.value)
            session.add(model)
            session.commit()
            session.refresh(model)
            return to_application_entity(model)

    def get(self, job_id: int) -> Application | None:
        with self._session_factory() as session:
            model = session.execute(
                select(ApplicationModel).where(ApplicationModel.job_id == job_id)
            ).scalar_one_or_none()
            return to_application_entity(model) if model else None

    def update(self, application: Application) -> Application:
        with self._session_factory() as session:
            model = session.execute(
                select(ApplicationModel).where(ApplicationModel.job_id == application.job_id)
            ).scalar_one()
            model.status = application.status.value
            model.notes = application.notes
            model.applied_at = application.applied_at
            model.updated_at = application.updated_at
            session.commit()
            session.refresh(model)
            return to_application_entity(model)
