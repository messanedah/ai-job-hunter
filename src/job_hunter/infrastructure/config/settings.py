"""Configuration applicative, chargée depuis les variables d'environnement / `.env`."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Paramètres de configuration de l'agent, voir `.env.example` à la racine du projet."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg2://job_hunter:job_hunter@localhost:5433/job_hunter"

    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    adzuna_country: str = "ca"

    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-5"

    cv_docx_path: str = ""

    max_results_per_search: int = 20

    log_level: str = "INFO"
