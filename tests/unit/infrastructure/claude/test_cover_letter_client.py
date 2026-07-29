"""Tests unitaires de `ClaudeCoverLetterClient` (client Anthropic simulé)."""

from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from job_hunter.infrastructure.claude.cover_letter_client import ClaudeCoverLetterClient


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
    def test_extracts_text_block_from_response(self) -> None:
        fake_client = MagicMock()
        fake_client.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="text", text="Madame, Monsieur...")]
        )
        client = ClaudeCoverLetterClient(
            api_key="dummy", model="claude-sonnet-5", client=fake_client
        )

        result = client.generate(make_job(), cv_text="CV de test.")

        assert result.content == "Madame, Monsieur..."
        assert result.model_used == "claude-sonnet-5"

    def test_ignores_non_text_blocks(self) -> None:
        fake_client = MagicMock()
        fake_client.messages.create.return_value = SimpleNamespace(
            content=[
                SimpleNamespace(type="thinking", thinking=""),
                SimpleNamespace(type="text", text="Lettre finale."),
            ]
        )
        client = ClaudeCoverLetterClient(
            api_key="dummy", model="claude-sonnet-5", client=fake_client
        )

        result = client.generate(make_job(), cv_text="CV de test.")

        assert result.content == "Lettre finale."

    def test_raises_when_no_text_block_returned(self) -> None:
        fake_client = MagicMock()
        fake_client.messages.create.return_value = SimpleNamespace(
            content=[], stop_reason="refusal"
        )
        client = ClaudeCoverLetterClient(
            api_key="dummy", model="claude-sonnet-5", client=fake_client
        )

        with pytest.raises(RuntimeError, match="refusal"):
            client.generate(make_job(), cv_text="CV de test.")
