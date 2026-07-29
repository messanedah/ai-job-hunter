"""Entité métier `Job` : une offre d'emploi, agrégée via Adzuna ou ajoutée manuellement.

Entité pure du domaine : aucune dépendance à SQLAlchemy, httpx ou tout autre framework
d'infrastructure. Immuable (frozen) - toute modification produit une nouvelle instance.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from job_hunter.domain.enums import JobSource
from job_hunter.domain.exceptions import InvalidJobDataError


@dataclass(frozen=True, slots=True)
class Job:
    """Offre d'emploi.

    Attributes:
        id: Identifiant en base, `None` avant la première persistance.
        source: Provenance de l'offre (Adzuna ou saisie manuelle).
        external_id: Identifiant chez la source externe (obligatoire pour Adzuna, absent en
            saisie manuelle) — sert de clé de déduplication avec `source`.
        title: Intitulé du poste.
        company: Nom de l'entreprise, si connu.
        location: Lieu de travail, si connu.
        url: Lien vers l'annonce originale, si connu.
        description: Texte intégral de l'annonce (utilisé pour le scoring et la lettre).
        posted_date: Date de publication de l'annonce, si connue.
        fetched_at: Horodatage de récupération/saisie de l'offre.
    """

    id: int | None
    source: JobSource
    external_id: str | None
    title: str
    company: str | None
    location: str | None
    url: str | None
    description: str
    posted_date: date | None
    fetched_at: datetime

    def __post_init__(self) -> None:
        self._validate_not_blank("title", self.title)
        self._validate_not_blank("description", self.description)
        if self.source is JobSource.ADZUNA and not (self.external_id and self.external_id.strip()):
            raise InvalidJobDataError(
                "external_id", "obligatoire pour une offre provenant d'Adzuna"
            )

    @staticmethod
    def _validate_not_blank(field_name: str, value: str) -> None:
        if not value or not value.strip():
            raise InvalidJobDataError(field_name, "ne peut pas être vide")
