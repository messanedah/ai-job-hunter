"""Implémentation du port `ScoringPort` via un modèle local (Ollama) — alternative gratuite à
Claude.

Appelle l'API locale d'Ollama (`http://localhost:11434` par défaut, voir `.env.example`) plutôt
que l'API Anthropic. Qualité et vitesse moindres qu'avec Claude (modèle plus petit, inférence
CPU sur du matériel sans GPU dédié) — voir `docs/architecture.md` (ADR-010) pour le compromis.
"""

from __future__ import annotations

import httpx
from pydantic import BaseModel, Field, ValidationError

from job_hunter.application.ports.scoring import ScoringPort, ScoringResult
from job_hunter.domain.entities.job import Job

_REQUEST_TIMEOUT_SECONDS = 120.0

_SYSTEM_PROMPT = (
    "Tu es un expert en recrutement et en ATS (Applicant Tracking Systems) pour le marché de "
    "l'emploi québécois/canadien. Réponds uniquement avec un objet JSON valide contenant "
    "exactement les clés : fit_score (entier de 0 à 100), matching_skills (liste de chaînes), "
    "gaps (liste de chaînes), missing_ats_keywords (liste de chaînes), summary (chaîne, en "
    "français)."
)


class _ScoreSchema(BaseModel):
    fit_score: int = Field(ge=0, le=100)
    matching_skills: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    missing_ats_keywords: list[str] = Field(default_factory=list)
    summary: str = ""


class OllamaScoringClient(ScoringPort):
    """Évalue la pertinence d'une offre par rapport au CV via un modèle Ollama local."""

    def __init__(self, base_url: str, model: str, client: httpx.Client | None = None) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._client = client or httpx.Client(timeout=_REQUEST_TIMEOUT_SECONDS)

    def score(self, job: Job, cv_text: str) -> ScoringResult:
        response = self._client.post(
            f"{self._base_url}/api/chat",
            json={
                "model": self._model,
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": self._build_prompt(job, cv_text)},
                ],
                "stream": False,
                "format": "json",
            },
        )
        response.raise_for_status()
        content = response.json()["message"]["content"]
        try:
            parsed = _ScoreSchema.model_validate_json(content)
        except ValidationError as error:
            raise RuntimeError(
                f"Le modèle local ({self._model}) n'a pas retourné un JSON valide : {error}"
            ) from error
        return ScoringResult(
            fit_score=parsed.fit_score,
            matching_skills=tuple(parsed.matching_skills),
            gaps=tuple(parsed.gaps),
            missing_ats_keywords=tuple(parsed.missing_ats_keywords),
            summary=parsed.summary,
            model_used=f"ollama:{self._model}",
        )

    @staticmethod
    def _build_prompt(job: Job, cv_text: str) -> str:
        return (
            f"CV du candidat :\n{cv_text}\n\n"
            f"Offre d'emploi — {job.title} chez {job.company or 'entreprise inconnue'} :\n"
            f"{job.description}\n\n"
            "Évalue l'adéquation entre ce CV et cette offre."
        )
