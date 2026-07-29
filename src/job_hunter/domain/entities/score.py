"""Entité métier `JobScore` : résultat de l'analyse IA de pertinence d'une offre."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from job_hunter.domain.exceptions import InvalidScoreDataError

MIN_SCORE = 0
MAX_SCORE = 100


@dataclass(frozen=True, slots=True)
class JobScore:
    """Score de pertinence d'une offre par rapport au CV, produit par Claude.

    Attributes:
        id: Identifiant en base, `None` avant la première persistance.
        job_id: Identifiant de l'offre analysée.
        fit_score: Score d'adéquation, de 0 à 100.
        matching_skills: Compétences du CV qui correspondent à l'offre.
        gaps: Écarts identifiés entre le profil et l'offre.
        missing_ats_keywords: Mots-clés ATS présents dans l'offre mais absents du CV.
        summary: Résumé court de l'analyse.
        model_used: Identifiant du modèle Claude utilisé.
        analyzed_at: Horodatage de l'analyse.
    """

    id: int | None
    job_id: int
    fit_score: int
    matching_skills: tuple[str, ...] = field(default_factory=tuple)
    gaps: tuple[str, ...] = field(default_factory=tuple)
    missing_ats_keywords: tuple[str, ...] = field(default_factory=tuple)
    summary: str = ""
    model_used: str = ""
    analyzed_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        if not (MIN_SCORE <= self.fit_score <= MAX_SCORE):
            raise InvalidScoreDataError(
                "fit_score", f"doit être compris entre {MIN_SCORE} et {MAX_SCORE}"
            )
