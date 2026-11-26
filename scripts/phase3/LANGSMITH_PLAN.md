# LangSmith — complément Phase 3 : observabilité et évaluation du retrieval

2026-11-12 — CHG-0147 : cadrage initial documentaire. **Mise à jour CHG-0148 : code d'observabilité et évaluateurs offline intégrés/testés ; voir [guide courant](LANGSMITH_README.md). Connexion SaaS et qualification complète non validées.** Le contenu ci-dessous décrit les objectifs de la proposition initiale ; les mentions « à implémenter/non implémenté » de cet inventaire correspondent à l'état inspecté avant CHG-0148. La DoD finale conserve les cases non attestées par cette livraison de code.

## 1. Décision, numérotation et portée

Demande propriétaire : ajouter LangSmith à Phase 3 et documenter son implémentation. Autorité : **OWNER INSTRUCTION / MANDATORY locale** pour ce cadrage ; détails techniques **DERIVED / TARGET** de la traçabilité et de l'évaluation (FR-008–019, CON-006/007, SEC-003/004 ; PDF §4.2 p4, §7 p5, §9 p6–7). LangSmith n'est pas présenté comme une prescription du PDF. Seuils et volumes ci-dessous : **PROPOSED / TARGET**, à figer avant mesures.

La demande nomme « phase 3 — Améliorer la recherche ». Dans la roadmap effective, **Phase 2 = Améliorer la recherche ; Phase 3 = Ajouter l'orchestration agentique**. Ce complément P3-LS couvre l'observation et l'évaluation de la recherche utilisée par Phase 3 ; il ne renumérote aucune phase ni aucun sprint déjà validé. Les étapes L0–L6 ci-dessous sont des lots du complément, pas de nouveaux sprints S1–S4.

Décision conservée, ADR-017/CHG-0047 : **BGE-M3 dense + BM25 lexical → RRF fusion → BAAI/bge-reranker-v2-m3**. LangSmith reçoit des événements et résultats d'évaluation ; il ne produit ni embeddings, ni candidats, ni scores de recherche. Aucun remplacement de Qdrant, aucun learned sparse ajouté, aucun entraînement VLM. L'adaptation du reranker reste Phase 6.

## 2. Inventaire vérifié : disponible / planifié

| Composant | Réalité inspectée | Travail LangSmith prévu |
|---|---|---|
| Ingestion Phase 1 | Extraction native PyMuPDF/OCR docTR, provenance et index existants | Spans d'extraction et liaison à la génération d'index ; pas de réingestion pour obtenir des traces historiques |
| Retrieval | `src/maintidoc/assistant/retrieval.py`, `RetrievalSettings(depth=20, rrf_k=60, text_mode='hybrid')` ; dense/BM25 et RRF dans une requête Qdrant `prefetch` | Span mesuré de cette requête combinée, compteurs et configuration ; détail serveur seulement si réellement observable |
| Recherche globale | `corpus.py`, P3-C1 : encodage commun, recherche par index autorisé, regroupement puis reranking commun | Parent corpus, enfants par index pseudonymisé, span du vrai helper GPU |
| Orchestration | LangGraph réel, LangChain Core, sorties strictes, SQLite/reprise et droits ; S1–S4 validés, P3-C1 testé/démontré CHG-0144 | Rattacher les appels custom au graphe existant, sans doublons ni export de l'état brut |
| Traçage actuel | `live_workflow.py` force `LANGSMITH_TRACING=false` et `LANGCHAIN_TRACING_V2=false` à l'import ; scripts de vérification également | Remplacer uniquement la politique applicative par une configuration explicite sûre, garder tests/preuves historiques désactivés |
| API/UI | UI Streamlit locale ; FastAPI figure dans l'architecture cible, aucune application FastAPI trouvée dans `src/` et aucun extra API déclaré | Préparer contrat HTTP ; middleware seulement lorsque l'API est effectivement implémentée |
| MCP | Transport réel/création non livrés, contrats et cas TEST_ONLY distincts | Instrumenter les appels réels en Phase 4, jamais inventer des spans d'actions non exécutées |
| Livraison | Livraison humaine Phase 3 encore en attente | Ce document n'accorde aucune validation de phase ni ouverture de Phase 4 |

Les 266 tests et essais CUDA historiques CHG-0144 concernent l'application existante, pas LangSmith. Aucune campagne LangSmith, nouvelle mesure de qualité ou installation n'est réalisée par cette modification Markdown.

## 3. Versions et compatibilité vérifiées le 2026-11-12

Inspection de `pyproject.toml`, métadonnées `.venv/Lib/site-packages` et métadonnées officielles PyPI :

| Paquet | Déclaré / observé | Contrainte officielle utile | Conclusion |
|---|---|---|---|
| Python | Projet `>=3.11` | Les trois paquets ci-dessous acceptent Python `>=3.10` ; Core exige aussi `<4` | Choisir et figer un interpréteur réellement testé ; pas toutes les versions futures `>=3.11` |
| `langgraph` | `==1.2.20`, installé 1.2.20 | `langchain-core>=1.4.7,<2` ; checkpoint `>=4.3.0,<5` | Core 1.7.6 respecte la contrainte |
| `langchain-core` | `==1.7.6`, installé 1.7.6 | `langsmith>=0.14.9,<1.0.0` | SDK 0.14.17 respecte la contrainte |
| `langsmith` | Transitif, installé 0.14.17 ; version courante PyPI 0.14.17 lors de la consultation | Python `>=3.10` | Candidat à épingler explicitement `==0.14.17` dans un extra observability |
| `langchain` monolithique | Non déclaré/non observé | Inutile pour les Runnable/PromptTemplate/PydanticOutputParser actuels | Ne pas l'ajouter pour le seul traçage |
| `langgraph-checkpoint-sqlite` | Extra orchestration `==3.1.3` | Compatibilité transitive complète à résoudre avec les pins existants | Conserver la version et contrôler le résolveur à L0 |
| FastAPI | Cible, non déclaré | Version à sélectionner avec Starlette/Pydantic existants | Aucun pin inventé ni migration API dans ce complément initial |

**Compatibilité déclarative vérifiée, intégration d'exécution non certifiée.** Pas de mise à niveau générale. L0 doit produire résolution complète/lock, `pip check` dans un environnement isolé et smoke tests de `traceable`, `tracing_context`, graphe, SQLite et reprise. Consigner versions transitives et Python ; arrêter si conflit. Reconsulter les sources lors de l'implémentation plutôt que supposer ces versions encore courantes.

Sources mainteneurs : [LangGraph 1.2.20](https://pypi.org/pypi/langgraph/1.2.20/json), [Core 1.7.6](https://pypi.org/pypi/langchain-core/1.7.6/json), [LangSmith courant](https://pypi.org/pypi/langsmith/json). Les API de traçage sont décrites par [LangGraph/LangSmith](https://docs.langchain.com/langsmith/trace-with-langgraph) et [configuration explicite](https://docs.langchain.com/langsmith/trace-without-env-vars).

## 4. Architecture et data flow prévus

```mermaid
flowchart TD
    PDF[PDF autorisé] --> EX[Extraction native ou OCR Phase 1]
    EX --> IDX[Index Qdrant et provenance]
    UI[UI locale actuelle / future API FastAPI] --> ROOT[Requête et correlation_id serveur]
    ROOT --> ACL[Accès et corpus actif autorisé]
    ACL --> GRAPH[LangGraph existant]
    GRAPH --> RET[Retrieval par index]
    IDX --> RET
    RET --> HY[BGE-M3 dense + BM25 puis RRF dans Qdrant]
    HY --> RR[Reranking commun bge-reranker-v2-m3]
    RR --> GEN[VLM local et vérification citations/soutien]
    GEN --> OUT[Réponse ou clarification/abstention]
    EX -. événements filtrés .-> AD[Adaptateur observabilité prévu]
    ROOT -. contexte .-> AD
    GRAPH -. événements filtrés .-> AD
    RET -. événements filtrés .-> AD
    RR -. événements filtrés .-> AD
    AD --> MODE{Mode explicite}
    MODE --> OFF[Désactivé : aucun export]
    MODE --> LOCAL[JSONL et métriques locales privées]
    MODE --> LS[LangSmith distant autorisé]
    GOLD[Dataset local versionné et qrels] --> EVAL[Évaluateurs déterministes]
    OUT --> EVAL
    EVAL --> LOCAL
    EVAL -. publication autorisée .-> LS
```

Les flèches pointillées représentent le complément planifié. Les traces ne sont jamais une autorité d'accès, un checkpoint, une preuve originale ou un mécanisme d'approbation. Les magasins actuels restent les autorités métier. Une panne d'export doit laisser fonctionner les contrôles métier et la réponse.

## 5. Prérequis, configuration et secrets

L0 : inventorier le code/preuves sans les réécrire, figer révision applicative et corpus/index, sauvegarder les notes privées hors Git, résoudre l'extra observability. Aucun téléchargement modèle ; modèles non-VLM sous `D:\models`, ordonnanceur GPU existant conservé.

Contrat de configuration **à implémenter** : `MAINTIDOC_OBSERVABILITY_MODE=off|local|langsmith`. Priorité à `off` (défaut) et refus d'une valeur inconnue. `local` force le traçage SDK externe désactivé et n'instancie aucun client exporteur. En mode `langsmith`, clé/destination invalides : signaler une erreur de configuration et poursuivre sans export ; jamais choisir un autre endpoint par défaut. Les variables applicatives ci-dessous n'existent pas encore dans le code.

Exemple partageable sans secret (à mettre plus tard dans `.env.example`, sans charger automatiquement `.env` en production) :

```dotenv
MAINTIDOC_OBSERVABILITY_MODE=off
LANGSMITH_TRACING=false
LANGCHAIN_TRACING_V2=false
LANGSMITH_HIDE_INPUTS=true
LANGSMITH_HIDE_OUTPUTS=true
LANGSMITH_TRACING_SAMPLING_RATE=0.1
# Seulement après autorisation d'export et injection d'une clé côté serveur :
# LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com
# LANGSMITH_PROJECT=maintidoc-dev
# LANGSMITH_WORKSPACE_ID=<identifiant non secret du workspace>
# LANGSMITH_API_KEY : injectée par gestionnaire de secrets, jamais ici
# Workspace basé sur agents : LANGSMITH_AGENT_ID et
# LANGSMITH_AGENT_ENVIRONMENT=local, selon son mode d'adressage officiel.
```

Créer séparément les destinations dev/test/prod et eval ; clé à portée minimale, accessible au serveur seulement, rotation/révocation documentées, aucun passage à l'UI ni aux helpers GPU. `LANGSMITH_PROJECT` désigne un projet classique ; pour les workspaces basés sur agents, créer l'agent et utiliser l'adressage documenté (ou son `tracer_session_name` compatible). Ne pas mélanger ces modes sans smoke test. Choisir région/endpoint et workspace avant tout envoi.

`LANGSMITH_TRACING=false` seul ne suffit pas à prouver l'absence d'envoi : aucun `Client.create_run`, évaluation distante, `RunTree.post` ou autre export manuel n'est autorisé en off/local. Le contrôle applicatif doit couvrir tous les chemins. Sampling décidé à la racine et transmis aux enfants ; évaluations contrôlées à 100 %, production échantillonnée selon budget. Pas de changement global d'environnement par requête, incompatible avec la concurrence.

## 6. Confidentialité et redaction avant export

Profil par défaut : entrées/sorties cachées et metadata en liste blanche. Exclure texte de question, prompts, sorties VLM, extraits OCR, chunks, tableaux, PDF/photos/base64, chemins disque, URL signées, clés/tokens, cookies/Authorization, identités/groupes ACL, équipement réel et payload MCP. Ne jamais exporter directement le dictionnaire `trace` actuel de retrieval : il contient filtre et requête/vecteurs. Les états/checkpoints LangGraph et arguments `app/index/subject` ne doivent pas être sérialisés.

Construire des enveloppes sûres explicites avec nombres/statuts/versions. Utiliser `Client(hide_inputs=True, hide_outputs=True)` et les protections documentées pour les callbacks automatiques ; tester aussi metadata, événements custom, noms de run et messages d'erreur. Les erreurs externes reçoivent un code stable, aucune exception brute contenant du texte. Les callbacks LangChain ne doivent pas contourner ce filtre. Masquage regex seul insuffisant ; pas de contenu libre autorisé en production. Un profil de debug riche reste local et restreint ou réservé à des fixtures synthétiques autorisées.

Pseudonymiser identifiants utilisateur/document avec HMAC et secret distinct, jamais un simple hash d'une question devinable. Garder correspondance et qrels localement ; publier uniquement les identifiants de fixtures autorisées. Définir avant activation propriétaire des données, accès au workspace, région, durée de conservation et procédure d'effacement des traces/datasets/exports. Proposition initiale : dev 7 jours, prod 30 jours si contrat et besoin validés ; aucune durée garantie par ce document. Même contrôle sur JSONL local, rotation et permissions de fichiers. Référence : [protection des données de trace](https://docs.langchain.com/langsmith/mask-inputs-outputs).

## 7. Propagation, spans et instrumentation concrète

### Racine et IDs

Créer un `correlation_id` UUID serveur à chaque requête, y compris off/local ; le renvoyer dans les logs structurés et futur `X-Correlation-ID`. L'ID fourni par un client non fiable n'est pas un parent de trace. `trace_id` LangSmith désigne la trace, `run_id` chaque span ; `thread_id` LangGraph désigne la session persistante. Ne pas les confondre ni exposer la clé de session interne. Stocker une relation locale pseudonymisée session/opération/correlation/run, sans en faire un droit d'accès.

Dans la future API publique : retirer `langsmith-trace`/`baggage` entrants non fiables, puis créer la racine après authentification. Pour les appels internes authentifiés uniquement, transmettre `get_current_run_tree().to_headers()` et rejoindre le parent via `tracing_context(parent=...)`. `TracingMiddleware` FastAPI/Starlette convient à ce périmètre interne, après filtrage des headers. Ne pas l'ajouter aveuglément sur une API publique. [Guide officiel](https://docs.langchain.com/langsmith/distributed-tracing).

Threads/async : conserver le contexte via les mécanismes SDK/contextvars et le tester sous concurrence. Sous-processus GPU : transmettre uniquement une enveloppe sûre correlation/parent interne, jamais tout l'environnement ni la clé. Mesurer au parent autour du vrai processus si le SDK n'est pas chargé dans le worker. Redémarrage/reprise humaine : nouvelle racine d'opération liée à la session pseudonymisée et à l'opération précédente ; aucun span maintenu artificiellement ouvert pendant une pause de plusieurs jours, aucune réexécution modèle pour recréer une trace.

### Catalogue de spans cible

| Nom stable | Placement / mesure réelle | Champs sûrs particuliers |
|---|---|---|
| `ingestion.extract` | Parent du job Phase 1, indépendant de la requête de recherche | génération pseudonymisée, nombre pages, statut |
| `extraction.native`, `extraction.ocr` | Autour des appels réellement exécutés ; OCR absent = pas de faux run | moteur/version, pages traitées, durée ; aucun texte |
| `request.documentary` | Entrée actuelle UI/service puis future API | correlation, mode, statut final, total monotone |
| `retrieval.corpus` | Découverte autorisée, encodage unique, résultats communs | nombre index recherchés/exclus, taille corpus versionnée |
| `retrieval.encode` | Vrai helper BGE-M3 et branche visuelle éventuelle | modèle/révision, dimensions, temps queue/initialisation/inférence si mesurables |
| `retrieval.hybrid` | Une requête Qdrant dense+BM25+RRF par index, revalidation incluse clairement bornée | depth=20, rrf_k=60, candidats, index pseudonymisé |
| `retrieval.dense`, `retrieval.lexical`, `retrieval.fusion` | Sous-étapes souhaitées ; aujourd'hui exécutées côté Qdrant dans la même requête | configuration et `timing_available=false` si pas de télémétrie serveur ; jamais durée inventée |
| `retrieval.rerank` | Autour du vrai helper GPU commun, pas seulement le tri Python `rerank()` | BAAI/bge-reranker-v2-m3/révision, candidats entrée/sortie, durée |
| `context.build` | Après revalidation, construction des cinq textes et images autorisées | nombre éléments, budget et troncature sans contenu |
| `answer.generate`, `answer.verify` | Appels locaux existants + vérification déterministe | modèle/prompt versions, appels consommés, résultat soutenu/abstention |
| `graph.*`, puis `mcp.*` | Nœuds réels et futurs appels Phase 4 ; éviter les doubles spans automatiques/custom | transition, statut, budget, approval_present booléen ; jamais approval_token |

Ne pas séparer la requête hybride en trois requêtes pour le seul affichage des spans : cela changerait comportement et latence. Première livraison : `retrieval.hybrid` mesuré, description des trois étapes dans metadata. L'obtention de durées indépendantes est conditionnée à une télémétrie serveur fiable ; sinon rester `unavailable` et documenter cette limite dans la DoD.

Employer `traceable`/`trace` pour code custom ; utiliser les callbacks natifs de LangChain/LangGraph pour Runnable et nœuds déjà instrumentés. Passer `RunnableConfig` (`run_name`, `tags`, `metadata`) explicitement aux `invoke/ainvoke` imbriqués. Wrapper sûrs et `tracing_context(enabled=...)` au point d'entrée, configuration centrale au démarrage. Ne pas décorer une fonction recevant tout l'état métier sans bloquer sa capture. Exemple de contrat, pas de code livré :

```python
safe_metadata = {"correlation_id": correlation_id,
                 "retrieval_strategy": "bge-m3+bm25/rrf/bge-reranker-v2-m3",
                 "depth": 20, "rrf_k": 60, "dataset_version": "fr-en-v1"}
config = {"run_name": "maintidoc.documentary",
          "tags": ["env:dev", "phase:3", "mode:documentary"],
          "metadata": safe_metadata}
# L'adaptateur futur ouvre le contexte filtré, puis graph.invoke(state, config).
# Aucun export de state ; mode off/local : aucun client distant ni callback exporteur.
```

Metadata commune : version schéma trace, révision code (commit si disponible, sinon empreinte locale : dépôt actuellement largement non committé), modèles/révisions, prompts/checksums, versions Python/SDK/Qdrant, index/corpus/génération pseudonymisés, dataset/split, variante et paramètres. Tags bornés : environnement, phase, mode, langue/sens cross-language, variante, statut. Les UUID et identifiants documentaires restent en metadata, pas dans les tags à forte cardinalité. Temps monotone pour durées, UTC pour horodatages ; champs absents explicitement non mesurés.

## 8. Datasets FR/EN/cross-language et métriques

Créer une source de référence locale JSONL et un manifeste versionnés par empreinte. Export LangSmith facultatif, après contrôle de droits/redaction ; « offline evaluation » dans LangSmith signifie évaluation avant production et ne garantit pas absence de réseau. Le mode local exige réellement zéro envoi.

Proposition : 80 questions (20 FR→FR, 20 EN→EN, 20 FR→EN, 20 EN→FR), plus 12 cas négatifs séparés (absence, ambiguïté, contradiction, révocation/accès interdit). Au moins deux familles documentaires ; séparer développement/contrôle par document ou famille, et regrouper traductions/paraphrases dans le même split. Les 18 questions déjà vues en Phase 2 restent développement/historiques, pas un nouveau test indépendant. Annotation humaine des pertinences et double revue des désaccords avant référence figée ; aucun cas généré automatiquement tenu pour vérité sans revue.

Exemple synthétique de ligne, **format proposé** (aucune pertinence réelle prétendue) :

```json
{"id":"fr_en_001","inputs":{"question":"Quelle alimentation électrique est requise ?","query_language":"fr","document_language":"en"},"outputs":{"relevance":{"fixture_manual_v1:p12:e03":2,"fixture_manual_v1:p13:e01":1}},"metadata":{"split":"control","family":"fixture-A","corpus_version":"fixtures-v1","answerable":true}}
```

Identité complète d'un résultat : document/version/génération/index/élément, avec page et empreinte du passage dans les qrels locaux. Évaluer au même niveau (chunk canonique), dédupliquer les voisins recouvrants selon règle figée ; aucune collision d'element_id entre manuels. Grades 0/1/2 : non pertinent/utile/répond directement. Grades >=1 sont pertinents pour Recall/MRR. Pour chaque cas positif, qrels non vides, corpus actif figé et droits connus.

| Mesure | Définition vérifiable |
|---|---|
| Recall@5 | Nombre de chunks pertinents uniques dans les cinq premiers / nombre total de pertinents annotés ; moyenne par question |
| nDCG@5 | DCG = somme aux rangs 1..5 de `(2**grade-1)/log2(rank+1)` ; diviser par IDCG@5 construit depuis les qrels |
| MRR | Moyenne de `1/premier rang pertinent` sur liste finale complète évaluée ; absent = 0. Publier profondeur effectivement disponible ; ne pas appeler MRR complet une mesure top5 |
| MRR@5 | Mesure complémentaire tronquée à cinq, 0 si premier pertinent après cinq ; explicitement distincte de MRR |
| Latence | p50/p95/p99 et N, par requête retrieval, rerank, extraction/job et bout en bout ; inclure timeout/échecs séparément, pas seulement succès |

Cas sans pertinent : Recall/nDCG/MRR non définis, exclus des moyennes positives et comptés séparément (abstention correcte, faux positif, fuite ACL). Requêtes interdites : zéro contenu divulgué est un garde bloquant ; un classement performant ne compense aucune fuite. Rapports global et par langue/sens/famille, N et taux d'erreur ; bootstrap apparié par question/famille pour intervalles de différence, sans prétendre à une amélioration sur un très petit contrôle.

## 9. Baseline, expérimentation, coût et modes locaux

Figer d'abord **B0 = pipeline courant hybride depth20/k60 + reranker pré-entraîné**, sur même corpus, qrels, hardware, seeds/configuration. Comparer B0 off et B0 instrumenté sans changer classement/modèles. Ablations dense seul, lexical seul, hybride sans reranker servent au diagnostic ; elles ne remplacent pas la décision d'architecture. Optimisations ultérieures testées une par une ; résultats défavorables conservés. Les chiffres historiques de README/ADR ne sont pas la baseline de cette nouvelle campagne sans identité corpus/questions/configuration.

Protocole proposé : un warm-up identifié, mesures cold séparées, au moins trois répétitions chaudes par cas positif, ordre alterné/randomisé et concurrence fixée à 1 sur ce GPU ; chrono retrieval distinct du VLM. Mesurer surcoût off/local/SDK distant avec export normal et panne réseau. Seuil proposé à figer avant mesure : qualité et ordre strictement identiques sur fixtures déterministes, aucun contrôle d'accès dégradé ; p95 retrieval instrumenté <= baseline + max(5 %, 20 ms). Pas de p95 global promis ; cible PDF p95 et retrait local du plafond60s CHG-0110 restent distincts.

Budget : estimer racines/jour × sampling × rétention et volume d'événements/stockage ; compter aussi expériences/retries. Usage réel et limites de compte à suivre, alerte et arrêt de l'export au plafond configuré. Tarifs non figés ici : [tarification officielle](https://www.langchain.com/pricing), consultée le 2026-11-12 ; coût SaaS, stockage local et éventuelle licence self-hosted distincts. Évaluateurs Recall/nDCG/MRR déterministes sans LLM-as-judge requis. Les coûts tokens VLM local ne sont pas une facture API ; publier durée GPU/ressources, tokens seulement si réellement mesurés.

Trois profils :

- **off**, défaut : pas d'export ni dépendance réseau ; fonctionnalité métier disponible.
- **local offline facultatif** : mêmes métriques via fonctions locales, fichiers JSONL/CSV privés et correlation IDs ; aucune clé, aucun compte ou backend LangSmith nécessaire. Les sorties ne sont pas un « projet LangSmith local » ni une UI LangSmith. Vérifier sorties réseau bloquées, tous modèles déjà présents, aucune synchronisation implicite future.
- **langsmith** : export filtré vers destination autorisée ; projet de traçage et expériences évaluées. Self-hosting LangSmith réel = option séparée avec infrastructure/licence/conditions air-gap à vérifier, pas un service gratuit embarqué supposé. Voir [self-hosted](https://docs.langchain.com/langsmith/self-hosted).

## 10. Lots de mise en œuvre et preuves attendues

| Lot | Travail technique | Sortie et critère de passage |
|---|---|---|
| L0 — Compatibilité | Inventaire, résolution pins, extra observability explicite, config et modèle de données sûr | Lock/versions, `pip check` et smoke import/graphe/SQLite PASS ; aucune mise à niveau silencieuse |
| L1 — Sécurité et modes | Adaptateur off/local/langsmith, hide I/O, whitelist, quotas, faux exporteur en tests | off/local sans socket export, canaris absents de tous payloads, aucun secret dans fichiers suivis |
| L2 — Retrieval/extraction | Spans autour des vrais appels, IDs corrélés dans workers, durées combinées Qdrant honnêtes | Arbre contrôlé sans doublons, erreurs/revocations tracées sans payload, classement inchangé |
| L3 — Graphe et reprise | Callbacks filtrés, config propagée, sessions/opérations séparées | Concurrence sans mélange, reprise sans nouvel appel modèle, budgets/droits identiques |
| L4 — Évaluation | Dataset FR/EN revu, qrels/splits/manifeste, évaluateurs locaux et publication optionnelle | Oracles métriques PASS, B0 reproductible et rapports par strate avec N/latence |
| L5 — Résilience et démonstration | Timeout/401/429/export indisponible, overhead, retour arrière | Résultat métier préservé, buffer borné, arrêt SDK borné, aucune attente réseau sur chemin critique |
| L6 — Livraison documentaire | Preuves, limites, guide config/rotation/effacement, bilan | Statuts mis à jour seulement avec preuves ; revue humaine de livraison toujours distincte |

FastAPI : contrat de IDs et frontière de confiance défini maintenant ; tests HTTP/middleware exécutés lorsque cette API existe, avec livraison séparée documentée. MCP Phase 4 : traces par appel et corrélation idempotente sans token/contenu ; sécurité Phase 5 : accès/rétention consolidés ; Phase 6 : expériences original/adapté sur splits étanches ; Phase 7 : exploitation/quota. Ces raccordements futurs ne bloquent pas une première livraison locale correctement bornée et ne sont pas déclarés implémentés.

Tests requis : absence de secrets et contenu canari (entrées/sorties/metadata/erreurs/callbacks), clé héritée avec mode off, deux requêtes concurrentes, worker arrêté, annulation, reprise SQLite et révocation, refus de headers publics, transmission interne, résultat sans source, index indisponible, extra observability absent avec dépendances d'orchestration présentes en off/local, export en panne/queue saturée, shutdown borné. Fixtures de métriques : pertinent rang1, rang5, rang6, absent, plusieurs pertinents, grades différents, doublon et qrels vides. Pas de tests factices reproduisant seulement le décorateur.

Rollback : passer le mode à off et redémarrer/recharger proprement la configuration ; désinscrire callbacks/exporteur et vider/abandonner la queue selon politique bornée, sans vider checkpoints ni index. Revenir au commit/empreinte avant complément si nécessaire ; révoquer la clé séparément si fuite, suivre procédure d'effacement du backend. Vérifier même réponse/classement/budgets, reprise intacte et zéro export après rollback. Aucun appel de traçage ne doit pouvoir désactiver les contrôles d'accès métier.

## 11. Definition of done du complément P3-LS

- [ ] Pins/résolution et version Python enregistrés ; tests de compatibilité et régression pertinents PASS.
- [ ] Modes off/local/distant vérifiés, off par défaut ; zéro secret committé, zéro contenu interdit exporté, même via callbacks automatiques.
- [ ] Corrélation racine/graphe/worker/reprise vérifiée ; extraction liée au bon index, sans recréer de faux historique.
- [ ] Retrieval et reranker réel observables ; durées dense/lexical/fusion absentes explicitement signalées si Qdrant ne les expose pas ; aucun faux timing.
- [ ] Qrels FR/EN/cross-language revus, splits et baseline figés ; Recall@5/nDCG@5/MRR/MRR@5/latence publiés avec N, strates et limites.
- [ ] Classement/budgets/ACL inchangés par instrumentation ; overhead et panne réseau conformes aux seuils figés avant campagne.
- [ ] Quota, coût estimé, rétention, rotation/effacement et rollback démontrés ; parcours local sans réseau démontré.
- [ ] Guide utilisateur/exploitation, preuves et limites mis à jour ; aucun raccordement FastAPI/MCP futur présenté comme livré ; revue humaine distincte enregistrée.

## 12. Prompt pour l'implémentation ultérieure

```text
Dans le dépôt MAINTiDOC, implémente le complément P3-LS décrit dans
scripts/phase3/LANGSMITH_PLAN.md. Lis AGENTS.md et l'état courant avant toute
modification. Vérifie à nouveau les versions officielles et résous les pins
sans mise à niveau générale. Conserve BGE-M3 dense + BM25 → RRF →
BAAI/bge-reranker-v2-m3, modèles et contrôles d'accès/budgets/citations.
Travaille par lots L0–L6, avec preuves et régression utiles. Implémente
off par défaut, local réellement offline sans SDK exporteur, et distant
explicitement activé. Centralise configuration, redaction et quotas ; ne
capture pas l'état LangGraph brut, les documents, photos, prompts ou secrets.
Remplace la désactivation applicative à l'import par ce contrat sûr, sans
réécrire les anciens scripts/preuves. Instrumente les vrais appels retrieval,
extraction et helper reranker ; ne fabrique pas des timings séparés pour la
requête Qdrant combinée. Propage correlation/trace/run IDs de façon sûre,
teste concurrence, workers et reprise sans nouvelle inférence. Crée datasets
FR/EN/cross-language autorisés et qrels revus ; calcule localement Recall@5,
nDCG@5, MRR, MRR@5 et latence ; compare à B0 figé. Aucun upload de document
privé ni activation SaaS sans destination/politique autorisées : préparer et
tester l'export avec fixtures/faux transport si clé absente. FastAPI reste un
raccordement futur tant qu'aucune API réelle n'est dans le périmètre ; ne
crée pas une nouvelle API ou un serveur MCP pour cette seule tâche. Respecte
D:\models et les contraintes GPU. Mets à jour CHANGELOG/docs avec résultats
réels, limites, fichiers changés, tests et rollback ; ne prétends pas à une
validation humaine de phase. Pas de staging/commit/push ni secrets committés.
```
