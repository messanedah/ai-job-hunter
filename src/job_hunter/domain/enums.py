"""Énumérations du domaine métier."""

from __future__ import annotations

from enum import StrEnum


class JobSource(StrEnum):
    """Provenance d'une offre d'emploi."""

    ADZUNA = "adzuna"
    MANUAL = "manual"


class ApplicationStatus(StrEnum):
    """Statut d'une candidature, du repérage de l'offre jusqu'à son issue."""

    TO_APPLY = "to_apply"
    APPLIED = "applied"
    INTERVIEW = "interview"
    REJECTED = "rejected"
    OFFER = "offer"
