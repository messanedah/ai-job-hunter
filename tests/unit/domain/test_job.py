from __future__ import annotations

from datetime import datetime

import pytest

from job_hunter.domain.entities.job import Job
from job_hunter.domain.enums import JobSource
from job_hunter.domain.exceptions import InvalidJobDataError


def make_job(**overrides: object) -> Job:
    defaults: dict[str, object] = {
        "id": None,
        "source": JobSource.MANUAL,
        "external_id": None,
        "title": "Analyste de données",
        "company": "Acme inc.",
        "location": "Québec, QC",
        "url": "https://example.com/job/1",
        "description": "Description complète de l'offre.",
        "posted_date": None,
        "fetched_at": datetime(2026, 7, 28, 12, 0, 0),
    }
    defaults.update(overrides)
    return Job(**defaults)  # type: ignore[arg-type]


class TestValidation:
    def test_creates_valid_manual_job(self) -> None:
        job = make_job()

        assert job.title == "Analyste de données"
        assert job.source is JobSource.MANUAL

    def test_rejects_blank_title(self) -> None:
        with pytest.raises(InvalidJobDataError):
            make_job(title="   ")

    def test_rejects_blank_description(self) -> None:
        with pytest.raises(InvalidJobDataError):
            make_job(description="")

    def test_adzuna_job_requires_external_id(self) -> None:
        with pytest.raises(InvalidJobDataError):
            make_job(source=JobSource.ADZUNA, external_id=None)

    def test_adzuna_job_accepts_external_id(self) -> None:
        job = make_job(source=JobSource.ADZUNA, external_id="adzuna-123")

        assert job.external_id == "adzuna-123"

    def test_manual_job_does_not_require_external_id(self) -> None:
        job = make_job(source=JobSource.MANUAL, external_id=None)

        assert job.external_id is None
