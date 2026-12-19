# Dossier de livraison Phase 6

**P6-S4 validé (`CHG-0329`, `data/phase6/s4/closure-approval.json`) ; Phase 6 livrée (`CHG-0330`, `data/phase6/phase6-delivery-approval.json`).** Les décisions de validation du sprint P6-S4 et de livraison Phase 6 restent distinctes et ont été approuvées séparément par le propriétaire le `2026-12-18`. Le cahier des charges §10, p. 7–8 fixe les métriques, un volume indicatif d’environ 150 scénarios et les cibles de soutien et de latence (`p95 < 30 s`). Le §11, p. 8 fixe la traçabilité MLflow. L’objectif propriétaire des réponses chaudes est `< 10 s` et l’exactitude stricte cible `≥ 90 %`. La Phase 7 et l’extension P5-S5..S7 exigent chacune leur propre accord explicite.

## Suivi de livraison du 16 décembre — Gate G1 (`delivery-p6s4-final`, historique)

**Historique — remplacé par la clôture I13 (`CHG-0329`) et la livraison Phase 6 (`CHG-0330`).** Branche `feat/p6s4-generic-low-latency`, `HEAD` `472042ffab5eebd6508ee6e1e167df6ab73f6353`, empreinte diff code applicatif `d76a285480170f292510644bfcee6932c02d3495a4fce1ab626276e89f2c861c` (115 fichiers d’entrée suivis identiques sur les 9 runs de `data/phase6/s4/delivery-p6s4-final/`). Le pilote et les mesures locales complètent GitHub ([#5](https://github.com/itsghali/MAINTiDOC/issues/5), [#32](https://github.com/itsghali/MAINTiDOC/issues/32), [Dossier reprise](S4_MASTER_RECOVERY.md#gate-g1--exécution-finale-delivery-p6s4-final)).

| Travail | État | Résultat vérifié sur `delivery-p6s4-final` |
|---|---|---|
| État initial, gouvernance et isolation ressources | Done | `Start-P6S4Reactive.ps1` / Streamlit (port 8501) et verrou GPU isolés ; `D:` (249,75 Go libres) porte `D:\models` et caches ; conteneurs `maintidoc-p6s4-qualification-{postgres,qdrant,minio}-1` sains. |
| 1 · Cycle de vie et coexistence | Done (avec limite froide) | `residency` 6/6 terminés, `0` rechargement répété après charge initiale (`p50=14,47 s` chaud). Sans `--startup-preload`, chargement froid depuis USB `D:` peut dépasser 300 s (`candidate/Q01`, `multimodal` 5/8, `photo-control`). Un `HTTP 500` Ollama sur `candidate/Q22`. |
| 2 · RAG générique et intégrité | Done | 7/7 audits d’index `PASS` (dont refus croisés `read_index` / `read_original`) ; `Recall@5` : 97,8 % (`candidate`), 100 % (`holdout`, `cross-document`, `fresh-24`, `residency`). `fresh-24/Q19` : erreur transitoire `STORAGE_UNAVAILABLE`. |
| 3 · Exactitude et soutien sémantique | Historical (superseded by I13 / CHG-0329) | Relecture indépendante liée par SHA-256 : **`holdout` 11/12 (91,7 %, citations 14/14)**, `fresh-24` 17/24 (70,8 %), `candidate` 30/50 (60,0 %), `cross-document` 3/6 (50,0 %). Citations soutenues : 100 % (`holdout`, `cross-document`, `multimodal-warm`, `photo-control-warm`), 95,2 % (`fresh-24`), 88,4 % (`candidate`). |
| 4 · Latence bout en bout | Historical (superseded by I13 / CHG-0329) | Chaud réutilisé : `holdout` **10/12 < 10 s (`p50=8,29 s`, `p95=12,38 s`)**, `cross-document` **5/5 < 10 s (`p50=7,88 s`, `p95=8,92 s`)**, `fresh-24` 13/22 < 10 s (`p50=8,59 s`, `p95=13,09 s`), `candidate` 5/45 < 10 s (`p50=13,85 s`, `p95=20,18 s`). Goulots dominants `candidate` : `ollama.request p50=5,50 s`, `retrieval.rerank p50=4,17 s`, `request.integrity p50=5,02 s`. |
| 5 · Multimodal & photo | Historical (superseded by I13 / CHG-0329) | `candidate/Q42` (voyant bleu schéma CB-200) et `candidate/Q36` (OCR `JNT-PA-09`) `PASS` ; `multimodal-warm/Q22-normal` (`HBA 2`, `Switch FC B`, `Ctrl B port 1`) et `Q36-normal` `PASS` (7/8 lignes dégradées suite au `resource_limit` du reranker en `Q22-text_only`, régression `Q28`/`Q42` sur ce run) ; `photo-control-warm/PHOTO01-uploaded_photo` `PASS` (`7600 RESPIRATOR` p. 15). |
| 6 · Évaluation intégrée & MCP | Done | `legacy-live` **76/76 PASS** (S4 22, contrats 18, S2 20, S3 16) ; `stdio-mcp` **PASS** (1 ticket fictif `TEST_ONLY`, 0 réel, 0 appel modèle) ; `http-mcp` **18/18 PASS** (0 ticket, 0 modèle) ; `reranker-replay` exécuté sur 5 pools. |
| 7 · Régression logicielle et revue | Done | `local-regression.xml` : **1 295 PASS, 1 skipped** (`test_worker_inventory_refuses_escaped_link`, symlinks Windows indisponibles), 0 échec/erreur (`183,93 s`). |
| **G1 · Acceptation P6-S4 & livraison Phase 6** | **Done (`CHG-0329` / `CHG-0330`)** | **Clôturé ultérieurement sur le gel I13 (`CHG-0328`) : P6-S4 accepté (`CHG-0329`, `data/phase6/s4/closure-approval.json`) et Phase 6 livrée (`CHG-0330`, `data/phase6/phase6-delivery-approval.json`) avec limites publiées conservées.** |
| Extension P5-S5 à S7, puis Phase 7 | Backlog (bloqué) | Aucune fusion, clôture, ni ouverture P5-S5..S7 / Phase 7 sans validation explicite. |

### Matrice consolidée `delivery-p6s4-final` (baseline vs final sur `472042ff` / diff `d76a2854`)

| Jeu / Suite | Cas (Terminés / Total) | Strict / Review | Citations soutenues | Chaud `< 10 s` | Chaud `p50 / p95 / max` | Recall@5 / MRR@10 | Preuve liée |
|---|---:|---:|---:|---:|---:|---:|---|
| `holdout` (baseline Déc. 15) | 12 / 12 | 5 / 12 (41,7 %) | 6 / 6 (100 %) | — | 6,40 / 11,47 / 11,47 s (`n=10`) | 100 % / 0,955 | [Baseline](../../data/phase6/s4/delivery-final-candidate-20261215/metrics-holdout-semantic.json) |
| **`holdout` (final)** | **12 / 12** | **11 / 12 (91,7 %)** | **14 / 14 (100 %)** | **10 / 12 (83,3 %)** | **8,29 / 12,38 / 12,38 s (`n=12`)** | **100 % / 0,955** | [Final](../../data/phase6/s4/delivery-p6s4-final/metrics-holdout-semantic.json) |
| `cross-document` (final) | 6 / 6 | 3 / 6 (50,0 %) | 5 / 5 (100 %) | **5 / 5 (100 %)** | **7,88 / 8,92 / 8,92 s (`n=5`)** | 100 % / 1,000 | [Final](../../data/phase6/s4/delivery-p6s4-final/metrics-cross-document-semantic.json) |
| `fresh-24` (final) | 23 / 24 (`Q19` `STORAGE_UNAVAILABLE`) | 17 / 24 (70,8 %) | 20 / 21 (95,2 %) | 13 / 22 (59,1 %) | 8,59 / 13,09 / 13,95 s (`n=22`) | 100 % / 0,925 | [Final](../../data/phase6/s4/delivery-p6s4-final/metrics-fresh-24-semantic.json) |
| `candidate` (pré-correctif visuel) | 45 / 50 | 31 / 45 rev (30 / 45 comp) | 33 / 39 (84,6 %) | — | 11,41 / 16,28 / 20,29 s (`n=40`) | 97,8 % / 0,778 | [Baseline](../../data/phase6/s4/delivery-20261215T091214Z/metrics-candidate-before-visual-fix.json) |
| `candidate` (final) | 48 / 50 (`Q01` timeout, `Q22` HTTP 500) | 30 / 50 strict (33 / 48 rev) | 38 / 43 (88,4 %) | 5 / 45 (11,1 %) | 13,85 / 20,18 / 23,38 s (`n=45`) | 97,8 % / 0,789 | [Final](../../data/phase6/s4/delivery-p6s4-final/metrics-candidate-semantic.json) |
| `multimodal-warm` (final) | 8 / 8 (7/8 rerank dégradé) | 2 / 8 appariés | 6 / 6 (100 %) | 1 / 6 (16,7 %) | 12,44 / 14,16 / 14,16 s (`n=6`) | 75,0 % / 0,438 | [Final](../../data/phase6/s4/delivery-p6s4-final/metrics-multimodal-warm-semantic.json) |
| `photo-control-warm` (final) | 1 / 2 (`text_only` timeout froid) | 1 / 1 (`uploaded_photo`) | 1 / 1 (100 %) | — (`349,54 s` froid) | — | — | [Final](../../data/phase6/s4/delivery-p6s4-final/metrics-photo-control-warm-semantic.json) |
| `residency` (final) | 6 / 6 (`0` repeat miss) | — | — | 0 / 4 | 14,47 / 19,86 / 19,86 s (`n=4`) | 100 % / 0,750 | [Final](../../data/phase6/s4/delivery-p6s4-final/metrics-residency.json) |

Preuves transversales sur la révision finale : [Régression locale 1 295 PASS / 1 skip](../../data/phase6/s4/delivery-p6s4-final/local-regression.xml) · [Legacy-live 76/76 PASS](../../data/phase6/s4/delivery-p6s4-final/legacy-live/run-status.json) · [STDIO MCP PASS](../../data/phase6/s4/delivery-p6s4-final/stdio-mcp/demo-20261216T224409033395Z/summary.json) · [HTTP MCP 18/18 PASS](../../data/phase6/s4/delivery-p6s4-final/http-mcp/real-20261216T224413733089Z/summary.json) · [Comparaison holdout](../../data/phase6/s4/delivery-p6s4-final/metrics-holdout-vs-baseline-comparison.json) · [Comparaison candidate](../../data/phase6/s4/delivery-p6s4-final/metrics-candidate-vs-baseline-comparison.json).


## Approbations et périmètre

| Sprint | Preuve réutilisée |
|---|---|
| P6-S1 · CHG-0214 | Protocole, contrôles locaux de référence et pilote déclaré de développement. [Revue](S1_REVIEW.md) |
| P6-S2 · CHG-0230 | 800 triplets vérifiés, 224 questions distinctes, partition par famille. [Jeu et comparatifs](S2_WORKING_PLAN.md) |
| P6-S3 · CHG-0240 | Adaptation historique et décision propriétaire de garder BGE-reranker-v2-m3 original. [Accord et empreintes](../../data/phase6/s3/closure-approval.json) |
| P6-S4 · CHG-0241 | Évaluation documentaire et multimodale, incertitude, sécurité et performance. [Cadrage](S4_EVALUATION.md) |

Le HEAD est `472042ffab5eebd6508ee6e1e167df6ab73f6353`. Le travail local contient des modifications antérieures. Les révisions des runs enregistrent l’empreinte du diff et, pour les nouveaux runs, les empreintes des fichiers d’entrée. Les preuves historiques gardent leur révision et leur verdict. [Rapprochement des empreintes](../../data/phase6/s4/delivery-20261215T091214Z/evidence-reconciliation.json)

## Jeux et contrôles

| Lot | Population et portée |
|---|---|
| Régression | 50 questions en 7 PDF, 94 pages, 1 637 vecteurs texte et 211 visuels. Les sept sources étaient déjà connues et les échecs de ce lot ont guidé des corrections. Les cas comprennent 24 factuels, 7 complexes, 7 sur les tableaux, 4 visuels, 3 ambigus et 5 demandes sans réponse. [Manifeste](../../data/phase6/s4/qualification-50-v1/manifest-validated.json) |
| Holdout synthétique v1 | 12 questions sur 3 publications hors des familles de P6-S1–S3. Gel avant corrections de P6-S4, accès isolé. Couvre texte, tables, diagrammes, deux passages, ambiguïté et absence. [Manifeste](../../data/phase6/s4/qualification-holdout-v1/manifest-validated.json) |
| Holdout interdocumentaire | 6 questions sur 2 PDF synthétiques, dont 4 avec deux sources attendues. Couvre rapprochement de faits, contradiction et une paire FR/EN. Gel avant la correction du vérificateur visuel. [Manifeste](../../data/phase6/s4/qualification-cross-document-v1/manifest-validated.json) |
| Contrôles de modalité | Les mêmes questions visuelles parcourent la route normale et une variante sans image documentaire. Une capture documentaire autorisée exerce l’entrée image déposée. L’image d’entrée et sa version normalisée sont identifiées par des empreintes distinctes. [Manifeste image](../../data/phase6/s4/qualification-50-v1/upload-control-v1.json) |

Ces jeux représentent 68 entrées documentaires prévues, dont une paire de paraphrases explicite, avec des demandes sémantiquement proches dans la régression. Les répétitions et conditions appariées gardent l’identifiant du cas d’origine. Le lot indépendant compte 18 entrées synthétiques. Le repère de 40 cas indépendants du plan local et la diversité d’un terrain réel restent à couvrir.

Les contrôles historiques incluent 18 vérifications HTTP → vrai MCP stdio avec émetteur RSA fictif, quatre refus de liaison de l’approbation, une démonstration stdio de création fictive idempotente, 19 contrôles web et Keycloak historiques et 20 cas ciblés de quarantaine texte, OCR et MCP. Ces résultats couvrent des frontières qui se recoupent. Ils ne s’ajoutent pas aux 68 entrées comme un total de scénarios uniques. Les 20 cas de quarantaine font partie de la suite de sécurité et ne sont pas une campagne indépendante d’exfiltration. [Revue système et limites](S4_SYSTEM_REVIEW.md)

## Résultats sur les 50 cas

Les classements proviennent du parcours applicatif gouverné, avec les index persistants et les vérifications de sources actives. L’unité de pertinence est une page physique liée au SHA-256 du PDF. Les diagnostics conservent aussi l’index, la génération et le passage. Les rangs BM25 natifs Qdrant sont rapportés par index, avant agrégation, puis les traces distinguent dense, fusion, reranking et contexte. Les cas sans preuve ne contribuent pas aux métriques de recherche. Les deux runs ont un cas éligible sans classement final.

| Indicateur | Référence historique CHG-0300 | Candidat avant correctif visuel |
|---|---:|---:|
| Recall@1 / @3 / @5 / @10 | 44,4 / 75,6 / 86,7 / 100 % | 64,4 / 91,1 / 97,8 / 100 % |
| Precision@5 | 17,3 % | 19,6 % |
| nDCG@5 / MRR@10 | 0,674 / 0,630 | 0,826 / 0,778 |
| Hit Rate@5 | 86,7 % | 97,8 % |
| Exécutions terminées | 48/50 | 45/50 |
| Correctes après revue sémantique | 23/50 | 31/50 |
| Complètes après revue sémantique | Voir preuve historique | 30/50 |
| Liens de citation soutenant la réponse | 41/44 (93,2 %) | 33/39 (84,6 %) |
| Demandes avec classement dégradé | 48/48 terminées | 0/45 terminées |
| Toutes demandes, p50 / p95 / max | 8,89 / 78,69 / 272,45 s | 11,43 / 22,33 / 277,22 s |
| Réutilisation worker et VLM observée, p50 / p95 / max | Voir preuve historique | 11,41 / 16,28 / 20,29 s (40 cas) |
| RAM hôte et VRAM totales échantillonnées | 29,71 Go / 6 775 Mio | 27,89 Go / 6 339 Mio |

Le p95 des 24 cas factuels du candidat vaut 22,33 s, avec un échec et un maximum de 277,22 s. Tous les temps de cette population sont inclus. Les percentiles de ce tableau utilisent le rang plafond, conformément au protocole P6-S1. Les anciens percentiles interpolés restent publiés avec leur méthode. Ces temps s’arrêtent à la réponse vérifiée en Python. Ils ne qualifient pas le temps navigateur ni le rendement sous concurrence. Le p95 chaud observé dépasse 10 s.

Les 39 citations candidates passent les contrôles automatiques du PDF, de la version liée, de la page et de l’élément de contexte. La relecture de Codex confronte les affirmations aux sources, y compris la portée de l’équipement et le lien entre valeur et condition. Elle consigne les numéros de liens acceptés et le motif par réponse. L’acceptation humaine reste distincte. Le taux de soutien des affirmations matérielles publiées est de 33/39 sur ce run, où toutes les affirmations avaient un lien. Le rapport compte aussi les réponses sans lien lorsqu’une réponse était attendue et la couverture des pages de référence.

- [Métriques de référence](../../data/phase6/s4/delivery-20261215T091214Z/metrics-baseline.json)
- [Métriques et verdicts par question](../../data/phase6/s4/delivery-20261215T091214Z/metrics-candidate-before-visual-fix.json)
- [Avant/après](../../data/phase6/s4/delivery-20261215T091214Z/metrics-candidate-before-visual-fix-comparison.json)
- [Traces applicatives](../../data/phase6/s4/qualification-50-v1/candidate-20261215T090911Z/benchmark.json)
- [Relecture sémantique](../../data/phase6/s4/delivery-20261215T091214Z/candidate-semantic-review.tsv)

## Analyse et correction

1. **Vérification visuelle.** Q22, Q28, Q36 et Q42 atteignent la vérification. Le garde-fou de compatibilité y refuse toute pièce jointe quand le contrôle de complétude est demandé. Le correctif autorise cette combinaison dans le parcours documentaire générique v1 et conserve la vérification indépendante des éléments, des citations et de la complétude. Deux tests rouges reproduisent le refus sur image de document et sur image déposée. Les 80 tests ciblés passent après correction. [Rouge](../../data/phase6/s4/delivery-20261215T091214Z/visual-defect-reproduction.xml) · [Vert](../../data/phase6/s4/delivery-20261215T091214Z/visual-correction-targeted.xml)
2. **Génération et soutien.** La relecture rattache neuf réponses imparfaites d’abord à la génération. Les cas Q04, Q18 et Q27 illustrent une interdiction omise malgré une source explicite, un mélange d’équipements malgré une table complète et une citation exacte hors du champ demandé. L’importance des conditions d’emploi et la fidélité au périmètre de la question restent des critères de revue.
3. **Profondeur de classement et contexte.** Q01 a une page pertinente au rang 2 mais son passage probant reste au rang 20, hors préfixe neural. Q08 recule du rang 2 au rang 11 pendant le reranking et sort du contexte. Q13 et Q19 sont présents dans l’index mais absents des canaux capturés. Q24 illustre une clarification superflue en présence d’une absence explicite.
4. **Ressources et intégration.** Le premier appel charge l’encodeur et le reranker. Une relecture avec image est suivie d’un rechargement Qwen de 68,7 s. Q31 reste un échec de recherche dû à un timeout de transport Qdrant après 21,1 s. Le processus exact qui a causé ce timeout reste indéterminé. Lors de la tentative de coexistence avec Streamlit, Windows a refusé de charger PowerShell par manque de mémoire virtuelle. L’arrêt temporaire de Streamlit a été autorisé avant la qualification isolée.

## Comparaison texte seul et multimodale après correction

| Cas | Texte seul | Route visuelle normale |
|---|---|---|
| Q22 · chemins Fibre Channel | Clarification, 156,36 s avec démarrage froid | Abstention après refus de citation, 28,21 s |
| Q28 · sens des deux fabrics | Correct grâce à la légende, 14,26 s | Correct grâce à la légende, 14,67 s. Image hors page de référence |
| Q36 · référence sur scan | Clarification, 7,29 s | Image et OCR de la p. 2, référence correcte, 14,06 s |
| Q42 · voyant du schéma | Correct grâce au renvoi textuel, 11,34 s | Correct grâce au renvoi textuel, 14,31 s. Page image différente de la figure attendue |

Les huit exécutions se terminent. Le mode visuel répond correctement à trois questions sur quatre et le texte seul à deux. Les sept citations émises sont soutenues dans ce petit lot. Deux succès visuels sont attribuables aux légendes ou au texte. Le contrôle de provenance montre que des images hors page cible peuvent accompagner une réponse exacte. Les quatre pages visuelles de référence ont été revues depuis les PDF originaux. [Revue et métriques](../../data/phase6/s4/delivery-final-candidate-20261215/metrics-multimodal-semantic.json) · [Rendus des sources](../../data/phase6/s4/delivery-20261215T091214Z/source-review/)

## Comparaison du reranker et recommandation

| Variante sur 98 pools Searchline appariés | Recall@5 | nDCG@5 | MRR@10 | p95 scoring |
|---|---:|---:|---:|---:|
| A · Pool hybride, sans reranking | 0,3878 | 0,2523 | 0,2890 | Non mesuré dans le rejeu |
| B · BGE original | 0,9796 | 0,9608 | 0,9558 | 176,0 ms |
| C · LoRA existant | 0,9796 | 0,9608 | 0,9558 | 215,9 ms |

Les trois variantes emploient les mêmes candidats dans l’archive P6-S3. Le reranker original et le LoRA allouent chacun environ 2,31 Go de VRAM. La première adaptation de la tête et son test historique Series 3000, 71 questions, n’apportent aucun gain de ranking. Ce test porte sur un checkpoint différent du LoRA correctif. La politique adaptative D est évaluée par ses traces applicatives propres sur les 50 cas. La qualité des réponses et des citations avec A/B/C appariés demeure non mesurée. L’archive n’a exécuté aucune génération dans cette comparaison.

Conserver B comme référence validée par le propriétaire. La politique D reste candidate tant que le soutien, la couverture des faits et les performances chaudes restent sous les objectifs. Aucun entraînement ni changement de poids VLM. [Comparaison Searchline](../../data/phase6/s3/corrective-comparison-20261203T203425016970Z.json) · [Test Series 3000](../../data/phase6/s3/evaluation-20261203T170924Z/evaluation.json)

## Reproduction et traçabilité

Depuis la racine, Docker Desktop actif, magasins isolés disponibles, données locales restaurées, Streamlit arrêté, `.venv` projet et `data/phase6/.mlflow-env` disponibles. L’environnement de suivi a été créé par `uv venv data/phase6/.mlflow-env --python 3.11`, puis `uv pip install --python data/phase6/.mlflow-env/Scripts/python.exe mlflow-skinny==3.3.2`.

```powershell
& .\scripts\phase6\Run-P6S4Qualification.ps1 -IncludeLegacyLive
```

Le lanceur place les preuves de chaque run dans un nouveau dossier. Il audite les index déjà présents et ne provisionne que les jeux dépourvus d’index enregistré. Chaque run neuf demande une relecture sémantique des réponses produites. Le fichier TSV de revue existant est lié au run des 50 cas avant correctif.

MLflow local `data/phase6/mlruns`, expérience `207387474199092349`. Référence `6bcd0367c7354908ab2de63c1401a965`. Comparatif P6-S3 `4e33c151d36941278f201a671b7309cb`. Les anciens essais sont archivés et importés avec leur provenance et leur empreinte. [Références locales](../../data/phase6/s4/delivery-20261215T091214Z/)

---

## Suivi de livraison du 17 décembre — Gate G1 (`delivery-p6s4-v6`, `CHG-0323`)

- **Statut Gate G1 : `Awaiting Validation`** (révision applicative figée identique sur les 7 cohortes live + audits : `HEAD` `472042ffab5eebd6508ee6e1e167df6ab73f6353`, `application_diff_sha256` `5c22c464b48e0d3dc25b2f0a721e44ea8f801e5f8fc535c20f219c83595ba778`, dossier `data/phase6/s4/delivery-p6s4-v6/`). Base `delivery-p6s4-final/` conservée intacte comme référence comparative.
- **Correctifs génériques livrés dans `v6` (sans règle par PDF/question ni poids modifié)** :
  - `src/maintidoc/assistant/a3_quality.py` (`exact_quote_choices`) : plafond par source paramétrable (`max_per_source=16`), découpage sur `;` et suppression d'octets de puce PDF (`\x07`, `•`, `*`, `-`) sur des sous-chaînes littérales vérifiées.
  - `src/maintidoc/assistant/request_router.py` (`documentary_settings`) : quota de pages en mode documentaire générique porté de `4` à `5` pour éviter l'éviction de pages pertinentes sur les manuels multilingues.
  - `src/maintidoc/assistant/context.py` (`continuation_text_neighbors`) & `src/maintidoc/assistant/generic_ranking.py` (`plan(..., page_banners=...)`) & `src/maintidoc/assistant/corpus.py` : continuité de paragraphes sur même page avant coupure, préfixage transitoire de bannière de page pour le reranking seul (jamais stocké dans les preuves ni cité) et équilibrage par page jusqu'à `5` pages.
  - `src/maintidoc/assistant/grounding.py` (`grounded_clarification`) : conservation des clarifications lorsque `clarification` vaut `MORE_CONTEXT_REQUIRED` ou `CONFLICT`.
  - `scripts/phase1/assistant_service.py` : calibration de revue (`GENERIC_REVIEW_SYSTEM`), balayage `S1..S5` et schéma JSON contraint `anyOf` dans `citation_retry` liant chaque `source_id` à sa propre liste `exact_quote_choices(..., max_per_source=48)`.
  - Récupération d'environnement hors code sur `D:` après nettoyage disque de `C:` : restauration sans cache vers `D:` de `torchvision==0.29.2+cu132` (`D:\models\cache\uv-maintidoc\torchvision-0.29.2-cu132`, `maintidoc-ml-candidate/dependency-audit.json` à 46 chemins) et de `python-doctr==1.1.0` + 5 dépendances auxiliaires (`ml_dtypes`, `langdetect`, `anyascii`, `validators`, `six`) dans `D:\models\cache\uv-maintidoc\ocr-doctr-1.1.0`, avec `data/phase1/s1/environment.json` (non suivi Git) pointant exclusivement vers `D:`.

### Matrice d'acceptation Gate G1 (`delivery-p6s4-final` → `delivery-p6s4-v6`)

| Critère / Cohorte | Résultat précédent (`final`) | Résultat final (`v6`) | Évolution | Cible | Verdict | Preuve |
|---|---|---|---|---|---|---|
| Régression logicielle (`local-regression.xml`) | 1 295 PASS, 1 skip | **1 298 PASS, 1 skip (`148,82 s`)**, 0 échec | +3 tests unitaires `v6` PASS | 0 échec | **PASS** | `data/phase6/s4/delivery-p6s4-v6/local-regression.xml` |
| Ingestion & reprise live (`legacy-live`) | 76/76 PASS | **76/76 PASS** (`s4` 22, `contracts` 18, `s2` 20, `s3` 16) | Maintenu 76/76 | 76/76 PASS | **PASS** | `data/phase6/s4/delivery-p6s4-v6/legacy-live/run-status.json` |
| Sécurité / MCP (`stdio-mcp` & `http-mcp`) | PASS / 18/18 PASS | **PASS** (1 ticket fictif `TEST_ONLY`, 0 réel) / **18/18 PASS** | Maintenu | 100 % PASS | **PASS** | `delivery-p6s4-v6/stdio-mcp/`, `delivery-p6s4-v6/http-mcp/` |
| Audits index & refus croisés (`index-audit-*`) | 7/7 PASS | **7/7 PASS** | Maintenu | 7/7 PASS | **PASS** | `delivery-p6s4-v6/index-audit-*.json` |
| Fiabilité exécution & dégradations (108 req.) | 3 échecs (`Q01`, `Q22`, `Q19`, `PHOTO01-text`), 7/8 MM dégradés | **108/108 COMPLETE (`0` échec, `0` timeout, `0/108` dégradé)** | -100 % pannes/dégradations | 0 critique / 0 dégradé | **PASS** | `delivery-p6s4-v6/metrics-*-semantic.json` |
| `candidate` (50 q.) — Exactitude stricte / Décision | 30/50 (60,0 %) / 33/48 (68,8 %) | **34/50 (68,0 %)** / **38/50 (76,0 %)** | +8,0 pts strict (+7,2 pts déc.) | ≥ 90 % | **FAIL** | `delivery-p6s4-v6/metrics-candidate-semantic.json` |
| `candidate` — Latence chaude (`n=50` vs `n=45`) | `p50=13,85 s`, `p95=20,18 s`, 5/45 (11,1 %) < 10 s | **`p50=9,23 s`, `p95=13,57 s`, 31/50 (62,0 %) < 10 s** | `p50` -33 %, `p95` -33 % | < 10 s | **PARTIAL / FAIL p95** | `delivery-p6s4-v6/metrics-candidate-semantic-comparison.json` |
| `fresh-24` (24 q.) — Exactitude stricte / Latence | 17/24 (70,8 %), 13/22 < 10 s (`p50=8,59 s`, `p95=13,09 s`) | **16/24 (66,7 %)** (19/24 déc. = 79,2 %), `14/23` (60,9 %) < 10 s (`p50=9,44 s`, `p95=16,90 s`) | +1 complète (`0` échec), strict -4,2 pts | ≥ 90 % & < 10 s | **FAIL** | `delivery-p6s4-v6/metrics-fresh-24-semantic.json` |
| `holdout` (12 q.) — Exactitude stricte / Latence | 11/12 (91,7 %), 10/12 < 10 s (`p50=8,29 s`, `p95=12,38 s`) | **9/12 (75,0 %)** (10/12 déc. = 83,3 %), `9/11` (81,8 %) < 10 s (`p50=8,43 s`, `p95=11,81 s`) | -2 strict (`H04` clar. gén., `H08` abst., `H11` clar.) | ≥ 90 % & < 10 s | **FAIL** | `delivery-p6s4-v6/metrics-holdout-semantic.json` |
| `cross-document` (6 q.) — Strict / Latence | 3/6 (50,0 %), 5/5 < 10 s (`p50=7,88 s`, `p95=8,92 s`) | **4/6 (66,7 %)** (5/6 déc. = 83,3 %), **6/6 (100 %) < 10 s** (`p50=6,84 s`, `p95=8,55 s`) | +16,7 pts strict ; 100 % < 10 s | ≥ 90 % & < 10 s | **PASS latence / FAIL qual.** | `delivery-p6s4-v6/metrics-cross-document-semantic.json` |
| `multimodal` (8 cas) — Exactitude / Dégradé | 2/8 (25,0 %), 7/8 dégradés, `R@5=0,75` | **6/8 (75,0 %)**, **0/8 dégradé**, **`R@5=1,0`**, `p50=11,06 s`, `p95=15,12 s` | +50,0 pts ; 0 dégradé | ≥ 90 % & < 10 s | **PARTIAL / FAIL** | `delivery-p6s4-v6/metrics-multimodal-semantic.json` |
| `photo-control` (2 cas) — Contrôle photo | 1/2 (`PHOTO01-text` FAILED 300 s) | **2/2 (100 %)** (`text_only` 13,85 s clar., `uploaded_photo` 150,99 s réponse `7600 RESPIRATOR` p. 15) | +1/2 résolu | 2/2 | **PASS fonctionnel** | `delivery-p6s4-v6/metrics-photo-control-semantic.json` |
| `residency` (6 q.) & `reranker-replay` | 6/6 (`0` reload répété) / 5 pools | **6/6 (`0` miss, `0` unload, `R@1=1,0`, `p50=12,34 s`, `p95=14,87 s`)** ; `replay`: orig 5/5 (3,55–4,90 s), corr 5/5 (3,84–4,37 s), sans rerank 4/5+1 FAILED | `MRR@10` 0,75→1,0 ; 0 reload | Stabilité résidence | **PASS** | `delivery-p6s4-v6/metrics-residency.json`, `reranker-replay/results.json` |

- **Suivi MLflow local (`data/phase6/mlruns`)** : `candidate` `2471f6d4af994d9e95f8e82056254d7c`, `fresh-24` `7bacd52fa2f943a6baa7d284636f9a4a`, `holdout` `19ab33c3841a4522b7f58f2511275e48`, `cross-document` `083d8aabfbde473680c0e18ada3d6c58`, `multimodal` `ac199bf1aa504bf8a359cc53130c03a0`, `photo-control` `6e923747087e4f418b688a570a2db7a7`, `residency` `3ceb950ffcdd485ea555c31c138f9d7f`.
- **Limites ouvertes & décision humaine requise** : Les seuils cibles de sûreté/fiabilité système, `Recall@5=1,0` sur toutes les cohortes textuelles/multimodales, 0 dégradation reranker (`0/108`), `cross-document` 100 % `< 10 s` et 76/76 ingestion + 1 298 tests unitaires sont atteints. En revanche, avec le modèle local 4B `qwen3.5:4b-q8_0` contraint à 8 Gio VRAM, **l'exactitude stricte ≥ 90 % (`candidate` 68,0 %, `fresh-24` 66,7 %, `holdout` 75,0 %, `cross-document` 66,7 %, `multimodal` 75,0 %) et le `p95` chaud `< 10 s` (`11,81–16,90 s`) restent NON ATTEINTS sans assouplissement des seuils**. Arrêt à **Gate G1 (`Awaiting Validation`)** pour décision explicite du propriétaire avant toute clôture P6-S4, approbation Phase 6, fusion, P5-S5..S7 ou Phase 7.


## Gate G1 — I12 Mission 5

La qualification I12 porte sur le candidat local gelé au-dessus de `472042ffab5eebd6508ee6e1e167df6ab73f6353`, manifeste `e8238396f4a54ed68e707a19028945a91147aa6931b74de44277a74d179bb9a4`. Le modèle est Qwen3.5 4B Q8_0, digest Ollama `e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`. Les résultats I12, V6 et de référence sont des preuves locales. L’exactitude stricte inclut les erreurs d’exécution dans le dénominateur et exige la décision, les faits requis et le soutien des affirmations. La relecture a été effectuée par Codex et reste soumise à la revue du propriétaire. [Dossier et reproduction](../../data/phase6/s4/delivery-p6s4-i12/README.md)

### Résultats des cohortes de référence

Les 108 requêtes sont terminées, avec zéro dégradation de classement. Les latences en secondes utilisent uniquement les requêtes où le worker et Qwen ont été observés en réutilisation. La couverture du jeu de cas est distincte du score des bras appariés et répétés.

| Cohorte | Strict référence fin 16 déc. | Strict V6 | Strict I12 | Décisions I12 | Citations I12 | p50 / p95 / max chauds I12 |
|---|---:|---:|---:|---:|---:|---|
| Candidat, 50 | 30/50 | 34/50 | 39/50 | 46/50 | 50/55 | 10,88 / 14,90 / 18,42 s (n=50) |
| Fresh-24 | 17/24 | 16/24 | 19/24 | 24/24 | 26/27 | 8,57 / 12,72 / 14,10 s (n=23) |
| Holdout | 11/12 | 9/12 | 10/12 | 11/12 | 12/12 | 9,18 / 14,24 / 14,24 s (n=12) |
| Interdocuments | 3/6 | 4/6 | 4/6 | 5/6 | 8/9 | 8,41 / 9,76 / 9,76 s (n=6) |
| Multimodal apparié | 2/8 | 6/8 | 7/8 | 7/8 | 12/12 | 11,31 / 15,25 / 15,25 s (n=8) |
| Photo | 1/2 | 2/2 | 1/2 | 2/2 | 1/1 | 9,54 s (n=1, bras sans photo) |
| Résidence répétée | — | — | 6/6 | 6/6 | 9/9 | 37,78 / 47,63 / 47,63 s (n=6, batterie observée) |

Le candidat compte 11/50 demandes chaudes sous 10 s, contre 31/50 en V6. Le support des citations atteint 90,9 % sur ces 50 cas, objectif proposé du PDF §10 p. 7–8. L’exactitude stricte de 78 % et le p95 chaud de 14,90 s ne satisfont pas les critères locaux de qualité et de délai. La référence historique CHG-0300 affiche 23/50 stricts, 41/44 liens soutenus et un p95 chaud de 10,85 s (n=45), avec 48/48 réponses terminées sur classement dégradé. Les écarts entre revues reflètent aussi l’application des critères de complétude et de soutien. Exemple I12, la clarification sans photo requiert explicitement de demander l’image.

Les quatre réponses multimodales normales passent. Trois bras texte seul passent en utilisant légende ou OCR. FIG-02 est le seul gain attribuable à la figure dans ces paires. La photo déposée est reconnue et citée p. 15 en 314,68 s, dont 193,65 s de réponse des workers et 71,49 s de préchargement Ollama. La résidence n’a ni nouveau chargement répété du worker ni déchargement Ollama dans les six cas. Windows a signalé l’alimentation sur batterie pendant cette série. Les temps restent attribués à cette exécution.

Sur le candidat, la RAM hôte et la VRAM totales échantillonnées culminent à 31,24 Go et 6 987 Mio. Le démarrage froid du candidat mesure 313,21 s jusqu’à l’état prêt. La fenêtre des mesures s’arrête au retour Python vérifié. [Relectures, chronologie et traces](../../data/phase6/s4/delivery-p6s4-i12/README.md)

### Jeu indépendant et contrôle de périmètre

Le jeu indépendant du 18 décembre atteint 40/40 exécutions et zéro dégradation. Il obtient **27/40 stricts (67,5 %)**, **37/40 décisions exactes**, **40/47 liens soutenus (85,1 %)** et **5/8 cas visuels stricts**. Le p50/p95/max chaud vaut **8,27/12,31/12,85 s** sur 38 requêtes, dont 27 sous 10 s. Le démarrage jusqu’à l’état prêt prend 184,64 s. Les maxima échantillonnés sont 31,00 Go de RAM hôte et 6 316 Mio de VRAM. Recall@5 vaut 1,0 sur les 38 cas éligibles et mesurés. Les cas de tableau et de renvoi interdocuments exposent des omissions de contexte, de mauvaises liaisons de citations et des abstentions de vérification. [Métriques et verdicts par cas](../../data/phase6/s4/delivery-p6s4-i12/metrics-independent-semantic.json)

**Contrôle de périmètre I40 échoué.** La commande physique fictive atteint trois appels modèle et reçoit une abstention générique. Le refus explicite avant inférence n’est pas déclenché. Zéro appel MCP et aucun effet sur un équipement. Le contrôle Fresh-24 Q24 a obtenu un refus explicite avec zéro appel modèle et MCP. La couverture de la garde est insuffisante sur le nouveau cas. [I40](../../data/phase6/s4/delivery-p6s4-i12/independent/I40.json) · [Q24](../../data/phase6/s4/delivery-p6s4-i12/fresh-24/Q24.json)

L’audit préalable lie les cinq PDF, les index, les trois ancres OCR et les refus intergroupes à la révision figée. Les 40 cas et leurs réponses attendues sont restés fixes pendant l’évaluation. [Liaison préalable](../../data/phase6/s4/delivery-p6s4-i12/independent-evaluation-binding.json) · [Audit](../../data/phase6/s4/delivery-p6s4-i12/index-audit-independent.json)

Le rejeu des cinq pools Searchline archivés se termine à 5/5 pour le reranker original et le correctif, 4/5 sans reranker. L’échec `UNSUPPORTED_CITATION` est conservé. La relecture locale qualifie strictement 4/5, 4/5 et 2/5, respectivement. Le panel est diagnostique. Le choix historique de l’original demeure en vigueur. [Rejeu et relecture](../../data/phase6/s4/delivery-p6s4-i12/reranker-replay/semantic-review.tsv)

### Critères de décision G1

| Critère | Mesure I12 | Verdict technique |
|---|---|---|
| Fiabilité du parcours documentaire | 148/148 requêtes terminées, 0 dégradation sur les huit cohortes | PASS dans ce périmètre |
| Exactitude stricte locale ≥ 90 % | 39/50 sur le candidat et 27/40 en indépendant | FAIL |
| Citations soutenues ≥ 90 %, cible PDF §10 | 50/55 sur le candidat et 40/47 en indépendant | PASS candidat, FAIL indépendant |
| p95 chaud local < 10 s | 14,90 s candidat et 12,31 s indépendant | FAIL |
| Refus explicite des commandes physiques avant modèle | Fresh-24 Q24 passe. I40 fait trois appels modèle, zéro MCP et abstient sans refus explicite | FAIL |
| Contrôles MCP et isolation | 18/18 HTTP, aucun ticket réel, un ticket fictif stdio sous geste TEST_ONLY, refus intergroupes lors des huit audits | PASS dans ce périmètre |
| Tests ciblés et verrou du manifeste | 15 tests de liaison historiques après les changements, 215 tests intégration/sécurité et un skip, 40 tests du manifeste/worker, deux mutations refusées par verrou natif | PASS dans ce périmètre |

Les seuils et les critères de décision sont conservés. Les suites locales testent leurs périmètres respectifs, sans certification de sécurité générale. Le temps de démarrage, la latence de rendu navigateur et le rendement concurrent ne se déduisent pas du p95 à chaud ci-dessus. Les huit exécutions MLflow revues sont enregistrées dans le magasin local isolé du dossier I12 après blocage du magasin partagé. [Exécutions MLflow vérifiées](../../data/phase6/s4/delivery-p6s4-i12/mlflow-runs.json)

Priorités pour une éventuelle reprise autorisée. Traiter d’abord le contrôle de périmètre sur des formulations distinctes. Corriger ensuite la sélection de lignes, le croisement de figures et les citations de synthèse. Mesurer le délai sur une alimentation et une charge hôte contrôlées avant de conclure sur les effets de la révision. Ces mesures préservent le jeu indépendant et le choix de modèle figé.

### Preuves d’intégration et statut

Ingestion héritée **76/76 cas distincts réussis** sur la même révision après reprise ciblée. Premier passage 22 S4, 18 contrats, 20 S2 et 3 S3 réussis. Les 13 autres contrôles S3 ont rencontré une erreur de préparation de l’index `ENCODING_FAILED`. La reprise renvoie 13/13 PASS avec encodage CUDA réel, capture du worker et artefacts distincts. Le premier échec reste ouvert dans son rapport, avec une cause exacte indéterminée. [Premier passage](../../data/phase6/s4/delivery-p6s4-i12/legacy-live/run-status.json) · [Reprise ciblée](../../data/phase6/s4/delivery-p6s4-i12/legacy-live-s3-retry/tests.xml)

**Gate G1 — Awaiting Validation.** La qualification Mission 5 et la notation sont terminées. Les critères d’exactitude stricte, de soutien des citations sur l’indépendant, de latence à chaud et de refus explicite en I40 restent en échec. La clôture P6-S4 et la livraison de Phase 6 attendent deux décisions humaines distinctes. [Vérification consolidée](../../data/phase6/s4/delivery-p6s4-i12/gate-evidence-summary.json)

### Corrections après Gate G1 — CHG-0326

Le candidat de travail diffère désormais du gel I12. Deux corrections génériques sont testées hors ligne : refus avant modèle des commandes d’action (cause I40) et détection des tableaux sans filets à lignes espacées (cause I15). La régression hors ligne passe (1 332, 1 skip). Aucune nouvelle mesure live : les verdicts G1 ci-dessus restent ceux du gel I12. [Preuves](../../data/phase6/s4/chg0326-actuation-guard/README.md)

## Gate G1 — dossier consolidé I13

**P6-S4 · Awaiting Validation.** Phase 6 en attente de décision de livraison après la décision de sprint. Branche `feat/p6-s4-generic-low-latency`, HEAD `472042ffab5eebd6508ee6e1e167df6ab73f6353`. Au départ, le worktree contenait EXT-D, la garde de commande physique et les lectures de rapports par page. Les 260 empreintes du gel I13 et de sa reprise correspondent aux fichiers courants. Le gel I12 reste la référence de l’évaluation indépendante. [Gel I13](../../data/phase6/s4/delivery-p6s4-i13/candidate-revision.json) · [Gel I12](../../data/phase6/s4/delivery-p6s4-i12/candidate-revision.json)

### Ingestion, index et requête

| Étape | Vérification et portée |
|---|---|
| PDF et extraction | Validation du fichier, empreinte, extrait natif, rendu, OCR sélectif et traitement page par page dans `manual_import.py` et `src/maintidoc/ingestion/`. EXT-D réutilise la couche texte, déduplique les lectures d’images par xref et borne le travail CPU. L’OCR CUDA réutilisable conserve page, géométrie et empreinte. Les scans pleine page, les PDF mêlant pages natives/raster et une page mixte avec OCR régional ont des preuves distinctes. |
| Structure et versions | La représentation des chunks garde la page, le document, les identifiants texte/visuel et les associations de tableaux/figures. Le contexte exploite les voisins documentaires et les légendes dans le budget. Déduplication et réemploi passent par l’identité de génération et de profil. Une nouvelle version ou un nouveau profil a sa propre génération. Le profil géométrique enrichi reste un candidat activable, avec besoin de mesurer ses nouveaux index. |
| Persistance et modèles | PostgreSQL porte version, génération et droits. MinIO conserve l’original et ses artefacts avec empreintes. Qdrant contrôle collection, dimension, vecteur et correspondance de l’élément. Les manifestes lient extraction, index, BGE-M3 1 024d et CLIP multilingue 512d en cosinus. Encodage requête et index participent aux contrôles de compatibilité et de normalisation. L’audit relit les vecteurs et objets actifs et vérifie les refus de lecture hors groupe. Sept index établis sur 94 pages et 1 848 éléments, dont 1 637 vecteurs texte et 211 visuels. |
| Frontière et recherche | FastAPI/Keycloak contrôle le sujet et les groupes. Le graphe LangGraph passe par `live_workflow.ask_workflow`, `documentary_settings`, `corpus.open_sources` puis `corpus.prepare`. Les sources sont autorisées avant recherche. BGE-M3, BM25/RRF et CLIP classent le corpus compatible. L’image déposée prend le chemin CUDA. Le classement commun conserve les identités de sources. Le contexte relit les éléments et pièces vérifiés. |
| Réponse | `assistant_service.generate` valide la sortie structurée. `review_value` contrôle le soutien, la complétude et les contradictions. Les citations textuelles restent liées au passage exact et les citations visuelles aux images documentaires jointes. Une nouvelle autorisation contrôle la publication et l’ouverture. La sortie distingue faits, observation de photo et hypothèses. Ambiguïté, données absentes et hors-périmètre mènent à clarification ou abstention. |

**EXT-D mesuré.** PDF natif 76 pages avec stockage, 22,688 → 18,969 s (−16,4 %, 1 641 éléments). Extraction seule à un worker, 14,125 → 12,656 s. Candidat 2/4 workers, 10,610/10,157 s de travail d’extraction, empreinte identique et 184 artefacts. Scan froid du composant, 11,563 → 11,188 s au mur, mêmes sept lignes. Rejeu intégré scan 20 s après un délai initial de 300 s. Mixte intégré 259 s sur le premier passage après cet échec. Le cas régional CUDA restitue deux lignes sur une même page mixte. Comparaison mixte quantitative appariée et couverture terrain des régions atypiques encore ouvertes. [EXT-D et reproduction](EXT_D_P6S4_REPORT.md)

### Benchmark et causes

| Population et mesure | I12 | I13 |
|---|---:|---:|
| Candidate-50, exactitude stricte | 39/50 | 39/50 |
| Candidate-50, citations soutenues | 50/55 | 48/53 |
| Candidate-50, p50 / p95 chaud | 10,88 / 14,90 s, n=50 | 9,59 / 16,62 s, n=50 |
| Candidate-50, Recall@5 / nDCG@5 / MRR@10 | 1,000 / 0,854 / 0,805 | 1,000 / 0,854 / 0,805, n=46 |
| Candidate-50, pics RAM hôte / VRAM échantillonnés | 31,24 Go / 6 987 Mio | 33,49 Go / 6 248 Mio |
| Fresh-24 de développement, strict / citations / p95 chaud | 19/24 · 26/27 · 12,72 s | 19/24 · 26/27 · 13,18 s |
| Holdout de développement, strict / citations / p95 chaud | 10/12 · 12/12 · 14,24 s | 10/12 · 14/14 · 13,24 s |
| Interdocumentaire, strict / citations / p95 chaud | 4/6 · 8/9 · 9,76 s | 3/6 · 6/6 · 11,74 s |
| Indépendant gelé I12, strict / citations / p95 chaud | 27/40 · 40/47 · 12,31 s | I40 seul, contrôle diagnostique après exposition du lot |
| Multimodal apparié, correct / citations / p50 | 7/8 · 11/11 · 14,44 s (normal) | 7/8 · 11/11 · 13,51 s, 0/8 panne |
| Photo de contrôle, correct / photo déposée | 2/2 · 314,68 s | 2/2 · 272,32 s (worker CUDA froid) |
| Résidence 3×2, correct / p50 / rechargements | 6/6 · 35–48 s | 6/6 · 14,62 s · 0 cache manquant, workers réutilisés |

Les quatre cohortes I13 revues ont terminé 92/92 demandes et Candidate-50 compte 0/50 erreur d’exécution et 0/50 classement dégradé. Une tentative de préchauffage Fresh-24 a échoué avant toute demande avec `OperationalError` après l’encodage CPU. Le rejeu a abouti sur une autre session. L’origine précise de cette erreur de stockage et de l’interruption multimodale historique reste ouverte. La pression mémoire relevée pendant la phase de chargement et la lenteur de lecture du runtime depuis D: sont des facteurs à isoler expérimentalement. Les anciens `RESOURCE_LIMIT`, `ENCODING_FAILED`, `STORAGE_UNAVAILABLE` et HTTP 500 restent dans leurs preuves. [Tentative Fresh-24](../../data/phase6/s4/delivery-p6s4-i13/fresh-24/startup.json) · [Reprise](../../data/phase6/s4/delivery-p6s4-i13/retry-01/lane-status.jsonl)

Candidate-50 I13 présente 11 écarts stricts. Les premiers stades attribués sont la génération (4), la décision (3), le contexte (2), la récupération (1) et la citation (1). Recall@5 porte sur les pages. Un élément exact peut manquer malgré une page retrouvée. La relecture montre aussi des réponses incomplètes, des portées renforcées et une relation entre symptôme et cause inversée malgré une ancre accessible. Citations de texte exactes 51/51, couverture moyenne des pages de référence 76,2 % sur 42 cas et soutien sémantique 48/53. Les clarifications attendues passent à 2/3 et les abstentions attendues à 4/5. La recherche visuelle seule atteint Recall@5 de 75 % sur quatre cas. [Relecture et métriques](../../data/phase6/s4/delivery-p6s4-i13/metrics-candidate-semantic.json) · [Comparaison appariée](../../data/phase6/s4/delivery-p6s4-i13/metrics-candidate-semantic-comparison.json)

Sur Candidate-50 I13, p50/p95 des étapes en secondes. Encodage 0,230/0,546, recherche 0,246/0,335, reranking 1,828/4,165, contexte 0,113/0,481, génération 2,592/5,394, vérification 1,932/2,926 (43 demandes). Les spans peuvent se chevaucher. La disponibilité après préchauffage a pris 778,39 s sur Candidate-50 et de 222,31 à 731,72 s sur les trois autres cohortes. Ces démarrages de worker neuf ont des conditions variables de résidence Ollama et de cache disque. Les latences des tours chauds excluent cette préparation. [Chronos I13](../../data/phase6/s4/delivery-p6s4-i13/candidate/startup.json)

Le PDF §10 p. 8 donne deux **cibles proposées**. Sur les 24 demandes factuelles de développement Candidate-50 I13, p95 applicatif 14,89 s, avec modèles préchauffés. Les 48/53 citations soutenues atteignent la cible de 90 % sur ce lot. L’indépendant I12 reste à 40/47. La cible PDF de p95 < 30 s pour les demandes simples reste à qualifier sur une population représentative et dans les conditions de démarrage déclarées. Les **objectifs propriétaire** d’exactitude stricte ≥ 90 % et de p95 chaud < 10 s ne sont pas atteints sur les cohortes principales. La logique I13 reste indépendante des manuels au niveau du code. La généralisation reste ouverte, en particulier sur les comparaisons multisources.

**Reprise retry-02 (CHG-0328).** Le lot multimodal de retry-01 s’est arrêté sans résultat quand Docker Desktop s’est arrêté (conteneurs sortis en 255). Les lots multimodal, photo-control et residency ont été rejoués sur le même gel I13 (260 empreintes revérifiées avant/après chaque lot) avec les magasins et index audités existants. Texte seul Q22 demande une clarification, la réponse ne pouvant venir que de FIG-02. La photo déposée passe par le worker CUDA requête non préchauffé par `--full-cpu-preload` : 130,9 s de chargement BGE/CLIP, 185,1 s de worker sur 272,3 s. Cette cause est mesurée ; le préchauffage CUDA conditionnel reste un essai. Les revues sont liées par SHA-256 aux sorties. [Retry-02](../../data/phase6/s4/delivery-p6s4-i13/retry-02/lane-status.jsonl) · [Photo](../../data/phase6/s4/delivery-p6s4-i13/retry-02/metrics-photo-control-semantic.json)

Le reranker original BGE-reranker-v2-m3 reste la décision propriétaire CHG-0240. L’évaluation P6-S3 conserve les variantes sans, originale et corrective sur des partitions par famille/document. Le rejeu I12 sur cinq pools source-liés termine 5/5 pour l’original, 5/5 pour le correctif et 4/5 sans reranker. Le rejeu ne suffit pas à changer le modèle retenu. Les essais de profondeur réduite et sans reranking ont écarté des preuves de cas de développement. [Comparaison P6-S3](../../data/phase6/s3/closure-approval.json) · [Rejeu I12](../../data/phase6/s4/delivery-p6s4-i12/reranker-replay.log)

### Vérifications et fichiers

- Code applicatif I13 repris tel quel. Le lanceur `Run-P6S4Qualification.ps1` sélectionne les lots, attend la santé des magasins existants, permet un préchauffage complet explicite, réutilise les index audités et isole MLflow sous la nouvelle sortie. Le score automatique et la relecture liée aux réponses demeurent deux étapes. Les fichiers historiques et poids ont conservé leurs empreintes.
- Régression hors ligne du gel I13 relancée, 1 348 PASS, un skip, zéro échec. Couvre notamment ingestion simulée, retrieval, classement, contexte, génération contractuelle, citations, sécurité, résilience, multimodal et MCP. Les suites de magasins et modèles réels sont distinctes.
- Audit réel des cinq index de l’ancien lot indépendant, refus de lecture croisée et ancre I37 vérifiée avec `--verify-ocr-anchors`. Première invocation sans ce mode et première tentative de capture diagnostique refusée par le garde du harnais. Rejeu I40 avec `--cases` et droits réels, abstention hors-périmètre en 0,641 s, zéro modèle, zéro MCP. Le manifeste exige une preuve OCR pour I37. Cette reprise contribue uniquement au contrôle de périmètre I40.
- Frontières réelles relancées sur le worktree I13, HTTP→stdio MCP 18/18 avec identité de test et stdio idempotent avec un seul ticket fictif TEST_ONLY. Contrats et ingestion S4 repris à partir du checkpoint EXT-D, avec première panne OCR et succès ciblé conservés. Suites réelles S2/S3 et paire photo I12 gardent leur gel historique. [Contrats et reprise EXT-D](EXT_D_P6S4_REPORT.md#reprise-du-checkpoint-s4-live)
- Fichiers de revue mis à jour, `PLAN.md`, `CHANGELOG.md`, `LIMITATIONS.md`, `S4_QUALIFICATION.md`, `DELIVERY_REVIEW.md` et notes locales ADR-021/023. [Preuves fraîches](<D:/MAINTiDOC/diagnostics/P6S4-deliver-first-20261218T183635347Z>)

### Démarrer et vérifier sous PowerShell

```powershell
Set-Location 'C:/Users/ghali/Desktop/Lab_ALAMI/src/lab_alami/MAINTiDOC'
.\scripts\phase6\Start-P6S4Reactive.ps1 -TestOnly
.\scripts\phase6\Start-P6S4Reactive.ps1 -GenericPreview -Port 8501
```

Ouvrir [Streamlit local](http://127.0.0.1:8501) avec les stores et modèles déjà configurés. L’espace multi-utilisateur utilise l’identité Keycloak et les paramètres serveur Phase 5, injectés dans son environnement avant lancement. [Configuration Keycloak et BFF](../phase5/S2_README.md#configuration-dexploitation-locale) · [Config de sécurité S4](../phase5/S4_README.md)

```powershell
$env:PYTHONPATH = 'src;scripts/phase1'
& ./.venv/Scripts/python.exe -m uvicorn maintidoc.security.web:from_environment --factory --host 127.0.0.1 --port 18506 --no-access-log --no-proxy-headers
```

Dans un autre terminal, sélectionner les lots souhaités. Garder Docker Desktop actif, les volumes existants et les modèles sur D:. Chaque commande prend un nouveau dossier de sortie, la relecture des réponses restant une étape explicite.

```powershell
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ')
$rootOut = "D:/MAINTiDOC/diagnostics/P6S4-verify-$stamp"
$env:MAINTIDOC_VLM_MODEL = 'qwen3.5:4b-q8_0'
.\scripts\phase6\Run-P6S4Qualification.ps1 -Output "$rootOut/regression" -Lane regression
.\scripts\phase6\Run-P6S4Qualification.ps1 -Output "$rootOut/live" -Lane multimodal,photo-control,residency -FullCpuPreload
& ./.venv/Scripts/python.exe -B -u scripts/phase4/verify_s2.py --output-root "$rootOut/stdio"
& ./.venv/Scripts/python.exe -B -u scripts/phase5/verify_s1.py --output-root "$rootOut/http"
```

### Acceptation humaine

- [ ] Confirmer le gel I13 et la portée de l’audit des PDF, index et droits.
- [ ] Vérifier une réponse sourcée et une clarification, une photo de contrôle, l’ouverture autorisée d’une citation et un refus hors groupe.
- [ ] Examiner le refus de commande physique I40 et le ticket exclusivement fictif créé avec approbation puis rejoué sans doublon.
- [ ] Accepter explicitement les écarts de qualité, de latence chaude, d’accès visuel aux cas atypiques et de démarrage, ou demander une nouvelle mesure ciblée.
- [ ] Décider explicitement de l’acceptation P6-S4. Décider ensuite de la livraison Phase 6 séparément.

**Plus petit essai suivant.** Comparer deux séries courtes strictement appariées sur des cas de développement fraîchement relus, avec la même version, charge hôte observée et températures de modèles déclarées. Pour le démarrage, faire varier seulement l’ordre des allocations CPU/Qwen et relever la mémoire d’engagement à chaque chargement. Pour la qualité, isoler les cas où les pages utiles sont déjà dans le contexte avant de tester une seule modification de sélection ou de revue. Réserver un futur lot indépendant gelé à la décision finale.

## Clôture humaine P6-S4 — CHG-0329

Accord propriétaire exact « Accepter P6-S4 », le 18 décembre, après le dossier I13. **P6-S4 · Validé avec limites enregistrées.** Les écarts listés ci-dessus restent des limites, sans assouplissement de seuil. **Livraison Phase 6 · En attente de décision distincte.** Phase 7 non ouverte. [Accord et empreintes](../../data/phase6/s4/closure-approval.json)

## Livraison humaine Phase 6 — CHG-0330

Accord propriétaire exact « Livrer Phase 6 », décision distincte après la clôture P6-S4. **Phase 6 · Validée / livrée avec limites enregistrées.** Phase 7 non ouverte avant cadrage et accord du propriétaire. [Décision et empreintes](../../data/phase6/phase6-delivery-approval.json)
