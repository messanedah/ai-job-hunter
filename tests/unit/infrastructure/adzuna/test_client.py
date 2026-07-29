"""Tests unitaires de `AdzunaClient` (httpx mocké via respx, aucun appel réseau réel)."""

from __future__ import annotations

import httpx
import respx

from job_hunter.domain.enums import JobSource
from job_hunter.infrastructure.adzuna.client import AdzunaClient

BASE_URL = "https://api.adzuna.test/v1/api/jobs"


def make_client() -> AdzunaClient:
    return AdzunaClient(app_id="id-123", app_key="key-456", base_url=BASE_URL)


class TestSearch:
    @respx.mock
    def test_maps_results_to_jobs(self) -> None:
        respx.get(f"{BASE_URL}/ca/search/1").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": "12345",
                            "title": "Data Analyst",
                            "company": {"display_name": "Acme Inc."},
                            "location": {"display_name": "Quebec City, QC"},
                            "redirect_url": "https://example.com/job/12345",
                            "description": "Analyse de données pour Acme.",
                            "created": "2026-07-20T10:00:00Z",
                        }
                    ]
                },
            )
        )

        jobs = make_client().search(
            keyword="data analyst", location="Quebec", country="ca", max_results=20
        )

        assert len(jobs) == 1
        job = jobs[0]
        assert job.source is JobSource.ADZUNA
        assert job.external_id == "12345"
        assert job.title == "Data Analyst"
        assert job.company == "Acme Inc."
        assert job.location == "Quebec City, QC"
        assert job.url == "https://example.com/job/12345"
        assert job.posted_date is not None and job.posted_date.isoformat() == "2026-07-20"

    @respx.mock
    def test_truncates_to_max_results(self) -> None:
        results = [
            {
                "id": str(i),
                "title": f"Poste {i}",
                "description": "Description.",
            }
            for i in range(5)
        ]
        respx.get(f"{BASE_URL}/ca/search/1").mock(
            return_value=httpx.Response(200, json={"results": results})
        )

        jobs = make_client().search(
            keyword="data analyst", location=None, country="ca", max_results=2
        )

        assert len(jobs) == 2

    @respx.mock
    def test_skips_results_missing_required_fields(self) -> None:
        respx.get(f"{BASE_URL}/ca/search/1").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {"id": "1", "title": "", "description": "Texte."},
                        {"id": "2", "title": "Poste valide", "description": "Texte complet."},
                    ]
                },
            )
        )

        jobs = make_client().search(
            keyword="data analyst", location=None, country="ca", max_results=20
        )

        assert len(jobs) == 1
        assert jobs[0].external_id == "2"

    @respx.mock
    def test_returns_empty_list_when_no_results(self) -> None:
        respx.get(f"{BASE_URL}/ca/search/1").mock(
            return_value=httpx.Response(200, json={"results": []})
        )

        jobs = make_client().search(
            keyword="data analyst", location=None, country="ca", max_results=20
        )

        assert jobs == []
