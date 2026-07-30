"""Implémentation du port `CoverLetterGenerationPort` via un modèle local (Ollama) — alternative
gratuite à Claude. Voir `docs/architecture.md` (ADR-010).
"""

from __future__ import annotations

import httpx

from job_hunter.application.ports.cover_letter_generation import (
    CoverLetterGenerationPort,
    CoverLetterResult,
)
from job_hunter.domain.entities.job import Job

_REQUEST_TIMEOUT_SECONDS = 120.0

_SYSTEM_PROMPT = (
    "Tu es un expert en rédaction de lettres de motivation pour le marché de l'emploi "
    "québécois/canadien. Rédige en français, ton professionnel et direct, sans préambule ni "
    "méta-commentaire — le texte doit être prêt à être envoyé tel quel."
)


class OllamaCoverLetterClient(CoverLetterGenerationPort):
    """Génère une lettre de motivation personnalisée via un modèle Ollama local."""

    def __init__(self, base_url: str, model: str, client: httpx.Client | None = None) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._client = client or httpx.Client(timeout=_REQUEST_TIMEOUT_SECONDS)

    def generate(self, job: Job, cv_text: str) -> CoverLetterResult:
        response = self._client.post(
            f"{self._base_url}/api/chat",
            json={
                "model": self._model,
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": self._build_prompt(job, cv_text)},
                ],
                "stream": False,
            },
        )
        response.raise_for_status()
        content = response.json()["message"]["content"]
        return CoverLetterResult(content=content, model_used=f"ollama:{self._model}")

    @staticmethod
    def _build_prompt(job: Job, cv_text: str) -> str:
        return (
            f"CV du candidat :\n{cv_text}\n\n"
            f"Offre d'emploi — {job.title} chez {job.company or 'entreprise inconnue'} :\n"
            f"{job.description}\n\n"
            "Rédige une lettre de motivation personnalisée (300 à 400 mots) reliant "
            "explicitement l'expérience du candidat aux exigences de cette offre."
        )
