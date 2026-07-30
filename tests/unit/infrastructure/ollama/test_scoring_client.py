"""Tests unitaires de `OllamaScoringClient` (httpx mocké via respx, aucun appel réseau réel)."""

from __future__ import annotations

from datetime import datetime

import httpx
import pytest
import respx

from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from job_hunter.infrastructure.ollama.scoring_client import OllamaScoringClient

BASE_URL = "http://localhost:11434"


def make_job() -> Job:
    return Job(
        id=1,
        source=JobSource.MANUAL,
        external_id=None,
        title="Analyste de données",
        company="Acme",
        location=None,
        url=None,
        description="Poste exigeant SQL et Power BI.",
        posted_date=None,
        fetched_at=datetime(2026, 7, 28),
    )


class TestScore:
    @respx.mock
    def test_maps_json_response_to_scoring_result(self) -> None:
        respx.post(f"{BASE_URL}/api/chat").mock(
            return_value=httpx.Response(
                200,
                json={
                    "message": {
                        "role": "assistant",
                        "content": (
                            '{"fit_score": 70, "matching_skills": ["SQL"], "gaps": ["Python"], '
                            '"missing_ats_keywords": ["Tableau"], "summary": "Correct."}'
                        ),
                    }
                },
            )
        )
        client = OllamaScoringClient(base_url=BASE_URL, model="llama3.2:3b")

        result = client.score(make_job(), cv_text="CV de test.")

        assert result.fit_score == 70
        assert result.matching_skills == ("SQL",)
        assert result.gaps == ("Python",)
        assert result.missing_ats_keywords == ("Tableau",)
        assert result.summary == "Correct."
        assert result.model_used == "ollama:llama3.2:3b"

    @respx.mock
    def test_requests_json_format_from_configured_model(self) -> None:
        route = respx.post(f"{BASE_URL}/api/chat").mock(
            return_value=httpx.Response(
                200,
                json={
                    "message": {
                        "content": (
                            '{"fit_score": 50, "matching_skills": [], "gaps": [], '
                            '"missing_ats_keywords": [], "summary": ""}'
                        )
                    }
                },
            )
        )
        client = OllamaScoringClient(base_url=BASE_URL, model="llama3.2:3b")

        client.score(make_job(), cv_text="CV de test.")

        payload = route.calls.last.request.content
        assert b'"format":"json"' in payload or b'"format": "json"' in payload
        assert b"llama3.2:3b" in payload

    @respx.mock
    def test_raises_runtime_error_on_invalid_json(self) -> None:
        respx.post(f"{BASE_URL}/api/chat").mock(
            return_value=httpx.Response(
                200, json={"message": {"content": "ceci n'est pas du JSON valide"}}
            )
        )
        client = OllamaScoringClient(base_url=BASE_URL, model="llama3.2:3b")

        with pytest.raises(RuntimeError, match="JSON valide"):
            client.score(make_job(), cv_text="CV de test.")
