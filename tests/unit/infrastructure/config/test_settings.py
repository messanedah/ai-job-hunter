"""Tests unitaires de `Settings`."""

from __future__ import annotations

import pytest

from job_hunter.infrastructure.config.settings import Settings


class TestSettings:
    def test_has_sensible_defaults(self) -> None:
        settings = Settings(_env_file=None)  # type: ignore[call-arg]

        assert "postgresql" in settings.database_url
        assert settings.llm_provider == "claude"
        assert settings.claude_model == "claude-sonnet-5"
        assert settings.ollama_base_url == "http://localhost:11434"
        assert settings.ollama_model == "llama3.2:3b"
        assert settings.adzuna_country == "ca"
        assert settings.max_results_per_search == 20
        assert settings.log_level == "INFO"

    def test_reads_database_url_from_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://x:y@z/db")

        settings = Settings(_env_file=None)  # type: ignore[call-arg]

        assert settings.database_url == "postgresql+psycopg2://x:y@z/db"

    def test_reads_claude_model_from_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("CLAUDE_MODEL", "claude-opus-4-8")

        settings = Settings(_env_file=None)  # type: ignore[call-arg]

        assert settings.claude_model == "claude-opus-4-8"

    def test_reads_llm_provider_from_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("LLM_PROVIDER", "ollama")

        settings = Settings(_env_file=None)  # type: ignore[call-arg]

        assert settings.llm_provider == "ollama"

    def test_ignores_unknown_environment_variables(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("SOME_UNRELATED_VARIABLE", "x")

        # Ne doit pas lever, même en présence de variables d'environnement non reconnues.
        Settings(_env_file=None)  # type: ignore[call-arg]
