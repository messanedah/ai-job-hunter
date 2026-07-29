"""Conversions entre entités du domaine et modèles ORM SQLAlchemy."""

from __future__ import annotations

from job_hunter.domain.entities.application import Application
from job_hunter.domain.entities.cover_letter import CoverLetter
from job_hunter.domain.entities.job import Job
from job_hunter.domain.entities.score import JobScore
from job_hunter.domain.enums import ApplicationStatus, JobSource
from job_hunter.infrastructure.persistence.models import (
    ApplicationModel,
    CoverLetterModel,
    JobModel,
    ScoreModel,
)


def to_job_model(job: Job) -> JobModel:
    return JobModel(
        source=job.source.value,
        external_id=job.external_id,
        title=job.title,
        company=job.company,
        location=job.location,
        url=job.url,
        description=job.description,
        posted_date=job.posted_date,
        fetched_at=job.fetched_at,
    )


def to_job_entity(model: JobModel) -> Job:
    return Job(
        id=model.id,
        source=JobSource(model.source),
        external_id=model.external_id,
        title=model.title,
        company=model.company,
        location=model.location,
        url=model.url,
        description=model.description,
        posted_date=model.posted_date,
        fetched_at=model.fetched_at,
    )


def to_score_model(score: JobScore) -> ScoreModel:
    return ScoreModel(
        job_id=score.job_id,
        fit_score=score.fit_score,
        matching_skills=list(score.matching_skills),
        gaps=list(score.gaps),
        missing_keywords=list(score.missing_ats_keywords),
        summary=score.summary,
        model_used=score.model_used,
    )


def to_score_entity(model: ScoreModel) -> JobScore:
    return JobScore(
        id=model.id,
        job_id=model.job_id,
        fit_score=model.fit_score,
        matching_skills=tuple(model.matching_skills),
        gaps=tuple(model.gaps),
        missing_ats_keywords=tuple(model.missing_keywords),
        summary=model.summary or "",
        model_used=model.model_used,
        analyzed_at=model.analyzed_at,
    )


def to_application_entity(model: ApplicationModel) -> Application:
    return Application(
        id=model.id,
        job_id=model.job_id,
        status=ApplicationStatus(model.status),
        notes=model.notes,
        applied_at=model.applied_at,
        updated_at=model.updated_at,
    )


def to_cover_letter_model(letter: CoverLetter) -> CoverLetterModel:
    return CoverLetterModel(
        job_id=letter.job_id,
        content=letter.content,
        model_used=letter.model_used,
    )


def to_cover_letter_entity(model: CoverLetterModel) -> CoverLetter:
    return CoverLetter(
        id=model.id,
        job_id=model.job_id,
        content=model.content,
        model_used=model.model_used,
        generated_at=model.generated_at,
    )
