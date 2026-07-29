"""Dashboard Streamlit : vue en lecture des offres suivies + mise à jour de statut.

Vue fine réutilisant directement la couche application (mêmes cas d'usage que le CLI), sans API
REST intermédiaire. Le scoring et la génération de lettres restent CLI-only (actions payantes,
avec garde-fous de confirmation) : ce dashboard n'a qu'une seule action d'écriture, la mise à jour
du statut de candidature. Exclu de la couverture de tests (UI Streamlit fine, validée
manuellement — voir docs/architecture.md).
"""

from __future__ import annotations

import streamlit as st

from job_hunter.application.use_cases.list_jobs import ListJobsUseCase
from job_hunter.application.use_cases.update_application_status import (
    UpdateApplicationStatusUseCase,
)
from job_hunter.domain.enums import ApplicationStatus, JobSource
from job_hunter.interface.cli import container

st.set_page_config(page_title="AI Job Hunter", layout="wide")

job_repository = container.get_job_repository()
application_repository = container.get_application_repository()

st.title("AI Job Hunter — Suivi de candidatures")

summaries = ListJobsUseCase(job_repository).execute()

scored = [s for s in summaries if s.latest_score is not None]
avg_score = (
    sum(s.latest_score.fit_score for s in scored if s.latest_score) / len(scored) if scored else 0.0
)
status_counts: dict[ApplicationStatus, int] = {}
for summary in summaries:
    if summary.application:
        status_counts[summary.application.status] = (
            status_counts.get(summary.application.status, 0) + 1
        )

col1, col2, col3 = st.columns(3)
col1.metric("Offres suivies", len(summaries))
col2.metric("Score moyen", f"{avg_score:.0f}/100" if scored else "-")
sent_statuses = (ApplicationStatus.APPLIED, ApplicationStatus.INTERVIEW, ApplicationStatus.OFFER)
col3.metric("Candidatures envoyées", sum(status_counts.get(status, 0) for status in sent_statuses))

if status_counts:
    st.subheader("Répartition par statut")
    st.bar_chart({status.value: count for status, count in status_counts.items()})

st.sidebar.header("Filtres")
status_filter = st.sidebar.selectbox("Statut", ["Tous"] + [s.value for s in ApplicationStatus])
source_filter = st.sidebar.selectbox("Source", ["Toutes"] + [s.value for s in JobSource])
min_score_filter = st.sidebar.slider("Score minimum", 0, 100, 0)

filtered = summaries
if status_filter != "Tous":
    filtered = [
        s for s in filtered if s.application and s.application.status.value == status_filter
    ]
if source_filter != "Toutes":
    filtered = [s for s in filtered if s.job.source.value == source_filter]
if min_score_filter > 0:
    filtered = [
        s for s in filtered if s.latest_score and s.latest_score.fit_score >= min_score_filter
    ]

st.subheader(f"Offres ({len(filtered)})")
st.dataframe(
    [
        {
            "ID": s.job.id,
            "Titre": s.job.title,
            "Entreprise": s.job.company or "-",
            "Source": s.job.source.value,
            "Score": s.latest_score.fit_score if s.latest_score else None,
            "Statut": s.application.status.value if s.application else "-",
        }
        for s in filtered
    ],
    use_container_width=True,
)

st.subheader("Détail d'une offre")
job_ids = [s.job.id for s in filtered]
if not job_ids:
    st.info("Aucune offre ne correspond aux filtres.")
else:
    selected_id = st.selectbox("Sélectionner une offre", job_ids)
    selected = next(s for s in filtered if s.job.id == selected_id)
    job = selected.job

    st.markdown(f"### {job.title} — {job.company or 'Entreprise inconnue'}")
    st.write(f"Lieu : {job.location or '-'} | Source : {job.source.value}")
    if job.url:
        st.write(f"[Lien vers l'annonce]({job.url})")

    if selected.latest_score:
        score = selected.latest_score
        st.metric("Score IA", f"{score.fit_score}/100")
        st.write("**Compétences correspondantes :** " + (", ".join(score.matching_skills) or "-"))
        st.write("**Écarts :** " + (", ".join(score.gaps) or "-"))
        st.write("**Mots-clés ATS manquants :** " + (", ".join(score.missing_ats_keywords) or "-"))
        st.caption(score.summary)

    with st.expander("Description complète"):
        st.write(job.description)

    if selected.cover_letter:
        with st.expander("Lettre de motivation générée"):
            st.text_area(
                "Lettre",
                selected.cover_letter.content,
                height=300,
                key=f"letter_{job.id}",
            )

    st.markdown("#### Mettre à jour le statut")
    current_status = (
        selected.application.status if selected.application else ApplicationStatus.TO_APPLY
    )
    statuses = list(ApplicationStatus)
    new_status = st.selectbox(
        "Statut",
        statuses,
        index=statuses.index(current_status),
        format_func=lambda s: s.value,
        key=f"status_select_{job.id}",
    )
    note = st.text_area("Note (optionnelle)", key=f"note_{job.id}")
    if st.button("Enregistrer", key=f"save_{job.id}"):
        assert job.id is not None
        use_case = UpdateApplicationStatusUseCase(job_repository, application_repository)
        use_case.execute(job.id, new_status, notes=note or None)
        st.success("Statut mis à jour.")
        st.rerun()
