from __future__ import annotations

import sys
from datetime import date, datetime

import anthropic
import httpx
import pytest
from typer.testing import CliRunner

from job_hunter.application.ports.cover_letter_generation import CoverLetterResult
from job_hunter.application.ports.scoring import ScoringResult
from job_hunter.domain.entities.application import Application
from job_hunter.domain.entities.cover_letter import CoverLetter
from job_hunter.domain.entities.job import Job
from job_hunter.domain.entities.score import JobScore
from job_hunter.domain.enums import ApplicationStatus, JobSource
from job_hunter.infrastructure.config.settings import Settings
from job_hunter.interface.cli import container, main
from tests.unit.application.fakes import (
    FakeApplicationRepository,
    FakeCoverLetterGenerationPort,
    FakeCoverLetterRepository,
    FakeCvTextPort,
    FakeJobRepository,
    FakeJobSearchPort,
    FakeScoreRepository,
    FakeScoringPort,
)

runner = CliRunner()


def _make_api_error(message: str = "Your credit balance is too low.") -> anthropic.APIError:
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    return anthropic.APIError(message, request=request, body=None)


class _RaisingScoringPort:
    def score(self, job: object, cv_text: str) -> object:
        raise _make_api_error()


class _RaisingCoverLetterPort:
    def generate(self, job: object, cv_text: str) -> object:
        raise _make_api_error()


class _ConnectionRefusedScoringPort:
    def score(self, job: object, cv_text: str) -> object:
        request = httpx.Request("POST", "http://localhost:11434/api/chat")
        raise httpx.ConnectError("Connection refused", request=request)


class _ConnectionRefusedCoverLetterPort:
    def generate(self, job: object, cv_text: str) -> object:
        request = httpx.Request("POST", "http://localhost:11434/api/chat")
        raise httpx.ConnectError("Connection refused", request=request)


class _InvalidJsonScoringPort:
    def score(self, job: object, cv_text: str) -> object:
        raise RuntimeError("Le modèle local n'a pas retourné un JSON valide.")


@pytest.fixture()
def job_repository() -> FakeJobRepository:
    return FakeJobRepository()


@pytest.fixture()
def job_search() -> FakeJobSearchPort:
    return FakeJobSearchPort([])


@pytest.fixture()
def cv_text_port() -> FakeCvTextPort:
    return FakeCvTextPort()


@pytest.fixture()
def application_repository(job_repository: FakeJobRepository) -> FakeApplicationRepository:
    return FakeApplicationRepository(job_repository)


@pytest.fixture()
def scoring_port() -> FakeScoringPort:
    return FakeScoringPort(
        ScoringResult(
            fit_score=75,
            matching_skills=("SQL",),
            gaps=(),
            missing_ats_keywords=(),
            summary="Bonne adéquation.",
            model_used="claude-sonnet-5",
        )
    )


@pytest.fixture()
def cover_letter_port() -> FakeCoverLetterGenerationPort:
    return FakeCoverLetterGenerationPort(
        CoverLetterResult(content="Madame, Monsieur...", model_used="claude-sonnet-5")
    )


@pytest.fixture()
def settings() -> Settings:
    # `_env_file=None` : les tests CLI ne doivent jamais dépendre du vrai `.env` du développeur
    # (ex : LLM_PROVIDER peut y valoir "ollama" pour l'usage réel, mais un test qui ne le
    # monkeypatch pas explicitement doit quand même voir un comportement déterministe).
    return Settings(_env_file=None)  # type: ignore[call-arg]


@pytest.fixture(autouse=True)
def _wire_container(
    monkeypatch: pytest.MonkeyPatch,
    job_repository: FakeJobRepository,
    job_search: FakeJobSearchPort,
    cv_text_port: FakeCvTextPort,
    scoring_port: FakeScoringPort,
    cover_letter_port: FakeCoverLetterGenerationPort,
    application_repository: FakeApplicationRepository,
    settings: Settings,
) -> None:
    score_repository = FakeScoreRepository(job_repository)
    cover_letter_repository = FakeCoverLetterRepository(job_repository)
    monkeypatch.setattr(container, "get_settings", lambda: settings)
    monkeypatch.setattr(container, "get_job_repository", lambda: job_repository)
    monkeypatch.setattr(container, "get_application_repository", lambda: application_repository)
    monkeypatch.setattr(container, "get_job_search", lambda: job_search)
    monkeypatch.setattr(container, "get_cv_text_port", lambda: cv_text_port)
    monkeypatch.setattr(container, "get_score_repository", lambda: score_repository)
    monkeypatch.setattr(container, "get_cover_letter_repository", lambda: cover_letter_repository)
    monkeypatch.setattr(container, "get_scoring_port", lambda: scoring_port)
    monkeypatch.setattr(container, "get_cover_letter_port", lambda: cover_letter_port)


class TestSearchCommand:
    def test_reports_new_jobs_found(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        found_job = Job(
            id=None,
            source=JobSource.ADZUNA,
            external_id="adzuna-1",
            title="Analyste de données",
            company="Acme",
            location="Quebec, QC",
            url="https://example.com/job",
            description="Description Adzuna.",
            posted_date=None,
            fetched_at=datetime(2026, 7, 28),
        )
        monkeypatch.setattr(container, "get_job_search", lambda: FakeJobSearchPort([found_job]))

        result = runner.invoke(main.app, ["search", "--keyword", "data analyst"])

        assert result.exit_code == 0
        assert "1 nouvelle(s) offre(s)" in result.stdout
        assert len(job_repository.jobs) == 1

    def test_reports_no_new_jobs_when_search_is_empty(self) -> None:
        result = runner.invoke(main.app, ["search", "--keyword", "data analyst"])

        assert result.exit_code == 0
        assert "0 nouvelle(s) offre(s)" in result.stdout


class TestAddCommand:
    def test_saves_job_and_prints_confirmation(self, job_repository: FakeJobRepository) -> None:
        result = runner.invoke(
            main.app,
            ["add", "--title", "Analyste de données", "--description", "Texte complet."],
        )

        assert result.exit_code == 0
        assert "Offre ajoutée" in result.stdout
        assert len(job_repository.jobs) == 1


class TestListCommand:
    def test_shows_empty_table_when_no_jobs(self) -> None:
        result = runner.invoke(main.app, ["list"])

        assert result.exit_code == 0
        assert "Offres suivies" in result.stdout

    def test_shows_saved_job(self, job_repository: FakeJobRepository) -> None:
        job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )

        result = runner.invoke(main.app, ["list"])

        assert result.exit_code == 0
        assert "Analyste de données" in result.stdout


class TestShowCommand:
    def test_shows_job_detail(self, job_repository: FakeJobRepository) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet de l'annonce.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )

        result = runner.invoke(main.app, ["show", str(saved.id)])

        assert result.exit_code == 0
        assert "Analyste de données" in result.stdout

    def test_exits_with_error_for_unknown_job(self) -> None:
        result = runner.invoke(main.app, ["show", "999"])

        assert result.exit_code == 1

    def test_shows_score_notes_and_cover_letter_when_present(
        self, job_repository: FakeJobRepository
    ) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet de l'annonce.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        assert saved.id is not None
        job_repository.applications[saved.id] = Application(
            id=saved.id,
            job_id=saved.id,
            status=ApplicationStatus.APPLIED,
            notes="Envoyée le 28 juillet",
            applied_at=None,
            updated_at=datetime(2026, 7, 28),
        )
        job_repository.scores[saved.id] = [
            JobScore(
                id=1,
                job_id=saved.id,
                fit_score=88,
                matching_skills=("SQL",),
                gaps=("Power BI avancé",),
                missing_ats_keywords=("Tableau",),
                summary="Bonne adéquation.",
                model_used="claude-sonnet-5",
            )
        ]
        job_repository.cover_letters[saved.id] = [
            CoverLetter(
                id=1, job_id=saved.id, content="Madame, Monsieur...", model_used="claude-sonnet-5"
            )
        ]

        result = runner.invoke(main.app, ["show", str(saved.id)])

        assert result.exit_code == 0
        assert "Envoyée le 28 juillet" in result.stdout
        assert "88/100" in result.stdout
        assert "Madame, Monsieur" in result.stdout


class TestScoreCommand:
    def test_scores_job_and_prints_result(self, job_repository: FakeJobRepository) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )

        result = runner.invoke(main.app, ["score", str(saved.id)])

        assert result.exit_code == 0
        assert "75/100" in result.stdout

    def test_exits_with_error_for_unknown_job(self) -> None:
        result = runner.invoke(main.app, ["score", "999"])

        assert result.exit_code == 1

    def test_exits_cleanly_on_anthropic_api_error(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        monkeypatch.setattr(container, "get_scoring_port", lambda: _RaisingScoringPort())

        result = runner.invoke(main.app, ["score", str(saved.id)])

        assert result.exit_code == 1
        assert "Erreur API Claude" in result.stdout
        assert "credit balance" in result.stdout

    def test_exits_cleanly_when_ollama_is_unreachable(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        monkeypatch.setattr(container, "get_scoring_port", lambda: _ConnectionRefusedScoringPort())

        result = runner.invoke(main.app, ["score", str(saved.id)])

        assert result.exit_code == 1
        assert "modèle local (Ollama)" in result.stdout

    def test_exits_cleanly_on_invalid_local_model_response(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        monkeypatch.setattr(container, "get_scoring_port", lambda: _InvalidJsonScoringPort())

        result = runner.invoke(main.app, ["score", str(saved.id)])

        assert result.exit_code == 1
        assert "JSON valide" in result.stdout


class TestScoreAllCommand:
    def test_reports_no_jobs_to_score(self) -> None:
        result = runner.invoke(main.app, ["score-all"])

        assert result.exit_code == 0
        assert "Aucune offre à analyser" in result.stdout

    def test_mentions_free_local_model_when_provider_is_ollama(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        ollama_settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            llm_provider="ollama",
            ollama_model="llama3.2:3b",
        )
        monkeypatch.setattr(container, "get_settings", lambda: ollama_settings)

        result = runner.invoke(main.app, ["score-all"], input="y\n")

        assert result.exit_code == 0
        assert "modèle local" in result.stdout
        assert "gratuit" in result.stdout

    def test_scores_unscored_jobs_after_confirmation(
        self, job_repository: FakeJobRepository
    ) -> None:
        job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )

        result = runner.invoke(main.app, ["score-all"], input="y\n")

        assert result.exit_code == 0
        assert "1 offre(s) seront analysées" in result.stdout
        assert "score=75/100" in result.stdout

    def test_cancels_when_user_declines_confirmation(
        self, job_repository: FakeJobRepository
    ) -> None:
        job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )

        result = runner.invoke(main.app, ["score-all"], input="n\n")

        assert result.exit_code == 0
        assert "Annulé" in result.stdout

    def test_exits_cleanly_on_anthropic_api_error(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        monkeypatch.setattr(container, "get_scoring_port", lambda: _RaisingScoringPort())

        result = runner.invoke(main.app, ["score-all"], input="y\n")

        assert result.exit_code == 1
        assert "échec" in result.stdout

    def test_exits_cleanly_when_ollama_is_unreachable(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        monkeypatch.setattr(container, "get_scoring_port", lambda: _ConnectionRefusedScoringPort())

        result = runner.invoke(main.app, ["score-all"], input="y\n")

        assert result.exit_code == 1
        assert "échec de connexion" in result.stdout

    def test_exits_cleanly_on_invalid_local_model_response(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        monkeypatch.setattr(container, "get_scoring_port", lambda: _InvalidJsonScoringPort())

        result = runner.invoke(main.app, ["score-all"], input="y\n")

        assert result.exit_code == 1
        assert "échec" in result.stdout


class TestCoverLetterCommand:
    def test_generates_and_prints_letter(self, job_repository: FakeJobRepository) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )

        result = runner.invoke(main.app, ["cover-letter", str(saved.id)])

        assert result.exit_code == 0
        assert "Madame, Monsieur" in result.stdout

    def test_exits_with_error_for_unknown_job(self) -> None:
        result = runner.invoke(main.app, ["cover-letter", "999"])

        assert result.exit_code == 1

    def test_exits_cleanly_on_anthropic_api_error(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        monkeypatch.setattr(container, "get_cover_letter_port", lambda: _RaisingCoverLetterPort())

        result = runner.invoke(main.app, ["cover-letter", str(saved.id)])

        assert result.exit_code == 1
        assert "Erreur API Claude" in result.stdout

    def test_exits_cleanly_when_ollama_is_unreachable(
        self, monkeypatch: pytest.MonkeyPatch, job_repository: FakeJobRepository
    ) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        monkeypatch.setattr(
            container, "get_cover_letter_port", lambda: _ConnectionRefusedCoverLetterPort()
        )

        result = runner.invoke(main.app, ["cover-letter", str(saved.id)])

        assert result.exit_code == 1
        assert "modèle local (Ollama)" in result.stdout


class TestStatusCommand:
    def test_updates_status(
        self,
        job_repository: FakeJobRepository,
        application_repository: FakeApplicationRepository,
    ) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        assert saved.id is not None
        application_repository.create_default(saved.id)

        result = runner.invoke(main.app, ["status", str(saved.id), "--set", "applied"])

        assert result.exit_code == 0
        assert "applied" in result.stdout
        assert job_repository.applications[saved.id].status == ApplicationStatus.APPLIED

    def test_appends_note_and_applied_at(
        self,
        job_repository: FakeJobRepository,
        application_repository: FakeApplicationRepository,
    ) -> None:
        saved = job_repository.save(
            Job(
                id=None,
                source=JobSource.MANUAL,
                external_id=None,
                title="Analyste de données",
                company="Acme",
                location=None,
                url=None,
                description="Texte complet.",
                posted_date=None,
                fetched_at=datetime(2026, 7, 28),
            )
        )
        assert saved.id is not None
        application_repository.create_default(saved.id)

        result = runner.invoke(
            main.app,
            [
                "status",
                str(saved.id),
                "--set",
                "applied",
                "--note",
                "Envoyée par courriel",
                "--applied-at",
                "2026-07-28",
            ],
        )

        assert result.exit_code == 0
        application = job_repository.applications[saved.id]
        assert application.notes == "Envoyée par courriel"
        assert application.applied_at == date(2026, 7, 28)

    def test_exits_with_error_for_unknown_job(self) -> None:
        result = runner.invoke(main.app, ["status", "999", "--set", "applied"])

        assert result.exit_code == 1


class TestCvRefreshCommand:
    def test_refreshes_and_reports_character_count(self, cv_text_port: FakeCvTextPort) -> None:
        result = runner.invoke(main.app, ["cv", "refresh"])

        assert result.exit_code == 0
        assert "CV rafraîchi" in result.stdout
        assert cv_text_port.refresh_calls == 1


class TestDashboardCommand:
    def test_launches_streamlit_via_subprocess(self, monkeypatch: pytest.MonkeyPatch) -> None:
        calls: list[tuple[object, ...]] = []
        monkeypatch.setattr("subprocess.run", lambda *args, **kwargs: calls.append((args, kwargs)))

        result = runner.invoke(main.app, ["dashboard"])

        assert result.exit_code == 0
        assert len(calls) == 1
        (command_args,), kwargs = calls[0]
        assert command_args[:3] == [sys.executable, "-m", "streamlit"]
        assert command_args[3] == "run"
        assert command_args[4].endswith("app.py")
        assert kwargs == {"check": True}
