"""Port d'agrégation d'offres d'emploi depuis une source externe (Adzuna)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from job_hunter.domain.entities.job import Job


class JobSearchPort(ABC):
    """Recherche des offres d'emploi chez un agrégateur externe.

    Implémentation concrète : `infrastructure.adzuna.AdzunaClient`. Retourne des `Job` non
    persistés (`id=None`, `source=JobSource.ADZUNA`) : la déduplication et la sauvegarde sont
    de la responsabilité du cas d'usage appelant, pas de ce port.
    """

    @abstractmethod
    def search(
        self, keyword: str, location: str | None, country: str, max_results: int
    ) -> list[Job]:
        """Retourne au plus `max_results` offres correspondant à `keyword`/`location`/`country`."""
        raise NotImplementedError
