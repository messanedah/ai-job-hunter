"""Doublons de test (fakes) pour les ports de la couche application.

Ces fakes sont de véritables implémentations (pas des mocks) : simples, en mémoire, et
suffisantes pour tester l'orchestration des use cases sans dépendance externe.
"""

from __future__ import annotations

from datetime import datetime
from itertools import count

from job_hunter.application.dto import JobSummary
from job_hunter.application.ports.application_repository import ApplicationRepository
from job_hunter.application.ports.cover_letter_generation import (
    CoverLetterGenerationPort,
    CoverLetterResult,
)
from job_hunter.application.ports.cover_letter_repository import CoverLetterRepository
from job_hunter.application.ports.cv_text import CvTextPort
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.application.ports.job_search import JobSearchPort
from job_hunter.application.ports.score_repository import ScoreRepository
from job_hunter.application.ports.scoring import ScoringPort, ScoringResult
from job_hunter.domain.entities.application import Application
from job_hunter.domain.entities.cover_letter import CoverLetter
from job_hunter.domain.entities.job import Job
from job_hunter.domain.entities.score import JobScore
from job_hunter.domain.enums import ApplicationStatus, JobSource


class FakeJobRepository(JobRepository):
    def __init__(self, jobs: list[Job] | None = None) -> None:
        self._ids = count(1)
        self.jobs: dict[int, Job] = {}
        self.applications: dict[int, Application] = {}
        self.scores: dict[int, list[JobScore]] = {}
        self.cover_letters: dict[int, list[CoverLetter]] = {}
        for job in jobs or []:
            self.save(job)

    def save(self, job: Job) -> Job:
        job_id = job.id if job.id is not None else next(self._ids)
        saved = Job(
            id=job_id,
            source=job.source,
            external_id=job.external_id,
            title=job.title,
            company=job.company,
            location=job.location,
            url=job.url,
            description=job.description,
            posted_date=job.posted_date,
            fetched_at=job.fetched_at,
        )
        self.jobs[job_id] = saved
        return saved

    def get(self, job_id: int) -> Job | None:
        return self.jobs.get(job_id)

    def find_by_source(self, source: JobSource, external_id: str) -> Job | None:
        for job in self.jobs.values():
            if job.source is source and job.external_id == external_id:
                return job
        return None

    def get_summary(self, job_id: int) -> JobSummary | None:
        job = self.jobs.get(job_id)
        if job is None:
            return None
        return self._build_summary(job)

    def list_summaries(
        self,
        status: ApplicationStatus | None = None,
        min_score: int | None = None,
        source: JobSource | None = None,
    ) -> list[JobSummary]:
        summaries = [self._build_summary(job) for job in self.jobs.values()]
        if source is not None:
            summaries = [s for s in summaries if s.job.source is source]
        if status is not None:
            summaries = [s for s in summaries if s.application and s.application.status is status]
        if min_score is not None:
            summaries = [
                s for s in summaries if s.latest_score and s.latest_score.fit_score >= min_score
            ]
        return summaries

    def _build_summary(self, job: Job) -> JobSummary:
        assert job.id is not None
        job_scores = self.scores.get(job.id, [])
        job_letters = self.cover_letters.get(job.id, [])
        return JobSummary(
            job=job,
            latest_score=max(job_scores, key=lambda s: s.analyzed_at, default=None),
            application=self.applications.get(job.id),
            cover_letter=max(job_letters, key=lambda c: c.generated_at, default=None),
        )


class FakeApplicationRepository(ApplicationRepository):
    def __init__(self, job_repository: FakeJobRepository) -> None:
        self._job_repository = job_repository

    def create_default(self, job_id: int) -> Application:
        application = Application(
            id=job_id,
            job_id=job_id,
            status=ApplicationStatus.TO_APPLY,
            notes=None,
            applied_at=None,
            updated_at=datetime.now(),
        )
        self._job_repository.applications[job_id] = application
        return application

    def get(self, job_id: int) -> Application | None:
        return self._job_repository.applications.get(job_id)

    def update(self, application: Application) -> Application:
        self._job_repository.applications[application.job_id] = application
        return application


class FakeScoreRepository(ScoreRepository):
    def __init__(self, job_repository: FakeJobRepository) -> None:
        self._job_repository = job_repository
        self._ids = count(1)

    def save(self, score: JobScore) -> JobScore:
        saved = JobScore(
            id=next(self._ids),
            job_id=score.job_id,
            fit_score=score.fit_score,
            matching_skills=score.matching_skills,
            gaps=score.gaps,
            missing_ats_keywords=score.missing_ats_keywords,
            summary=score.summary,
            model_used=score.model_used,
            analyzed_at=score.analyzed_at,
        )
        self._job_repository.scores.setdefault(score.job_id, []).append(saved)
        return saved

    def get_latest(self, job_id: int) -> JobScore | None:
        scores = self._job_repository.scores.get(job_id, [])
        return max(scores, key=lambda s: s.analyzed_at, default=None)


class FakeCoverLetterRepository(CoverLetterRepository):
    def __init__(self, job_repository: FakeJobRepository) -> None:
        self._job_repository = job_repository
        self._ids = count(1)

    def save(self, cover_letter: CoverLetter) -> CoverLetter:
        saved = CoverLetter(
            id=next(self._ids),
            job_id=cover_letter.job_id,
            content=cover_letter.content,
            model_used=cover_letter.model_used,
            generated_at=cover_letter.generated_at,
        )
        self._job_repository.cover_letters.setdefault(cover_letter.job_id, []).append(saved)
        return saved

    def get_latest(self, job_id: int) -> CoverLetter | None:
        letters = self._job_repository.cover_letters.get(job_id, [])
        return max(letters, key=lambda c: c.generated_at, default=None)


class FakeJobSearchPort(JobSearchPort):
    def __init__(self, results: list[Job] | None = None) -> None:
        self._results = list(results or [])

    def search(
        self, keyword: str, location: str | None, country: str, max_results: int
    ) -> list[Job]:
        return self._results[:max_results]


class FakeScoringPort(ScoringPort):
    def __init__(self, result: ScoringResult | None = None) -> None:
        self._result = result or ScoringResult(
            fit_score=75,
            matching_skills=("SQL", "Python"),
            gaps=("Power BI avancé",),
            missing_ats_keywords=("Tableau",),
            summary="Bonne adéquation générale.",
            model_used="claude-sonnet-5",
        )

    def score(self, job: Job, cv_text: str) -> ScoringResult:
        return self._result


class FakeCoverLetterGenerationPort(CoverLetterGenerationPort):
    def __init__(self, result: CoverLetterResult | None = None) -> None:
        self._result = result or CoverLetterResult(
            content="Madame, Monsieur,\n\nJe vous soumets ma candidature...",
            model_used="claude-sonnet-5",
        )

    def generate(self, job: Job, cv_text: str) -> CoverLetterResult:
        return self._result


class FakeCvTextPort(CvTextPort):
    def __init__(self, text: str = "CV de Messan Edah, analyste de données.") -> None:
        self._text = text
        self.refresh_calls = 0

    def get_text(self) -> str:
        return self._text

    def refresh(self) -> str:
        self.refresh_calls += 1
        return self._text
