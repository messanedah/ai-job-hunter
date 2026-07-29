"""Implémentation du port `ScoringPort` via l'API Claude (sortie structurée, appel unique).

Tâche d'extraction simple (pas de raisonnement multi-étapes) : `thinking` est désactivé pour
limiter la latence et le coût, cohérent avec `claude-sonnet-5` comme modèle par défaut du projet.
"""

from __future__ import annotations

from anthropic import Anthropic
from pydantic import BaseModel, Field

from job_hunter.application.ports.scoring import ScoringPort, ScoringResult
from job_hunter.domain.entities.job import Job

_MAX_TOKENS = 2048

_SYSTEM_PROMPT = (
    "Tu es un expert en recrutement et en ATS (Applicant Tracking Systems) pour le marché de "
    "l'emploi québécois/canadien. Analyse l'adéquation entre le CV fourni et l'offre d'emploi, "
    "en français."
)


class _ScoreSchema(BaseModel):
    fit_score: int = Field(ge=0, le=100)
    matching_skills: list[str]
    gaps: list[str]
    missing_ats_keywords: list[str]
    summary: str


class ClaudeScoringClient(ScoringPort):
    """Évalue la pertinence d'une offre par rapport au CV via l'API Claude."""

    def __init__(self, api_key: str, model: str, client: Anthropic | None = None) -> None:
        self._client = client or Anthropic(api_key=api_key)
        self._model = model

    def score(self, job: Job, cv_text: str) -> ScoringResult:
        response = self._client.messages.parse(
            model=self._model,
            max_tokens=_MAX_TOKENS,
            thinking={"type": "disabled"},
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": self._build_prompt(job, cv_text)}],
            output_format=_ScoreSchema,
        )
        parsed = response.parsed_output
        if parsed is None:
            raise RuntimeError(
                f"Claude n'a pas retourné de résultat structuré (stop_reason="
                f"{response.stop_reason!r}) — probablement un refus ou une troncature."
            )
        return ScoringResult(
            fit_score=parsed.fit_score,
            matching_skills=tuple(parsed.matching_skills),
            gaps=tuple(parsed.gaps),
            missing_ats_keywords=tuple(parsed.missing_ats_keywords),
            summary=parsed.summary,
            model_used=self._model,
        )

    @staticmethod
    def _build_prompt(job: Job, cv_text: str) -> str:
        return (
            f"CV du candidat :\n{cv_text}\n\n"
            f"Offre d'emploi — {job.title} chez {job.company or 'entreprise inconnue'} :\n"
            f"{job.description}\n\n"
            "Évalue l'adéquation entre ce CV et cette offre : un score de 0 à 100, les "
            "compétences du CV qui correspondent à l'offre, les écarts identifiés, les "
            "mots-clés ATS présents dans l'offre mais absents du CV, et un résumé court."
        )
