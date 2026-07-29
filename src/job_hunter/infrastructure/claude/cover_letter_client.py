"""Implémentation du port `CoverLetterGenerationPort` via l'API Claude (génération de texte)."""

from __future__ import annotations

from anthropic import Anthropic

from job_hunter.application.ports.cover_letter_generation import (
    CoverLetterGenerationPort,
    CoverLetterResult,
)
from job_hunter.domain.entities.job import Job

_MAX_TOKENS = 1500

_SYSTEM_PROMPT = (
    "Tu es un expert en rédaction de lettres de motivation pour le marché de l'emploi "
    "québécois/canadien. Rédige en français, ton professionnel et direct, sans préambule ni "
    "méta-commentaire — le texte doit être prêt à être envoyé tel quel."
)


class ClaudeCoverLetterClient(CoverLetterGenerationPort):
    """Génère une lettre de motivation personnalisée via l'API Claude."""

    def __init__(self, api_key: str, model: str, client: Anthropic | None = None) -> None:
        self._client = client or Anthropic(api_key=api_key)
        self._model = model

    def generate(self, job: Job, cv_text: str) -> CoverLetterResult:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=_MAX_TOKENS,
            thinking={"type": "disabled"},
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": self._build_prompt(job, cv_text)}],
        )
        content = next((block.text for block in response.content if block.type == "text"), None)
        if content is None:
            raise RuntimeError(
                f"Claude n'a pas retourné de texte (stop_reason={response.stop_reason!r}) — "
                "probablement un refus ou une troncature."
            )
        return CoverLetterResult(content=content, model_used=self._model)

    @staticmethod
    def _build_prompt(job: Job, cv_text: str) -> str:
        return (
            f"CV du candidat :\n{cv_text}\n\n"
            f"Offre d'emploi — {job.title} chez {job.company or 'entreprise inconnue'} :\n"
            f"{job.description}\n\n"
            "Rédige une lettre de motivation personnalisée (300 à 400 mots) reliant "
            "explicitement l'expérience du candidat aux exigences de cette offre."
        )
