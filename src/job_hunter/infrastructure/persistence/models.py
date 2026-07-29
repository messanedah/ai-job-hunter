"""Modèles ORM SQLAlchemy 2 de l'agent.

Quatre tables : `jobs` (offres), `scores` (historique d'analyses IA), `applications` (une ligne
par offre, suivi de statut) et `cover_letters` (historique de lettres générées). `scores` et
`cover_letters` conservent l'historique plutôt que d'écraser : "le score actuel" ou "la lettre
actuelle" est simplement la ligne la plus récente par `job_id` (`analyzed_at`/`generated_at`).
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from job_hunter.infrastructure.persistence.database import Base


class JobModel(Base):
    """Table `jobs` : une ligne par offre d'emploi, connue via Adzuna ou ajoutée manuellement."""

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    posted_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    scores: Mapped[list[ScoreModel]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    application: Mapped[ApplicationModel | None] = relationship(
        back_populates="job", cascade="all, delete-orphan", uselist=False
    )
    cover_letters: Mapped[list[CoverLetterModel]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class ScoreModel(Base):
    """Table `scores` : résultat d'une analyse IA de pertinence pour une offre."""

    __tablename__ = "scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    fit_score: Mapped[int] = mapped_column(Integer, nullable=False)
    matching_skills: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    gaps: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    missing_keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    model_used: Mapped[str] = mapped_column(String(50), nullable=False)
    analyzed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    job: Mapped[JobModel] = relationship(back_populates="scores")


class ApplicationModel(Base):
    """Table `applications` : suivi de candidature, une ligne par offre."""

    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="to_apply")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    applied_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    job: Mapped[JobModel] = relationship(back_populates="application")


class CoverLetterModel(Base):
    """Table `cover_letters` : lettre de motivation générée par Claude pour une offre."""

    __tablename__ = "cover_letters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    model_used: Mapped[str] = mapped_column(String(50), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    job: Mapped[JobModel] = relationship(back_populates="cover_letters")
