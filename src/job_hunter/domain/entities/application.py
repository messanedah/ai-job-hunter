"""Entité métier `Application` : suivi de candidature pour une offre donnée."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from job_hunter.domain.enums import ApplicationStatus


@dataclass(frozen=True, slots=True)
class Application:
    """Suivi de candidature, une ligne par offre (créée automatiquement à `to_apply`).

    Attributes:
        id: Identifiant en base, `None` avant la première persistance.
        job_id: Identifiant de l'offre suivie.
        status: Statut courant de la candidature.
        notes: Notes libres (relance prévue, contact, etc.).
        applied_at: Date d'envoi de la candidature, si applicable.
        updated_at: Horodatage de la dernière mise à jour du statut.
    """

    id: int | None
    job_id: int
    status: ApplicationStatus
    notes: str | None
    applied_at: date | None
    updated_at: datetime

    def with_status(
        self, status: ApplicationStatus, *, notes: str | None = None, applied_at: date | None = None
    ) -> Application:
        """Retourne une nouvelle `Application` avec le statut mis à jour.

        Les notes fournies s'ajoutent aux notes existantes plutôt que de les remplacer, pour
        garder un historique lisible des relances/commentaires successifs.
        """
        merged_notes = self.notes
        if notes:
            merged_notes = f"{self.notes}\n{notes}" if self.notes else notes
        return Application(
            id=self.id,
            job_id=self.job_id,
            status=status,
            notes=merged_notes,
            applied_at=applied_at or self.applied_at,
            updated_at=datetime.now(),
        )
