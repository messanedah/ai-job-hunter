"""Assemble les implémentations concrètes (infrastructure) à partir de la configuration.

Composition root de la CLI : le seul module qui construit des objets d'infrastructure réels.
Les tests remplacent ces fonctions par monkeypatch (`container.get_job_repository = ...`) pour
injecter des fakes, sans jamais toucher aux commandes Typer elles-mêmes.
"""

from __future__ import annotations

from functools import lru_cache

from sqlalchemy.orm import Session, sessionmaker

from job_hunter.application.ports.application_repository import ApplicationRepository
from job_hunter.application.ports.cover_letter_generation import CoverLetterGenerationPort
from job_hunter.application.ports.cover_letter_repository import CoverLetterRepository
from job_hunter.application.ports.cv_text import CvTextPort
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.application.ports.job_search import JobSearchPort
from job_hunter.application.ports.score_repository import ScoreRepository
from job_hunter.application.ports.scoring import ScoringPort
from job_hunter.infrastructure.adzuna.client import AdzunaClient
from job_hunter.infrastructure.claude.cover_letter_client import ClaudeCoverLetterClient
from job_hunter.infrastructure.claude.scoring_client import ClaudeScoringClient
from job_hunter.infrastructure.config.settings import Settings
from job_hunter.infrastructure.cv.docx_extractor import DocxCvTextExtractor
from job_hunter.infrastructure.ollama.cover_letter_client import OllamaCoverLetterClient
from job_hunter.infrastructure.ollama.scoring_client import OllamaScoringClient
from job_hunter.infrastructure.persistence.application_repository import (
    PostgresApplicationRepository,
)
from job_hunter.infrastructure.persistence.cover_letter_repository import (
    PostgresCoverLetterRepository,
)
from job_hunter.infrastructure.persistence.database import create_session_factory
from job_hunter.infrastructure.persistence.job_repository import PostgresJobRepository
from job_hunter.infrastructure.persistence.score_repository import PostgresScoreRepository


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    return create_session_factory(get_settings().database_url)


def get_job_repository() -> JobRepository:
    return PostgresJobRepository(_session_factory())


def get_application_repository() -> ApplicationRepository:
    return PostgresApplicationRepository(_session_factory())


def get_score_repository() -> ScoreRepository:
    return PostgresScoreRepository(_session_factory())


def get_cover_letter_repository() -> CoverLetterRepository:
    return PostgresCoverLetterRepository(_session_factory())


def get_job_search() -> JobSearchPort:
    settings = get_settings()
    return AdzunaClient(app_id=settings.adzuna_app_id, app_key=settings.adzuna_app_key)


def get_cv_text_port() -> CvTextPort:
    return DocxCvTextExtractor(get_settings().cv_docx_path)


def get_scoring_port() -> ScoringPort:
    settings = get_settings()
    if settings.llm_provider == "ollama":
        return OllamaScoringClient(base_url=settings.ollama_base_url, model=settings.ollama_model)
    return ClaudeScoringClient(api_key=settings.anthropic_api_key, model=settings.claude_model)


def get_cover_letter_port() -> CoverLetterGenerationPort:
    settings = get_settings()
    if settings.llm_provider == "ollama":
        return OllamaCoverLetterClient(
            base_url=settings.ollama_base_url, model=settings.ollama_model
        )
    return ClaudeCoverLetterClient(api_key=settings.anthropic_api_key, model=settings.claude_model)
