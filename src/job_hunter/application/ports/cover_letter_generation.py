"""Port de génération IA de lettre de motivation personnalisée."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from job_hunter.domain.entities.job import Job


@dataclass(frozen=True, slots=True)
class CoverLetterResult:
    """Résultat brut d'une génération IA, avant assemblage en `CoverLetter` par le cas d'usage."""

    content: str
    model_used: str


class CoverLetterGenerationPort(ABC):
    """Génère une lettre de motivation personnalisée via un modèle de langage.

    Implémentation concrète : `infrastructure.claude.ClaudeCoverLetterClient`.
    """

    @abstractmethod
    def generate(self, job: Job, cv_text: str) -> CoverLetterResult:
        """Rédige une lettre de motivation pour `job`, personnalisée avec `cv_text`."""
        raise NotImplementedError
