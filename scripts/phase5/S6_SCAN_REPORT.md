# P5-S6 — Rapport d'analyse automatisée (SAST, SCA, Conteneurs, Secrets, SBOM) et triage

**Branche :** `feat/p5-s6-hardening` | **Date :** `2026-12-19` | **Portée :** Étape 2 (`SECURITY_EXTENSION.md §P5-S6`)  
**Isolation des outils :** Tous les outils ont été installés hors dépôt sur `C:\Users\ghali\.cache\maintidoc-s6-tools\` (`venv\` et `bin\`), jamais sur `D:` ni dans le dépôt. Aucun code ou secret n'a été téléversé vers un service en ligne (`semgrep --metrics=off` exécuté sur règles locales téléchargées sur `C:`).

---

## 1. Inventaire des outils et versions exactes

| Domaine | Outil | Version | Rôle | Rapport généré (`data/phase5/s6/scans/`) |
|---|---|---|---|---|
| **SAST** | `bandit` | `1.9.4` | Analyse statique AST Python (injections SQL, `subprocess`, XML, expressions, secrets codés) | `bandit.json` |
| **SAST** | `semgrep` | `1.190.0` | Analyse sémantique multi-langages (`python/lang/security`, `dockerfile/security`) avec `--metrics=off` et règles locales | `semgrep.json` |
| **SCA** | `pip-audit` | `2.10.1` | Audit des vulnérabilités connues (OSV/PyPI) sur dépendances verrouillées et `.venv` | `pip-audit-locked.json`, `pip-audit-venv.json` |
| **Conteneurs & IaC** | `trivy` | `0.77.0` | Audit des Dockerfiles (`config`) et des 7 images Docker locales (`image`, sévérités `CRITICAL,HIGH`) | `trivy-config.json`, `trivy-image-*.json` |
| **Secrets (historique Git)** | `gitleaks` | `8.30.1` | Balayage intégral de l'historique Git (150 commits, 5,30 Mo) | `gitleaks-history.json` |
| **Secrets (arbre courant)** | `detect-secrets` | `1.5.0` | Détection d'entropie/mots-clés dans les sources suivies (`src/`, `scripts/`, `docker/`, `.env.example`) | `detect-secrets.json` |
| **SBOM** | `cyclonedx-py` (`cyclonedx-bom`) | `9.0.2` | Génération du nomenclateur logiciel CycloneDX JSON pour dépendances verrouillées et `.venv` | `sbom-locked.cdx.json`, `sbom-venv.cdx.json` |

---

## 2. Synthèse et triage complet des résultats

### 2.1 Secrets (historique Git + espace de travail)

- **`gitleaks` (`150` commits, `5,30 Mo`, `2` alertes) :**
  1. `tests/test_security_s5_privacy.py:383` (`canary_secret = 'CANARY_RAW_OI...'`) → **Faux positif** (`TEST_ONLY` canari synthétique de test P5-S5).
  2. `CHANGELOG.md:2903` (`authentification HTTP, VLM/MCP/...`) → **Faux positif** (texte documentaire en français).
- **`detect-secrets` (arbre courant) :**
  - `docker/s1/.env.template:1,3` (`replace-with-a-random-local-secret`) → **Faux positif** (modèle de configuration).
  - `scripts/phase5/verify_s5.py:88` (`'fictional-secret'`) → **Faux positif** (secret fictif de test local).
  - Empreintes SHA-256 hexadécimales dans `catalogue.py`, `generation_policy.py`, `presentation_data.py`, `scripts/project_sync/*.json`, `scripts/phase6/*.py` → **Faux positifs** (empreintes publiques de PDF/prompts/commits, aucun secret).
- **Verdict Secrets :** **0 secret réel** dans l'historique Git et dans les fichiers suivis. Aucune réécriture d'historique nécessaire.

### 2.2 SAST — Bandit (`1.9.4`) & Semgrep (`1.190.0`, `--metrics=off`)

- **Bandit (`709` alertes totales sur `src/maintidoc`, `scripts/`, `streamlit_app.py` : `0 HIGH`, `59 MEDIUM`, `650 LOW`) :**
  - `B608` SQL string formatting (`src/maintidoc/maintenance/catalogue.py:77,113,118`, `creation.py:82`, `assistant/sessions.py:303`, `security/privacy.py:434`, `scripts/phase5/verify_s3_runtime.py:31`) → **Faux positif** (noms de tables/colonnes provenant exclusivement de tuples littéraux codés en dur ; toutes les valeurs utilisent des paramètres `?`).
  - `B615` `from_pretrained` / `snapshot_download` sans `revision=` (`src/maintidoc/assistant/worker.py:226,230`, `indexing/worker.py:49,50`, `scripts/benchmarks/...`) → **Faux positif** dans les workers applicatifs (`local_files_only=True` + `HF_HUB_OFFLINE=1` + `validate_model_path`) ; **Non atteignable** dans les scripts de benchmark hors runtime.
  - `B310` `urllib.request.urlopen` (`scripts/phase1/assistant_service.py:486`, `scripts/benchmarks/...`) → **Faux positif / Atténué** (`assistant_service.py:472` appelle `outbound.url()` avant requête et utilise `LOCAL_HTTP` lorsque `MAINTIDOC_NETWORK_PROFILE` est actif ; durcissement de l'activation par défaut couvert par `R-04`).
  - `B314` / `B405` `xml.etree.ElementTree.parse` (`scripts/phase1/{demo_s4_honeywell,recheck_s4_regressions,run_s4_validation}.py`) → **Non atteignable** (scripts offline lisant uniquement des rapports JUnit locaux générés par pytest).
  - `B404` / `B603` / `B607` `subprocess` (`ingestion/service.py:118`, `indexing/encoder.py:20`, `assistant_service.py:226,521`, `manual_processing.py:95`, `scripts/phase5/*`) → **Faux positif** (listes d'arguments fixes sans `shell=True`, environnement filtré par `worker_environment`, chemins validés par `RuntimeSettings.validate_model_path`).
  - `B311` `random.random()` (`src/maintidoc/observability.py:476`) → **Faux positif** (taux d'échantillonnage télémétrique non cryptographique ; tous les secrets/jetons utilisent `secrets` et `hmac`).
  - `B101` `assert` / `B110` `try/except/pass` (`650 LOW`) → Dans `src/maintidoc/security/web.py:42` (`periodic purge` silencieuse), traité sous **`R-10`** ; ailleurs dans `scripts/` et `benchmarks/`, **Non atteignable / Faux positif**.

- **Semgrep (`35` alertes sur `129` fichiers, `101` règles) :**
  - `dockerfile.security.missing-user` (`5` alertes : `docker/{doctr,easyocr,ppocrv6,ppocrv6_gpu,tesseract}/Dockerfile`) → **Exploitable ici (défense en profondeur, `R-07`)** (les images OCR tournent en `root`).
  - `python.lang.security.audit.regex_dos` (`src/maintidoc/security/content.py:6`, regex `PHONE`) → **Exploitable ici / Faible (`R-02b`)** (bien que `\d` et `[\s().-]` soient disjoints, simplifier et borner la regex avec `+212` Maroc supprime l'alerte ReDoS).
  - `dynamic-urllib-use-detected` (`assistant_service.py:486`), `use-defused-xml` (`scripts/phase1/*`), `formatted-sql-query` (`creation.py:82`), `dangerous-subprocess-use-*` (`scripts/*`, `encoder.py`, `ingestion/service.py`) → **Faux positifs / Non atteignables** (mêmes motifs que Bandit ci-dessus).

### 2.3 SCA — `pip-audit` (`2.10.1`) & SBOM CycloneDX (`9.0.2`)

Note : `venv-freeze.txt` contient `134` paquets dont `paddlepaddle-gpu==2.6.2` (index externe Paddle) et `maintidoc` (éditable local), exclus de la requête OSV/PyPI (`132` paquets audités dans `pip-audit-venv.json` ; `104` paquets résolus pour `reference-regression-requirements.txt` dans `pip-audit-locked.json`). Aucune mise à jour aveugle appliquée.

| Paquet & Version | CVEs détectées | Correctif amont | Triage & Justification |
|---|---|---|---|
| `pillow==12.3.0` | `42` CVEs (ex. `CVE-2026-112899` TIFF, `CVE-2026-112900` EPS, `CVE-2026-112891` GIF, `CVE-2026-112391` PDF, `CVE-2026-96638` BMP, `GHSA-78g4-xqwv-q3g8` JPEG2000, `CVE-2026-112399` APNG, `CVE-2026-112892` MSP) | `13.0.0` | **Exploitable ici sur `Photos.put` (`R-08`)** car `documents.py:49` ouvre `Image.open(io.BytesIO(raw))` sans `formats=('JPEG','PNG','WEBP')`, exposant les décodeurs vulnérables (TIFF/EPS/GIF/BMP/JP2/MSP) aux utilisateurs authentifiés ; bloqué immédiatement par `formats=('JPEG','PNG','WEBP')` + `DecompressionBombWarning` en erreur sans mise à niveau majeure aveugle vers Pillow 13. |
| `filelock==4.2.4` | `30` CVEs (ex. `CVE-2026-144352`, `CVE-2026-144404`, etc.) | `4.3.0` | **Non atteignable ici** : toutes les CVE concernent `ReadWriteLock`, `SoftReadWriteLock`, `StrictSoftFileLock`, `SoftFileLock`, `AsyncReadWriteLock` ou des répertoires POSIX partagés. Le code utilise uniquement `FileLock` (`WindowsFileLock` via `msvcrt.locking`) dans des répertoires privés de confiance. (Montée mineure `4.2.4 -> 4.3.0+` optionnelle et sans rupture à discuter). |
| `orjson==3.13.0` | `4` CVEs (`PYSEC-2026-4403`..`4406`) | Aucun (`[]`) | **Non atteignable ici** : non importé directement ; `api.py` utilise `JSONResponse` et `json` standard ; aucun `memoryview` non fiable passé à `orjson.loads`. |
| `protobuf==3.20.2` (`.venv` seulement) | `4` CVEs (`PYSEC-2026-1805`, `1806`) | `4.25.8+` / `5.29.6+` | **Non atteignable ici** : absent de `reference-regression-requirements.txt`, uniquement requis par `paddlepaddle-gpu==2.6.2` dans `.venv` ; `ParseDict` non exposé à des entrées externes. Une mise à jour aveugle casserait `paddlepaddle-gpu`. |

### 2.4 Conteneurs & Configuration Docker — Trivy (`0.77.0`)

- **Configuration `docker/` (`trivy-config.json`) :**
  - `DS-0002` (`HIGH`) sur les 5 Dockerfiles OCR (`doctr`, `easyocr`, `ppocrv6`, `ppocrv6_gpu`, `tesseract`) : exécution en `root` → **Exploitable ici (`R-07`, défense en profondeur)**.
  - `DS-0026` (`LOW`) sur les 6 Dockerfiles : absence de `HEALTHCHECK` → **Exploitable ici / Faible (`R-07`)**.
  - Observation manuelle confirmée (`compose.yaml`, `s4.yaml`) : `user: "0:0"` sur `minio` annule `USER 1000:1000` de `Dockerfile.minio` → **`R-07`**.
- **Images locales (`trivy-image-*.json`, `CRITICAL,HIGH`) :**
  - `maintidoc-minio:s1-20251015` : `7 CRITICAL`, `90 HIGH` (dont `CVE-2026-33322`, `CVE-2026-33419` MinIO, `stdlib v1.24.8`, `grpc v1.72.0`).
  - `postgres:18-alpine` : `2 CRITICAL`, `71 HIGH` (`stdlib v1.24.6`, `brotli-libs`, `krb5-libs`, `openssl`).
  - `qdrant/qdrant:v1.20.0` : `0 CRITICAL`, `95 HIGH` (`openssl`, `apt`, `undici` doc/UI embarquée).
  - `quay.io/keycloak/keycloak:26.8.2` : `1 CRITICAL` (`CVE-2026-114938` openjdk), `14 HIGH`.
  - `maintidoc-ocr:ppocrv6` (`7 CRITICAL, 182 HIGH`), `ppocrv6-gpu` (`7 CRITICAL, 62 HIGH`), `tesseract` (`5 CRITICAL, 42 HIGH`) : majoritairement `pillow==11.1.0`, `imgaug`, `libxml2`, `certifi`, `setuptools`, `apt`.
  - **Triage global images :** **Non atteignables depuis l'extérieur sous le profil loopback P5-S4 actuel (`127.0.0.1`)**, car aucun port conteneur n'est exposé sur le réseau et seules des requêtes applicatives authentifiées/locales atteignent MinIO/Postgres/Qdrant/Keycloak. En revanche, pour une future mise en production (Phase 7), le rafraîchissement de l'image MinIO (ou migration hors MinIO communautaire archivé), Keycloak et la reconstruction des images OCR avec `pillow>=13` / `USER` non-root seront requis.
