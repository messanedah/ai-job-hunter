from __future__ import annotations

import pytest

from job_hunter.domain.entities.score import JobScore
from job_hunter.domain.exceptions import InvalidScoreDataError


def make_score(**overrides: object) -> JobScore:
    defaults: dict[str, object] = {
        "id": None,
        "job_id": 1,
        "fit_score": 80,
        "matching_skills": ("SQL", "Python"),
        "gaps": ("Power BI avancé",),
        "missing_ats_keywords": ("Tableau",),
        "summary": "Bonne adéquation.",
        "model_used": "claude-sonnet-5",
    }
    defaults.update(overrides)
    return JobScore(**defaults)  # type: ignore[arg-type]


class TestValidation:
    def test_creates_valid_score(self) -> None:
        score = make_score()

        assert score.fit_score == 80

    @pytest.mark.parametrize("invalid_score", [-1, 101, 1000])
    def test_rejects_out_of_range_score(self, invalid_score: int) -> None:
        with pytest.raises(InvalidScoreDataError):
            make_score(fit_score=invalid_score)

    @pytest.mark.parametrize("boundary_score", [0, 100])
    def test_accepts_boundary_scores(self, boundary_score: int) -> None:
        score = make_score(fit_score=boundary_score)

        assert score.fit_score == boundary_score
