"""Tests d'intégration des repositories PostgreSQL (`jobs`, `applications`, `scores`, `lettres`).

Nécessitent une vraie base PostgreSQL (`docker compose up -d`, puis `pytest -m integration`).
"""

from __future__ import annotations

from datetime import datetime

import pytest
from sqlalchemy.orm import Session, sessionmaker

from job_hunter.domain.entities.cover_letter import CoverLetter
from job_hunter.domain.entities.job import Job
from job_hunter.domain.entities.score import JobScore
from job_hunter.domain.enums import ApplicationStatus, JobSource
from job_hunter.infrastructure.persistence.application_repository import (
    PostgresApplicationRepository,
)
from job_hunter.infrastructure.persistence.cover_letter_repository import (
    PostgresCoverLetterRepository,
)
from job_hunter.infrastructure.persistence.job_repository import PostgresJobRepository
from job_hunter.infrastructure.persistence.score_repository import PostgresScoreRepository

pytestmark = pytest.mark.integration


def make_job(source: JobSource = JobSource.MANUAL, **overrides: object) -> Job:
    defaults: dict[str, object] = {
        "id": None,
        "source": source,
        "external_id": "adzuna-1" if source is JobSource.ADZUNA else None,
        "title": "Analyste de données",
        "company": "Acme inc.",
        "location": "Québec, QC",
        "url": "https://example.com/job",
        "description": "Description complète de l'offre.",
        "posted_date": None,
        "fetched_at": datetime(2026, 7, 28, 12, 0, 0),
    }
    defaults.update(overrides)
    return Job(**defaults)  # type: ignore[arg-type]


class TestJobRepository:
    def test_save_assigns_id(self, session_factory: sessionmaker[Session]) -> None:
        repo = PostgresJobRepository(session_factory)

        saved = repo.save(make_job())

        assert saved.id is not None

    def test_get_returns_none_for_unknown_job(self, session_factory: sessionmaker[Session]) -> None:
        repo = PostgresJobRepository(session_factory)

        assert repo.get(999_999) is None

    def test_get_returns_saved_job(self, session_factory: sessionmaker[Session]) -> None:
        repo = PostgresJobRepository(session_factory)
        saved = repo.save(make_job())

        found = repo.get(saved.id)  # type: ignore[arg-type]

        assert found is not None
        assert found.title == "Analyste de données"

    def test_find_by_source_deduplicates_adzuna_jobs(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        repo = PostgresJobRepository(session_factory)
        repo.save(make_job(source=JobSource.ADZUNA, external_id="adzuna-1"))

        found = repo.find_by_source(JobSource.ADZUNA, "adzuna-1")

        assert found is not None

    def test_find_by_source_returns_none_when_unknown(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        repo = PostgresJobRepository(session_factory)

        assert repo.find_by_source(JobSource.ADZUNA, "unknown") is None


class TestJobSummary:
    def test_summary_includes_latest_score_and_application(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        job_repo = PostgresJobRepository(session_factory)
        application_repo = PostgresApplicationRepository(session_factory)
        score_repo = PostgresScoreRepository(session_factory)
        letter_repo = PostgresCoverLetterRepository(session_factory)

        saved_job = job_repo.save(make_job())
        assert saved_job.id is not None
        application_repo.create_default(saved_job.id)
        score_repo.save(
            JobScore(id=None, job_id=saved_job.id, fit_score=82, model_used="claude-sonnet-5")
        )
        letter_repo.save(
            CoverLetter(
                id=None,
                job_id=saved_job.id,
                content="Madame, Monsieur...",
                model_used="claude-sonnet-5",
            )
        )

        summary = job_repo.get_summary(saved_job.id)

        assert summary is not None
        assert summary.latest_score is not None
        assert summary.latest_score.fit_score == 82
        assert summary.application is not None
        assert summary.application.status is ApplicationStatus.TO_APPLY
        assert summary.cover_letter is not None

    def test_get_summary_returns_none_for_unknown_job(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        job_repo = PostgresJobRepository(session_factory)

        assert job_repo.get_summary(999_999) is None

    def test_list_summaries_filters_by_min_score(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        job_repo = PostgresJobRepository(session_factory)
        score_repo = PostgresScoreRepository(session_factory)

        low = job_repo.save(make_job(title="Poste peu pertinent"))
        high = job_repo.save(make_job(title="Poste très pertinent"))
        assert low.id is not None and high.id is not None
        score_repo.save(JobScore(id=None, job_id=low.id, fit_score=30, model_used="sonnet-5"))
        score_repo.save(JobScore(id=None, job_id=high.id, fit_score=90, model_used="sonnet-5"))

        summaries = job_repo.list_summaries(min_score=80)

        assert [s.job.id for s in summaries] == [high.id]

    def test_list_summaries_filters_by_source(self, session_factory: sessionmaker[Session]) -> None:
        job_repo = PostgresJobRepository(session_factory)
        manual = job_repo.save(make_job(source=JobSource.MANUAL))
        job_repo.save(make_job(source=JobSource.ADZUNA, external_id="adzuna-99"))

        summaries = job_repo.list_summaries(source=JobSource.MANUAL)

        assert [s.job.id for s in summaries] == [manual.id]

    def test_list_summaries_filters_by_status(self, session_factory: sessionmaker[Session]) -> None:
        job_repo = PostgresJobRepository(session_factory)
        application_repo = PostgresApplicationRepository(session_factory)
        to_apply = job_repo.save(make_job(title="À postuler"))
        applied = job_repo.save(make_job(title="Déjà postulé"))
        assert to_apply.id is not None and applied.id is not None
        application_repo.create_default(to_apply.id)
        application = application_repo.create_default(applied.id)
        application_repo.update(application.with_status(ApplicationStatus.APPLIED))

        summaries = job_repo.list_summaries(status=ApplicationStatus.APPLIED)

        assert [s.job.id for s in summaries] == [applied.id]


class TestApplicationRepository:
    def test_create_default_sets_to_apply_status(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        job_repo = PostgresJobRepository(session_factory)
        application_repo = PostgresApplicationRepository(session_factory)
        saved_job = job_repo.save(make_job())
        assert saved_job.id is not None

        application = application_repo.create_default(saved_job.id)

        assert application.status is ApplicationStatus.TO_APPLY

    def test_update_persists_new_status(self, session_factory: sessionmaker[Session]) -> None:
        job_repo = PostgresJobRepository(session_factory)
        application_repo = PostgresApplicationRepository(session_factory)
        saved_job = job_repo.save(make_job())
        assert saved_job.id is not None
        application = application_repo.create_default(saved_job.id)

        updated = application.with_status(ApplicationStatus.APPLIED, notes="Envoyée")
        application_repo.update(updated)

        reloaded = application_repo.get(saved_job.id)
        assert reloaded is not None
        assert reloaded.status is ApplicationStatus.APPLIED
        assert reloaded.notes == "Envoyée"


class TestScoreRepository:
    def test_get_latest_returns_most_recent_score(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        job_repo = PostgresJobRepository(session_factory)
        score_repo = PostgresScoreRepository(session_factory)
        saved_job = job_repo.save(make_job())
        assert saved_job.id is not None

        score_repo.save(JobScore(id=None, job_id=saved_job.id, fit_score=50, model_used="sonnet-5"))
        score_repo.save(JobScore(id=None, job_id=saved_job.id, fit_score=95, model_used="sonnet-5"))

        latest = score_repo.get_latest(saved_job.id)

        assert latest is not None
        assert latest.fit_score == 95

    def test_get_latest_returns_none_when_no_score_exists(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        score_repo = PostgresScoreRepository(session_factory)

        assert score_repo.get_latest(999_999) is None


class TestCoverLetterRepository:
    def test_get_latest_returns_most_recent_letter(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        job_repo = PostgresJobRepository(session_factory)
        letter_repo = PostgresCoverLetterRepository(session_factory)
        saved_job = job_repo.save(make_job())
        assert saved_job.id is not None

        letter_repo.save(
            CoverLetter(id=None, job_id=saved_job.id, content="Brouillon 1", model_used="sonnet-5")
        )
        letter_repo.save(
            CoverLetter(id=None, job_id=saved_job.id, content="Brouillon 2", model_used="sonnet-5")
        )

        latest = letter_repo.get_latest(saved_job.id)

        assert latest is not None
        assert latest.content == "Brouillon 2"

    def test_get_latest_returns_none_when_no_letter_exists(
        self, session_factory: sessionmaker[Session]
    ) -> None:
        letter_repo = PostgresCoverLetterRepository(session_factory)

        assert letter_repo.get_latest(999_999) is None
