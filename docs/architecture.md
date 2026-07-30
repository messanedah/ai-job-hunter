# Architecture Decision Records (ADR)

## Statut du projet

114 tests (unitaires + intégration), couverture 99 %. Vérifié de bout en bout avec une vraie base
PostgreSQL et le vrai CV via le CLI (`add`/`list`/`show`/`status`/`search`, extraction CV,
dashboard Streamlit). Recherche Adzuna testée avec de vraies offres. Scoring vérifié avec un vrai
appel à un modèle local (Ollama, `llama3.2:3b`, voir ADR-010) — l'appel réel à l'API Claude reste
bloqué par un solde de crédit Anthropic insuffisant, ce qui a révélé que les erreurs API non
gérées faisaient planter le CLI avec une trace Python complète (corrigé, voir ADR-008).

## Limites connues

- **Adzuna : description tronquée.** L'API de recherche gratuite retourne un extrait de
  l'annonce (quelques centaines de caractères), pas le texte intégral. Le scoring et les lettres
  de motivation générés à partir d'une offre Adzuna auront donc un contexte plus pauvre que pour
  une offre ajoutée manuellement (`job-hunter add`) avec le texte complet collé depuis l'annonce.
- **Adzuna : une seule page de résultats.** `AdzunaClient.search()` ne pagine pas — au-delà de 50
  résultats (limite d'une page), les résultats suivants ne sont pas récupérés. Suffisant pour
  l'usage personnel visé (`MAX_RESULTS_PER_SEARCH` par défaut à 20).
- **Pas de nouvelle tentative applicative sur les appels Claude.** Au-delà des tentatives
  automatiques du SDK Anthropic (erreurs réseau, 429, 5xx), aucune logique de retry additionnelle
  n'a été ajoutée — un échec (ex : refus de sécurité, troncature) remonte une `RuntimeError`
  explicite plutôt que de réessayer silencieusement.
- **Le dashboard Streamlit est en lecture seule pour tout sauf le statut.** Le scoring et la
  génération de lettres restent volontairement CLI-only (voir ADR-007).
- **Qualité du scoring avec Ollama sensiblement inférieure à Claude.** Vérifié en usage réel
  (voir ADR-010) : `llama3.2:3b` a tendance à lister l'ensemble des compétences du CV comme
  « correspondantes » plutôt que de les croiser rigoureusement avec les exigences de l'offre.
  Attendu pour un modèle de cette taille — voir ADR-010 pour le compromis assumé.

## ADR-001 : Architecture hexagonale allégée

**Contexte** : contrairement à un pipeline à étapes séquentielles, cet agent a réellement 4 ports
externes indépendants (Adzuna, Claude, extraction CV, PostgreSQL) qui doivent pouvoir être testés
sans dépendance réseau ni base de données réelle.

**Décision** : `domain` (entités pures) / `application` (ports + use cases) / `infrastructure`
(implémentations concrètes) / `interface` (CLI + dashboard, composition root). Contrairement à
`montreal-open-data-pipeline`, pas de couche Factory/Strategy supplémentaire : une seule source
d'offres (Adzuna) et un seul fournisseur IA (Claude) ne justifient pas cette indirection
(principe YAGNI — voir aussi l'ADR-004 de ce même projet frère, qui documente un choix similaire).

## ADR-002 : PostgreSQL plutôt que SQLite

**Contexte** : un outil personnel mono-utilisateur pourrait raisonnablement utiliser SQLite
(zéro configuration).

**Décision** : PostgreSQL, comme `montreal-open-data-pipeline`. Une instance tourne déjà
localement sur le poste de développement (le coût de configuration de SQLite ne s'applique donc
pas), la cohérence du récit de portfolio (SQLAlchemy/Alembic sur deux projets) est plus forte, et
le pattern CI-avec-service-Postgres est directement réutilisable.

## ADR-003 : `claude-sonnet-5` comme modèle par défaut, `thinking` désactivé

**Contexte** : le scoring (extraction structurée) et la génération de lettres sont des tâches à
appel unique, sans raisonnement multi-étapes — pas un agent au sens strict.

**Décision** : `claude-sonnet-5` par défaut (`CLAUDE_MODEL` configurable), avec
`thinking={"type": "disabled"}` sur les deux appels. Sonnet est environ 40 % moins cher qu'Opus
pour un usage personnel récurrent payé de la poche de l'utilisateur, et largement suffisant pour
ces deux tâches d'extraction/génération simples.

## ADR-004 : Agrégation via l'API Adzuna plutôt que le scraping LinkedIn/Indeed

**Contexte** : LinkedIn et Indeed bloquent le scraping automatisé par leurs conditions
d'utilisation (déjà constaté sur ce projet : un simple `WebFetch` vers un profil LinkedIn a
retourné un HTTP 999, la réponse anti-scraping de LinkedIn).

**Décision** : Adzuna (agrégateur officiel, gratuit, couverture Canada) comme source automatisée,
complétée par l'ajout manuel (`job-hunter add`) pour les offres trouvées sur LinkedIn ou ailleurs.
Aucune tentative de contournement technique des protections anti-scraping.

## ADR-005 : Container de composition testable, séparé du CLI

**Contexte** : contrairement au CLI de `montreal-open-data-pipeline` (composition root pure, non
testée — sa validation passe par l'exécution réelle), ce CLI contient de vrais garde-fous
(estimation de coût, confirmations sur `score-all`) qui méritent d'être testés.

**Décision** : `interface/cli/container.py` isole la construction des implémentations réelles
(`get_job_repository()`, `get_scoring_port()`, etc.), que les tests remplacent par monkeypatch
pour injecter des fakes — sans jamais mocker l'infrastructure réelle ni toucher aux commandes
Typer. `container.py` lui-même reste exclu de la couverture (composition root pure, testerait des
mocks contre des mocks).

## ADR-006 : Garde-fous de coût sur les appels Claude

**Contexte** : chaque scoring/génération de lettre est un appel API payant ; un usage
irréfléchi (ré-analyser la même offre en boucle, analyser tout en lot sans confirmation) coûte
de l'argent réel à l'utilisateur.

**Décision** : `ScoreJobUseCase`/`GenerateCoverLetterUseCase` réutilisent un résultat existant
sauf `--force` (une description d'offre est immuable après création dans cet outil — pas de
commande d'édition — donc un score existant reste valide indéfiniment, pas besoin de comparer un
hash de contenu). La commande CLI `score-all` affiche un décompte et demande une confirmation
avant d'envoyer N appels.

## ADR-007 : Dashboard Streamlit en lecture seule (sauf statut)

**Contexte** : le dashboard doit rester une vue de consultation rapide, pas une seconde
application dupliquant la logique du CLI.

**Décision** : le dashboard réutilise directement les mêmes cas d'usage que le CLI (pas d'API
REST intermédiaire). Une seule action d'écriture : mise à jour du statut de candidature
(`UpdateApplicationStatusUseCase`). Le scoring et la génération de lettres — des actions
payantes avec garde-fous de confirmation dans le CLI — restent volontairement absents du
dashboard pour garder un point de contrôle unique sur les dépenses API.

## ADR-008 : Erreurs de l'API Claude interceptées proprement dans le CLI

**Contexte** : trouvé en usage réel — un premier appel réel à `score` (solde de crédit Anthropic
insuffisant) a fait planter le CLI avec une trace Python complète (`BadRequestError` non
interceptée), au lieu d'un message clair pour un outil personnel.

**Décision** : `score`, `score-all` et `cover-letter` interceptent désormais `anthropic.APIError`
(classe de base couvrant les erreurs HTTP et réseau du SDK) et affichent `error.message` en rouge
avant de sortir en code 1, plutôt que de laisser remonter l'exception brute.

## ADR-009 : Base de données de test isolée de la base d'usage réel

**Contexte** : trouvé en usage réel — la valeur par défaut de `DATABASE_URL` dans
`tests/integration/persistence/conftest.py` pointait vers la même base (`job_hunter`) que celle
utilisée par le CLI/dashboard pour le suivi réel. Lancer `pytest` depuis un terminal où aucune
variable d'environnement `DATABASE_URL` n'était positionnée a silencieusement vidé les offres et
candidatures de démonstration via la fixture `_clean_tables` (autouse, vide `jobs` — et par
CASCADE `scores`/`applications`/`cover_letters` — après chaque test).

**Décision** : la valeur par défaut pointe maintenant vers une base dédiée `job_hunter_test`
(à créer une fois, voir README), et un garde-fou explicite dans la fixture `engine` refuse de
démarrer si `DATABASE_URL` résout vers `job_hunter` (le nom de la base réelle), qu'il s'agisse de
la valeur par défaut ou d'une variable d'environnement positionnée par erreur. Le workflow CI a
été aligné sur le même nom de base pour la cohérence, même si le conteneur Postgres y est
éphémère et ne risque donc rien.

**Conséquences** : contrairement à `montreal-open-data-pipeline` (où le même risque existe en
théorie mais ne s'est pas matérialisé, la base de test par défaut restant identique à la base de
développement dans ce projet frère), ici le garde-fou est actif et empêche activement la
récidive plutôt que de simplement documenter le risque.

## ADR-010 : Fournisseur IA configurable — Claude ou Ollama (modèle local gratuit)

**Contexte** : le scoring et la génération de lettres passent par l'API Claude, payante (quelques
centimes par appel). Pour un usage personnel quotidien sans frais récurrents, un modèle local via
[Ollama](https://ollama.com) est une alternative gratuite et déjà envisageable grâce aux ports
`ScoringPort`/`CoverLetterGenerationPort` définis dès l'ADR-001.

**Décision** : ajout de `OllamaScoringClient`/`OllamaCoverLetterClient` (mêmes ports, appels HTTP
vers `http://localhost:11434/api/chat`) et d'un réglage `LLM_PROVIDER=claude|ollama` dans
`Settings`. `container.get_scoring_port()`/`get_cover_letter_port()` choisissent l'implémentation
selon ce réglage — Claude reste le fournisseur par défaut. Modèle local recommandé pour ce
projet : `llama3.2:3b`, choisi après mesure du matériel de développement (16 Go de RAM, pas de
GPU dédié — Llama 3.3 70B ou même Mistral/Gemma en 7-9B y seraient nettement plus lents).

**Conséquences** :
- Pour le scoring, Ollama est appelé avec `format: "json"` (JSON forcé côté serveur) plutôt que
  la sortie structurée native de Claude (`messages.parse`) — le JSON retourné est validé
  manuellement avec le même schéma Pydantic ; une réponse invalide lève une `RuntimeError`
  explicite (voir ADR-008 pour la gestion d'erreurs CLI, étendue à ce cas).
- Testé en usage réel (voir « Limites connues ») : `llama3.2:3b` produit un JSON valide et un
  score exploitable, mais avec une rigueur d'analyse sensiblement inférieure à Claude Sonnet 5 —
  compromis assumé pour un usage gratuit, pas un bug à corriger.
- Le CLI distingue les erreurs des deux fournisseurs (`anthropic.APIError` vs `httpx.HTTPError`
  pour un Ollama non démarré/injoignable) et adapte le message de confirmation de `score-all`
  (mention du coût uniquement quand `LLM_PROVIDER=claude`).

---

*Ce document est mis à jour à chaque décision d'architecture structurante du projet.*
