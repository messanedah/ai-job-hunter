"""Point d'entrée CLI (`job-hunter`).

Les commandes restent délibérément fines : elles construisent leurs dépendances via
`container` (composition root) puis délèguent toute la logique aux cas d'usage
(`application.use_cases`). C'est ce qui permet de les tester avec `CliRunner` + fakes en
substituant les fonctions de `container` plutôt qu'en mockant l'infrastructure réelle.
"""

from __future__ import annotations

import logging

import typer
from rich.console import Console
from rich.table import Table

from job_hunter.application.use_cases.add_manual_job import AddManualJobUseCase
from job_hunter.application.use_cases.list_jobs import ListJobsUseCase
from job_hunter.application.use_cases.search_jobs import SearchJobsUseCase
from job_hunter.application.use_cases.show_job import ShowJobUseCase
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


@cv_app.command("refresh")
def cv_refresh() -> None:
    """Force la ré-extraction du texte du CV (à relancer après une modification du fichier)."""
    text = container.get_cv_text_port().refresh()
    console.print(f"[green]CV rafraîchi[/green] ({len(text)} caractères extraits).")


if __name__ == "__main__":  # pragma: no cover
    app()
