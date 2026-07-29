"""Objets de lecture composés (read models), utilisés par les cas d'usage de consultation.

Contrairement aux entités du domaine, ces objets ne représentent pas une règle métier : ils
assemblent plusieurs entités pour l'affichage (CLI, dashboard) et n'ont pas de validation propre.
"""

from __future__ import annotations

from dataclasses import dataclass

from job_hunter.domain.entities.application import Application
from job_hunter.domain.entities.cover_letter import CoverLetter
from job_hunter.domain.entities.job import Job
from job_hunter.domain.entities.score import JobScore


@dataclass(frozen=True, slots=True)
class JobSummary:
    """Une offre avec son dernier score et sa candidature associée, pour l'affichage."""

    job: Job
    latest_score: JobScore | None
    application: Application | None
    cover_letter: CoverLetter | None = None
