"""Port d'analyse IA de pertinence d'une offre par rapport au CV."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from job_hunter.domain.entities.job import Job


@dataclass(frozen=True, slots=True)
class ScoringResult:
    """Résultat brut d'une analyse IA, avant assemblage en `JobScore` par le cas d'usage."""

    fit_score: int
    matching_skills: tuple[str, ...]
    gaps: tuple[str, ...]
    missing_ats_keywords: tuple[str, ...]
    summary: str
    model_used: str


class ScoringPort(ABC):
    """Évalue la pertinence d'une offre par rapport au CV via un modèle de langage.

    Implémentation concrète : `infrastructure.claude.ClaudeScoringClient`.
    """

    @abstractmethod
    def score(self, job: Job, cv_text: str) -> ScoringResult:
        """Analyse `job` par rapport à `cv_text` et retourne un `ScoringResult`."""
        raise NotImplementedError
