"""Tests unitaires de `ClaudeScoringClient` (client Anthropic simulé, aucun appel réseau réel)."""

from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from job_hunter.infrastructure.claude.scoring_client import ClaudeScoringClient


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
    def test_maps_parsed_output_to_scoring_result(self) -> None:
        fake_client = MagicMock()
        fake_client.messages.parse.return_value = SimpleNamespace(
            parsed_output=SimpleNamespace(
                fit_score=85,
                matching_skills=["SQL", "Power BI"],
                gaps=["Python avancé"],
                missing_ats_keywords=["Tableau"],
                summary="Bonne adéquation.",
            )
        )
        client = ClaudeScoringClient(api_key="dummy", model="claude-sonnet-5", client=fake_client)

        result = client.score(make_job(), cv_text="CV de test.")

        assert result.fit_score == 85
        assert result.matching_skills == ("SQL", "Power BI")
        assert result.gaps == ("Python avancé",)
        assert result.missing_ats_keywords == ("Tableau",)
        assert result.summary == "Bonne adéquation."
        assert result.model_used == "claude-sonnet-5"

    def test_disables_thinking_and_uses_configured_model(self) -> None:
        fake_client = MagicMock()
        fake_client.messages.parse.return_value = SimpleNamespace(
            parsed_output=SimpleNamespace(
                fit_score=50, matching_skills=[], gaps=[], missing_ats_keywords=[], summary=""
            )
        )
        client = ClaudeScoringClient(api_key="dummy", model="claude-sonnet-5", client=fake_client)

        client.score(make_job(), cv_text="CV de test.")

        _, kwargs = fake_client.messages.parse.call_args
        assert kwargs["model"] == "claude-sonnet-5"
        assert kwargs["thinking"] == {"type": "disabled"}

    def test_raises_when_no_structured_output_returned(self) -> None:
        fake_client = MagicMock()
        fake_client.messages.parse.return_value = SimpleNamespace(
            parsed_output=None, stop_reason="refusal"
        )
        client = ClaudeScoringClient(api_key="dummy", model="claude-sonnet-5", client=fake_client)

        with pytest.raises(RuntimeError, match="refusal"):
            client.score(make_job(), cv_text="CV de test.")
