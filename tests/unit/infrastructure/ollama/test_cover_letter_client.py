"""Tests unitaires de `OllamaCoverLetterClient` (httpx mocké via respx)."""

from __future__ import annotations

from datetime import datetime

import httpx
import respx

from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from job_hunter.infrastructure.ollama.cover_letter_client import OllamaCoverLetterClient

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


class TestGenerate:
    @respx.mock
    def test_returns_message_content_as_letter(self) -> None:
        respx.post(f"{BASE_URL}/api/chat").mock(
            return_value=httpx.Response(200, json={"message": {"content": "Madame, Monsieur..."}})
        )
        client = OllamaCoverLetterClient(base_url=BASE_URL, model="llama3.2:3b")

        result = client.generate(make_job(), cv_text="CV de test.")

        assert result.content == "Madame, Monsieur..."
        assert result.model_used == "ollama:llama3.2:3b"

    @respx.mock
    def test_does_not_request_json_format(self) -> None:
        route = respx.post(f"{BASE_URL}/api/chat").mock(
            return_value=httpx.Response(200, json={"message": {"content": "Lettre."}})
        )
        client = OllamaCoverLetterClient(base_url=BASE_URL, model="llama3.2:3b")

        client.generate(make_job(), cv_text="CV de test.")

        payload = route.calls.last.request.content
        assert b"format" not in payload
