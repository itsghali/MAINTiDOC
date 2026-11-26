# LangSmith — utilisation de l'intégration P3-LS

**Résultat courant confirmé — 2026-11-15, CHG-0157 : `FULL_WORKFLOW_REMOTE_VERIFIED`.** Vrai parcours documentaire soumis dans Streamlit via AppTest : recherche globale, encodage/reranking, génération et contrôle locaux, réponse citant Searchline p66 (18–32Vcc), rendu et reprise vérifiés. 4appels modèle/0MCP ; 15événements soumis sans erreur/abandon, dont 13spans du parcours relus effectivement dans LangSmith EU après correction du harnais (noms, corrélation, trace, ancêtres, absence d'erreur et inputs/outputs vides). Les deux autres événements ne sont pas inclus dans cette confirmation de trace. Root distant : `cd02c7f1-0e72-4b40-9c4b-c2ea1ceeca9b`. Rapport privé `data/observability/workflow-ff4f8a3d68c441c0a9ffa0b8fe57e725/readback-recovery.json`, lu localement et conforme à la sortie propriétaire ; résultat applicatif original et échecs des premières relectures conservés. Relecture finale sans nouvelle inférence. Cet essai nominal n'est pas une qualification générale multimodale, une mesure p95/surcoût ni une livraison humaine Phase3 ; aucun navigateur client connecté au serveur Streamlit ni dashboard inspecté dans ce test. Les sections suivantes conservent l'historique des corrections.

**Correction de lecture actuelle — CHG-0156 :** l'essai de reprise via `list_runs()` a reçu HTTP400 et reste conservé. Les harnais utilisent désormais `runs.query()` asynchrone, consommé dans une boucle asyncio, avec UUID du projet, fenêtre temporelle explicite, pagination et champs sélectionnés en majuscules. Les métadonnées et ancêtres proviennent des champs modernes `metadata`/`parent_run_ids`. 25tests locaux PASS, dont transport simulé avec vrai parseur/paginateur SDK et refus d'un ID manquant. Aucune réussite distante du nouveau contrôle déduite ; relancer la même commande `--readback-only`. La reprise précédente est archivée avant tout nouveau rapport de reprise. Source : [migration officielle des requêtes](https://docs.langchain.com/langsmith/smithdb-sdk-migration-query-runs).

**Rectification courante — CHG-0155 :** le parcours applicatif réel a réussi (formulaire/réponse citant Searchline66/rendu/reprise, 4appels modèle, 15événements acceptés sans échec/abandon). Le contrôle de relecture a échoué : `Client.runs.retrieve()` était asynchrone, appelé sans attente ; le smoke CHG-0153 surestimait donc sa relecture. Harnais corrigés vers `list_runs()` synchrone et validation effective des IDs/champs. Reprise de lecture seule disponible avec `verify_langsmith_workflow.py --readback-only <summary.json>` ; aucun nouveau calcul modèle requis. La confirmation distante complète attend cette relecture corrigée ; l'ancien statut ci-dessous est historique et rectifié ici.

**État courant — 2026-11-15, CHG-0153 : smoke test distant EU confirmé par la sortie fournie par le propriétaire.** `REMOTE_VERIFIED`, 2 événements acceptés, 0 échec, 0 abandon ; run `b908930a-6c07-4c3b-b5f9-12064e8d5d21`. Le harnais vérifie par API les deux spans synthétiques sans contenu métier. Cela valide l'export et la relecture avec la configuration EU utilisée dans sa fenêtre PowerShell ; pas un parcours RAG/VLM complet instrumenté, ni une inspection du dashboard. Les mentions de connexion non validée ci-dessous décrivent le bilan historique CHG-0148. Configuration effective : `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com`, clé EU correspondante, projet `maintidoc-dev`. Les variables de cette fenêtre ne configurent pas automatiquement un serveur Streamlit déjà lancé.

2026-11-12 — CHG-0148. **Code intégré et testé localement ; connexion SaaS non validée.** Autorisation propriétaire : « vas implemente langsmith ». Complément Phase 3, sans accord de livraison humaine de phase. Le [plan initial](LANGSMITH_PLAN.md) reste la référence des objectifs et du travail de qualification restant.

## Ce qui fonctionne

- Modes `off` (défaut), `local` (JSONL sans réseau) et `langsmith` (export via SDK public).
- Spans hiérarchiques sur entrée documentaire, nœuds LangGraph, retrieval corpus/index, appels GPU query/reranker, génération/vérification, chargement/édition/approbation de session et préparation/indexation des manuels.
- Extraction : span réel autour du sous-processus `_extract` ; le parent `extract_and_persist` inclut aussi persistance et peut représenter une réutilisation de génération. Aucun span `_extract` si la génération est déjà disponible. Aucun faux timing par page/native/OCR.
- BGE-M3 dense + BM25 lexical → RRF → BAAI/bge-reranker-v2-m3 conservé. Dense/BM25/RRF restent une seule requête Qdrant ; `timing_available=false` concerne leur décomposition, la durée globale est mesurée. Le span hybride inclut validation et branches visuelles éventuelles ; ces dernières ont aussi leurs spans enfants. Ne pas additionner les durées parents/enfants.
- `correlation_id` serveur aléatoire dans le résultat documentaire et les traces ; run/trace IDs distincts. Parenté propagée par contextvars, y compris les threads LangGraph ; temps monotone pour durées, UTC pour horodatages.
- Références session/index/génération HMAC ; aucune identité/document brut. Versions SDK/Core/Graph, stratégie et empreintes code/prompts/runtime, compteurs et durées uniquement.
- Évaluation indépendante du réseau : Recall@5, nDCG@5 gradué, MRR à la profondeur fournie, MRR@5, p50/p95/p99, erreurs et faux positifs négatifs, strates langue/sens/famille, comparaison appariée à des prédictions baseline sur le même dataset.

## Configuration

### Démarrage quotidien sans recopier les commandes — CHG-0158

Double-cliquer `Start-MAINTiDOC.cmd` à la racine du projet. Le lanceur choisit le répertoire, Python local, l'adresse EU, le projet `maintidoc-dev` par défaut et les modes de traçage filtré. Une clé EU déjà présente avec l'endpoint EU est réutilisée ; sinon une saisie masquée demande la clé. Elle n'est jamais enregistrée dans un fichier ou dans les paramètres persistants Windows. Après fermeture du processus, une nouvelle ouverture depuis l'Explorateur demande donc la clé à nouveau. Aucun stockage permanent de secret n'est activé par ce lanceur. Le navigateur s'ouvre sur `http://127.0.0.1:8501` ; laisser la fenêtre ouverte pendant l'utilisation. Aucun serveur existant n'est arrêté pour libérer le port. Vérification des dépendances sans clé, réseau ou modèle : `powershell.exe -NoProfile -File scripts/phase3/start_maintidoc.ps1 -Check`.

Le SDK `langsmith==0.14.17` était déjà installé transitivement ; l'extra `observability` le déclare désormais explicitement. Aucun paquet existant mis à niveau. LangGraph1.2.20/Core1.7.6/Pydantic2.14.2/checkpoint-sqlite3.1.3 conservés. Le verrou [observability-requirements.lock](observability-requirements.lock) contient les 41 paquets résolus avec hashes, cohérents avec l'environnement testé Python3.11. `uv pip check` contrôle les 99 paquets installés ; installation simulée du verrou : aucun changement requis.

Sur un autre environnement, installer cet extra avec les extras habituels du projet. Le verrou permet une installation reproductible de la pile observabilité/orchestration, sans promettre de verrouiller les bibliothèques GPU externes :

```powershell
uv pip install --python .venv/Scripts/python.exe --require-hashes -r scripts/phase3/observability-requirements.lock
```

L'application ne charge aucun `.env` automatiquement. Le [modèle de configuration](../../.env.example) est sans secret ; injecter les variables dans le processus qui lance Streamlit. Configuration lue une fois au premier appel, puis conservée ; **redémarrer l'application après changement**.

Local sans LangSmith/compte/clé :

```powershell
$env:MAINTIDOC_OBSERVABILITY_MODE='local'
$env:LANGSMITH_TRACING='false'
$env:LANGCHAIN_TRACING_V2='false'
.venv/Scripts/python.exe -m streamlit run streamlit_app.py
```

Les événements sont écrits dans `data/observability/traces-<pid>.jsonl`, exclu de Git. Un autre dossier privé peut être fourni via `MAINTIDOC_OBSERVABILITY_DIR`. Le profil local interdit tout client exporteur, même si une clé ou une activation LangChain est héritée. Il n'héberge pas l'interface LangSmith.

Pour exporter, sélectionner `MAINTIDOC_OBSERVABILITY_MODE=langsmith`, `LANGSMITH_ENDPOINT` HTTPS explicite, `LANGSMITH_PROJECT` explicite, puis injecter `LANGSMITH_API_KEY` côté serveur via le gestionnaire de secrets. `LANGSMITH_WORKSPACE_ID` si nécessaire. Laisser le traçage automatique LangChain désactivé : les appels SDK explicites transportent uniquement les enveloppes filtrées. L'adressage par agents n'est pas implémenté dans cette première version : utiliser un projet classique compatible avec le compte. Aucune destination par défaut en cas de paramètre manquant : avertissement stable et export désactivé. Aucune clé cherchée dans les fichiers privés.

Facultatif : injecter un secret distinct `MAINTIDOC_OBSERVABILITY_HMAC_KEY` pour retrouver les références pseudonymisées entre redémarrages. Sans lui, clé aléatoire par processus, corrélation valable dans ce processus seulement. Ne pas utiliser la clé API comme clé HMAC. Rotation HMAC = rupture volontaire de corrélation ; aucune incidence sur les droits métier.

## Confidentialité et comportement en panne

L'intégration utilise des spans explicites autour des nœuds réels, **sans activer les callbacks automatiques qui sérialiseraient l'état LangGraph**. C'est une adaptation du plan initial, motivée par la confidentialité : la structure réelle est observée, le state brut n'entre jamais dans l'exporteur. Tout nouvel appel direct à `build_graph().invoke()` hors adaptateur doit être placé dans `span('request.documentary')` pour maintenir cette protection ; les points d'entrée applicatifs existants sont couverts.

Noms de spans fixes, compteurs en liste blanche, empreintes validées et références HMAC. Jamais question, texte/chunk/prompt/réponse, PDF/photo, vecteur, ACL, chemin, exception brute, token ou état de checkpoint. Même filtrage pour le JSONL. `hide_inputs/outputs=True` et suppression des infos runtime automatiques du SDK en seconde protection. L'environnement des workers extraction et query/reranker ne contient aucune variable LangSmith/LangChain secrète ; ils sont chronométrés au parent, sans SDK exporteur dans les processus GPU.

L'export distant se fait sur un thread daemon, file bornée à 256 événements. HTTP connect/read limités à 1s, aucun retry applicatif ; une erreur 401/429/500 est comptée sans modifier la réponse métier. Pas d'attente réseau dans le thread métier. Arrêt borné ; une requête déjà en vol peut finir après l'arrêt, les événements encore en attente peuvent être abandonnés. Pas de garantie de livraison des traces. Diagnostic interne disponible par `observer().accepted/dropped/failed` ; aucune exception brute loggée par l'adaptateur.

Limites : `MAINTIDOC_OBSERVABILITY_MAX_EVENTS` (défaut10000) par processus ; `MAINTIDOC_OBSERVABILITY_MAX_BYTES` (défaut10Mo) par fichier JSONL/PID, pas un quota disque global. `LANGSMITH_TRACING_SAMPLING_RATE` entre0 et1, décidé une fois à la racine puis hérité. Garder1 pour les évaluations ; réduire pour exploitation. Le quota d'événements peut produire une trace incomplète. Accès au dossier à restreindre au compte applicatif. Purge/rétention locale et quotas SaaS restent à configurer dans l'exploitation ; ce code n'efface aucune donnée automatiquement et ne garantit pas les durées proposées dans le plan.

## Évaluation offline

```powershell
$env:PYTHONPATH='src'
.venv/Scripts/python.exe -m maintidoc.retrieval_evaluation --dataset scripts/phase3/fixtures/retrieval-fr-en.jsonl --predictions scripts/phase3/fixtures/synthetic-predictions.json --baseline scripts/phase3/fixtures/synthetic-predictions.json --output data/observability/synthetic-evaluation.json
```

Les huit exemples fournis couvrent FR→FR, EN→EN, FR→EN et EN→FR. **Fixtures synthétiques de calcul, aucune preuve de qualité réelle ni annotation humaine prétendue.** Questions et traductions restent dans un même split/famille. Le CLI exige tous les IDs, y compris échecs/timeouts ; refuse doublons de cas, grades invalides, NaN/latences négatives et fuite de famille entre dev/contrôle. Il déduplique les IDs de chunks. Les cas sans pertinent ont des métriques non définies et sont comptés séparément. La profondeur réelle évaluée est publiée par cas. Les résultats au rang6 n'améliorent pas MRR@5.

Pour une campagne réelle : fournir questions autorisées et qrels vérifiés, identifiants canoniques document/version/génération/index/élément et prédictions du retrieval figé B0 avec latences réelles. Le CLI mesure des classements fournis ; il ne lance pas automatiquement les modèles ni ne fabrique les annotations. Aucun upload de dataset automatique. Export d'expériences LangSmith, intervalles bootstrap et campagne GPU/langues indépendante restent à qualifier avant toute affirmation de qualité.

## Vérifications et limites de livraison

### Vérification applicative réelle instrumentée — CHG-0154

Depuis la fenêtre PowerShell dont les variables EU ont passé le smoke test :

```powershell
& 'C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\.venv\Scripts\python.exe' 'C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\scripts\phase3\verify_langsmith_workflow.py'
```

Le harnais soumet le vrai formulaire Streamlit via AppTest (pas de serveur web requis), lance retrieval/reranking et génération/contrôle locaux réels sur les index existants, exige une réponse citant Searchline page66, vérifie rendu/reprise et relit les spans du parcours dans LangSmith. Aucun upload/réindexation ni MCP. La reprise doit préserver réponse et compteurs. Les preuves privées sont sous `data/observability/workflow-*` et le pointeur `data/observability/latest-workflow.json` ; seules les enveloppes filtrées vont au SaaS. `FULL_WORKFLOW_REMOTE_VERIFIED` est exigé pour conclure à la réussite ; préparation du harnais et smoke synthétique ne valent pas exécution. AppTest ne certifie pas un navigateur utilisateur connecté au serveur Streamlit. Le processus attend l'export avant de se terminer ; aucune modification du délai d'arrêt du runtime applicatif. Garde cette fenêtre ouverte pendant le calcul. Les variables ne sont pas persistées après fermeture de PowerShell.

Tests dédiés : désactivation malgré activation héritée, canaris/erreurs, hiérarchie/concurrence/HMAC, limites disque/file/quota, SDK réel avec HTTP simulé, 401/429/500, faux transport bloqué, extraction native dans un vrai sous-processus, comparaison des réponses/budgets du vrai graphe off/local et oracles métriques. Régression de l'interface, droits, retrieval et reprise exécutée. **297 tests PASS**, zéro échec/erreur/skip ; bilan CHG-0148 et `scratch/langsmith-regression.xml` local. Microtest de 200 opérations avec deux spans : p95 off0,0168ms/local0,7582ms, sans extrapolation GPU/produit.

La commande globale `pytest tests` rencontre un prérequis historique absent dès la collecte : `MAINTIDOC_S4_OUTPUT` pour les tests réels S4. Les suites d'infrastructure/GPU `test_s1_*` à `test_s4_*` sont exclues de cette régression ciblée, sans les changer ni les déclarer PASS. Aucun magasin ni modèle réel redémarré pour ces anciens tests. Aucun benchmark GPU qualité/p95 global réalisé. Le PDF officiel n'étant pas présent à la racine, les rattachements PDF du plan proviennent des notes existantes, sans relecture prétendue.

**Point de vigilance :** `src/maintidoc/ingestion/service.py` change uniquement pour le span du worker et son environnement sans secrets. Le calcul existant d'identité d'implémentation change donc lors d'une prochaine ingestion explicite : elle peut créer une nouvelle génération. Aucune génération existante n'a été réécrite/réingérée ici. Les changements de code assistant modifient aussi les empreintes de session : une ancienne session peut être refusée par la garde de version existante et demander une nouvelle réponse. Ne pas désactiver cette garde.

FastAPI/transport MCP réels restent futurs. Aucune clé/destination SaaS configurée ici ; authentification/rendu dans le compte distant non vérifiés. Dataset réel revu, rétention/droits cloud et campagne de surcoût GPU restent prérequis de qualification production, pas des résultats obtenus par les fixtures.

## Rollback

Mettre `MAINTIDOC_OBSERVABILITY_MODE=off` puis redémarrer le processus. Aucun exporteur ni écriture locale ne sera créé ; les fonctions métier restent les mêmes et un correlation_id reste disponible. La fermeture du processus termine les requêtes éventuellement déjà en vol. Aucun index/checkpoint à supprimer. Vérifier une nouvelle requête et une reprise autorisée. Le retour à off ne rétablit pas les anciennes empreintes de code ; pour rejouer une ancienne révision, restaurer ensemble son code et son environnement vérifiés, sans falsifier les contrôles de version. Révoquer une clé ou effacer des traces du backend relève d'une action séparée explicite.
