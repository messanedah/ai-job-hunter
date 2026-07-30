# AI Job Hunter

Agent IA de recherche et d'assistance à la candidature pour le marché canadien : agrégation
d'offres, analyse de pertinence par IA contre un CV, suivi de candidatures et génération de
lettres de motivation personnalisées.

```
Recherche (Adzuna) / Ajout manuel → Score IA (Claude) → Lettre de motivation (Claude) → Suivi de candidature
```

Outil à double usage : utilisé au quotidien pour ma propre recherche d'emploi, et projet
portfolio démontrant une intégration Python/API/IA de bout en bout.

## Architecture

Architecture hexagonale allégée : le cœur métier (`domain`, `application`) ne dépend d'aucune
bibliothèque d'infrastructure. Les implémentations concrètes (Adzuna, Claude, extraction de CV,
PostgreSQL) vivent dans `infrastructure` et sont injectées via des ports (interfaces).

```
src/job_hunter/
├── domain/            # Entités métier pures (Job, JobScore, Application, CoverLetter)
├── application/        # Ports (interfaces) + cas d'usage (orchestration)
├── infrastructure/      # Adzuna, Claude, extraction CV (.docx), persistence PostgreSQL
└── interface/           # CLI (Typer) + dashboard (Streamlit)
```

Voir [`docs/architecture.md`](docs/architecture.md) pour le détail des décisions d'architecture
(ADR) et les limites connues.

## Stack technique

- Python 3.13, SQLAlchemy 2, PostgreSQL, Alembic
- Fournisseur IA configurable (scoring + lettres) : API Claude (Anthropic) — `claude-sonnet-5`,
  sortie structurée (`messages.parse`) — ou [Ollama](https://ollama.com) (modèle local gratuit,
  ex. `llama3.2:3b`) — voir `docs/architecture.md` ADR-010
- API Adzuna (agrégation d'offres, Canada)
- Typer (CLI), Streamlit (dashboard), python-docx (extraction CV)
- Pytest (+ couverture), Ruff, Black, Mypy (strict)
- GitHub Actions (CI)

## Démarrage

```bash
# Installer les dépendances (dev incluses)
pip install -e ".[dev]"

# Démarrer PostgreSQL en local (ou utiliser une instance déjà installée)
docker compose up -d

# Copier la configuration d'exemple et la compléter
cp .env.example .env
```

Le fichier `.env` nécessite une inscription gratuite (Adzuna) et un choix de fournisseur IA :

- **Adzuna** (obligatoire) : app_id/app_key sur [developer.adzuna.com](https://developer.adzuna.com/)
- **Fournisseur IA** (`LLM_PROVIDER`) — deux options pour le scoring et les lettres de motivation :
  - `claude` (par défaut, payant, meilleure qualité) : clé API sur
    [console.anthropic.com](https://console.anthropic.com/)
  - `ollama` (gratuit, 100 % local) : installer [Ollama](https://ollama.com), lancer
    `ollama serve`, puis `ollama pull llama3.2:3b`. Qualité d'analyse plus limitée qu'avec Claude
    (voir `docs/architecture.md` ADR-010) mais aucun coût ni clé API requise.

```bash
# Appliquer les migrations (crée le schéma : jobs, scores, applications, cover_letters)
alembic upgrade head

# Créer une base séparée pour les tests (⚠️ obligatoire — voir encadré ci-dessous)
psql -U postgres -c "CREATE DATABASE job_hunter_test OWNER job_hunter;"

# Lancer les tests (unitaires + intégration ; ces derniers nécessitent Postgres démarré)
pytest

# Vérifier la qualité du code
ruff check .
black --check .
mypy src
```

## Usage

```bash
# Rechercher des offres via Adzuna et sauvegarder celles pas encore connues
job-hunter search --keyword "data analyst" --location "Quebec"

# Ajouter manuellement une offre trouvée hors Adzuna (ex : LinkedIn)
job-hunter add

# Lister les offres suivies, avec leur dernier score et leur statut
job-hunter list

# Afficher le détail complet d'une offre
job-hunter show <id>

# Analyser la pertinence d'une offre par rapport au CV (score, compétences, écarts)
job-hunter score <id>

# Analyser en lot les offres pas encore scorées (estimation de coût + confirmation)
job-hunter score-all

# Générer une lettre de motivation personnalisée
job-hunter cover-letter <id>

# Mettre à jour le statut de candidature
job-hunter status <id> --set applied --note "Envoyée par courriel"

# Rafraîchir le texte du CV en cache (à relancer après modification du fichier)
job-hunter cv refresh

# Lancer le dashboard Streamlit (vue des offres + mise à jour de statut)
job-hunter dashboard
```

## Statut du projet

114 tests (unitaires + intégration), couverture 99 %. Vérifié de bout en bout avec une vraie base
PostgreSQL et le vrai CV : recherche Adzuna réelle, extraction du CV (5582 caractères extraits du
CV réel), suivi de statut, dashboard Streamlit (health check confirmé), et scoring réel via un
modèle local Ollama (gratuit, `llama3.2:3b`).

Voir `docs/architecture.md` pour l'historique des décisions d'architecture (ADR) et les limites
connues (notamment : les descriptions Adzuna sont tronquées, pas le texte intégral de l'annonce).

## Tests

⚠️ **Ne jamais lancer `pytest` avec `DATABASE_URL` pointant vers la base d'usage réel.** Les
tests d'intégration vident leurs tables après chaque test (`_clean_tables`,
`tests/integration/persistence/conftest.py`) — pointer par erreur vers la base réelle
détruirait silencieusement les offres et candidatures suivies (déjà arrivé une fois pendant le
développement de ce projet). `pytest` cible par défaut une base séparée, `job_hunter_test`
(à créer une fois, voir Démarrage) ; un garde-fou dans `conftest.py` refuse de démarrer si
`DATABASE_URL` pointe explicitement vers `job_hunter`.

`pytest` applique un seuil de couverture minimal de 90 % (`pyproject.toml`,
`[tool.coverage.report]`) sur **chaque invocation**, y compris les invocations filtrées.

⚠️ Piège courant : lancer un sous-ensemble de tests par marqueur (ex : `pytest -m integration`
ou `pytest -m unit`) désélectionne le reste de la suite, donc la couverture n'est mesurée que sur
ce que ce sous-ensemble exerce — le seuil de 90 % échouera alors presque toujours, même si tous
les tests exécutés passent.

- Pour un run complet avec le vrai seuil de couverture (ce que fait la CI) : `pytest` (sans `-m`)
- Pour lancer un sous-ensemble sans se soucier de la couverture : ajoute `--no-cov`, ex.
  `pytest -m integration --no-cov`
