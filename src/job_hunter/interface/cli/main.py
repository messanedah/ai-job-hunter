"""Point d'entrée CLI (`job-hunter`).

Les commandes restent délibérément fines : elles construisent leurs dépendances via
`container` (composition root) puis délèguent toute la logique aux cas d'usage
(`application.use_cases`). C'est ce qui permet de les tester avec `CliRunner` + fakes en
substituant les fonctions de `container` plutôt qu'en mockant l'infrastructure réelle.
"""

from __future__ import annotations

import logging
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import anthropic
import httpx
import typer
from rich.console import Console
from rich.table import Table

from job_hunter.application.use_cases.add_manual_job import AddManualJobUseCase
from job_hunter.application.use_cases.generate_cover_letter import GenerateCoverLetterUseCase
from job_hunter.application.use_cases.list_jobs import ListJobsUseCase
from job_hunter.application.use_cases.score_job import ScoreJobUseCase
from job_hunter.application.use_cases.search_jobs import SearchJobsUseCase
from job_hunter.application.use_cases.show_job import ShowJobUseCase
from job_hunter.application.use_cases.update_application_status import (
    UpdateApplicationStatusUseCase,
)
from job_hunter.domain.enums import ApplicationStatus, JobSource
from job_hunter.domain.exceptions import JobNotFoundError
from job_hunter.interface.cli import container

app = typer.Typer(help="AI Job Hunter : agent IA de recherche et d'assistance à la candidature.")
console = Console()

cv_app = typer.Typer(help="Gestion du texte du CV utilisé comme contexte pour l'IA.")
app.add_typer(cv_app, name="cv")


@app.command()
def add(
    title: str = typer.Option(..., prompt="Titre du poste"),
    description: str = typer.Option(..., prompt="Description de l'offre (colle le texte complet)"),
    company: str | None = typer.Option(None, help="Nom de l'entreprise"),
    location: str | None = typer.Option(None, help="Lieu de travail"),
    url: str | None = typer.Option(None, help="Lien vers l'annonce originale"),
) -> None:
    """Ajoute manuellement une offre trouvée hors Adzuna (ex : LinkedIn)."""
    logging.basicConfig(level=container.get_settings().log_level)
    use_case = AddManualJobUseCase(
        container.get_job_repository(), container.get_application_repository()
    )
    job = use_case.execute(
        title=title, description=description, company=company, location=location, url=url
    )
    console.print(f"[green]Offre ajoutée[/green] (id={job.id}) : {job.title}")


@app.command()
def search(
    keyword: str = typer.Option(
        ..., "--keyword", help="Mot-clé de recherche (ex : 'data analyst')"
    ),
    location: str | None = typer.Option(None, "--location", help="Lieu (ex : 'Quebec')"),
    country: str | None = typer.Option(None, "--country", help="Code pays Adzuna (ex : 'ca')"),
    max_results: int | None = typer.Option(
        None, "--max-results", help="Nombre maximum d'offres à récupérer"
    ),
) -> None:
    """Recherche des offres via Adzuna et sauvegarde celles pas encore connues."""
    settings = container.get_settings()
    resolved_country = country or settings.adzuna_country
    resolved_max_results = max_results or settings.max_results_per_search

    use_case = SearchJobsUseCase(
        container.get_job_search(),
        container.get_job_repository(),
        container.get_application_repository(),
    )
    result = use_case.execute(
        keyword=keyword,
        location=location,
        country=resolved_country,
        max_results=resolved_max_results,
    )

    console.print(
        f"[green]{len(result.new_jobs)} nouvelle(s) offre(s)[/green], "
        f"{result.skipped_count} déjà connue(s) (ignorée(s))."
    )
    for job in result.new_jobs:
        console.print(f"  (id={job.id}) {job.title} — {job.company or 'Entreprise inconnue'}")


@app.command(name="list")
def list_jobs(
    status: ApplicationStatus | None = typer.Option(
        None, "--status", help="Filtrer par statut de candidature"
    ),
    min_score: int | None = typer.Option(None, "--min-score", help="Filtrer par score minimum"),
    source: JobSource | None = typer.Option(
        None, "--source", help="Filtrer par source (adzuna|manual)"
    ),
) -> None:
    """Liste les offres suivies, avec leur dernier score et leur statut de candidature."""
    use_case = ListJobsUseCase(container.get_job_repository())
    summaries = use_case.execute(status=status, min_score=min_score, source=source)

    table = Table(title="Offres suivies")
    table.add_column("ID", justify="right")
    table.add_column("Titre")
    table.add_column("Entreprise")
    table.add_column("Source")
    table.add_column("Score", justify="right")
    table.add_column("Statut")

    for summary in summaries:
        table.add_row(
            str(summary.job.id),
            summary.job.title,
            summary.job.company or "-",
            summary.job.source.value,
            str(summary.latest_score.fit_score) if summary.latest_score else "-",
            summary.application.status.value if summary.application else "-",
        )
    console.print(table)


@app.command()
def show(job_id: int) -> None:
    """Affiche le détail complet d'une offre : description, score, candidature, lettre."""
    use_case = ShowJobUseCase(container.get_job_repository())
    try:
        summary = use_case.execute(job_id)
    except JobNotFoundError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error

    job = summary.job
    console.print(f"[bold]{job.title}[/bold] — {job.company or 'Entreprise inconnue'}")
    console.print(f"Lieu : {job.location or '-'}")
    console.print(f"Source : {job.source.value}  |  URL : {job.url or '-'}")
    if summary.application:
        console.print(f"Statut de candidature : {summary.application.status.value}")
        if summary.application.notes:
            console.print(f"Notes : {summary.application.notes}")
    if summary.latest_score:
        score = summary.latest_score
        console.print(f"\n[bold]Score IA : {score.fit_score}/100[/bold]")
        console.print(f"Résumé : {score.summary}")
        console.print(f"Compétences correspondantes : {', '.join(score.matching_skills) or '-'}")
        console.print(f"Écarts : {', '.join(score.gaps) or '-'}")
        console.print(f"Mots-clés ATS manquants : {', '.join(score.missing_ats_keywords) or '-'}")
    if summary.cover_letter:
        console.print("\n[bold]Lettre de motivation générée[/bold]")
        console.print(summary.cover_letter.content)
    console.print("\n[bold]Description de l'offre[/bold]")
    console.print(job.description)


@app.command()
def score(
    job_id: int,
    force: bool = typer.Option(
        False, "--force", help="Force une nouvelle analyse même si un score existe déjà"
    ),
) -> None:
    """Analyse la pertinence d'une offre par rapport au CV (score, compétences, écarts)."""
    use_case = ScoreJobUseCase(
        container.get_job_repository(),
        container.get_score_repository(),
        container.get_scoring_port(),
        container.get_cv_text_port(),
    )
    try:
        result = use_case.execute(job_id, force=force)
    except JobNotFoundError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    except anthropic.APIError as error:
        console.print(f"[red]Erreur API Claude : {error.message}[/red]")
        raise typer.Exit(code=1) from error
    except httpx.HTTPError as error:
        console.print(f"[red]Erreur de connexion au modèle local (Ollama) : {error}[/red]")
        raise typer.Exit(code=1) from error
    except RuntimeError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    console.print(f"[green]Score : {result.fit_score}/100[/green] — {result.summary}")


@app.command(name="score-all")
def score_all(
    only_unscored: bool = typer.Option(
        True,
        "--only-unscored/--all",
        help="Ne scorer que les offres pas encore analysées (--all pour tout ré-analyser)",
    ),
) -> None:
    """Analyse en lot les offres suivies (estimation de coût + confirmation avant l'envoi)."""
    job_repository = container.get_job_repository()
    summaries = ListJobsUseCase(job_repository).execute()
    target_ids = [s.job.id for s in summaries if not only_unscored or s.latest_score is None]
    if not target_ids:
        console.print("Aucune offre à analyser.")
        return

    settings = container.get_settings()
    if settings.llm_provider == "ollama":
        console.print(
            f"[yellow]{len(target_ids)} offre(s) seront analysées via le modèle local "
            f"(Ollama, modèle : {settings.ollama_model}) — gratuit.[/yellow]"
        )
    else:
        console.print(
            f"[yellow]{len(target_ids)} offre(s) seront analysées via l'API Claude "
            f"(modèle : {settings.claude_model}). Chaque analyse est un appel facturé.[/yellow]"
        )
    if not typer.confirm("Continuer ?"):
        console.print("Annulé.")
        return

    use_case = ScoreJobUseCase(
        job_repository,
        container.get_score_repository(),
        container.get_scoring_port(),
        container.get_cv_text_port(),
    )
    for job_id in target_ids:
        assert job_id is not None
        try:
            result = use_case.execute(job_id, force=not only_unscored)
        except anthropic.APIError as error:
            console.print(f"[red]  (id={job_id}) échec : {error.message}[/red]")
            raise typer.Exit(code=1) from error
        except httpx.HTTPError as error:
            console.print(
                f"[red]  (id={job_id}) échec de connexion au modèle local : {error}[/red]"
            )
            raise typer.Exit(code=1) from error
        except RuntimeError as error:
            console.print(f"[red]  (id={job_id}) échec : {error}[/red]")
            raise typer.Exit(code=1) from error
        console.print(f"  (id={job_id}) score={result.fit_score}/100")


@app.command(name="cover-letter")
def cover_letter(
    job_id: int,
    force: bool = typer.Option(
        False, "--force", help="Force une nouvelle génération même si une lettre existe déjà"
    ),
) -> None:
    """Génère une lettre de motivation personnalisée pour une offre."""
    use_case = GenerateCoverLetterUseCase(
        container.get_job_repository(),
        container.get_cover_letter_repository(),
        container.get_cover_letter_port(),
        container.get_cv_text_port(),
    )
    try:
        result = use_case.execute(job_id, force=force)
    except JobNotFoundError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    except anthropic.APIError as error:
        console.print(f"[red]Erreur API Claude : {error.message}[/red]")
        raise typer.Exit(code=1) from error
    except httpx.HTTPError as error:
        console.print(f"[red]Erreur de connexion au modèle local (Ollama) : {error}[/red]")
        raise typer.Exit(code=1) from error
    console.print("[green]Lettre de motivation générée[/green]\n")
    console.print(result.content)


@app.command()
def status(
    job_id: int,
    set_status: ApplicationStatus = typer.Option(
        ..., "--set", help="Nouveau statut de candidature"
    ),
    note: str | None = typer.Option(
        None, "--note", help="Note à ajouter (s'ajoute aux notes existantes)"
    ),
    applied_at: datetime = typer.Option(
        None,
        "--applied-at",
        formats=["%Y-%m-%d"],
        help="Date d'envoi de la candidature (AAAA-MM-JJ)",
    ),
) -> None:
    """Met à jour le statut de candidature d'une offre."""
    use_case = UpdateApplicationStatusUseCase(
        container.get_job_repository(), container.get_application_repository()
    )
    try:
        application = use_case.execute(
            job_id,
            set_status,
            notes=note,
            applied_at=applied_at.date() if applied_at else None,
        )
    except JobNotFoundError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    console.print(f"[green]Statut mis à jour[/green] : {application.status.value}")


@cv_app.command("refresh")
def cv_refresh() -> None:
    """Force la ré-extraction du texte du CV (à relancer après une modification du fichier)."""
    text = container.get_cv_text_port().refresh()
    console.print(f"[green]CV rafraîchi[/green] ({len(text)} caractères extraits).")


@app.command()
def dashboard() -> None:
    """Lance le dashboard Streamlit (vue des offres suivies + mise à jour de statut)."""
    app_path = Path(__file__).resolve().parent.parent / "dashboard" / "app.py"
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path)], check=True)


if __name__ == "__main__":  # pragma: no cover
    app()
