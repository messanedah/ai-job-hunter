"""Entité métier `CoverLetter` : lettre de motivation générée par Claude pour une offre."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True, slots=True)
class CoverLetter:
    """Lettre de motivation générée pour une offre donnée.

    Attributes:
        id: Identifiant en base, `None` avant la première persistance.
        job_id: Identifiant de l'offre ciblée.
        content: Texte intégral de la lettre.
        model_used: Identifiant du modèle Claude utilisé.
        generated_at: Horodatage de génération.
    """

    id: int | None
    job_id: int
    content: str
    model_used: str
    generated_at: datetime = field(default_factory=datetime.now)
