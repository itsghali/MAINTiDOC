# P5-S6 — Durcissement (issue `#29`) — Guide de synthèse

**Branche :** `feat/p5-s6-hardening` | **Date :** `2026-12-19` | **Statut :** Prêt pour revue humaine (en attente décision Pillow `13.0.0` et confirmation sauvegarde volumes `R-07`)

## Livrables principaux

| Livrable | Chemin | Contenu |
|---|---|---|
| Modèle de menaces, matrices OWASP, registre & arbitrages | `scripts/phase5/THREAT_MODEL.md` | STRIDE, diagramme Mermaid `TB0`–`TB6`, actifs `A-01`–`A-08`, OWASP Web 2025 / LLM 2026 / Agentic, risques classés, §8 acceptations, audit Pillow, ré-estimation GPU P5-S7, matrice `R-04` |
| Rapport scans SAST/SCA/Conteneurs/Secrets/SBOM | `scripts/phase5/S6_SCAN_REPORT.md` | Bandit `1.9.4`, Semgrep `1.190.0` (`--metrics=off`), `pip-audit 2.10.1`, Trivy `0.77.0`, Gitleaks `8.30.1`, `detect-secrets 1.5.0`, CycloneDX `9.0.2` |
| Journal dry-run volumes MinIO (`R-07`) | `data/phase5/s6/r07-minio-dryrun.log` | Inspection en lecture seule de 29 volumes (`0:0 755 /data`), SHA-256 `380cc00a217f5e89362fa3646411169a67fd4780f61c9b277c5eb328ba99316f` |
| Script migration UID MinIO (opt-in) | `scripts/phase5/migrate_minio_volume_uid.ps1` | Dry-run par défaut ; exige `-Execute -BackupConfirmed` |
| Overlay Docker production (opt-in) | `docker/production.override.yaml` | Keycloak `start` + TLS + admin events, Qdrant API key + TLS (**non testé localement**) |
| Essai isolé `photo-control` Pillow `13.0.0` | `data/phase5/s6/pillow13-photo-control/` | 2/2 exact match (`clarify` + `answer`), JPEG stocké identique octet pour octet (`15d660699477...`) |
| Tests S6 & attaques isolées Étape 4 | `tests/test_security_s6_*.py`, `tests/test_actuation_guard.py` | Régression dédiée par risque (`R-01`..`R-10`, `R-02c`), CVEs Pillow, suite adversariale 9 catégories |

## Commandes de vérification hors-ligne

```powershell
$env:PYTHONPATH = 'src'
$live = @('test_s1_ingestion.py','test_s2_honeywell.py','test_s3_honeywell.py',
          'test_s4_contracts.py','test_s4_honeywell.py','test_s4_ocr_control.py','test_s4_qdrant_readiness.py')
$tests = @(Get-ChildItem tests/test_*.py | Where-Object { $_.Name -notin $live } | ForEach-Object { $_.FullName })
.\.venv\Scripts\python.exe -B -X utf8 -m pytest @tests -q -p no:cacheprovider

$suite = Get-Content scripts/phase6/reference-regression-tests.txt
.\.venv\Scripts\python.exe -B -X utf8 -m pytest @suite -q -p no:cacheprovider
```
