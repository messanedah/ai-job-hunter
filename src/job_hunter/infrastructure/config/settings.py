"""Configuration applicative, chargée depuis les variables d'environnement / `.env`."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Paramètres de configuration de l'agent, voir `.env.example` à la racine du projet."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg2://job_hunter:job_hunter@localhost:5432/job_hunter"

    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    adzuna_country: str = "ca"

    # "claude" (payant, API Anthropic) ou "ollama" (gratuit, modèle local) — voir
    # docs/architecture.md ADR-010
    llm_provider: str = "claude"

    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-5"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"

    cv_docx_path: str = ""

    max_results_per_search: int = 20

    log_level: str = "INFO"
