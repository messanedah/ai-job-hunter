"""Cas d'usage : génération d'une lettre de motivation personnalisée pour une offre."""

from __future__ import annotations

from job_hunter.application.ports.cover_letter_generation import CoverLetterGenerationPort
from job_hunter.application.ports.cover_letter_repository import CoverLetterRepository
from job_hunter.application.ports.cv_text import CvTextPort
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.domain.entities.cover_letter import CoverLetter
from job_hunter.domain.exceptions import JobNotFoundError


class GenerateCoverLetterUseCase:
    """Génère une lettre de motivation, en réutilisant une lettre existante sauf `force=True`."""

    def __init__(
        self,
        job_repository: JobRepository,
        cover_letter_repository: CoverLetterRepository,
        cover_letter_port: CoverLetterGenerationPort,
        cv_text_port: CvTextPort,
    ) -> None:
        self._job_repository = job_repository
        self._cover_letter_repository = cover_letter_repository
        self._cover_letter_port = cover_letter_port
        self._cv_text_port = cv_text_port

    def execute(self, job_id: int, force: bool = False) -> CoverLetter:
        job = self._job_repository.get(job_id)
        if job is None:
            raise JobNotFoundError(job_id)

        if not force:
            existing = self._cover_letter_repository.get_latest(job_id)
            if existing is not None:
                return existing

        cv_text = self._cv_text_port.get_text()
        result = self._cover_letter_port.generate(job, cv_text)
        letter = CoverLetter(
            id=None, job_id=job_id, content=result.content, model_used=result.model_used
        )
        return self._cover_letter_repository.save(letter)
