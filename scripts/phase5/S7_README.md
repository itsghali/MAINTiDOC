# P5-S7 — Qualification & livraison étendue (**`PAUSED` — différé après Phase 7**)

**Statut :** **`PAUSED` (décision propriétaire du `2026-12-19`, `CHG-0341`)** | **Issue :** `#30` (ouverte, `Paused`) | **Branche :** `feat/p5-s7-qualification` (depuis `main` `b0c77c0`)

> **Décision propriétaire du `2026-12-19` (`CHG-0341`) :** La règle de séquencement `P5-S7 -> extended Phase 5 delivery -> Phase 7 scoping` est modifiée. **Le cadrage de la Phase 7 peut démarrer dès maintenant** (Phase 7 non ouverte par cette décision). **P5-S7 et la livraison étendue Phase 5 sont différés après la Phase 7.** La **requalification live des correctifs P5-S6** (`R-02a`, `R-02b`, `R-04`, `R-08` sur la suite complète 7 lots I13 + `I40`) reste une **limite ouverte enregistrée**.

---

## 1. Travaux réalisés avant mise en pause (conservés localement dans `data/phase5/s7/`)

| Étape | Statut | Preuve / SHA-256 | Résultat |
|---|---|---|---|
| **Ouverture** | FAIT (`CHG-0340`) | `data/phase5/s7/opening-approval.json` (`5196952445f60de9f87dc0c554ab807f565b94ffa493b7541d576dee1b784c55`) | Accord exact : `« J'ouvre P5-S7 »` ; décision `« no paddle in it »` (`paddlepaddle-gpu==2.6.2` hors runtime P6/MAINTiDOC ; `.venv` reste en `pillow==13.0.0`, `streamlit==1.66.1`, `protobuf==7.37.1`). |
| **Étape 1 — Gel de révision** | FAIT | `data/phase5/s7/candidate-revision.json` (`977e660ee6a3445577bdfff36c7fb52daa1fa8a91cbed0d58d7c7bd45b62ed4e`) | **204 fichiers** figés sur `b0c77c0f978c4fdf9ae78e8525ff5a360efb929e`. |
| **Étape 2 (hors ligne)** | FAIT | `data/phase5/s7/security-regression.xml` (`71e25362debdf88872d434e7764e4ad041e73d5291f2ae27962c33728f43f8c9`) | **437 passed, 0 skipped, 0 failed** (`104,87 s`, 24 fichiers sécurité/confidentialité/attaques/actuation/MCP/résilience). |
| **Étape 2 — Incident simulé `S7-INC-01`** | FAIT | `data/phase5/s7/incident-simulation.json` (`25efae626adb861c9d579386e469f675946495703e97856bb3dc9a2110011b61`) | **`PASS`** (procédure P5-S5 sur données fictives : traces HMAC sans brut, export pré-confinement, `403` non-admin, `dry-run` par défaut, effacement, rotation clé/HMAC simulée, refus post-effacement `403` + photo, archive historique intacte, `0` hit canari). |
| **Étape 2 — Intégration réelle HTTP → MCP** | FAIT | `data/phase5/s7/http-mcp/real-20261219T133427408834Z/summary.json` (`1e93126b30a96999b9edcc4ccdAB3971bb0a90be53a88e271ef78c7e3758f927`) | **`18/18 PASS`** (`0` appel modèle, `0` ticket créé, code et tickets inchangés). |
| **Étape 2 — Keycloak 26.8.2 live** | **DIFFÉRÉ / NON ABOUTI** | `data/phase5/s7/keycloak-live/` | Conteneur démarré sainement (`OIDC discovery` + login page), mais le script ad-hoc de scraping de formulaire `verify_s7_keycloak.py` a reçu `HTTP 400` à la soumission HTML avant mise en pause (conteneurs supprimés proprement). |
| **Étape 3 — `is_repaired` (CPU)** | FAIT | Exécution directe | `95` PDFs sous `data/` inspectés : **`0` faux positif** (seul `data/phase1/s1/fixtures/corrupt.pdf` lève `FileDataError`). |
| **Étape 3 — Qualification live P6 (7 lots + `I40`)** | **PAUSÉ / PARTIEL** | `data/phase5/s7/p6-qualification/metrics-candidate.json` (`6e83eb90ba1d46b1f2b0a4ef42672c6bc4ea912bcd717bcd6bc15427DD335C17`) | Seul `candidate` a tourné jusqu'au bout (**47/50 `COMPLETE`**, `Recall@5=1,0`, `nDCG@5=0,850`, `MRR@10=0,800`, `p50=11,97 s`, `p95=18,35 s`). `Q36–Q38` ont échoué sur `STORAGE_UNAVAILABLE` accompagné de `RuntimeError: can't start new thread` (`D:\models` resté joignable, digest `e15635ee…` inchangé). `holdout` a échoué au préchargement (`WinError 1455`, `commit_limit`, `available_commit_bytes=10,68 Go`). Cause identifiée : un processus tiers non-MAINTiDOC (`OCR-Based Information Extraction.../cv_module/tools/evaluate.py`, PID `16356`/`29840`) consommait la mémoire commit de l'hôte (laissé intact). Les lots `fresh-24`, `cross-document`, `multimodal`, `photo-control`, `residency` et `scope-regression` (`I40`) sont **non exécutés** (en pause). |
| **Étape 5 — Obligations responsable & CNDP** | FAIT | [S7_CNDP_CONTROLLER_REVIEW.md](S7_CNDP_CONTROLLER_REVIEW.md) | Revue préparée, **non déposée**, aucune certification juridique prétendue. |
| **Étape 6 — Contrat sécurité/privacy Phase 7** | FAIT | [S7_P7_SECURITY_CONTRACT.md](S7_P7_SECURITY_CONTRACT.md) | Web/Desktop/Mobile, caméra/micro/vidéo/voix/avatar, Telegram, migration MinIO `0:0 → 1000:1000` différée, rafraîchissement images Docker et tests appareils réels. |

---

## 2. Limites ouvertes enregistrées (reportées après Phase 7)

1. **Requalification live des correctifs P5-S6** (`R-02a`, `R-02b`, `R-04`, `R-08` sur la suite complète 7 lots I13 + `I40` + Keycloak live + TLS/profil production) **non clôturée**.
2. **Risques résiduels acceptés en P5-S6 (`THREAT_MODEL.md` §8.1)** toujours actifs : `R-02c`, `filelock==4.2.4`, CVEs images Docker (loopback uniquement), volumes MinIO existants `0:0` via override explicite (`docker/minio-legacy-root.override.yaml`).
3. **Volume `D:` (`exFAT`, `Full Repair Needed` / `Dirty`)** : aucune sauvegarde externe (`scripts/ops/Backup-LocalState.ps1`) ni réparation exécutée.
4. **Conflit `.venv` hors runtime :** `paddlepaddle-gpu==2.6.2` requiert `protobuf<=3.20.2` vs `7.37.1` installé (`no paddle in it`).
5. **TLS / profil production (`docker/production.override.yaml`)** : **`not tested`** localement.
