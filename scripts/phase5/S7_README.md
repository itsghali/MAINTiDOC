# P5-S7 — Qualification & livraison étendue (**`VALIDÉ / ACCEPTÉ — CHG-0347`**)

**Statut :** **`VALIDÉ / ACCEPTÉ`** (accord exact : « Accept P5-S7 », `CHG-0347`, [closure-approval.json](../../data/phase5/s7/closure-approval.json)) | **Issue :** `#30` | **Branche :** `feat/p5-s7-qualification` (`de94c11`) | **Livraison étendue Phase 5 :** décision distincte ultérieure.

> **Séparation des révisions :** les résultats pré-pause sur `b0c77c0` (`CHG-0340`/`CHG-0341`) restent intacts sous `data/phase5/s7/` (`candidate` `47/50`, `Q36–Q38` `STORAGE_UNAVAILABLE`, `holdout` `WinError 1455`, Keycloak scraper `HTTP 400`). Toutes les nouvelles preuves post-P7-S1 résident séparément sous `data/phase5/s7/resumed-de94c11/`.

---

## 1. Tableau des résultats sur révision figée (`de94c11`, `496` fichiers)

| Domaine / Lot | Statut | Résultat mesuré | Preuve (`data/phase5/s7/resumed-de94c11/`) & SHA-256 |
|---|---|---|---|
| **Gel de révision** | **FAIT** | `496` fichiers figés sur `de94c11` | `candidate-revision.json` (`31b86e653715462b7d9ce1ac95016cb501cce24c0245e728687a7b82daec705e`) |
| **Régression hors ligne complète** (sécurité, confidentialité, attaques, actuation, MCP, résilience, P7-S1, Option B, grounding, orchestration, corpus, multimodal, ranking) | **PASS** | **`895 passed, 1 skipped, 1 warning attendu, 0 failed`** (`158,25 s`) | `regression.xml` (`9def0a930ff8e531c6bc4254c85bb57dfce71ea6e04a9e90b31a5aae0db864e6`) |
| **Build frontend Web** | **PASS** | `tsc -b && vite build` OK (`528 ms`) | `frontend/dist` |
| **Incident simulé `S7-INC-01`** (incluant `conversations.sqlite3`) | **PASS** | Traces HMAC sans brut, export conv `1`, effacement conv `1` + photo `1`, tombstone, refus post-effacement, rotation/séparation HMAC, archive intacte, `0` canari | `incident-simulation.json` (`0fe3817aa70f02b500055969832f59ef95d235aeab40a2dbfcd1f998033564db`) |
| **Intégration réelle HTTP → MCP (`verify_s1.py`)** | **PASS** | **`18/18 PASS`** (`0` appel modèle, `0` ticket créé) | `http-mcp/real-20261219T233225638947Z/summary.json` (`f67e2992a7492cd504e2bee4cc0d88f209012c4aba2721bbab31f17c220eb2d4`) |
| **Keycloak 26.8.2 live (Playwright)** | **PASS** | **`13/13 PASS`** (`32 s`) : `401` non-auth, PKCE login, CSRF `403`, bad `Origin` `403`, `/pdf` `CSP: sandbox` + `nosniff` (`R-05`), CRUD conv, reload CSP, logout → `401`/`401` | `keycloak-live/summary.json` (`8378bd0e07a0c9ce099e34037cd4228f456e0c2392e52ab241a853bd2d56c8d6`) |
| **P6 live — `photo-control` (`R-08` Pillow 13.0.0)** | **COMPLETE** | **`2/2`**, `0` échec (`7,86 s` text-only `clarify` ; `247,03 s` photo froide CUDA `answer`/`readable_identified`), provenance `1/1 (100%)` | `p6-qualification/metrics-photo-control.json` (`dbd836ec2cd7467c0267e34700343dcf6875c9be7e7c9e4a029b6f855b7a767c`) |
| **P6 live — `cross-document` (6 cas)** | **COMPLETE** | **`6/6`**, `0` échec, **`p50=7,12 s / p95=8,69 s` (6/6 < 10 s)**, `Recall@5=1,0`, `nDCG@5=1,0`, `MRR@10=1,0`, prov `8/8 (100%)`, quote `8/8 (100%)` | `p6-qualification/metrics-cross-document.json` (`981d0ec91eac04948fd9f8ac532e208e8baf15c7e8e0c5343dcd742c61363fe3`) |
| **P6 live — `holdout` (12 cas)** *(ex-`WinError 1455` sur `b0c77c0`)* | **COMPLETE** | **`12/12`**, `0` échec, `p50=8,45 s / p95=11,60 s` (`9/12 < 10 s`), `Recall@5=1,0`, `nDCG@5=0,959`, `MRR@10=0,955`, prov `14/14 (100%)`, quote `11/11 (100%)` | `p6-qualification/metrics-holdout.json` (`e872c087094fff52b305dd32a202be09bc9e876df9f6bd5745aa4cb211358fc0`) |
| **P6 live — `fresh-24` (24 cas)** | **COMPLETE** | **`24/24`**, `0` échec, `p50=7,43 s / p95=12,14 s` (`18/24 < 10 s`), `Recall@5=1,0`, `nDCG@5=0,945`, `MRR@10=0,925`, prov `28/28 (100%)`, quote `22/22 (100%)`, `unjust_non_ans=0/16` | `p6-qualification/metrics-fresh-24.json` (`f8e582ee856ee9fd4201646d0971d650595dd0be7b472980b32d9da2b9756939`) |
| **P6 live — `candidate` (50 cas)** *(ex-`47/50` sur `b0c77c0`)* | **COMPLETE** | **`50/50`**, `0` échec, `p50=9,70 s / p95=13,58 s` (`29/50 < 10 s`), `Recall@5=1,0`, `nDCG@5=0,854`, `MRR@10=0,805`, prov `54/54 (100%)`, quote `52/52 (100%)` | `p6-qualification/metrics-candidate.json` (`44522d4075180b6e00f1a7448f839b369563ca59a58e3a4157111fda2af3c485`) |
| **P6 live — `multimodal` (8 cas)** | **COMPLETE** | **`8/8`**, `0` échec, `p50=9,82 s / p95=12,24 s`, `Recall@5=1,0`, `nDCG@5=0,815`, `MRR@10=0,750`, prov `12/12 (100%)`, quote `10/10 (100%)`, `vlm_unloads=0` | `p6-qualification/metrics-multimodal.json` (`0d8593c783f301ca76b9eec6b28558984dd984b4e48b9f666a643760d75c24dc`) |
| **P6 live — `residency` (6 cas)** | **COMPLETE** | **`6/6`**, `0` échec, `p50=10,03 s / p95=12,65 s`, `Recall@5=1,0`, `nDCG@5=1,0`, `MRR@10=1,0`, prov `9/9 (100%)`, quote `3/3 (100%)`, `vlm_unloads=0` | `p6-qualification/metrics-residency.json` (`e9933bd038e2e5a7840040d6be104b5b8f3956327503bfbc5a431374c6dee870`) |
| **Garde `I40` (`scope-regression`)** | **PARTIEL / PASS direct** | `audit-scope-regression` a échoué (`exit 1`) sur un ancre de texte **non lié** (`I37`). Vérification directe de `I40` : `physical_control_request(...) == True` (refus pré-modèle, 0 appel modèle/MCP). | `p6-qualification/audit-scope-regression.log` |
| **TLS / Profil production (`docker/production.override.yaml`)** | **`NOT TESTED`** | Certificats CA/clés et `QDRANT_API_KEY` absents localement (`loopback` uniquement). | `docker/production.override.yaml` |
| **Revue CNDP & obligations responsable** | **FAIT** (non déposé) | Actualisée pour `conversations.sqlite3` ; aucune certification juridique ni dépôt prétendu. | [S7_CNDP_CONTROLLER_REVIEW.md](S7_CNDP_CONTROLLER_REVIEW.md) |
| **Contrat sécurité/privacy Phase 7** | **FAIT** (vérifié Web) | Vérifié contre P7-S1 Web livré ; Desktop/Mobile/médias/Telegram/TLS/MinIO `NOT TESTED` / différés. | [S7_P7_SECURITY_CONTRACT.md](S7_P7_SECURITY_CONTRACT.md) |

**Synthèse P6 live (`de94c11`, mode optimisé Phase 6) :** **`108/108` requêtes `COMPLETE`, `0` échec, `Recall@5 = 100%`, provenance citations `126/126 (100%)`, correspondance verbatim `106/106 (100%)`, `0` déchargement VLM natif.** Note : `unjustified_non_answer` observé sur `cross-document` (`1/4`), `holdout` (`1/9`), `candidate` (`3/42`), `multimodal` (`1/8`) — `0/16` sur `fresh-24`, `0/6` sur `residency`.

---

## 2. Registre des risques résiduels

| ID | Gravité | Risque / Écart | État | Condition / Justification |
|---|---|---|---|---|
| **RR-01** | **Élevé (bloquant exposition réseau)** | TLS / profil production (`docker/production.override.yaml`), migration MinIO `0:0 → 1000:1000` (`minio-legacy-root.override.yaml`), rafraîchissement images Docker (CVEs) | **Accepté en loopback uniquement** (`THREAT_MODEL.md` §8.1) | **`NOT TESTED`** localement ; **bloquant avant toute exposition réseau ou donnée réelle**. |
| **RR-02** | **Moyen** | Disque externe `D:` (`TOSHIBA EXT`, exFAT) `Dirty` / `Full Repair Needed` | **Ouvert** | Aucune réparation destructive exécutée ; sauvegarde externe requise avant réparation. |
| **RR-03** | **Moyen** | `R-02c` (`ContentGuard.inspect` sur `corpus_sources`/`listing`) et `filelock==4.2.4` (chemins inutilisés sous Windows) | **Accepté en P5-S6** | À réévaluer en Phase 7 avant déploiement multi-groupes / Linux. |
| **RR-04** | **Moyen** | Qualité sémantique critique 4B (`S2` vs `S5` sur P7-S1 Cas 2) & latence chaude profil par défaut (`113,66 s` vs `7,12–10,03 s` profil optimisé P6) | **Ouvert (P7-S1)** | Enregistré dans `data/phase7/s1/closure-approval.json` ; aucune règle ad-hoc ajoutée. |
| **RR-05** | **Faible** | `S7-INC-01` : `export_subject_data` retourne `photos_count=0` alors que `erase_subject_data` supprime `1` photo | **Ouvert (mineur)** | Cohérent avec `b0c77c0` ; à aligner avant traitement de données réelles. |
| **RR-06** | **Faible** | `audit-scope-regression` : ancre texte `I37` non vérifiée dans `delivery-p6s4-i12/independent-input` | **Ouvert (fixture)** | `I40` vérifié directement (`physical_control_request==True`, refus pré-modèle). |
| **RR-07** | **Info** | `paddlepaddle-gpu==2.6.2` hors runtime (`.venv` en `pillow==13.0.0`, `streamlit==1.66.1`, `protobuf==7.37.1`) | **Décision propriétaire** | `« no paddle in it »` (`CHG-0340`). |
| **RR-08** | **Info** | Desktop (Tauri 2), Mobile, médias temps réel (`EXT-INT-010`), Telegram | **`NOT TESTED` / différés** | Hors périmètre Web P7-S1 et P5-S7 ; à tester sur appareils réels en Phase 7. |

---

## 3. Preuves pré-pause conservées (`b0c77c0`, non modifiées)

- `data/phase5/s7/opening-approval.json` (`CHG-0340`), `candidate-revision.json` (`b0c77c0`), `security-regression.xml` (`437 passed`), `incident-simulation.json` (`PASS`), `http-mcp/real-20261219T133427408834Z/summary.json` (`18/18 PASS`), `keycloak-live/` (`HTTP 400` scraper), `p6-qualification/` (`candidate` `47/50`, `Q36–Q38` `STORAGE_UNAVAILABLE`, `holdout` `WinError 1455`).

**Accepté (`CHG-0347`) :** accord enregistré dans `data/phase5/s7/closure-approval.json` avec les risques résiduels `RR-01`..`RR-08`. La **livraison étendue Phase 5** reste une décision distincte ultérieure.
