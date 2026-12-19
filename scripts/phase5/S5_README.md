# P5-S5 — Confidentialité et conformité (Guide & Limites)

**Statut : `Awaiting Validation` (issue `#28`, branche `feat/p5-s5-privacy`).**  
**Ouverture :** Accord propriétaire exact `« J'ouvre P5-S5 »` (`CHG-0334`, `data/phase5/s5/opening-approval.json`).  
**Dossier juridique et gouvernance :** [PRIVACY_COMPLIANCE.md](PRIVACY_COMPLIANCE.md) (*ne constitue pas un avis juridique*).

---

## Comment exécuter les mécanismes P5-S5

### 1. Purge de rétention (mode `dry-run` par défaut)

```powershell
$env:PYTHONPATH = 'src'
# Simulation sans suppression (par défaut) :
.\.venv\Scripts\python.exe -m maintidoc.security.privacy purge `
  --governance-root data/phase5/private/governance-v3 `
  --observability-dir data/observability

# Exécution réelle (supprime uniquement les enregistrements expirés hors preuves/archives) :
.\.venv\Scripts\python.exe -m maintidoc.security.privacy purge `
  --governance-root data/phase5/private/governance-v3 `
  --observability-dir data/observability --execute
```

### 2. Outil DSAR administrateur (export / effacement sur données fictives)

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m maintidoc.security.privacy export `
  --governance-root data/phase5/private/governance-v3 `
  --authority-file data/phase5/private/authority.json `
  --subject fictional_tech_01

.\.venv\Scripts\python.exe -m maintidoc.security.privacy erase `
  --governance-root data/phase5/private/governance-v3 `
  --authority-file data/phase5/private/authority.json `
  --subject fictional_tech_01 --execute
```

Routes HTTP authentifiées (désactivées par défaut sauf si `MAINTIDOC_PRIVACY_ADMIN_SUBJECTS` liste le sujet administrateur doté du rôle `responsable_maintenance`) :
- `POST /api/v1/admin/privacy/purge?execute=false`
- `GET /api/v1/admin/privacy/export/{subject_id}`
- `POST /api/v1/admin/privacy/erase/{subject_id}?execute=true`

### 3. Tests & démonstration P5-S5

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -B -X utf8 -m pytest tests/test_security_s5_privacy.py -v -p no:cacheprovider
.\.venv\Scripts\python.exe -B -X utf8 scripts/phase5/verify_s5.py
```

---

## Ce qui a été prouvé (`TEST_ONLY` / données fictives)

- **Purge sèche vs réelle :** `purge_runtime(..., dry_run=True)` signale les éléments expirés sans rien supprimer ; `dry_run=False` supprime sessions documentaires/checkpoints, sessions web, jobs/quotas/audit, photos et fichiers `traces-*.jsonl` expirés avec `PRAGMA secure_delete=ON` et `PRAGMA wal_checkpoint(TRUNCATE)`.
- **Protection des preuves historiques :** `data/phase*/`, `data/presentation/`, `data/benchmarks/`, `review.json` et `*-approval.json` sont explicitement refusés et préservés par la purge.
- **Cycle DSAR complet :** export JSON complet d'un sujet fictif (sans secrets ni clés Fernet), effacement/pseudonymisation (`actor='erased'` dans `audit`), désactivation de l'autorité + marqueur `erased_subjects`, et refus immédiat (`403 ACCESS_DENIED`) de toute tentative d'accès ultérieure avec le jeton existant.
- **Pseudonymisation des logs/traces :** `pseudonymize_subject` et `Span.subject(...)` appliquent HMAC-SHA256 avec `MAINTIDOC_OBSERVABILITY_HMAC_KEY` ; en mode `off`, zéro fichier de trace n'est écrit et aucun contenu brut (question, image, jeton) n'est journalisé.
- **Démonstration & régressions :** `verify_s5.py` `PASS` ([review.json](../../data/phase5/s5/review.json), SHA-256 `56dbabb0011c27e00acf8ed5c2ba58983adb41f494f746eb3d8dcfcc60d88557`) ; régression locale complète `1 352 PASS, 1 skip, 0 échec` ; suite de référence `692 PASS, 0 skip, 0 échec`.

---

## Limites conservées

- Ce dossier **ne constitue pas un avis juridique** et ne revendique aucune certification RGPD/09-08 ni dépôt CNDP réel.
- Les questions ouvertes (responsable de traitement cible, base légale définitive, nécessité d'AIPD pour la vidéo Phase 7, formalités CNDP F211/F118) restent à confirmer par le propriétaire / l'établissement avant tout usage sur données réelles.
- L'effacement SQLite (`secure_delete=ON` + checkpoint WAL) est logique/applicatif au niveau fichier ; le wear-leveling SSD et les sauvegardes hors ligne déjà copiées restent hors écrasement immédiat.
- Les médias/canaux Phase 7 (caméra, micro, voix, vidéo, avatar, Telegram) sont uniquement cadrés contractuellement ; aucun code client n'est implémenté en P5-S5.
