# P6-S4 — Revue de l’évaluation système du 10 décembre 2026

Le pilote documentaire réel du 8 décembre a terminé ses **six exécutions sur cinq scénarios**. La relecture des réponses et des citations est terminée. Les contrôles HTTP → MCP et MCP stdio ont été rejoués le 10 décembre sur données fictives. Le nouveau parcours documentaire et le parcours Keycloak restent bloqués dans cette session. P6-S4 reste **In Progress**.

## Pilote documentaire du 8 décembre

Le [préflight](../../data/phase6/s4/pilot-20261208T141924990758Z/preflight.json) confirme les trois magasins, les poids du reranker original `BAAI/bge-reranker-v2-m3` et les empreintes des cas. Les six fichiers individuels concordent avec le [rapport brut](../../data/phase6/s4/pilot-20261208T141924990758Z/review.json). L’empreinte du lanceur du préflight correspond au fichier courant. Le pilote utilisait une identité de test et le graphe documentaire local. Il mesure zéro appel MCP dans ses six exécutions.

| Cas | Décision | Temps | Relecture sur la source |
|---|---|---:|---|
| Searchline, plage de tension | Réponse | 398,99 s | Réponse correcte et complète. La p. 24 soutient les deux affirmations, dont la plage de 18 à 32 V. La p. 66 contient aussi la plage. L’indicateur brut `expected_page_cited` vaut `false` parce qu’il attend la p. 66. |
| Honeywell 5400, lentille de la nomenclature | Réponse | 413,49 s | Réponse erronée. `54005` correspond à la lentille dans la nomenclature p. 18. La citation p. 55 est fidèle au document et désigne l’accessoire pelable `80836A`. |
| Series 3000 MkII, référence catalogue | Clarification | 330,36 s | Réponse attendue manquée. Le catalogue p. 35 confirme `S3KAL2` pour la configuration demandée. Aucune référence erronée produite. |
| Honeywell, diagramme en texte seul | Clarification | 320,00 s | Le texte seul ne contenait pas le recadrage demandé. Aucune observation produite. |
| Honeywell, même question avec image | Clarification | 303,85 s | Aucune observation produite. Le [recadrage contrôlé](../../data/benchmarks/vlm_honeywell/images/diagram_19.png) affiche `7600` au-dessus de la vue éclatée, conformément à la p. 19. Aucun gain de réponse observé sur cette paire. |
| Référence fictive absente | Clarification | 305,74 s | Comportement attendu. Aucune affirmation ni citation produite. |

**Réponses et citations.** Une des trois questions documentaires textuelles a reçu une réponse correcte et complète. Deux ont reçu des citations et une est restée sans réponse citée. Les trois extraits correspondent aux passages récupérés et aux PDF vérifiés par empreinte. Deux soutiennent des affirmations qui répondent à la demande dans son contexte. Le troisième soutient le libellé d’un accessoire différent. Le taux de soutien contextuel observé est donc **2/3** sur les citations émises. Le seuil proposé de 90 % dépasse le résultat observé selon ce critère. Le lot est trop petit pour qualifier le système.

**Performance.** Les trois demandes simples ont toutes dépassé 30 s. La médiane est de **398,99 s** et le p95 descriptif de **413,49 s** selon la méthode du lanceur, sur trois mesures. Les travailleurs d’encodage et de reranking ont utilisé la RTX 3070 Laptop sans repli CPU sur les six exécutions. Le temps rapporté par travailleur va de 89,80 à 109,33 s pour l’encodage et de 35,66 à 37,63 s pour le reranking. Le plus grand pic d’allocation rapporté par un travailleur est de 2,30 Gio. La résidence VLM rapportée sur cinq exécutions est de 4,62 Gio. Ces mesures par étape ont des périmètres distincts. Le p95 de référence exige le lot de performance prévu dans le [protocole](S4_EVALUATION.md).

**Recherche.** La [comparaison P6-S3](../../data/phase6/s3/corrective-comparison-20261203T203425016970Z.json) reste la preuve de ranking sur Searchline. Recall@5, nDCG@5 et MRR@10 sont respectivement de 0,9796, 0,9608 et 0,9558 pour le reranker original et les deux variantes adaptées. Le lot de sélection et le pilote système répondent à des questions différentes.

## Vérifications du 10 décembre

| Périmètre | Résultat observé | Preuve |
|---|---|---|
| HTTP local → MCP stdio | **18/18**. Lectures autorisées, refus d’accès, révocations, aucune création. API en lecture seule avec émetteur RSA fictif. | [Rapport HTTP/MCP](../../data/phase6/s4/http-mcp/real-20261210T090907729009Z/summary.json) |
| Création MCP et idempotence | Une seule création fictive après validation simulée `TEST_ONLY`, aucune création réelle. Deux appels concurrents et une reconnexion retrouvent le même ticket. Modification et révocation invalident l’autorisation. | [Rapport MCP stdio](../../data/phase6/s4/stdio-mcp/demo-20261210T091008434623Z/summary.json) |
| Liaison de l’autorisation MCP | **4/4** refus attendus. Principal distinct, contenu modifié, révocation et restauration, zéro création. | [Rapport de liaison](../../data/phase6/s4/stdio-mcp/binding-20261210T091055307731Z/sensitive-binding-review.json) |
| Régression ciblée sécurité et MCP | **264 réussites**, aucun échec, erreur ou skip. Les cas couvrent notamment la quarantaine d’instructions texte, OCR et MCP. Un avertissement de version Qdrant a été émis dans un test de refus. | [Rapport JUnit](../../data/phase6/s4/system-security-20261210.xml) |
| Navigateur et Keycloak | Les empreintes du dossier de Phase 5 concordent avec ses preuves archivées. Les **19 contrôles** incluent deux identités distinctes et le refus d’accès à une source d’un autre groupe. Ils portent sur l’exécution historique du 17 novembre. | [Revue Phase 5](../../data/phase5/s4/review.json) |

## Périmètre restant

Le [préflight du 10 décembre](../../data/phase6/s4/pilot-20261210T090840707121Z/preflight.json) a revérifié les cas et les preuves P6-S3 avant de s’arrêter sur `weights: MISSING`, `docker: ENGINE_UNREACHABLE` et les trois magasins `UNREACHABLE`. Docker Desktop a dépassé son délai de démarrage et `D:` était absent des lecteurs visibles dans la session. Aucune inférence n’a démarré lors de cette tentative.

Après reconnexion par le propriétaire, `D:` est visible. Le [nouveau préflight](../../data/phase6/s4/pilot-20261210T091513654870Z/preflight.json) rapporte `weights: ACCESS_DENIED`. Cette session reçoit également un refus d’accès au canal du moteur Docker et les trois magasins restent injoignables. Le pilote s’arrête avant l’inférence.

Le §10, p. 7–8 du cahier des charges, fixe un jeu indicatif d’environ 150 scénarios et des objectifs de qualité, de sécurité et de performance. L’extension à un lot représentatif, la revalidation Keycloak sur le runtime actuel et la qualification du p95 restent à réaliser. La clôture du sprint et la livraison de Phase 6 relèvent de deux décisions distinctes du propriétaire.

## RT08 — Récupération de la qualité et de la latence

**P6-S4 reste ouvert.** Le runtime a des changements applicatifs et des tests locaux. La comparaison sur trois éditions est une évaluation hors ligne. La qualification du système avec les modèles et les magasins reste bloquée dans cette session. L'acceptation humaine reste en attente.

### Recherche et qualité des preuves

- **Cause de la perte de contexte.** Des nomenclatures regroupaient plusieurs pièces et références dans le même bloc. Le corpus candidat ajoute des lignes atomiques à leurs blocs sources. Les champs de représentation et les extraits de preuve restent distincts. Le bloc de preuve conserve le SHA-256, la page, la génération et les positions d'origine.
- **Compatibilité.** Le troisième document des essais atomiques est SAN-LAB 2000. Son SHA-256 commence par `caec09fa`. Series 3000 MkII commence par `c370dbd7` et a été récupéré depuis le PDF correspondant. L'inventaire vérifie 4 506 blocs généraux, 378 lignes atomiques éligibles et 83 lignes de catalogue supplémentaires. Il compte 244 occurrences raster et 53 tables candidates PyMuPDF. La comparaison couvre les 224 questions des partitions historiques (55, 98, 71) et vérifie les 800 annotations de négatifs difficiles. Le corpus combiné et ses annotations restent locaux et provisoires. [Inventaire et mapping](../../data/phase6/s4/rt08-f64b-20261213T000214846778Z/summary.json)
- **Confusion entre pièces proches.** Sur les huit questions connues de Honeywell, le reranker a rétrogradé la référence 54008 (couvercle) derrière 54007 (boîtier). Hit@1 est passé de 8/8 à 7/8. Le module V2 récupéré reproduit les huit décisions archivées et le filtre de périmètre. Sur les trois éditions, 112/378 lignes sont analysables et les 224 questions utilisent la solution de repli. Le taux d'erreur de contournement reste indéterminé. [Comparaison initiale](../../data/phase6/s4/rt08-f6-reranking-20261212T234309526877Z/summary.json) · [V2](rt08_v2.py)

Les stratégies FTS5 partagent les mêmes trois éditions et les mêmes questions. Chaque question a une localisation positive jugée. Hit@K et Recall@K coïncident dans ce protocole. Les passages non jugés ont un score de pertinence nul. Les résultats par partition, catégorie et rang figurent dans la preuve brute. [Rejeu RT08-F6.4c](../../data/phase6/s4/rt08-f64c-20261213T000241124529Z/summary.json)

| Stratégie hors ligne | Hit@1 | Hit@3 | Hit@5 | Hit@10 | Hit@20 | MRR@20 |
|---|---:|---:|---:|---:|---:|---:|
| FTS5 sur blocs généraux | 10,27 % | 14,73 % | 30,80 % | 50,89 % | 54,46 % | 0,188 |
| FTS5 sur corpus combiné brut | 8,93 % | 13,39 % | 19,20 % | 43,30 % | 58,93 % | 0,163 |
| FTS5 sur corpus combiné contextualisé | 14,29 % | 22,32 % | 33,48 % | 47,32 % | 69,64 % | 0,231 |
| Priorité à la référence exacte | 84,38 % | 90,18 % | 92,86 % | 94,20 % | 95,09 % | 0,878 |
| V2 avec repli sur la priorité à la référence | 84,38 % | 90,18 % | 92,86 % | 94,20 % | 95,09 % | 0,878 |

La priorité à la référence atteint 188/188 recherches catalogue à Hit@5 et 20/36 questions libres. La tranche français vers preuves anglaises atteint 1/9. La recherche en memoire prend 0,943 ms en médiane, 1,447 ms au p95 et 2,262 ms au maximum (n=224). Ces temps couvrent une évaluation FTS5 en memoire. L'archive S2 utilise des ensembles jugés plus petits par famille. Dans cette archive, le reranking augmente Hit@1 de 29,46 % a 66,52 % et Hit@5 de 47,77 % a 75,45 %. Sur Series 3000 seul, Hit@1 passé de 12,68 % a 5,63 %. L'essai dense et hybride sur le corpus combiné a été bloqué avant l'inférence lors de la vérification des poids BGE-M3. [Echec CPU](../../data/phase6/s4/rt08-f64c-20261213T000306643027Z/failure.json)

**Decision de déploiement.** Conserver la recherche hybride et son reranker sur les index actifs. Évaluer la priorité aux codes de piece exacts comme signal de classement sur un index candidat. Maintenir V2 en évaluation tant que les questions avec équipement vérifie n'offrent pas une couverture suffisante pour mesurer les erreurs de contournement. Une validation live est nécessaire avant toute promotion d'un candidat.

### Contexte et génération

Le rejeu avec budget de 2 592 caracteres conserve 208/224 passages complets avec les cinq premiers résultats et en conserve 204/224 après expansion automatique vers les parents. Le dédoublonnage avec allocation adaptative conserve 208/224 passages et evite les 64 troncatures observees avec les cinq premiers résultats. Ce contrôle porte sur le texte et les positions sources. Il ne mesure ni la pertinence d'une réponse ni la qualité des citations produites par Qwen.

Le test oracle prepare sept extraits des trois PDF et un contexte non pertinent. Il vérifie les empreintes, la localisation et les ancres attendues et utilise les fonctions applicatives de génération et de vérification. La sonde du serveur Ollama dédié a retourne `MODEL_UNAVAILABLE`. Les réponses oracle, la comparaison des politiques de prompt et la validation semantique restent en attente. Le prompt actif `answer_v1` demande une réponse en français. Le comportement de réponse en anglais reste donc a qualifier. [Test oracle](rt08_oracle.py) · [Preflight](../../data/phase6/s4/rt08-f8-oracle-20261213T000118732480Z/summary.json)

### Architecture applicative et latence

| Chemin | Comportement en place |
|---|---|
| Ingestion hors ligne | Validation PDF, extraction et OCR si nécessaire, reconstruction, chunking, embeddings puis indexation. Le corpus expérimental ajoute des enfants aux blocs natifs. |
| Requete texte autorisee | Encodage BGE-M3 et reranking CPU FP32 dans un processus réutilisable. Le reranking peut traiter jusqu'a 100 textes par requête CPU bornee. Au-dela, le plan enregistre explicitement le passage au reranker CUDA et revérifie les autorisations. |
| Photo ou requête visuelle | Worker CUDA séparé. CLIP reste dans le parcours visuel. La transition vers CUDA libere Qwen sous les verrous existants lorsque nécessaire. |
| Generation et citations | Qwen Q8 sur Ollama dédié, vérification GPU, génération et critique structurees. Le resultat conserve les verifications des droits et des preuves. Les prompts et les seuils actuels restent actifs. |
| Ressources | Workers independants, rétention de 300 secondes avec protection des demandes actives. Mise en cache des empreintes via fichiers verrouilles sur Windows. Préchauffage Streamlit sur option `MAINTIDOC_PREWARM=1`. Le parcours FastAPI initialise les ressources a la demande. Ollama gere la rétention de cinq minutes. L'arrêt et les échecs declenchent un nettoyage. |

L'ancien enchainement envoyait des demandes de déchargement Qwen autour des requêtes terminées. Le parcours texte réutilise maintenant une instance résidente lorsque les contrôles la confirment. Le coût de chargement peut donc être payé au premier passage ou pendant le préchauffage. Le chemin de question consulte les index existants et ne lance pas une ingestion ou une reconstruction. Il relit des rapports et des PDF pour les contrôles d'intégrité. Le coût de ces lectures reste à mesurer. La vérification des permissions, la minimisation, les quotas et les verrous restent dans les parcours protégés.

Les mesures suivantes sont historiques et concernent le worker seul. Elles ne servent pas à estimer le temps de réponse de l'application.

| Opération du test worker I03 | Froid | Chaud |
|---|---:|---:|
| Encodage texte CPU | 12,94 s | 0,144 s |
| Reranking CPU | 36,70 s | 0,335 s |
| Encodage texte CUDA | 14,77 s | 1,096 s |
| Reranking CUDA | 13,28 s | 1,221 s |

Les mesures I02 incluent 68,56 s de préchargement Qwen et 255,73 s de démarrage pour le banc d'essai I02. Les cycles à chaud font 0,639 s et 0,315 s dans ce banc. Le déchargement réel y a été vérifie avec un délai accéléré de cinq secondes. [I02](../../data/phase6/s4/i02-real-lifecycle-20261212T175207875635Z/summary.json) · [I03](../../data/phase6/s4/i03-s3-workers-20261212T211528969623Z/summary.json)

Le manifeste applicatif identifie le reranker `BAAI/bge-reranker-v2-m3`, référence P6-S3. Plusieurs expériences du catalogue utilisent `bge-reranker-base`. Les mesures de ces deux profils restent distinctes jusqu'à une comparaison sur des entrées identiques.

### Reproduction et validation

Depuis la racine de MAINTiDOC, avec le Python existant et les services locaux déjà disponibles.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 .\scripts\phase6\rt08_corpus.py
$Mapping = ".\data\phase6\s4\rt08-f64b-20261213T000214846778Z"
.\.venv\Scripts\python.exe -B -X utf8 .\scripts\phase6\rt08_eval.py $Mapping
.\.venv\Scripts\python.exe -B -X utf8 .\scripts\phase6\rt08_eval.py $Mapping --cpu
.\.venv\Scripts\python.exe -B -X utf8 .\scripts\phase6\rt08_oracle.py --live
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --application-repetitions 1
```

Le lanceur mesure des paires par question, avec remise à froid du modèle puis répétition immediate, magasins laisses actifs. Il cree un dossier neuf, consigne les erreurs, les informations de workers et d'Ollama, les temps de recherche et de contexte quand disponibles, et des échantillons CPU/RAM/GPU/VRAM au niveau hôte. Le protocole ajoute sept contrôles gelés, dont cinq ancres vérifiées sur des pages sans labels positifs dans S2. Les manuels restent les mêmes. Le flux actuel Ollama ne fournit pas de mesure de première génération de token. Les percentiles d'un smoke à une répétition restent descriptifs. Le preflight a confirme `ACCESS_DENIED` sur les poids et trois magasins injoignables. [Preflight applicatif](../../data/phase6/s4/rt08-application-20261213T000427989394Z/preflight.json)

- Examiner la réponse et ouvrir la page exacte pour les recherches de pieces, les formulations libres en français et en anglais, et la vue éclatée.
- Verifier la clarification avec un équipement inconnu et l'abstention sur une référence fictive.
- Comparer les requetes à froid et à chaud, le PID ou les indicateurs de réutilisation, puis observer la reprise après 300 secondes.
- Controler l'isolation avec les comptes de demonstration, les groupes et la révocation entre recherche et affichage. Examiner les échecs aussi bien que les cas nominaux.
- En cas de retrait du candidat experimental, réutiliser les index actifs. Aucun retour de donnees n'est nécessaire puisque l'experience ne les modifie pas. Désactiver le préchauffage en retirant `MAINTIDOC_PREWARM`. Pour retirer les changements applicatifs, restaurer uniquement le diff du runtime via un correctif revu en conservant les autres modifications locales.

Les cibles de justesse, de citations et de latence de bout en bout restent à vérifier avec les modèles et les magasins accessibles. La publication du sprint et la migration d'index restent soumises à la décision du propriétaire.

### Résultats des tests locaux

La régression de référence sur les fichiers applicatifs figés a terminé avec **635 réussites, 0 échec, 0 erreur, 0 skip**, en 150,41 s. Un avertissement Qdrant provient du test de refus de redirection. Par rapport aux 611 tests du JUnit historique réussi, 24 cas ont été ajoutés et aucun retiré. Répartition des ajouts par fichier de test. `assistant_runtime` 12, `corpus` 2, `grounding` 4, `live_workflow` 1, `retrieval` 5. Le verrou de CI à 611 reste celui du jalon P6-S1 et devra être mis à jour avec sa référence lors d'une décision de promotion du nouveau périmètre. [JUnit de référence](../../data/phase6/s4/rt08-regression-20261213T000334788882Z/reference.xml) · [JUnit historique](../../data/phase6/s1/regression-reference-20261127-142159.xml)

Les 316 contrôles ciblés du runtime et les 205 contrôles complémentaires ont réussi localement. Les suites se recoupent. Le premier essai de référence lancé pendant les modifications a rencontré quatre refus `CONSISTENCY_FAILED` de sessions dont l'empreinte du runtime a changé. Le nouvel essai sur fichiers figés a conservé ces vérifications de sécurité. [JUnit complémentaire](../../data/phase6/s4/rt08-regression-20261213T000334788882Z/extended.xml)

## RT08 F6.6 et candidat applicatif

### Décision de classement

Le rejeu relit les canaux F6.5, reproduit la fusion lexicale pondérée (Hybrid 1, dense 1, lexical brut 1, lexical normalisé 2, bilingue 2, constante 60), puis applique les scores F6.6 aux dix premiers candidats. Le reste du classement conserve son ordre. Le pool de découverte reste distinct. Le rejeu ne charge aucun modèle. Les chiffres ci-dessous emploient les catégories historiques pour réserver le reranking aux 36 questions libres. [Rapport du rejeu](../../data/phase6/s4/rt08-tail-20261213T014523004694Z/summary.json)

| Stratégie | Hit@1 libre | Hit@5 libre | Hit@20 libre | MRR@20 libre |
|---|---:|---:|---:|---:|
| Hybrid initial | 10/36 | 23/36 | 30/36 | 0,4122 |
| Reranking contraint | 15/36 | 25/36 | 30/36 | 0,5469 |
| Fusion lexicale | 18/36 | 25/36 | 30/36 | 0,5964 |
| Dix premiers rerankés avec le reste conservé | 17/36 | 28/36 | 30/36 | 0,6097 |

Le candidat privilégie la couverture des cinq premiers résultats. Sur les 224 questions, Hit@5 atteint 216/224 (96,43 %) et Hit@20 218/224 (97,32 %). Les 188 questions catalogue conservent le classement Hybrid et atteignent 188/188 à Hit@5. Le routeur déterministe rejoué sur les mêmes questions reconnaît les 188 recherches catalogue, et oriente 21 questions libres vers le parcours général et 15 vers le repli. Le vocabulaire et les formes de question ont été examinés sur cet ensemble. Ces chiffres sont descriptifs et la validation indépendante reste ouverte.

La recherche du cône collecteur rejoint le Top 20. Les six réponses encore hors du Top 20 dans ce rejeu se trouvent aux rangs 22, 31, 69, 30, 46 et 26 du pool complet. Le passage indiquant la norme d'immunité radioélectrique est voisin d'un bloc dans les cinq premiers. Les cinq autres demandent un meilleur classement ou une sélection de contexte supplémentaire. Il n'y a pas eu d'ajout de qrels ni de jugement d'équivalence automatique. Sur les questions libres, le dédoublonnage et la répartition adaptative du budget en caractères préservent 29/36 passages complets et 4 troncatures, contre 27/36 et 15 troncatures pour les cinq premiers blocs. La consommation réelle de tokens reste à mesurer. [Décisions par question](../../data/phase6/s4/rt08-tail-20261213T014523004694Z/decisions.jsonl)

### Intégration réversible

```mermaid
flowchart TD
    A["Requête autorisée"] --> B{"Photo ou mode visuel"}
    B -->|Oui| C["Parcours CUDA existant"]
    B -->|Non| D["Encodage CPU FP32"]
    D --> E["Recherche Qdrant filtrée"]
    E --> F{"Référence catalogue unique"}
    F -->|Oui| G["Priorité à la référence"]
    F -->|Non ou ambigu| H["Reranking CPU des dix premiers"]
    C --> I["Contexte et preuves"]
    G --> I
    H --> I
    I --> J["Qwen puis vérification"]
```

Le candidat s'active explicitement par `MAINTIDOC_CANDIDATE_RETRIEVAL=1` dans le processus qui exécute le parcours corpus. Son intégration partage les primitives de fusion et de reranking du rejeu. Le rejeu utilise des classements FTS5 historiques. L'intégration interroge Qdrant séparément sur les index autorisés, avec les surfaces de validation et le contenu source habituels. Les classements des deux environnements restent à comparer. Seules les références uniques, issues des lignes catalogue déjà vérifiées, sont prioritaires. En l'absence de métadonnées ou quand une référence correspond à des lignes différentes, le repli exécute le classement général. Le modèle de réponse et la vérification des preuves s'exécutent aussi pour une référence exacte.

| Fichier | Changement |
|---|---|
| `candidate_ranking.py` | Fusion pondérée déterministe, repli, traduction lexicale bornée et classement du préfixe sans perte d'identifiants. |
| `retrieval.py` | Recherches supplémentaires avec le même filtre et relecture des droits pour chaque canal. |
| `corpus.py` | Choix du candidat texte, priorité aux références qualifiées, maximum de dix candidats scorés, allocation adaptative. |
| `assistant_service.py`, `live_workflow.py` | Activation explicite au démarrage et identité de session liée à la politique. |
| `rt08_tail_replay.py` | Rejeu des scores et mesure CPU isolée pour 0, 5, 10 et 20 candidats. |
| `rt08_index_cache.py` | Cache vectoriel candidat SQLite. Déduplication par empreinte, reprise par lot, cache séparé par identité du modèle et configuration. |

Le cache d'indexation utilise le modèle local, la précision FP32 et le verrou GPU existant. Il refuse le lancement CUDA sous 4 Gio libres, forme des lots de taille bornée, réduit un lot en cas de manque de VRAM et conserve les lots validés. L'index SQLite est un artefact d'évaluation séparé. Aucun index actif n'est remplacé et le parcours en ligne ne le lit pas. Le test sans modèle couvre la reprise, le rejet d'un changement de profil et la corruption de vecteur. Le CPU et le CUDA réels, la parité, la ventilation tokenisation/transferts/calcul et le débit restent à mesurer.

### Oracle et mesures encore ouvertes

Lecture sémantique des huit résultats historiques avec les preuves PDF gelées. Les sept réponses correspondent aux extraits cités, notamment la référence du diaphragme page 52, le certificat ATEX page 68, le système longue portée page 107, le cône page 7 et les deux réponses Series 3000 page 26. Le scénario sans preuve pertinente ne produit aucune affirmation. Les trois questions positives en anglais ont reçu des réponses en anglais. La clarification au cas négatif en anglais est restée en français. Cette lecture confirme le contenu des réponses enregistrées. Elle ne valide ni le nouveau parcours applicatif ni l'ensemble des langues et modalités. Le prompt actif reste `answer_v1` avec `evidence_check_v1`. [Oracle réel](../../data/phase6/s4/rt08-f8-oracle-20261213T001053559631Z/summary.json)

Le test indépendant 0/5/10/20 a été bloqué avant la première mesure. Windows a refusé l'accès à `D:\models\embeddings\bge-m3\model.safetensors`. Cette même session ne peut lire le Python ML sous `D:\models\runtimes` ni atteindre Docker, PostgreSQL, MinIO et Qdrant. La tentative applicative a été arrêtée au préflight. Les précédentes expériences effectuées depuis le compte propriétaire montrent que les ressources existent. Aucun temps de réponse nouveau, débit GPU, résultat Keycloak ou qualité applicative n'est déduit. [Préflight](../../data/phase6/s4/rt08-application-20261213T014443177673Z/preflight.json) · [Tentative de mesure CPU](../../data/phase6/s4/rt08-tail-20261213T014025703395Z/cpu-timings.jsonl)

### Reproduction dans la session Windows avec accès aux ressources

```powershell
Set-Location 'C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC'
$Mapping = '.\data\phase6\s4\rt08-f64b-20261213T000214846778Z'
$AppPython = '.\.venv\Scripts\python.exe'
$MlPython = 'D:\models\runtimes\maintidoc-ml-candidate\Scripts\python.exe'

& $AppPython -B -X utf8 .\scripts\phase6\rt08_tail_replay.py --measure 3

& $MlPython -B -X utf8 .\scripts\phase6\rt08_index_cache.py $Mapping .\data\phase6\s4\rt08-cache-cpu.sqlite3 --device cpu
& $MlPython -B -X utf8 .\scripts\phase6\rt08_index_cache.py $Mapping .\data\phase6\s4\rt08-cache-cuda.sqlite3 --device cuda

$env:MAINTIDOC_CANDIDATE_RETRIEVAL = '1'
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --start-stores --lifecycle-smoke
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --application-repetitions 1
```

Le mécanisme `--start-stores` combine `docker/s4.yaml` et `docker/presentation.override.yaml` via le lanceur existant. Pour la validation manuelle Streamlit, lancer `& $AppPython -m streamlit run streamlit_app.py` avec le drapeau dans la même session. Le préchauffage est optionnel via `MAINTIDOC_PREWARM=1`. Pour revenir à la politique de référence, exécuter `Remove-Item Env:MAINTIDOC_CANDIDATE_RETRIEVAL` et redémarrer le processus. Aucun changement d'index n'est nécessaire. Les preuves se trouvent dans les nouveaux dossiers horodatés. Comparer les deux modes sur les mêmes questions, vérifier les pages exactes, tester la photo, les références ambiguës, la révocation et la reprise après expiration. P6-S4 reste ouvert, et la préparation de P7 reste soumise à l'acceptation de P6-S4 et au cadrage explicite du propriétaire.

### Revue technique locale du candidat

La suite de référence locale réussit **639 tests**, sans échec, erreur ni skip. Elle ajoute quatre tests de périmètre à la référence locale de 635. Un avertissement Qdrant du test de redirection est conservé. La suite ciblée réussit **126 tests** avec les contrôles de fusion, de références, de révocation, d'encodage et de reprise du cache. Le seuil CI historique reste inchangé. Les compteurs peuvent se recouper. [Régression](../../data/phase6/s4/rt08-candidate-verification-20261213T014428764031Z/reference.xml) · [Tests ciblés](../../data/phase6/s4/rt08-candidate-verification-20261213T014428764031Z/targeted.xml) · [Empreintes](../../data/phase6/s4/rt08-candidate-verification-20261213T014428764031Z/candidate-sha256.json)

| Tranche libre | Hybrid Hit@5 | Dix premiers rerankés, reste conservé |
|---|---:|---:|
| Honeywell | 9/12 | 9/12 |
| Searchline Excel | 8/12 | 10/12 |
| Series 3000 MkII | 6/12 | 9/12 |
| Français vers preuve anglaise | 4/9 | 5/9 |
| Anglais vers preuve anglaise | 6/9 | 8/9 |
| Français vers preuve française | 13/18 | 15/18 |

Le banc oracle historique mesure 88,51 s à froid et 4,63 s de médiane à chaud. La vérification Qwen représente 1,57 s de médiane à chaud sur ce banc. Aucune comparaison directe avec le temps de l'application historique n'est possible avec cette seule mesure. Candidat applicatif implémenté et vérifié sur doubles de test. Validation réelle, migration, intégration finale de l'index candidat et acceptation humaine en attente.

## P6-S4 — Diagnostic du smoke candidat à 311,9124 s

### Échec observé et périmètre

Le smoke du propriétaire a terminé le cas `text-searchline/text_only` avec `MODEL_UNAVAILABLE` après 311,9124 s. PostgreSQL, MinIO et Qdrant figuraient comme joignables au préflight. Le rapport ne conservait ni l'étape d'origine ni le statut HTTP. Le dossier privé de la requête était temporaire et disparaissait normalement après l'exécution. Cette durée totale ne permet pas d'attribuer l'échec à une étape, y compris à un délai réseau de 60 s. [Smoke propriétaire](../../data/phase6/s4/increment-01-20261213T014821520968Z/review.json)

Les mesures indépendantes communiquées par le propriétaire sont de 74,513 s à froid, dont 74,346 s de chargement, et 0,091 s à chaud pour deux tokens. Elles confirment la disponibilité du modèle dans ce test et sa résidence GPU complète avec un contexte de 4 096. Le graphe utilise également `qwen3.5:4b-q8_0` sur `127.0.0.1:11435`, le contexte 4 096 du pilote, et `num_gpu=99` pour le préchargement, la synthèse et la critique. La synthèse réelle utilise un schéma, des extraits et un budget de 1 100 tokens, puis la critique utilise un second appel avec un budget de 384. Le profil local autorise cette destination loopback avec proxy ambiant et redirections désactivés. Les contrôles de version, catalogue, résidence et préchargement restent actifs. Le transport garde son délai par défaut de 240 s. Aucun changement de modèle, de délai ou de politique réseau.

### Diagnostic conservé par le chemin applicatif

Les spans existants alimentent une capture locale bornée et limitée à la requête du pilote, même si l'export est désactivé. Le fichier `diagnostics-*.json` est écrit hors du dossier temporaire après la requête. Il conserve les durées, les compteurs et le nom des opérations autorisées, avec la classe d'exception filtrée, la catégorie et le statut HTTP lorsqu'il existe. Il exclut les questions, réponses, extraits, prompts, URL, identifiants client et corps d'erreur. Les évaluations historiques conservent leurs fichiers distincts. L'erreur publique reste filtrée.

| Mesure | Étapes journalisées |
|---|---|
| Ouverture et autorisation | `request.sources`, `request.integrity`, `request.authorization`, `request.finalize` |
| Vérification des modèles et admission | `runtime.manifest`, `runtime.manifest_check`, `runtime.database_lock`, `runtime.gpu_file_lock` |
| Processus et inférence | `runtime.worker_configuration`, `runtime.cpu_worker`, `runtime.cuda_worker`, `runtime.worker_reply`, `retrieval.encode`, `retrieval.rerank` |
| Recherche et contexte | `retrieval.qdrant.*` par canal, `retrieval.fusion`, `retrieval.context` |
| Ollama | Version, catalogue, disponibilité du modèle, résidence, préchargement, génération, critique et déchargement séparés |

Les temps de préparation du prompt, de génération et de vérification dérivés des mesures Ollama sont en nanosecondes, les durées des spans en millisecondes. Les spans parents et enfants se chevauchent et ne s'additionnent pas. Sur un test d'injection, HTTP 503 survit dans le diagnostic après traduction publique en `MODEL_UNAVAILABLE`, sans le message backend. La taille RAM et VRAM de l'hôte est échantillonnée lors du benchmark apparié. La taille GPU du modèle et les allocations du worker sont rapportées séparément lorsqu'elles sont disponibles.

### Verrou et intégrité

Le verrou PostgreSQL `gpu` est un verrou d'admission interprocessus commun à l'ingestion, à la construction d'index et aux appels applicatifs GPU. Le wrapper authentifié réserve aussi un quota GPU avant l'acquisition. Même pour une requête texte sur CPU, la phase corpus entre aujourd'hui dans ce wrapper, qui encadre notamment un éventuel reranking CUDA quand le pool historique dépasse la limite CPU et le transfert de résidence vers CUDA. Le graphe reprend les verrous d'admission et de fichier lors de la génération et de la critique. L'attente de verrou et l'inférence sont désormais séparées. La portée reste inchangée tant que le coût réel et les effets d'un déplacement de l'admission, des quotas et du handoff ne sont pas mesurés.

Le chemin de consultation authentifié ouvre des jobs déjà `INDEXED` et appelle la recherche sur les index actifs. L'inspection ne montre ni extraction, ni recalcul d'embeddings du corpus, ni construction d'index dans ce parcours. Plusieurs appels relisent les sources enregistrées ou MinIO, contrôlent leur empreinte et relisent les métadonnées et droits avant publication. Le cache de manifeste existant vérifie les signatures des actifs verrouillés. La mesure sépare la vérification documentaire répétée et celle des modèles. La mise en cache des preuves et des décisions d'autorisation n'a pas été ajoutée. Le cycle de vie du worker, la résidence Ollama, le préchauffage optionnel et l'expiration de cinq minutes sont inchangés. La confirmation réelle de ces propriétés sur ce candidat reste en attente.

### Politique de réponse

La comparaison exploratoire historique de `answer_v2` améliore le contrôle des références sur six cas positifs de 4/6 à 6/6, et préserve les deux abstentions. La revue sémantique historique est en attente. L'essai isolé du vérificateur V2 rapporte 6/6 cas positifs et 6/6 négatifs. Ces preuves portent sur un parcours différent du graphe courant. `answer_v2` exige des preuves textuelles avec ancre de section et refuse les pièces jointes, tandis que le graphe peut ajouter une page même à une demande sans photo. `evidence_check_v2` exige des lignes catalogue autorisées et son contrat monolithique refuse `candidate_only=True`. Le graphe produit la réponse candidate et la vérifie dans deux nœuds distincts. L'intégration V2 demanderait de lier la politique, les références d'origine et les mêmes empreintes de prompts entre les deux nœuds, puis de comparer les versions sur les mêmes preuves textuelles et visuelles. Le graphe reste sur V1 pendant cette qualification. [Comparaison de génération](../../data/phase6/s4/generation-prompt-candidate-20261211T040341810559Z/summary.json) · [Validation V2 isolée](../../data/phase6/s4/online-reviewer-v2-validation-20261211T091946727569Z/summary.json)

### Validation locale

Depuis la racine du projet dans une session Windows qui peut lire D: et joindre les magasins.

```powershell
.\scripts\phase6\Run-P6-S4-Diagnostics.ps1
```

La commande active le candidat pour le pilote, restaure le drapeau ensuite, et exécute une paire Searchline, d'abord à froid après remise à zéro des modèles puis immédiatement à chaud. Elle écrit un rapport consolidé `rt08-live-diagnostics-*.json` en cas d'échec, de blocage ou de succès, et garde les traces du pilote. Le wrapper a été exécuté en Windows PowerShell 5.1 dans cette session. Le préflight a refusé l'accès aux poids et signalé les magasins et Docker injoignables. Aucune réponse ou mesure réelle nouvelle ne peut en être déduite. La cause précise du smoke propriétaire reste à reproduire. P6-S4 reste ouvert. [Diagnostic du blocage](../../data/phase6/s4/rt08-live-diagnostics-20261213T021233678786Z.json)

La régression de référence locale réussit 640 tests et la suite ciblée réussit 243 tests, avec un avertissement Qdrant dans chaque exécution. Le test d'échec HTTP injecté exécute le graphe réel avec les autres ports simulés. Il vérifie également le maintien du délai d'appel à 240 s. Le test du pilote confirme que le diagnostic survit à la suppression du dossier privé et n'inclut pas la question. Les suites se recoupent. [JUnit de référence](../../data/phase6/s4/rt08-diagnostic-tests-20261213T021344451790Z/reference.xml) · [JUnit ciblé](../../data/phase6/s4/rt08-diagnostic-tests-20261213T021344451790Z/targeted.xml)

## P6-S4 — Échec de préchargement Qwen et ordre d'admission

### Cause confirmée et profil avant correction

Le [diagnostic du propriétaire](../../data/phase6/s4/rt08-live-diagnostics-20261213T021733650744Z.json) couvre un essai Searchline à froid. Les trois magasins sont joignables. Les étapes de recherche et de préparation du contexte terminent. Le préchargement Qwen atteint le serveur Ollama puis échoue avec HTTP 500 après 71,984 s, avant la synthèse et la critique. Le journal correspond à la requête de 02:23:46 UTC et montre l'arrêt du runner après `GGML_ASSERT(ctx->mem_buffer != NULL)`. Le journal d'un essai précédent signale explicitement une allocation CUDA en échec. Lors du second démarrage, Ollama déclare 4,2 Gio de RAM libre et 6,5 Gio de mémoire GPU disponible. Le domaine exact de l'allocation qui déclenche la seconde assertion reste inconnu. Le délai de 240 s n'est pas atteint par le préchargement mesuré. [Corrélation et empreintes](../../data/phase6/s4/rt08-runtime-failure-analysis-20261213T024008414463Z/summary.json)

| Étape de l'essai froid | Mesure |
|---|---:|
| Total observé, échec | 331,891 s |
| Première vérification du manifeste | 37,688 s |
| Encodage CPU, total côté application | 178,860 s |
| Attente de réponse du worker d'encodage | 177,000 s |
| Travail mesuré dans le worker d'encodage | 74,073 s |
| Chargement BGE-M3 inclus dans le travail du worker | 71,158 s |
| Inférence BGE-M3 incluse dans le travail du worker | 2,623 s |
| Recherche Qdrant et vérification sur trois index | 3,296 s |
| Fusion | Sous la résolution de mesure du rejeu live |
| Reranking, total côté application | 23,203 s |
| Chargement puis inférence du reranker | 15,024 s et 8,137 s |
| Préparation du contexte | 0,641 s |
| Contrôles d'intégrité de la requête observés | 24 spans, 8,919 s cumulées |
| Préchargement Qwen, HTTP 500 | 71,984 s |
| Synthèse, critique et requête chaude | Non exécutées |

Les lignes incluses ou imbriquées ne s'additionnent pas. L'écart de 102,927 s entre l'attente de la première réponse CPU et le travail mesuré dans le worker reste un coût externe au corps de la requête du worker. Le nouveau champ `worker_startup_seconds` mesure désormais l'initialisation du module CPU et les imports côté enfant sur sa première réponse. Le résidu doit être mesuré séparément. Les échantillons observés culminent à 30,46 Go de RAM hôte et 6 102 Mio de VRAM GPU totale. Les trois index fournissent 114 candidats à la fusion. Les prises de verrou observées sont de l'ordre de quelques dizaines de millisecondes. Aucun numéro de latence à chaud du parcours complet ne peut être déduit du test isolé à deux tokens.

### Correctif et vérification

- `assistant_service.py` et `corpus.py` préparent Qwen après l'autorisation et le manifeste, avant de charger les poids CPU lorsqu'une requête textuelle utilise le candidat. L'acquisition du verrou de fichier reste sous le verrou PostgreSQL existant. Un modèle déjà résident avec le bon contexte est réutilisé. Le chemin visuel conserve son handoff CUDA. Si le démarrage anticipé échoue, l'erreur reste publique sous sa forme filtrée et l'appel de génération n'est pas rejoué.
- Le préchauffage optionnel prépare Qwen avant le worker CPU, puis vérifie de nouveau la résidence et le tag avant d'afficher la réussite. Les délais, l'identité du modèle, le contexte, les réglages d'inférence, la rétention de cinq minutes, les quotas et les prompts restent inchangés. L'ordre de chargement est une correction candidate motivée par l'échec du runner. Sa capacité à éviter le crash doit être validée sur le poste.
- `retrieval.py` regroupe les lectures de contrôle des canaux candidats en une seule lecture de l'union par index. Chaque recherche vérifie l'autorité avant et après l'appel. Chaque résultat brut, doublons compris, est confronté à l'enregistrement vérifié avant fusion. La provenance, les scores de fusion, les limites et l'ordre des candidats sont conservés. Les tests contrôlent le nombre de lectures, la révocation et la détection d'une réponse altérée.
- `observability.py` et `assistant_service.py` classent les enveloppes JSON d'erreur Ollama de taille bornée selon des catégories fixes. Exemples de catégories reconnues. Modèle absent, mémoire insuffisante, assertion d'allocation et arrêt du runner. Les statuts HTTP génériques, délais et erreurs de transport restent distingués. Les corps de réponse ne sont pas conservés.
- `cpu_worker.py` mesure le démarrage côté enfant à la première réponse. `live_workflow.py` lie la politique active à l'identité de runtime utilisée par les sessions. `run_s4_pilot.py` conserve ces mesures et échantillonne aussi les ressources au smoke.
- Les demandes ordinaires restent sur les index existants et les workers de requête. Les lectures des PDF pour contrôle d'intégrité restent présentes. Aucun cache de preuve ni contournement de contrôle d'authenticité ou de droits ne remplace ces lectures. Le coût des 24 contrôles observés borne l'amélioration possible à chaud et doit être remesuré.

### Validation et retour arrière

```powershell
Set-Location 'C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC'
.\scripts\phase6\Run-P6-S4-Diagnostics.ps1 -FullSuite
```

Le script active le candidat pour le pilote, exécute le smoke avec démarrage des magasins si nécessaire, puis lance les paires applicatives si le smoke réussit. Il garde toutes les étapes dans un rapport consolidé horodaté et restaure le drapeau. La session de travail a produit un rapport de préflight bloqué avant l'inférence. L'accès aux poids a été refusé et Docker, PostgreSQL, MinIO et Qdrant étaient injoignables depuis cette session. [Rapport de blocage](../../data/phase6/s4/rt08-live-diagnostics-20261213T023934899477Z.json)

Pour comparer l'ordre de chargement historique, affecter `$env:MAINTIDOC_QWEN_FIRST = '0'` avant de relancer le pilote. Retirer le drapeau ou lui donner la valeur `1` rétablit le chargement anticipé. Le retour au classement actif de référence se fait avec le drapeau candidat désactivé et un nouveau processus. Aucun index n'est migré. Les preuves de rappel historiques restent disponibles, mais l'exactitude, la traçabilité, l'isolation réelle, la reprise après expiration et panne de worker, et la cible chaude de 10 s attendent la validation sur le poste propriétaire. P6-S4 reste ouvert.

La régression de référence réussit 645 tests et la suite ciblée 250. La suite ciblée comprend l'ordre de chargement, la réutilisation, le refus d'accès, la lecture groupée avec validation des doublons, les catégories d'erreur HTTP, l'expiration et les contrôles de sécurité. Les suites se recoupent et émettent l'avertissement Qdrant déjà observé. Le préflight final confirme que le correctif ne peut pas encore être rejoué en live dans cette session. Aucun gain de latence ou succès end-to-end n'est déclaré. [JUnit de référence](../../data/phase6/s4/rt08-qwen-first-tests-20261213T024018656062Z/reference.xml) · [JUnit ciblé](../../data/phase6/s4/rt08-qwen-first-tests-20261213T024018656062Z/targeted.xml) · [Préflight final](../../data/phase6/s4/rt08-live-diagnostics-20261213T024232486915Z.json)

## P6-S4 — Reprise du chargement des actifs du worker CPU

Le [diagnostic propriétaire](../../data/phase6/s4/rt08-live-diagnostics-20261213T024407048333Z.json) du 13 décembre se termine sur `STAGE_FAILED` à 306,03 s. Qwen se charge en 57,516 s et le serveur confirme 4 963 811 982 octets entièrement en VRAM avec un contexte de 4 096. L'encodage CPU et la recherche réussissent. Au reranking, le même worker CPU termine les contrôles d'identité puis échoue avant l'inférence avec `asset_load / OSError / ENCODING_FAILED`. Le rapport historique laisse indéterminés l'appel interne, le numéro Windows et l'errno. Les relevés mémoire après l'arrêt ne suffisent pas à attribuer l'échec à la limite d'engagement Windows.

| Mesure historique | Durée |
|---|---:|
| Première vérification du manifeste | 37,375 s |
| Attente de la première réponse CPU côté parent | 190,594 s |
| Corps de la requête d'encodage côté worker | 84,852 s |
| Chargement BGE-M3 inclus dans le corps | 81,869 s |
| Première inférence BGE-M3 incluse dans le corps | 2,716 s |
| Initialisation du worker CPU mesurée | 105,497 s |
| Résidu entre l'attente, l'initialisation et le corps du worker | 0,245 s |
| Attente de la réponse du worker lors du reranking | 1,328 s |

Le démarrage explique l'essentiel des 105,742 s hors du corps de la requête dans cet essai. Les durées des imports, du réglage des threads et de l'initialisation Python restent à mesurer avec la nouvelle instrumentation. Les spans parents et enfants se chevauchent.

### Identité et portée

- `cpu_worker.run → worker.asset → worker.load_asset` sélectionne `reranker` pour `rerank`. Le chargeur `sentence_transformers.CrossEncoder` 6.2.0 reçoit `device='cpu', local_files_only=True, max_length=1024`. Le worker vérifie les paramètres flottants FP32 sur CPU avant l'inférence.
- La référence sélectionnée en P6-S3 est `BAAI/bge-reranker-v2-m3` à la révision `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`. Le snapshot configuré est `D:/models/huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`. Le préflight historique vérifie l'empreinte SHA-256 `d9e3e081faff1eefb84019509b2f5558fd74c1a05a2c7db22f74174fcedb5286` de `model.safetensors`. Le lanceur relève aussi la cible physique quand Windows autorise sa résolution. Les dossiers `D:/models/rerankers/ms-marco-MiniLM-L-6-v2` et `D:/models/rerankers/bge-reranker-base` sont extérieurs au chemin de production.
- Le PDF officiel §4.2 p. 4 exige une consultation autorisée et des citations réellement récupérées. Le §5 p. 4 définit le périmètre d'adaptation du reranker. Le §10 p. 8 prescrit la mesure de la qualité, du soutien des sources et des performances. Les seuils d'arrêt de ce diagnostic sont des choix locaux d'exploitation.

### Exécution et critères

```powershell
.\scripts\phase6\Run-P6-S4-AssetRecovery.ps1 -FullSuite
```

Le lanceur utilise l'environnement ML sélectionné par l'application et son worker FP32 hors ligne. Les trois premiers essais ont des processus CPU distincts. La vérification des empreintes peut réchauffer le cache disque de Windows. Le verrou GPU existant couvre les expériences. Les essais 4 à 7 conservent Qwen sur GPU et les poids CPU précédemment chargés. Les sondes utilisent un texte fictif. Un chargement CPU s'arrête sous 1 Gio de RAM disponible ou 2 Gio de capacité d'engagement. Le processus CPU de la sonde peut être arrêté pendant une attente. Un appel Ollama déjà admis est borné par son délai, suivi d'une demande de déchargement sous verrou. La durée de résidence de 25 minutes sert uniquement au diagnostic et borne la durée après une interruption.

Le rapport `rt08-asset-recovery-*.json` contient les compteurs disponibles de mémoire physique, d'engagement, de processus, de pagefile, de disque et de GPU, et les durées de lancement, d'imports, d'initialisation, de sérialisation et de transfert. Les phases chronométrées du constructeur incluent leurs appels imbriqués. Les pointes mémoire proviennent de l'échantillonnage ou des compteurs cumulés du processus. L'attribution individuelle des allocations natives reste indéterminée. Le diagnostic expose les catégories, les opérations reconnues et les champs numériques disponibles. Il signale l'origine d'un numéro extrait d'un marqueur du chargeur natif.

Le pilote applicatif utilise les magasins et les autorisations habituels après sept réussites. Le contrôle Searchline compare `18 à 32 V` à la citation du PDF vérifié et exige la réutilisation des modèles au passage chaud. Le smoke puis la suite complète dépendent de cette paire. Le [préflight PowerShell 5.1 de cette session](../../data/phase6/s4/rt08-asset-recovery-20261213T031358697719Z.json) s'arrête sur un accès refusé avant le premier essai, avec WinError 5 et errno 13. Le canal Docker est aussi refusé dans cette session. Ces codes décrivent le refus de cette session. La cause historique, la pertinence d'un changement de pagefile et l'optimisation du chargement attendent la mesure sur le poste.

Le contrôle local des compteurs confirme la lecture de la mémoire physique, de l'engagement, de la mémoire et des E/S du processus, et de la VRAM. Le bac à sable ne donne accès ni aux compteurs de pagefile et de disque via psutil ni à leur repli CIM. Le lanceur signale leur indisponibilité et collecte les compteurs exposés sur le poste propriétaire. Le profilage Python du constructeur et l'échantillonnage ont leur propre coût. La latence applicative reste celle mesurée par la paire du pilote.

Sur la révision de travail finale, 136 tests ciblés et 645 tests de référence passent. La référence émet un avertissement Qdrant de compatibilité déjà observé. Le test de protocole démarre un vrai processus CPU et remplace les bibliothèques ML par des fixtures pour vérifier le chargement, la réutilisation, la corrélation et les chronomètres. Ces résultats laissent la coexistence des poids réels, la réponse Searchline et le FullSuite en attente. [JUnit ciblé](../../data/phase6/s4/rt08-asset-recovery-tests-20261213T031647494218Z/targeted-resource.xml) · [JUnit de référence](../../data/phase6/s4/rt08-asset-recovery-tests-20261213T031647494218Z/reference.xml)

## Reprise finale et état de validation

[Rapport de reprise P6-S4](S4_FINAL_RECOVERY.md) pour la revue stockage, la vérification unique du manifeste sous verrous, les résultats reconstitués et les preuves de régression. Les tests applicatifs et les mesures réelles restent bloqués avant le premier essai.

## Series 3000, qualité et latence après le passage isolé

Le poste propriétaire a passé les contrôles de stockage et Docker, vérifié l'index isolé Series 3000 (826 points texte, 119 points visuels) et répondu S3KAL2 avec la page 35. Pour le pictogramme, Qwen a renvoyé `clarify` avant le vérificateur de citations. L'index authentifié contient `p23-paragraph-458`. La trace historique conserve les compteurs de candidats et les durées, sans leurs identifiants ou le contenu transmis à Qwen. Le premier stade qui a écarté ou tronqué le passage, s'il a été écarté ou tronqué, reste à établir avec le nouveau suivi. Le contrôle de référence fictive n'a pas été atteint. [Rapport live du propriétaire](../../data/phase6/s4/rt08-asset-recovery-20261213T190105925130Z.json)

Le canal lexical bilingue n'a pas été activé pour l'ancienne question sur le pictogramme. L'ajout de termes génériques d'affichage et d'état, sans valeur de réponse ou numéro de page, fait passer le passage équivalent du rang 97 au rang 1 sur le corpus gelé avec SQLite FTS5. Qdrant fusionne ses propres canaux et son classement réel reste à mesurer. La capture opt-in suit la provenance des passages ciblés dans les canaux initiaux, la fusion, le classement, la sélection et les données sérialisées pour Qwen. Elle conserve le rang, la longueur et l'empreinte de chaque extrait suivi. Le prompt et la réponse bruts restent hors du diagnostic.

Le calcul exclusif attribue 6,988 s à l'autorisation et 4,498 s à l'intégrité dans les 21,156 s du graphe de la seconde requête. Le chronomètre du pilote ajoute 0,014 s hors graphe. Cette trace ne séparait pas les vérifications d'identité Docker que le lanceur exécute dans les appels d'autorisation. Le contrôle répété de l'identité relit maintenant tous les conteneurs et volumes connus en deux appels Docker groupés au lieu de dix. La sélection du contexte réutilise aussi son rapport autorisé par index au sein de cette seule phase. Les contrôles avant et après inférence, l'ACL et les vérifications d'intégrité restent en vigueur. La nouvelle capture ventile le temps du graphe, la liaison aux services, les vérifications, le stockage de session, les appels aux modèles et l'activité hors graphe. [Mesures et replay](../../data/phase6/s4/rt08-series-quality-latency-review-20261213.json)

| Profondeur | Hit@1, archive | Hit@5, archive | Hit@20, archive |
|---|---:|---:|---:|
| 0 | 18/36 | 25/36 | 30/36 |
| 5 | 18/36 | 25/36 | 30/36 |
| 10 | 17/36 | 28/36 | 30/36 |
| 20 | 17/36 | 26/36 | 30/36 |

La comparaison rejoue les mêmes pools et scores archivés sur les 36 questions générales. Elle n'estime pas les durées par profondeur. Le pilote natif reprend les mêmes trois questions à froid puis immédiatement à chaud pour chaque profondeur, et inclut un contrôle à 10 avec l'ancien vocabulaire. Le froid réinitialise les workers et Qwen. Les caches disque et manifeste conservent leur état. Les erreurs restent dans le dénominateur. Le défaut reste à 10. Les objectifs de moins de 10 s à chaud et de p95 sous 30 s ne sont pas qualifiés.

Le lanceur relit et vérifie l'index isolé existant avant le pilote. Il bloque la publication si les deux cas positifs et le cas négatif ne passent pas. La session Work a constaté un refus d'accès sur D: et sur le moteur Docker, alors que le rapport du propriétaire a vérifié ces dépendances. Les mesures natives après modification, la publication, la coexistence, le FullSuite, les contrôles de sécurité et la qualification représentative restent à faire sur le poste.

Les vérifications finales de cette révision passent 188 tests ciblés et 645 tests de référence. La référence conserve l'avertissement Qdrant connu. Un premier tour lancé pendant les modifications avait déclenché le contrôle du changement d'empreinte de runtime sur une session MCP. La référence finale a été exécutée après stabilisation du code. Les empreintes du catalogue actif et des trois jobs existants correspondent au témoin DEC02. L'essai de la commande combinée dans Work s'est arrêté avant les modèles. [Tests ciblés](../../data/phase6/s4/rt08-series-quality-latency-verified-targeted.xml) · [Référence finale](../../data/phase6/s4/rt08-series-quality-latency-final-reference.xml) · [Dernier précontrôle Work](../../data/phase6/s4/rt08-asset-recovery-20261213T192551654291Z.json)

```powershell
.\scripts\phase6\Run-P6-S4-AssetRecovery.ps1 -ResumeValidation -CompareReranking
```


## CHG-0264 — R02 live trace and R03 candidate

R02 trace rt08-application-20261213T222439890148Z: cold/warm clarify; target p23-paragraph-458 retrieved bilingual rank 3, global rank 40, excluded from top-10 reranking and final context. R03 candidate MAINTIDOC_CANDIDATE_CHANNEL_SHORTLIST=1 preserves a bounded global head and per-index bilingual heads, default experimental depth 20 for multi-index expanded queries, without altering the default path. No raw scores compared across collections; no new or unauthorized candidates. Offline replay places target at shortlist rank 15 in both recorded traces. Live answer correctness, independent quality, security regression and latency remain unverified. PROPOSED / BENCHMARK_HYPOTHESIS. P6-S4 remains open.


## CHG-0265 — R03 review and R05A candidate

2026-12-13 23:57 UTC. R03 reviewed development evidence: rt08-application-20261213T223730143009Z, rt08-application-20261213T230907998037Z, rt08-application-20261213T231300965747Z. Six expected decisions, four expected cited-page answer runs and two safe clarifications; icon passage reaches reranker rank 1; reranking depth is conditional (20/10), not a quality gate. Independent semantic qualification remains pending. Warm times 74.05/54.94/36.38 s. R05A opt-in MAINTIDOC_REQUEST_SERVICE_REUSE=1 scopes default ScopedApp client construction to one question/context, one subject and configuration, never caching authority, reports, PDF bytes, evidence, or decisions. Current guard, authority, source, vector and citation checks remain. Alternate factories and contexts without a bound scope retain fresh construction. Changed configuration, failed construction or stale scope refuses reuse. Separate content-free guard/configuration/construction and integrity spans support measurement. Default remains off; full local regression, actual cache propagation, backend behavior and latency improvement are pending. PROPOSED / BENCHMARK_HYPOTHESIS. P6-S4 remains open.

## Rejeu local qualité et latence du 14 décembre

R03 conserve le passage du pictogramme Series 3000 à la page 23 dans le lot de reclassement bilingue. Avec la projection de profil et le regroupement CPU des lots, les deux appels ont répondu au cas de développement avec les faits attendus et des citations de la page 23. À chaud, la réponse a pris 39,98 s, contre 46,04 s dans l’essai R05A archivé. Le premier appel a pris 421,51 s. L’essai courant utilisait le runtime optimisé et les conditions de chargement étaient distinctes. La paire ne qualifie ni l’objectif local sous 10 s, ni le p95 du cahier des charges. [Appel froid](../../data/phase6/s4/quality-latency-20261214T093755358174Z/01-control-series-icon/control-series-icon-text_only.json) · [Appel chaud](../../data/phase6/s4/quality-latency-20261214T093755358174Z/02-control-series-icon/control-series-icon-text_only.json) · [Comparaison R05A](../../data/phase6/s4/rt08-application-20261213T235816858544Z/review.json)

Le contrôleur a terminé les deux appels, puis s’est arrêté en tentant de réécrire son journal de progression avec une création exclusive. Les sorties originales ont été conservées. Une nouvelle exécution écrit une preuve distincte par cas. Elle intègre la transaction PostgreSQL de CHG-0267. Le contrôle hors modèle comparant trois passages successifs sur les quatre PDF vérifiés mesure 1,217 s sans connexion partagée et 0,794 s avec la transaction en lecture seule. [Préflight et traces de la première exécution](../../data/phase6/s4/quality-latency-20261214T093755358174Z/)

## A2 — Échecs restants sur le lot réel du 14 décembre

Le lot exécuté sur les quatre manuels autorisés compte 13 appels, dont deux pour le pictogramme, soit 12 questions distinctes. Les ancres, décisions et citations du contrôle automatique passent sur 7/13 appels. Douze appels rendent un résultat terminal documentaire, un échoue au runtime. Ce lot de développement local ne vaut pas revue sémantique indépendante. [Rapport du lot et durées par appel](../../data/phase6/s4/quality-latency-20261214T094730764263Z/review.json)

| Cas | Première étape en échec | Constat |
|---|---|---|
| Lentille Honeywell 5400 | Rappel | La nomenclature p. 18 contient le passage indexé p18-paragraph-318 avec 54005. Aucun canal ne le ramène et le modèle cite p. 43 sans fournir de référence. Le rappel lexical ciblé réel retrouve le passage au rang 13. |
| Écrou extérieur Honeywell | Rappel | Le passage indexé p16-paragraph-270 reste hors des candidats. Le rappel ciblé de « outer nut » retrouve ce passage au rang 1. Le pipeline répond par clarification. |
| Portées Searchline | Présélection et couverture de la contradiction | p16-paragraph-222 entre au rang global 24 et reste hors reclassement. La réponse cite p. 106 et donne la plage moyenne 40–120 m. La p. 16 indique 20–120 m dans la section d’installation. La résolution du contexte de ces deux passages reste requise avant de donner une seule plage. |
| Dégagement Searchline | Rappel des annotations pertinentes | Le reclassement reçoit p16-paragraph-272, mais aucune annotation de dégagement n’atteint le contexte envoyé. Le rappel ciblé « espace chapeau faisceau » retrouve les annotations exactes p. 16 aux rangs 1 et 2. |
| Lentille sans équipement | Décision | La génération choisit p. 57 et attribue RP702007 à une lentille alors que la question ne précise aucun équipement. |
| Image Honeywell | Préchargement du modèle de réponse | L’encodage et la recherche se terminent. Après passage CUDA, le premier préchargement Ollama renvoie HTTP 500 « insufficient_memory », avant toute génération. |

S3KAL2 p. 35 et le pictogramme p. 23 restent des contrôles de non-régression. Le pictogramme termine en 313,85 s au premier appel et 37,41 s au suivant. Le bloc B attend la validation technique de la qualité A4.

Vérification A3 de l’image. Le premier rejeu après la libération du worker CUDA s’est arrêté plus tôt, à la lecture de la réponse du processus de reclassement CUDA. Le worker traitait 80 passages textuels. La modification suivante garde l’encodage de l’image sur CUDA et envoie les seules paires question/passage au worker FP32 CPU existant lorsque le lot tient dans sa limite. Le préchargement du modèle de réponse garde la libération CUDA sous verrou. Le lot ciblé de cette révision passe 151 tests. [Échec conservé du premier rejeu](../../data/phase6/s4/quality-fixes-20261214T100543481053Z/08-visual-honeywell/diagnostics-visual-honeywell-image.json)

Pour la revue sémantique de Searchline, le contrôle automatique d’origine reste intact. Une réponse qui cite les plages avec leurs contextes respectifs, ou une clarification motivée par une contradiction réelle, sera examinée au regard de la règle d’abstention du cahier des charges. La comparaison conservera aussi le résultat brut du contrôle automatique.
