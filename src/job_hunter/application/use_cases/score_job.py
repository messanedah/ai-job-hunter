"""Cas d'usage : analyse IA de pertinence d'une offre par rapport au CV.

Une offre n'a pas de commande d'édition dans cet outil : sa description est donc immuable après
création, ce qui rend un score existant valide indéfiniment — pas besoin de comparer un hash de
contenu, seul `force=True` déclenche une ré-analyse.
"""

from __future__ import annotations

from job_hunter.application.ports.cv_text import CvTextPort
from job_hunter.application.ports.job_repository import JobRepository
from job_hunter.application.ports.score_repository import ScoreRepository
from job_hunter.application.ports.scoring import ScoringPort
from job_hunter.domain.entities.score import JobScore
from job_hunter.domain.exceptions import JobNotFoundError


class ScoreJobUseCase:
    """Score une offre par rapport au CV, en réutilisant un score existant sauf `force=True`."""

    def __init__(
        self,
        job_repository: JobRepository,
        score_repository: ScoreRepository,
        scoring_port: ScoringPort,
        cv_text_port: CvTextPort,
    ) -> None:
        self._job_repository = job_repository
        self._score_repository = score_repository
        self._scoring_port = scoring_port
        self._cv_text_port = cv_text_port

    def execute(self, job_id: int, force: bool = False) -> JobScore:
        job = self._job_repository.get(job_id)
        if job is None:
            raise JobNotFoundError(job_id)

        if not force:
            existing = self._score_repository.get_latest(job_id)
            if existing is not None:
                return existing

        cv_text = self._cv_text_port.get_text()
        result = self._scoring_port.score(job, cv_text)
        score = JobScore(
            id=None,
            job_id=job_id,
            fit_score=result.fit_score,
            matching_skills=result.matching_skills,
            gaps=result.gaps,
            missing_ats_keywords=result.missing_ats_keywords,
            summary=result.summary,
            model_used=result.model_used,
        )
        return self._score_repository.save(score)
