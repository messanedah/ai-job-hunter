"""Implémentation du port `JobSearchPort` via l'API Adzuna.

Adzuna (https://developer.adzuna.com/) est un agrégateur d'offres légal et gratuit (contrairement
au scraping de LinkedIn/Indeed, bloqué par leurs conditions d'utilisation — déjà constaté sur ce
projet via un HTTP 999 lors d'un simple WebFetch). Nécessite une inscription gratuite pour obtenir
`app_id`/`app_key` (voir `.env.example`).

Limite connue de l'API de recherche gratuite : le champ `description` retourné est un extrait
tronqué (quelques centaines de caractères), pas le texte intégral de l'annonce. Pour les offres où
un contexte plus riche est nécessaire (scoring fin, lettre de motivation), l'ajout manuel
(`job-hunter add`) avec le texte complet collé depuis l'annonce reste la solution de repli.
"""

from __future__ import annotations

import logging
from datetime import date, datetime

import httpx

from job_hunter.application.ports.job_search import JobSearchPort
from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from job_hunter.domain.exceptions import InvalidJobDataError

logger = logging.getLogger(__name__)

_BASE_URL = "https://api.adzuna.com/v1/api/jobs"
# Palier gratuit Adzuna : 50 résultats par page maximum.
_MAX_RESULTS_PER_PAGE = 50
_REQUEST_TIMEOUT_SECONDS = 15.0


class AdzunaClient(JobSearchPort):
    """Recherche des offres via l'API Adzuna (une seule page, voir `_MAX_RESULTS_PER_PAGE`)."""

    def __init__(self, app_id: str, app_key: str, base_url: str = _BASE_URL) -> None:
        self._app_id = app_id
        self._app_key = app_key
        self._base_url = base_url

    def search(
        self, keyword: str, location: str | None, country: str, max_results: int
    ) -> list[Job]:
        results_per_page = min(max_results, _MAX_RESULTS_PER_PAGE)
        params: dict[str, str | int] = {
            "app_id": self._app_id,
            "app_key": self._app_key,
            "results_per_page": results_per_page,
            "what": keyword,
            "content-type": "application/json",
        }
        if location:
            params["where"] = location

        url = f"{self._base_url}/{country}/search/1"
        with httpx.Client(timeout=_REQUEST_TIMEOUT_SECONDS) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()

        jobs: list[Job] = []
        for item in payload.get("results", [])[:max_results]:
            job = self._to_job(item)
            if job is not None:
                jobs.append(job)
        return jobs

    @staticmethod
    def _to_job(item: dict[str, object]) -> Job | None:
        try:
            return Job(
                id=None,
                source=JobSource.ADZUNA,
                external_id=str(item["id"]),
                title=str(item.get("title", "")).strip(),
                company=AdzunaClient._nested_display_name(item, "company"),
                location=AdzunaClient._nested_display_name(item, "location"),
                url=item.get("redirect_url"),  # type: ignore[arg-type]
                description=str(item.get("description", "")).strip(),
                posted_date=AdzunaClient._parse_created_date(item.get("created")),
                fetched_at=datetime.now(),
            )
        except (InvalidJobDataError, KeyError, ValueError) as error:
            logger.warning("Offre Adzuna ignorée (données invalides) : %s", error)
            return None

    @staticmethod
    def _nested_display_name(item: dict[str, object], key: str) -> str | None:
        nested = item.get(key)
        if isinstance(nested, dict):
            name = nested.get("display_name")
            return str(name) if name else None
        return None

    @staticmethod
    def _parse_created_date(created: object) -> date | None:
        if not isinstance(created, str):
            return None
        try:
            return datetime.fromisoformat(created.replace("Z", "+00:00")).date()
        except ValueError:
            return None
