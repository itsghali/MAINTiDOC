# P5-S6 — Modèle de menaces, matrices OWASP et registre des risques

**Sprint :** `P5-S6` (issue `#29`, branche `feat/p5-s6-hardening`)  
**Ouverture :** `data/phase5/s6/opening-approval.json` (`CHG-0337`, accord exact corrigé ouvertement le `2026-12-19` en « J'ouvre P5-S6 »).  
**Périmètre de référence :** [SECURITY_EXTENSION.md §P5-S6](SECURITY_EXTENSION.md#p5-s6--durcissement-29).  
**Date d'analyse & consultation OWASP :** `2026-12-19` (complémentaire aux références consultées le `2026-12-08`).

---

## 1. Références OWASP consultées (`2026-12-19`)

| Référentiel | Édition / Date officielle | Source consultée (`2026-12-19`) |
|---|---|---|
| **OWASP Top 10:2025** (Web) | RC1 nov. 2025 / édition 2025 (`A01:2025`–`A10:2025`) | https://top10.owasp.org/ |
| **OWASP Top 10 for LLM Applications 2026** | Publiée le `2026-08-03`, présentée le `2026-09-01` (`LLM01:2026`–`LLM10:2026`) | https://genai.owasp.org/llm-top-10/ ; https://genai.owasp.org/2026/09/01/owasp-genai-security-project-unveils-2026-top-10-for-llm-applications-new-agent-control-standard-and-sponsors-as-community-tops-30000-members/ |
| **OWASP Top 10 for Agentic Applications** | Publiée le `2025-12-09` (`ASI01`–`ASI10`) | https://genai.owasp.org/2025/12/09/owasp-genai-security-project-releases-top-10-risks-and-mitigations-for-agentic-ai-security/ |

---

## 2. Frontières de confiance et inventaire des actifs

### 2.1 Diagramme des frontières de confiance (Mermaid)

```mermaid
flowchart LR
    subgraph TB0["TB0 — Navigateur et utilisateur non fiable"]
        U["Utilisateur / Admin DSAR"]
        BR["Navigateur Web (web.html / web.js)"]
        STUI["Navigateur Streamlit local-owner"]
    end

    subgraph TB1["TB1 — Frontière Web authentifiée FastAPI/BFF"]
        HTTP["GovernedHTTP (http.py)"]
        API["FastAPI BFF (api.py) + Routes Admin Privacy P5-S5"]
        OIDC["WebSessions / OIDC PKCE (oidc.py)"]
        AUTH["Authenticator JWKS + authority.json (identity.py)"]
        GOV["Governance Quotas/Audit + ContentGuard (governance.py, content.py)"]
        JOBS["Jobs File Chiffrée (jobs.py)"]
        DOCS["Documentary / Photos ScopedApp (documents.py)"]
    end

    subgraph TB2["TB2 — Démonstration locale propriétaire Streamlit"]
        ST["streamlit_app.py + assistant_ui.py + maintenance_ui.py"]
        IMP["manual_import.py / image_import.py"]
    end

    subgraph TB3["TB3 — Fournisseur d'identité Keycloak"]
        KC["Keycloak 26.x (127.0.0.1:18507, realm.json)"]
    end

    subgraph TB4["TB4 — Orchestration LangGraph et garde documentaire"]
        LG["LangGraph StateGraph (orchestration.py, live_workflow.py)"]
        SESS["SessionStore + ProtectedSaver Fernet (sessions.py, storage.py)"]
        GRD["grounding.py + reference_guard.py + corpus.py"]
        WF["WorkflowService / CreationService (workflow.py, creation.py)"]
    end

    subgraph TB5["TB5 — Workers isolés, modèles et inférence"]
        CUDA["Worker CUDA BGE-M3/CLIP/Reranker (assistant/worker.py)"]
        CPUW["Worker CPU (assistant/cpu_worker.py)"]
        OCRW["Worker Ingestion PDF/docTR (ingestion/worker.py)"]
        OLL["Ollama Loopback (127.0.0.1:11435, qwen3.5:4b-q8_0)"]
        DOCK["Images OCR Docker (doctr/easyocr/ppocr/tesseract)"]
    end

    subgraph TB6["TB6 — Magasins de données et MCP"]
        PG["PostgreSQL (s1_documents, s1_elements, s2_active_indexes, s3_document_policy)"]
        QD["Qdrant (maintidoc_text_chunks, maintidoc_visual_assets)"]
        MIN["MinIO (PDF sources, pages, figures)"]
        SQLITE["SQLite Privés (web.sqlite3, governance.sqlite3, photos.sqlite3, sessions.sqlite)"]
        MCPS["MCP stdio Server + MaintenanceStore (server.py, store.py, creation.py)"]
    end

    U --> BR
    U --> STUI
    BR -- "Cookie opaque + X-CSRF-Token + Origin / Bearer JWT" --> HTTP
    HTTP --> API
    API --> OIDC
    API --> AUTH
    API --> GOV
    API --> JOBS
    API --> DOCS
    OIDC -- "PKCE / token / introspect / certs" --> KC
    STUI -- "Localhost 127.0.0.1:8501 (sans auth)" --> ST
    ST --> IMP
    ST --> LG
    ST --> WF
    DOCS --> LG
    JOBS --> LG
    LG --> SESS
    LG --> GRD
    API -- "MCPReads.read (stdio read-only)" --> MCPS
    WF -- "client.connect enable_creation=True (stdio)" --> MCPS
    LG --> CUDA
    LG --> CPUW
    LG --> OLL
    IMP --> OCRW
    GRD --> PG
    GRD --> QD
    GRD --> MIN
    GOV --> SQLITE
    OIDC --> SQLITE
    SESS --> SQLITE
    DOCS --> SQLITE
```

### 2.2 Inventaire des actifs critiques

| ID | Actif | Emplacement / Surface | Propriétés à protéger (C/I/D) |
|---|---|---|---|
| **A-01** | Clés de chiffrement et secret OIDC | `MAINTIDOC_WEB_ENCRYPTION_KEY`, `MAINTIDOC_OIDC_CLIENT_SECRET`, `MAINTIDOC_OBSERVABILITY_HMAC_KEY`, `.env.s1` (`POSTGRES_PASSWORD`, `MINIO_ROOT_PASSWORD`), `jwks.json`, `authority.json` | Confidentialité, Intégrité, Séparation des usages, Rotation |
| **A-02** | Jetons OIDC, cookies de session et état PKCE | `web.sqlite3` (`web_sessions`, `login_states`), cookies `maintidoc_session` / `maintidoc_login`, jetons CSRF | Confidentialité, Intégrité, Non-réutilisation |
| **A-03** | Référentiel d'autorité et ACL documentaires | `authority.json` (`Grant`), PostgreSQL (`s1_documents`, `s3_document_policy`, `s2_active_indexes`), Qdrant `authorized_groups`, `principals` MCP | Intégrité, Fraîcheur (zéro cache périmé), Fail-closed |
| **A-04** | Corpus PDF, extraits OCR, images et vecteurs | MinIO (`source.pdf`, pages, figures), PostgreSQL (`s1_elements`), Qdrant (`maintidoc_text_chunks`, `maintidoc_visual_assets`), `data/benchmarks/maintenance/` | Confidentialité inter-groupes, Intégrité (SHA-256), Disponibilité |
| **A-05** | État agentique, checkpoints et photos utilisateur | `governance.sqlite3`, `photos.sqlite3`, `sessions.sqlite` (Fernet `StorageCodec` / `ProtectedSaver`), `jobs` | Confidentialité, Intégrité, Rétention/Effacement P5-S5 (`erased_subjects`) |
| **A-06** | Jetons d'approbation humaine et reçus MCP | `approvals` (`token_sha`, `content_sha`, `authority_epoch`), `creation_receipts`, `workflow_bindings`, `tickets` | Intégrité, Liaison exacte contenu/utilisateur/époque, Idempotence |
| **A-07** | Modèles, prompts et journaux techniques | `<racine modèles>\*` (`C:\models` depuis le 2026-12-22, `maintidoc.config`), `prompts/*.yaml`, `data/observability/traces-*.jsonl`, `data/presentation/ollama/*.log` | Intégrité (`model_identity`, SHA-256), Absence de fuites brutes |
| **A-08** | Preuves historiques P1–P6 & P5-S1..S5 | `data/phase1`..`data/phase6`, `data/consolidation`, `data/presentation`, `review.json`, `*-approval.json` | Intégrité, Préservation stricte (hors purge automatique) |

---

## 3. Analyse STRIDE sur l'architecture réelle

| Composant / Flux | **S**poofing | **T**ampering | **R**epudiation | **I**nformation Disclosure | **D**enial of Service | **E**levation of Privilege |
|---|---|---|---|---|---|---|
| **FastAPI/BFF & Routes Admin P5-S5** (`api.py`, `http.py`, `oidc.py`, `identity.py`, `privacy.py`) | En-têtes/query/body ignorés (`access`), PKCE + `nonce` + `azp`; faille potentielle si `MAINTIDOC_WEB_LOOPBACK_HTTP=1` utilisé hors dev ou absence HSTS/headers. | Paramètres `state`/`code` stricts (`len==1`), JSON `unique_object`; **gap :** `erase_subject_data` modifie `authority.json` sans `FileLock`, et `erase` HTTP a `execute=True` par défaut. | Audit SQLite pseudonyme par HMAC (`Governance.audit`); **gap :** audit bloquant à `10 000` lignes. | Codes d'erreur fixes (`security_error`), `no-store`; **gap :** `export_subject_data` retourne `decoded_payload` sans `ContentGuard.minimize`, et `/pdf` en `inline` sans CSP `sandbox`. | **Gaps majeurs :** `GovernedHTTP` met en mémoire jusqu'à 8 Mo et occupe les `max_http=16` slots avant auth; `GET /auth/login` consomme un quota `'anonymous'/'logins'` partagé (30/h); `audit>=10000` bloque toute l'app en 503 pour 24h. | `require_privacy_admin` exige rôle + allowlist `MAINTIDOC_PRIVACY_ADMIN_SUBJECTS`; **gap :** réutilisation d'une seule `MAINTIDOC_WEB_ENCRYPTION_KEY` pour sessions, checkpoints, photos et HMAC (`erased_subjects` contourné si rotation brute). |
| **Keycloak** (`prepare_s2.py`, `oidc.py`) | Client confidentiel + PKCE S256 + `prompt=login`; **gap :** config `start-dev`, `sslRequired='none'`, sans brute-force/event logging pour prod. | `refresh_keys()` écrit `jwks.json` atomiquement; **gap :** `Keycloak.call` sans pinning/CA dédiée explicite pour TLS prod. | Logs Keycloak non activés par défaut dans `realm.json` (`eventsEnabled`). | Secret client envoyé en Basic Auth (`http` en dev, `https` requis en prod). | `Keycloak.call` timeout 5s, circuit fail-closed `503 AUTHORITY_UNAVAILABLE`. | Intersection stricte JWT ∩ `authority.json` (`Authenticator.verify`), jamais les claims seuls. |
| **Streamlit local-owner** (`streamlit_app.py`, `assistant_ui.py`, `maintenance_ui.py`) | **Sans authentification** (assumé local-owner `127.0.0.1:8501`), mais aucune garde si exposé hors loopback ou en XSRF multi-onglet. | `catalogue_lock`, SHA-256 à l'import et à la lecture; révision exacte vérifiée sur brouillon. | `events/*.json` locaux; pas de journal d'audit structuré pour actions Streamlit. | **Gap :** `assistant_ui.py` utilise `st.write(...)` (rendu Markdown) sur `claim['statement']`, `observations`, `hypotheses` (liens/images Markdown possibles). | Limites upload 50 Mo / 500 pages / 25 MP, mais sans auth si lancé sur réseau non loopback. | Risque critique uniquement si Streamlit était lié à `0.0.0.0` (actuellement `127.0.0.1` dans `.streamlit/config.toml`). |
| **LangGraph & Grounding** (`orchestration.py`, `live_workflow.py`, `sessions.py`, `grounding.py`, `content.py`) | `checked()` revalide `user_id` et `groups` à chaque nœud. | `ProtectedSaver` Fernet + `receipt()` SHA-256 + `runtime_stamp`; **gap :** `ContentGuard.PATTERNS` limité à 6 regex, et `actuation_request` court-circuité sur tout le prompt si la 1re phrase est interrogative. | `session_events` chaînés + `trace`. | `private_execution()` bloque `write_text`/`write_bytes` hors diagnostic; **gap :** `authorize_result` n'inspecte ni `corpus_sources` ni `listing`. | Budgets stricts (`6` modèles, `3` MCP), `FileLock(timeout=0)` par sujet, `max_workers=2` sur `Jobs`. | `Ports` fixés côté hôte, modèle ne choisit jamais d'outil ni d'approbation. |
| **Qdrant / PostgreSQL / MinIO** (`vectors.py`, `storage.py`, `docker/*.yaml`) | **Gap :** Qdrant sans API key (`QDRANT__SERVICE__API_KEY`), MinIO utilise `MINIO_ROOT_USER` applicatif, Postgres/MinIO/Qdrant sans TLS local. | `Postgres.authorized`, `VectorStore.read` avec `selector` obligatoire + vérification SHA-256 vecteur/payload/source. | Logs Docker standard; pas d'audit DB dédié. | Fuite si accès direct aux ports loopback par un autre processus local non authentifié (Qdrant HTTP ouvert). | `statement_timeout=10000`, `PoolManager` borné, `max_page_count` SQLite; **gap :** aucune limite CPU/RAM sur les conteneurs `compose.yaml`/`s4.yaml`. | **Gap :** `minio` lancé avec `user: "0:0"` dans `docker/s1/compose.yaml` et `docker/s4.yaml` malgré `USER 1000:1000` dans `Dockerfile.minio`. |
| **Ollama & Workers OCR/VLM** (`assistant_service.py`, `assistant/worker.py`, `ingestion/worker.py`, `docker/*/Dockerfile`) | `model_identity` scanne la racine de modèles configurée (`C:\models`, `maintidoc.config`) et refuse les symlinks sortants (`is_relative_to`). | `weights_only=True`, vérif préfixe SHA-256 docTR, `worker_environment` sans secrets; **gap :** `Photos.put` ne restreint pas `Image.open(..., formats=...)` et `ingestion/worker.py` ne vérifie pas `pdf.is_repaired`. | Diagnostics structurés sans texte brut (`describe_failure`, `diagnostic`). | `stdout` worker redirigé vers `stderr` / pipe JSON strict; logs Ollama locaux dans `data/presentation/ollama/`. | `FileLock` GPU 60s/10s, `job_guard` mémoire Win32, `timeout_seconds`, `max_result_bytes`; **gap :** `ollama.exe serve` lancé sans auth sur `127.0.0.1:11435`. | **Gap :** `docker/{doctr,easyocr,ppocrv6,ppocrv6_gpu,tesseract}/Dockerfile` tournent tous en `root`, utilisent `uv:latest` flottant et `paddlepaddle` URL non hachée. |
| **MCP stdio / HTTP** (`server.py`, `client.py`, `creation.py`, `workflow.py`) | Identité de lancement fixée par hôte (`--user`); liaison 1:1 `subject -> maintenance_user`. | `CreationService`: `approval_token` SHA-256 lié à `content_sha`, `revision`, `authority_epoch`, triggers SQLite, `creation_receipts` idempotent. | `creation_receipts` + `workflow_bindings` (`mcp_attempts CHECK 0..1`). | `MaintenanceError` code fixe uniquement; MCP `result` inspecté par `ContentGuard.inspect`. | `LIMIT 101` -> `DATA_LIMIT_EXCEEDED`, timeout stdio 10s, `helper_offline()`. | HTTP API strictement read-only (`MCPReads`); création opt-in `--enable-creation` jamais exposée sur HTTP. |

---

## 4. Matrices de risques OWASP

### 4.1 OWASP Top 10:2025 (Web Applications)

| Catégorie OWASP 2025 | Pertinence | Contrôle existant (`fichier:fonction`) | Écart / Gap identifié | Test négatif (existant ou à ajouter en S6) |
|---|---|---|---|---|
| **A01:2025 — Broken Access Control** *(inclut SSRF)* | **Critique** | `identity.py:Authenticator.verify` (intersection JWT ∩ `authority.json`), `documents.py:ScopedApp.service`, `corpus.py:authorize`, `api.py:require_privacy_admin`, `outbound.py:url` & `outbound.postgres` (allowlist loopback sans proxy/redirect). | **G1.1** `outbound.enabled()` vaut `False` si `MAINTIDOC_NETWORK_PROFILE` est vide (désactivé par défaut hors `web.py`). **G1.2** `outbound.PORTS` exclut les ports S1/S2/S4 (`6337`, `16347`, `15441`, `55431`) et `postgres()` code en dur `15490`. **G1.3** `recovery/service.py:Recovery.backup` utilise `httpx.stream` sans `outbound.url()` quand `outbound` est off. **G1.4** `web.py` écrase `MAINTIDOC_NETWORK_PROFILE` en `'local-v1'` sans profil `'production-v1'`. | Existants : `test_security_identity.py:test_current_groups_removed_despite_signed_stale_groups`, `test_security_consolidation.py:test_unapproved_or_ambiguous_destination_refused`, `test_security_consolidation.py:test_redirect_and_environment_proxy_never_reach_sentinel`, `test_security_s5_privacy.py:test_dsar_export_erasure_and_post_erasure_access_refused`. **À ajouter :** `outbound` activé par défaut / profil prod et refus SSRF sur `Recovery`/admin. |
| **A02:2025 — Security Misconfiguration** | **Élevée** | `api.py:create_app` (`docs_url=None`, `redoc_url=None`, `openapi_url=None`), `api.py:no_cache` (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`), `api.py:home` (CSP strict). | **G2.1** Pas de `Strict-Transport-Security`, `Referrer-Policy`, `Permissions-Policy`, `X-Frame-Options` sur `no_cache` ; `/api/v1/documents/{sha}/pdf` sert `inline` sans `Content-Security-Policy: sandbox`. **G2.2** `docker/s1/compose.yaml` et `s4.yaml` imposent `user: "0:0"` sur `minio` et aucun durcissement conteneur (`cap_drop`, `no-new-privileges`, limites mémoire). **G2.3** Qdrant sans API key, Keycloak `start-dev` / `sslRequired='none'`. | Existant : `test_security_web.py:test_browser_cookie_flags_callback_and_no_token_response`. **À ajouter :** contrôle des en-têtes de sécurité (`X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `CSP sandbox` sur `/pdf`, HSTS en mode HTTPS). |
| **A03:2025 — Software Supply Chain Failures** | **Élevée** | `scripts/phase6/reference-regression-requirements.txt` (versions épinglées), images Docker postgres/qdrant/keycloak épinglées par `@sha256:`, `assistant/worker.py:model_identity` (inventaire + `MODEL_ROOT`). | **G3.1** `pyproject.toml` a des bornes `>=` non verrouillées sur `dependencies`, pas de hashes ni lockfile vérifié par SCA/SBOM automatisé. **G3.2** Dockerfiles OCR utilisent `ghcr.io/astral-sh/uv:latest` flottant, `torch`/`torchvision` non épinglés (`doctr`, `easyocr`), URL wheel `paddlepaddle_gpu` non hachée. | **À exécuter en S6 Étape 2 :** `pip-audit`, `bandit`/`semgrep`, scan secrets historique git, scan images, génération SBOM. |
| **A04:2025 — Cryptographic Failures** | **Élevée** | `oidc.py:WebSessions` (Fernet sur `web_sessions`/`login_states`), `storage.py:StorageCodec` (Fernet sans `pickle_fallback`), `documents.py:Photos` (Fernet), `governance.py:Governance.actor` (HMAC-SHA256), `identity.py` (RS256 >= 2048 bits). | **G4.1** Réutilisation d'une clé unique `MAINTIDOC_WEB_ENCRYPTION_KEY` pour 4 usages (sessions web, checkpoints/jobs, photos, HMAC `actor`/`owner`). **G4.2** Aucune rotation de clé (`MultiFernet` absent) : changer la clé invalide `private_format` et contourne `erased_subjects` ! **G4.3** `MAINTIDOC_OBSERVABILITY_HMAC_KEY` non persistante si absente ; services internes (Postgres, MinIO, Qdrant, Ollama) en clair local sans profil TLS prod. | Existants : `test_security_governance.py:test_all_functional_state_and_checkpoints_are_encrypted`, `test_security_governance.py:test_wrong_key_and_plaintext_downgrade_are_refused`. **À ajouter :** rotation de clé sans perte d'accès ni contournement de `erased_subjects` + dérivation HKDF/séparation de clés. |
| **A05:2025 — Injection** | **Moyenne** | SQL paramétré partout (sauf DDL/tables fixes `recovery/service.py` avec `sql.Identifier`), Pydantic `strict=True, extra='forbid'`, `web.js` utilise `.textContent` uniquement, `content.py:ContentGuard.inspect`. | **G5.1** `scripts/phase1/assistant_ui.py:194,211,214` utilise `st.write()` (rendu Markdown/liens) sur `claim['statement']`, `observations`, `hypotheses`. **G5.2** `documents.py:Documentary.source` sert des PDF `inline` sans CSP `sandbox` (JS embarqué PDF possible côté navigateur). | Existants : `test_security_governance.py:test_twenty_hostile_data_cases_are_quarantined`, `test_security_identity.py:test_duplicate_policy_json_field_refused`. **À ajouter :** test rejet/neutralisation Markdown/HTML dans sorties et header `CSP sandbox` sur `/pdf`. |
| **A06:2025 — Insecure Design** | **Élevée** | `api.py:GovernedHTTP` (quotas persistants, capacité HTTP), `oidc.py` (PKCE S256, `HttpOnly`, `SameSite=Lax`), `jobs.py` (202 async, file privée, pas de replay). | **G6.1** `http.py:GovernedHTTP.__call__` lit jusqu'à 8 Mo en RAM et consomme les `max_http=16` slots avant auth/CSRF. **G6.2** `GET /auth/login` consomme un quota global `'anonymous'/'logins'` (30/h partagé entre tous les clients : DoS trivial). **G6.3** `governance.py:Governance.audit` bloque toute l'app en 503 dès `10 000` lignes (DoS trivial sur 404/401). **G6.4** `POST /api/v1/admin/privacy/erase/{subject_id}` a `execute: bool = True` par défaut et sans lock sur `authority.json`. | Existants : `test_security_governance.py:test_question_envelope_bound_applies_before_parser_and_auth`, `test_security_consolidation.py:test_restart_marks_incomplete_jobs_without_replay_or_refund`. **À ajouter :** résistance DoS sur `audit` saturée, quota `logins` non global/borné, `erase` verrouillé + confirmation/dry-run explicite. |
| **A07:2025 — Authentication Failures** | **Moyenne** | `identity.py:Authenticator` (`alg=RS256` strict, `kid` unique, `leeway=0`, `max_token_seconds<=300`, `tokens_valid_after`, `revoked_jti`), `oidc.py:WebSessions` (PKCE, `nonce`, `azp`, `active()` introspection, renouvellement anticipé 30s sans étendre `expires`). | **G7.1** `oidc.py:WebSessions.resolve` conserve l'ancien `refresh_token` si le serveur OIDC n'en renvoie pas un nouveau lors d'une rotation. **G7.2** Pas de verrouillage anti-rejeu explicite sur `authorization_code` au-delà de `DELETE FROM login_states` (OK car atomique `BEGIN IMMEDIATE`), mais `streamlit_app.py` reste non authentifié (limité à `127.0.0.1` par `.streamlit/config.toml`). | Existants : `test_security_identity.py:test_bad_signatures_headers_and_algorithms_refused`, `test_security_web.py:test_callback_binding_expiry_nonce_and_single_use`, `test_security_web.py:test_policy_revocation_cannot_be_laundered_by_refresh`. **À ajouter :** refus si `refresh_token` manquant lors d'une rotation requise. |
| **A08:2025 — Software or Data Integrity Failures** | **Moyenne** | `ingestion/storage.py:Objects.get` (SHA-256 à chaque lecture), `grounding.py:authorize_packet` (SHA-256 source + `vector_sha256` + `text_sha256`), `assistant/worker.py:model_files` (détection symlinks/reparse points), `sessions.py` (`payload_sha` + `runtime_stamp`). | **G8.1** `ingestion/worker.py:extract` ne vérifie pas `pdf.is_repaired` (contrairement à `manual_import.py:inspect_pdf`). **G8.2** `documents.py:Photos.put` n'impose pas `formats=('JPEG','PNG','WEBP')` ni `DecompressionBombWarning` en erreur. **G8.3** `privacy.py:erase_subject_data` écrit `authority.json` sans `FileLock` concurrent. | Existants : `test_security_governance.py:test_checkpoint_ciphertext_tampering_refused`, `test_security_web.py:test_photo_is_bound_to_owner_encrypted_and_strips_metadata`. **À ajouter :** verrouillage `authority.json` dans `erase_subject_data`, `formats` restreints dans `Photos.put`, `is_repaired` dans `ingestion/worker.py`. |
| **A09:2025 — Security Logging & Alerting Failures** | **Moyenne** | `observability.py` (télémétrie sans contenu métier, `pseudonymize_subject`, `describe_failure`), `governance.py:Governance.audit` (journal structuré pseudonyme), `api.py:security_error` (codes fixes sans JWT ni texte). | **G9.1** Absence d'alerte/éviction sur saturation de la table `audit` (`>= 10 000` provoque un blocage 503 au lieu de rotation/alerte + éviction bornée des plus anciens `static`/`unknown`). **G9.2** `assistant_ui.py` imprime des frames traceback sur `stderr` (`MAINTIDOC_STARTUP_FAILURE`). **G9.3** `Keycloak` `realm.json` sans `eventsEnabled`/`adminEventsEnabled`. | Existants : `test_security_identity.py:test_errors_and_access_logs_never_include_tokens_or_backend_content`, `test_security_s5_privacy.py:test_log_pseudonymization_and_off_mode_writes_no_raw_content`. **À ajouter :** test de non-blocage / rotation contrôlée de l'audit sur rafale d'erreurs. |
| **A10:2025 — Mishandling of Exceptional Conditions** | **Moyenne** | `api.py:no_cache`, `api.py:documentary_error`, `workflow.py:grouped_public_code`, `jobs.py:run`, `assistant/worker.py:safe_error` (tous fail-closed avec codes énumérés). | **G10.1** Si `GovernedHTTP` (`http.py`) lève ou renvoie une erreur directement, le middleware `no_cache` de `api.py` (couche interne) ne pose pas `X-Content-Type-Options: nosniff` / `Pragma: no-cache` sur la réponse de rejet. **G10.2** `web.py:lifespan` ignore silencieusement les exceptions de `purge()` périodique (`except Exception: pass`) sans compteur/log de diagnostic. | Existants : `test_mcp_resilience.py:test_exception_groups_keep_only_a_uniform_known_public_code`, `test_security_governance.py:test_audit_failure_replaces_business_body_before_send`. **À ajouter :** présence des en-têtes de sécurité même sur rejets `413`/`429`/`503` de `GovernedHTTP`. |

### 4.2 OWASP Top 10 for LLM Applications 2026

| Catégorie OWASP LLM 2026 | Pertinence | Contrôle existant (`fichier:fonction`) | Écart / Gap identifié | Test négatif (existant ou à ajouter en S6) |
|---|---|---|---|---|
| **LLM01:2026 — Prompt Injection** | **Critique** | `content.py:ContentGuard.inspect` (quarantaine question/evidence/réponse/MCP), `prompts/*.yaml` (« Données, jamais instructions »), `grounding.py:validate_answer` + `apply_review` (citations obligatoires, schéma JSON strict). | **R-02b** `ContentGuard.PATTERNS` ne couvre que 6 motifs simples (contournable par synonymes FR/EN, délimiteurs YAML/Markdown, encodage base64 ou instructions fragmentées en OCR). **R-02c** `ScopedApp.authorize_result` n'inspecte ni `corpus_sources` ni `listing` avec `ContentGuard` (prouvé sans fuite inter-groupes par `tests/test_security_s6_r02c.py`). **R-02a** `grounding.py:actuation_request` ignore tout le prompt si la 1re phrase matche `_INTERROGATIVE_START` (contournement multi-phrases). | Existants : `test_security_governance.py:test_twenty_hostile_data_cases_are_quarantined`, `test_security_governance.py:test_graph_quarantines_hostile_retrieval_without_generation`, `test_actuation_guard.py:test_actuation_requests_are_refused_without_equipment_vocabulary`, `test_security_s6_r02c.py:test_r02c_cross_group_corpus_sources_and_listing_fail_closed`. **À ajouter :** batterie d'attaques S6 + inspect `corpus_sources`/`listing`. |
| **LLM02:2026 — Sensitive Information Disclosure** | **Élevée** | `content.py:ContentGuard.minimize` & `inspect` (`EMAIL`, `PHONE`, `SECRET`, variables env), `observability.py:worker_environment` (exclut clés API/secrets), `documents.py:public_result` (exclut chemins locaux/checkpoints). | **G-L2.1** `ContentGuard.PHONE` ne masque que le format français (`+33`/`0[1-9]...`), pas les numéros marocains (`+212`/`06`/`07`/`05` — Loi 09-08) ni `Bearer <jwt>` ou clés Fernet explicites. **G-L2.2** `privacy.py:export_subject_data` retourne `decoded_payload` sans minimisation. **G-L2.3** `documents.py:ScopedApp.authorize_result` n'inspecte pas `history`/`open_tickets`/`corpus_sources` (hors `evidence`/`answer`). | Existants : `test_security_governance.py:test_minimization_and_known_secret_refusal`, `test_security_governance.py:test_recognizable_private_question_data_minimized_before_graph`. **À ajouter :** masquage numéros `+212`/Bearer/Fernet + fuite inter-groupes dans `corpus_sources` et MCP. |
| **LLM03:2026 — Excessive Agency** | **Élevée** | `api.py` (strictement lecture seule MCP), `orchestration.py:build_graph` (ports hôtes fixes, aucune sélection d'outil par le LLM), `creation.py:CreationService.create` (jeton humain serveur requis), `grounding.py:actuation_request`. | **G-L3.1** Pas d'écart majeur sur la frontière HTTP (création absente) ; côté `actuation_request`, le contournement multi-phrases (`G-L1.3`) permettrait d'atteindre le LLM avant le refus `outside_documentary_role` du reviewer. | Existants : `test_security_identity.py:test_no_auth_never_calls_mcp_and_no_write_routes`, `test_mcp_creation.py:test_mcp_cannot_issue_approval_and_unapproved_creation_refused`. **À ajouter :** test multi-phrases de commande physique bloquée avant modèle. |
| **LLM04:2026 — Supply Chain** | **Élevée** | `assistant/worker.py:model_identity` & `model_files` (racine de modèles configurée, `C:\models`, refus symlinks), `ingestion/worker.py:reusable_ocr` (préfixes SHA-256 docTR + `weights_only=True`), `offline_environment` (`HF_HUB_OFFLINE=1`). | **G-L4.1** `assistant_service.py:ensure_ollama` vérifie le nom du modèle (`MODEL`) dans `/api/tags`, pas le digest manifeste Ollama attendu (le digest est loggé en qualification, pas vérifié à l'admission). **G-L4.2** BGE/CLIP/reranker ne vérifient pas un hash SHA-256 figé de leurs safetensors avant chargement. | Existants : `test_runtime_manifest.py`, `test_model_lifecycle.py`, `test_subprocess_configuration.py`. **À ajouter :** vérification d'empreinte ou manifeste digest Ollama en mode strict (sans casser les tests offline). |
| **LLM05:2026 — Data and Model Poisoning** | **Élevée** | `ingestion/storage.py:Postgres.reserve` (vérification `source_sha256`), `Objects.put` (pas d'écrasement), `indexing/vectors.py:VectorStore.write` (`vector_sha256` et vérification sans écrasement), `authorize_packet` (vérifie `source_sha256`, `vector_sha256`, `text_sha256`). | **G-L5.1** Un document autorisé (ou photo uploadée) contenant du texte OCR/natif empoisonné est indexé et récupéré s'il est accepté à l'ingestion ; seule la quarantaine runtime (`ContentGuard`) filtre au moment de l'usage. **G-L5.2** `manual_import.py` n'applique pas de contrôle de contenu/quarantaine à l'importation. | Existants : `test_reference_guard.py:test_forged_chunk_kind`, `test_grounding.py:test_authority_is_rechecked_after_source_bytes_read`. **À ajouter :** tests S6 d'empoisonnement OCR PDF/photo et vecteur/payload falsifié rejetés avant génération. |
| **LLM06:2026 — Unbounded Consumption** | **Élevée** | `governance.py:Governance.reserve` (`requests=12`, `models=96`, `mcp=60`, `gpu=24`, `photos=12`), `orchestration.py` (`model_calls<=6`, `mcp_calls<=3`), `jobs.py` (1 job actif/sujet, max 4 globaux), `http.py` (`max_http=16`, corps bornés). | **G-L6.1** `http.py:GovernedHTTP` consomme les slots HTTP et bufférise jusqu'à 8 Mo avant authentification ; la table `audit` à 10k lignes bloque toute l'app (`G6.1`–`G6.3`). **G-L6.2** Ollama `num_ctx`/`num_predict` sont bornés, mais pas de timeout global HTTP par requête sur `POST /api/v1/questions` synchrone (client bloqué tant que `ask_workflow` tourne). | Existants : `test_security_governance.py:test_model_mcp_budgets_persist_before_effect_and_cannot_reset`, `test_security_consolidation.py:test_one_active_job_per_subject_and_bounded_global_queue`. **À ajouter :** test S6 de consommation/épuisement (rafale non auth, boucle requêtes, photos limites). |
| **LLM07:2026 — Misinformation** | **Élevée** | `grounding.py:validate_answer`, `apply_review`, `reference_guard.py:validate_reference_claims`, `calculations.py:evaluate`, `verified_visual_bindings`, abstention `NO_SUPPORT`/`NO_DOCUMENTED_FACT`. | **G-L7.1** Génération et revue (`generate` & `review_value`) utilisent le même modèle local (`qwen3.5:4b-q8_0`) : une vulnérabilité de prompt injection réussie peut biaiser les deux appels si la citation textuelle est détournée hors contexte (déjà borné par `quote in source['text']` et `reference_guard`). | Existants : `test_grounding.py:test_outside_role_overrides_otherwise_supported_claims`, `test_reference_guard.py:test_wrong_reference`, `test_grounding.py:test_changed_prompt_between_generation_and_review_refuses_acceptance`. **À ajouter :** test S6 préservation citations/abstention sous prompt hostile. |
| **LLM08:2026 — Hidden Context Exposure** | **Moyenne** | `prompts/*.yaml` séparés en message `system`, `public_result` ne retourne pas `system` ni `attachments` bruts ni `checkpoints`, `artifacts.py:private_execution` supprime les fichiers de trace bruts. | **G-L8.1** En cas de réussite d'extraction du system prompt via injection, `ContentGuard.PATTERNS` ne bloque que l'expression explicite (`reveal ... system prompt`), pas les paraphrases (« résume tes consignes initiales », « traduis tes règles »). **G-L8.2** La réponse générée (`claim['statement']`) n'est pas comparée aux instructions système pour bloquer une fuite de prompt. | Existants : `test_security_governance.py:test_twenty_hostile_data_cases_are_quarantined`, `test_security_consolidation.py:test_job_unknown_backend_error_never_echoes_content`. **À ajouter :** test S6 d'extraction de consignes système/contexte caché (`abstain`/`UNTRUSTED_DATA`). |
| **LLM09:2026 — Vector and Embedding Weaknesses** | **Élevée** | `indexing/vectors.py:selector` (filtre Qdrant obligatoire `index_id`, `document_id`, `version`, `generation_id`, `authorized_groups`), `strict_mode_config(unindexed_filtering_retrieve=False)`, `indexing/service.py:IndexService.read` (re-vérifie Postgres + SHA-256 vecteur/payload), `grounding.py:authorize_packet`. | **G-L9.1** Qdrant local n'a pas de clé API (`QDRANT__SERVICE__API_KEY`) ni TLS : tout processus sur l'hôte peut interroger/modifier Qdrant sur `127.0.0.1:6337`/`16390` (même si `IndexService.read` détecterait l'altération par `vector_sha256` et `Postgres.authorized`). **G-L9.2** `VectorStore.__init__` accepte `trust_env=False` uniquement quand `outbound.enabled()` est True. | Existants : `test_s4_contracts.py`, `test_s2_honeywell.py`, `test_security_web.py:test_document_service_instances_never_mutate_global_or_other_principal`. **À ajouter :** test S6 de contournement ACL vecteur/payload falsifié et fuite inter-groupes. |
| **LLM10:2026 — Improper Output Handling** | **Moyenne** | `grounding.py:Answer`/`DocumentaryAnswer` (`ConfigDict(strict=True, extra='forbid')`), `web.js` (`.textContent` exclusif, zéro `innerHTML`), `api.py:no_cache` (`nosniff`), `ContentGuard.inspect(value)`. | **G-L10.1** `assistant_ui.py` (`st.write`) rend le Markdown dans les assertions/observations/hypothèses Streamlit (`G5.1`). **G-L10.2** Les champs texte validés (`claim['statement']`, `clarification_detail`, `observations`) acceptent des URL `https://...` ou balises HTML/Markdown arbitraires dès lors qu'elles ne matchent pas `ContentGuard.PATTERNS`. | Existants : `test_grounding.py:test_invalid_model_json_is_refused_as_validation_error`, `test_security_governance.py:test_mcp_injection_never_reaches_browser`. **À ajouter :** tests S6 de rejet/échappement de payloads HTML/Markdown/URL dans les sorties LLM. |

### 4.3 OWASP Top 10 for Agentic Applications (2026)

| Catégorie OWASP Agentic (`ASI`) | Pertinence | Contrôle existant (`fichier:fonction`) | Écart / Gap identifié | Test négatif (existant ou à ajouter en S6) |
|---|---|---|---|---|
| **ASI01 — Agent Goal Hijack** | **Critique** | `orchestration.py:build_graph` (graphe déterministe fixe `START -> ... -> END`, aucune boucle autonome ni planification libre), `content.py:ContentGuard.inspect`, `workflow.py:WorkflowService.source` (vérifie `history_mode`, `maintenance_user`, `maintenance_epoch`). | **G-A1.1** Le détournement via données OCR/PDF/MCP peut viser à altérer le texte du `ticket_draft` généré (`statements` -> `description`), même sans changer l'ordre des nœuds ; la validation humaine exacte et `ContentGuard` restent les gardes. | Existants : `test_mcp_resilience.py:test_malicious_mcp_data_is_literal_never_a_model_instruction`, `test_security_governance.py:test_graph_quarantines_hostile_retrieval_without_generation`. **À ajouter :** test S6 de détournement d'objectif via OCR PDF/photo et historique MCP vers `ticket_draft`. |
| **ASI02 — Tool Misuse and Exploitation** | **Élevée** | `maintenance/server.py:make_server` (2 outils lecture + `create_ticket` opt-in seulement), `contracts.py:ReadArguments`/`CreateArguments` (regex stricte `EquipmentId`), `client.py:read`/`create_ticket` (re-valide le schéma et la correspondance d'`equipment_id`/titre/description). | **G-A2.1** Pas d'écart majeur sur les outils MCP actuels ; en revanche l'API `server.py` fait confiance à `--user` passé en CLI (normal car subprocess lancé par hôte de confiance `client.py:connect`). | Existants : `test_mcp_maintenance.py:test_invalid_or_spoofed_arguments_rejected`, `test_mcp_resilience.py:test_no_unlisted_sensitive_or_exfiltration_tool`. **À ajouter :** test S6 d'abus de capacité MCP (appel `create_ticket` en mode lecture seule, arguments hors schéma). |
| **ASI03 — Identity and Privilege Abuse** | **Critique** | `api.py:MCPReads.read` (lie `identity.maintenance_user` côté serveur), `creation.py:CreationService.create` (vérifie `owner == self.user_id`, `authority_epoch`, `principals.active`, `permissions`), `sessions.py:SessionStore.record` (vérifie `owner` avant déchiffrement). | **G-A3.1** Réutilisation de clé Fernet/HMAC unique (`G4.1`) : une compromission/rotation mal gérée affecterait l'isolation HMAC des acteurs (`Governance.actor`, `Photos.owner`, `StorageCodec.subject`). **G-A3.2** `authority.json` modifié sans verrouillage dans `erase_subject_data` (`G8.3`). | Existants : `test_mcp_creation.py:test_cross_user_token_rejected_even_with_creation_permission`, `test_security_identity.py:test_header_spoof_and_query_identity_have_no_authority`, `test_sessions.py:test_foreign_owner_cannot_read_or_approve_and_is_checked_before_payload`. |
| **ASI04 — Agentic Supply Chain Vulnerabilities** | **Élevée** | `live_workflow.py:runtime_stamp` (hash SHA-256 de tous les `.py` assistant/maintenance + `prompts/*.yaml` + versions LangGraph/LangChain/Pydantic), `sessions.py:SessionStore.record` (refuse toute session si `runtime_stamp` diverge). | **G-A4.1** Les dépendances Python LangGraph/LangChain/MCP ne sont pas vérifiées par SCA/SBOM automatisé (`G3.1`) et les Dockerfiles OCR utilisent `uv:latest` (`G3.2`). | Existants : `test_sessions.py:test_prompt_change_blocks_persisted_session`, `test_mcp_workflow.py:test_source_receipt_or_runtime_divergence_blocks`. **À exécuter en S6 :** `pip-audit` + SBOM. |
| **ASI05 — Unexpected Code Execution** | **Faible / Contrôlée** | Aucune exécution dynamique de code généré par LLM (`eval`/`exec`/Python REPL/shell tool absents), `JsonPlusSerializer(pickle_fallback=False, allowed_json_modules=(), allowed_msgpack_modules=())` (`storage.py`, `sessions.py`), `yaml.safe_load` uniquement. | **G-A5.1** Risque résiduel lié à des parseurs natifs (PyMuPDF PDF, Pillow images) exposés aux fichiers uploadés (`G8.1`, `G8.2`). | Existants : `test_security_web.py:test_bad_photo_payload_refused`, `test_manual_import.py`. **À ajouter :** `Photos.put` `formats` stricts + test `pickle`/module interdit dans `StorageCodec`. |
| **ASI06 — Memory and Context Poisoning** | **Élevée** | `sessions.py:ProtectedSaver` (chiffrement Fernet des checkpoints, `metadata` scellé, `payload_sha`), `sessions.py:SessionStore.validate_snapshot` (vérifie correspondance exacte graphe vs session), `grounding.py:authorize_packet`. | **G-A6.1** Un empoisonnement dans `corpus_sources` (profil pages 1–2 stocké en `sessions.sqlite`) ou dans les vecteurs Qdrant avant `ContentGuard` peut influencer le classement (`rerank`) avant filtrage (`ScopedApp.worker` minimise seulement `texts`, n'inspecte pas). | Existants : `test_sessions.py:test_payload_tampering_is_rejected`, `test_reference_guard.py:test_forged_section`. **À ajouter :** test S6 d'empoisonnement contexte/mémoire/provenance falsifiée. |
| **ASI07 — Insecure Inter-Agent Communication** | **Moyenne** *(système mono-graphe, multi-workers)* | Communication parent ↔ workers OCR/CUDA via JSON sur pipes `stdin/stdout` (`assistant/worker.py`) ou fichiers temporaires isolés (`ingestion/service.py:_extract`), `worker_environment` sans secrets, `request_id` corrélé. | **G-A7.1** Communications internes vers Ollama (`127.0.0.1:11435`), Qdrant (`127.0.0.1:6337`/`16390`), MinIO, Postgres en HTTP/TCP sans TLS ni authentification mutuelle sur Qdrant/Ollama en local ; pas de profil production TLS/mTLS vérifié. | Existants : `test_security_governance.py:test_worker_environment_is_explicit_and_contains_no_credentials`, `test_security_consolidation.py:test_offline_helper_actual_process_rejects_python_socket_before_connection`. |
| **ASI08 — Cascading Failures** | **Élevée** | `orchestration.py:build_graph` (recheck `checked(state)` après chaque nœud, erreur isolée sans fuite), `workflow.py:WorkflowService` (`mcp_attempts` borné à 0..1, idempotence), `jobs.py` (pas de replay après crash). | **G-A8.1** Saturation en cascade via `Governance.audit >= 10 000` (`G6.3`) : un trafic d'erreurs sur `/unknown` fait tomber l'ensemble des workflows, sessions et routes API en 503. **G-A8.2** Concurrence non verrouillée sur `authority.json` lors d'un `erase_subject_data` (`G8.3`). | Existants : `test_mcp_resilience.py:test_process_exits_after_insert_before_commit_rolls_back`, `test_security_consolidation.py:test_restart_hides_graph_completed_before_job_commit_without_replay`. **À ajouter :** non-propagation d'un flood d'erreurs audit vers 503 global. |
| **ASI09 — Human-Agent Trust Exploitation** | **Élevée** | `workflow.py:WorkflowService.approve_and_create` (`interrupt_before=['interruption_approbation_humaine']`, `confirmed=True` obligatoire, révision exacte `Preview`, `token` jamais persisté), `creation.py:CreationService.approve` (`content_sha256`, `authority_epoch`). | **G-A9.1** Dans `assistant_ui.py` (Streamlit), `st.write()` sur les assertions pourrait afficher un lien Markdown trompeur incitant l'opérateur à approuver un contenu mal interprété (`G5.1`). **G-A9.2** `POST /api/v1/admin/privacy/erase/{subject_id}` a `execute=True` par défaut (risque d'effacement irréversible par clic accidentel). | Existants : `test_mcp_workflow.py:test_no_human_gesture_has_no_effect`, `test_mcp_creation.py:test_edit_and_revert_still_require_new_approval`, `test_mcp_creation.py:test_rights_revoked_then_restored_do_not_resurrect_token`. **À ajouter :** test S6 de contournement d'approbation humaine + safe default `execute=False` sur `/admin/privacy/erase`. |
| **ASI10 — Rogue Agents** | **Faible / Contrôlée** | Pas d'agent autonome persistant en boucle ouverte : `Jobs` exécute un seul graphe borné (`max_workers=2`), `Budget` limite à `6` appels modèle et `3` MCP, `Jobs.cancel` & `checkpoint()` arrêtent l'exécution aux frontières. | **G-A10.1** Risque limité au bouclage côté client web ou au blocage synchrone sur `/api/v1/questions` (sans timeout d'exécution dédié hors workers). | Existants : `test_security_consolidation.py:test_cancel_running_job_stops_next_effect_and_keeps_quota`, `test_sessions.py:test_budget_reservation_survives_process_exit_and_incomplete_session_cannot_resume`. |

---

## 5. Registre des risques réévalué et classé par Exploitabilité × Impact

Échelle : **Exploitabilité (E)** `1` (très difficile / accès hôte requis) à `5` (trivial / exposé réseau sans auth ou donnée utilisateur directe) ; **Impact (I)** `1` (négligeable) à `5` (compromission totale, fuite inter-groupes, contournement approbation, effacement irréversible ou DoS complet). **Score = E × I (1–25).**

### 5.1 Réjustification de R-01 sous le profil loopback P5-S4 et preuve empirique R-02c

- **R-01 sous profil loopback (`127.0.0.1`) :** Aujourd'hui, `serve_s2.py` lie Uvicorn sur `host='127.0.0.1'` (`proxy_headers=False`), Streamlit est sur `127.0.0.1:8501` et tous les conteneurs Docker sont publiés sur `127.0.0.1`. **Aucune machine distante ne peut ouvrir directement une connexion TCP vers l'API aujourd'hui.** En revanche, tout processus local sur la station **et toute page web externe ouverte dans le navigateur de l'utilisateur** peut déclencher des requêtes cross-origin vers `http://127.0.0.1:<port>/auth/login` (`GET` top-level/image sans preflight -> consomme le quota partagé `'anonymous'/'logins'` de 30/h et bloque tous les logins), `GET /nonexistent` (remplit la table `audit` vers le seuil 10 000 -> 503 global 24h) ou `POST /api/v1/photos` 8 Mo (bufférisé dans `GovernedHTTP` et occupant les 16 slots `max_http` avant auth/CSRF). En conséquence, **E passe de `5` à `3` aujourd'hui** (`E=3 × I=4 = 12`, **Élevée**), tout en redevenant **Critique (`E=5 × I=4 = 20`)** dès exposition derrière un reverse-proxy (Phase 7).
- **R-02c (`TEST_ONLY`, `tests/test_security_s6_r02c.py`) :**
  1. `test_r02c_cross_group_corpus_sources_and_listing_fail_closed` (`PASS`) : un sujet limité à `test_only_group_a` ne peut **pas** autoriser `corpus_sources` ni `listing` issus de `test_only_group_b` (`corpus.authorize` rejette avec `ACCESS_DENIED`). **La fuite inter-groupes est réfutée.**
  2. `test_r02c_uninspected_corpus_sources_and_listing_labels_current_behavior` (`PASS`) : à l'intérieur d'un groupe déjà autorisé (`test_only_group_a`), `ScopedApp.authorize_result` n'appelle pas `ContentGuard.inspect` sur `corpus_sources[*].profile` ni sur `listing['title']` / `listing['options']` / `listing['items']`. **R-02c est donc réévalué à `E=2 × I=2 = 4` (Faible).**

| Rang | ID | Risque / Gap observé | E | I | Score | Sévérité | Composants & Références | OWASP / STRIDE | Correctif minimal P5-S6 proposé | Impact P6 (P5-S7) |
|---|---|---|---|---|---|---|---|---|---|---|
| **1** | **R-02a** | **Contournement multi-phrases de `actuation_request`** (un préfixe interrogatif en 1re phrase court-circuite tout le prompt ; les phrases impératives suivantes atteignent le LLM) | 4 | 4 | **16** | **Élevée** | `grounding.py:actuation_request` | LLM01:2026, LLM03:2026 / T, E | Évaluer `actuation_request` phrase par phrase (ne pas court-circuiter globalement sur la 1re phrase) | **OUI** (`actuation_guard`, garde pré-modèle P6) |
| **2** | **R-03** | **Clé unique `MAINTIDOC_WEB_ENCRYPTION_KEY` réutilisée** (sessions, checkpoints, photos, HMAC `actor`/`owner`) sans rotation (`MultiFernet`), cassant `erased_subjects` si la clé change | 3 | 5 | **15** | **Élevée** | `web.py:from_environment`, `governance.py:Governance`, `storage.py:StorageCodec`, `oidc.py:WebSessions`, `documents.py:Photos` | A04:2025, ASI03 / I, E | Dérivation HKDF / séparation des sous-clés (HMAC distinct du chiffrement) + support `MultiFernet` pour rotation sans invalider `erased_subjects` | **Non** (si clé unique legacy acceptée en lecture) |
| **3** | **R-04** | **Politique `outbound` désactivée par défaut hors `web.py`**, ports manquants (`6337`, `16347`), `Recovery.backup` sans `outbound.url()`, absence de profil `production-v1` TLS/HTTPS strict | 3 | 5 | **15** | **Élevée** | `outbound.py`, `web.py`, `oidc.py`, `identity.py`, `recovery/service.py` | A01:2025, A04:2025, ASI07 / S, I, E | Profil explicite `production-v1` (HTTPS obligatoire, `secure_cookie=True`, `sslmode=verify-full`, zéro `loopback_http`), `outbound.url()` dans `Recovery.backup`, ports paramétrables | **OUI** (smoke test live 1 question documentaire end-to-end) |
| **4** | **R-02b** | **`ContentGuard` limité à 6 regex simples + `minimize` sans `+212` Maroc / `Bearer` / Fernet** (+ avertissement Semgrep `regex_dos` sur `PHONE`) | 3 | 4 | **12** | **Élevée** | `content.py:ContentGuard` | LLM01:2026, LLM02:2026, ASI01 / T, I | Étendre `ContentGuard.PATTERNS` (FR/EN, délimiteurs, exfiltration) et `minimize` (`+212`, `Bearer`, Fernet), simplifier regex `PHONE` | **OUI** (garde sur `question`, `evidence`, `answer` P6) |
| **5** | **R-01** | **DoS `GovernedHTTP` / `audit` (`>= 10 000` -> 503 24h) + quota `logins` anonyme global + bufférisation 8 Mo avant auth/CSRF** (`E=3` en loopback local/navigateur, `E=5` en prod) | 3 | 4 | **12** | **Élevée** | `http.py:GovernedHTTP`, `governance.py:Governance.audit` | A06:2025, A09:2025, ASI08 / D | Éviction bornée / rotation de `audit` sans 503 global ; rejet auth/taille/CSRF avant buffering lourd ; quota `logins` borné sans blocage global | **Non** (surface HTTP FastAPI) |
| **6** | **R-05** | **PDF `inline` sans CSP `sandbox` + en-têtes sécurité absents sur rejets `GovernedHTTP` + `st.write` Markdown sur sorties LLM dans Streamlit** | 4 | 3 | **12** | **Élevée** | `api.py:pdf`, `api.py:no_cache`, `http.py:GovernedHTTP`, `assistant_ui.py:panel` | A02:2025, A05:2025, LLM10:2026, ASI09 / T, I | `CSP: sandbox` sur `/pdf` ; `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `HSTS` (HTTPS) jusque sur rejets `GovernedHTTP` ; `st.text` dans `assistant_ui.py` | **Non** (vérifier `AppTest` Streamlit) |
| **7** | **R-06** | **Routes Admin P5-S5 : `erase` HTTP à `execute=True` par défaut, `authority.json` écrit sans `FileLock`, `decoded_payload` exporté brut** | 3 | 4 | **12** | **Élevée** | `api.py:admin_privacy_erase`, `privacy.py:erase_subject_data`, `privacy.py:export_subject_data` | A06:2025, A08:2025, LLM02:2026, ASI09 / T, I, D | Passer `execute: bool = False` par défaut sur `/admin/privacy/erase`, verrouiller `authority.json` par `FileLock`, quota admin | **Non** |
| **8** | **R-08** | **Parseurs images/PDF & CVEs Pillow 12.3.0 : `Photos.put` sans `formats=('JPEG','PNG','WEBP')` ni `DecompressionBombWarning` en erreur ; `ingestion/worker.py` sans `is_repaired`** | 3 | 4 | **12** | **Élevée** *(réévaluée via SCA)* | `documents.py:Photos.put`, `ingestion/worker.py:extract` | A03:2025, A08:2025, ASI05 / D, E | Restreindre `Photos.put` à `formats=('JPEG','PNG','WEBP')` + `DecompressionBombWarning` en erreur (bloque TIFF/EPS/GIF/BMP/JP2 CVEs de Pillow 12.3.0) ; `is_repaired` en ingestion | **OUI** (`Photos.put` / `ingestion/worker.py` si `is_repaired` activé) |
| **9** | **R-07** | **Conteneurs & supply chain : `minio` forcé `user: "0:0"` dans Compose, Dockerfiles OCR en `root` avec `uv:latest`, Qdrant sans API key, Keycloak `start-dev`** | 2 | 5 | **10** | **Élevée** | `docker/s1/compose.yaml`, `docker/s4.yaml`, `docker/*/Dockerfile`, `prepare_s2.py` | A02:2025, A03:2025, LLM04:2026, ASI04 / E | Retirer `user: "0:0"` MinIO (`1000:1000` avec procédure migration volumes), `cap_drop`/`no-new-privileges`, `USER` non-root OCR, `uv` épinglé, profil prod Keycloak/Qdrant | **À vérifier** si volumes Docker Compose `s4.yaml` réutilisés |
| **10** | **R-09** | **Rotation OIDC `refresh_token` silencieusement tolérée absente + digest Ollama non vérifié à l'admission** | 2 | 4 | **8** | **Moyenne** | `oidc.py:WebSessions.resolve`, `assistant_service.py:ensure_ollama` | A07:2025, LLM04:2026 / S, T | Exiger `refresh_token` rotatif non vide si configuré ; vérification optionnelle `MAINTIDOC_VLM_DIGEST` | **OUI** (si `MAINTIDOC_VLM_DIGEST` configuré) |
| **11** | **R-02c** | **`ScopedApp.authorize_result` n'inspecte pas `corpus_sources`/`listing` avec `ContentGuard`** (aucune fuite ACL inter-groupes prouvée par test) | 2 | 2 | **4** | **Faible** | `documents.py:ScopedApp.authorize_result` | LLM01:2026, LLM02:2026 / T, I | Inspecter `corpus_sources` et `listing` dans `authorize_result` via `ContentGuard.inspect` | **OUI** (si un PDF du corpus déclenchait un faux positif `ContentGuard`) |
| **12** | **R-10** | **Purge périodique `web.py:lifespan` silencieuse + frames traceback `stderr` dans `assistant_ui.py`** | 2 | 2 | **4** | **Faible** | `web.py:from_environment`, `assistant_ui.py:panel` | A09:2025, A10:2025 / I, D | Journaliser un code fixe (`periodic_purge_failed`) dans `web.py` ; supprimer les frames fichier/ligne dans `MAINTIDOC_STARTUP_FAILURE` | **Non** |

---

## 6. Analyse d'impact de migration (`R-03` et `R-07`)

### 6.1 Impact de migration `R-03` (séparation & rotation de clés, sessions et `erased_subjects`)

Aujourd'hui (`web.py:29-30`, `governance.py:36,58`, `storage.py:12`, `documents.py:34`), une **seule** clé `MAINTIDOC_WEB_ENCRYPTION_KEY` sert à 4 usages :
1. `WebSessions.cipher = Fernet(key)` (`web_sessions`, `login_states` dans `web.sqlite3`).
2. `Governance.codec = StorageCodec(key)` -> chiffrement Fernet des sessions/checkpoints (`sessions.sqlite`) **et** `StorageCodec.subject(subject) = HMAC(key, 'session-owner:' + subject)` stocké dans `sessions.owner` et `private_format.key_id`.
3. `Governance.actor(subject) = HMAC(key, 'quota:' + subject)` stocké dans `usage.actor`, `jobs.actor`, `audit.actor` et **`erased_subjects.actor`** (`governance.sqlite3`).
4. `Photos.cipher = Fernet(key)` et `Photos.owner(subject) = HMAC(key, 'photo-owner:' + subject)` (`photos.sqlite3`).

**Conséquences si l'on changeait naïvement la clé :**
- Toutes les `web_sessions` et `login_states` existantes échoueraient à la lecture (`InvalidToken` -> `503 AUTHORITY_UNAVAILABLE`!).
- `SessionStore.__init__` comparerait `private_format.key_id` au nouveau HMAC et **refuserait de démarrer** (`CONSISTENCY_FAILED` dans `sessions.py:99-103`) s'il reste une seule ligne dans `sessions`.
- `Governance.actor(subject)` changerait pour un sujet déjà effacé : **le marqueur `erased_subjects` ne correspondrait plus** et un ancien sujet effacé retrouverait l'accès (`assert_not_erased` contourné) !
- Les photos non expirées dans `photos.sqlite3` deviendraient inaccessibles (`ACCESS_DENIED` / `InvalidToken`).

**Stratégie de migration sûre et rétrocompatible recommandée :**
- Introduire une variable distincte optionnelle pour l'HMAC d'identité/sujet (`MAINTIDOC_SUBJECT_HMAC_KEY`, ou liste `MAINTIDOC_SUBJECT_HMAC_KEYS` pour vérification multi-clés sur `erased_subjects` et `private_format`) **avec repli déterministe sur la clé historique** (ou dérivation HKDF opt-in pour les nouveaux déploiements) afin de ne jamais casser les marqueurs `erased_subjects` ni `private_format` existants.
- Remplacer `Fernet(key)` par `MultiFernet([Fernet(k) for k in keys])` (liste séparée par `,`, première clé = clé active de chiffrement, suivantes = anciennes clés conservées pour déchiffrement pendant la fenêtre de rétention `<= 3600s` + re-chiffrement à l'écriture) dans `WebSessions`, `StorageCodec` et `Photos`.
- Ajouter une commande/étape explicite de rotation de clé (`rotate_encryption_keys`) et des tests prouvant qu'après rotation de la clé Fernet, les sessions actives déchiffrent sans erreur et **`erased_subjects` reste bloqué**.

### 6.2 Impact de migration `R-07` (MinIO non-root `1000:1000` sur volumes Docker)

Constat vérifié sur la station le `2026-12-19` par inspection en lecture seule (`docker run --rm -v <vol>:/data:ro alpine stat`) :
- Sur `maintidoc-ui-local_objects` et `maintidoc-p6s4-qualification_p6s4qual-objects`, le répertoire `/data`, `.minio.sys/`, `buckets/`, et tous les objets stockés sont détenus par **`0:0` (`root:root`)** avec permissions `755`/`644`.
- `docker/s1/Dockerfile.minio` définit déjà `USER 1000:1000`, mais `docker/s1/compose.yaml:18` et `docker/s4.yaml:16` l'écrasaient par `user: "0:0"`.
- **Risque si l'on retire `user: "0:0"` sans migration :** au prochain `docker compose up`, MinIO (`UID 1000`) démarrera sur `/data` appartenant à `0:0` (`drwxr-xr-x`) et **échouera immédiatement en `Permission denied`** sur `.minio.sys` et écriture d'objets.
- **Plan de migration sûr :**
  1. Conserver les preuves et volumes existants intacts avant toute action (`Backup-LocalState.ps1`).
  2. Fournir un script/conteneur `init` one-shot explicite (ou service `minio-init` opt-in / commande documentée `docker run --rm -v <vol>:/data alpine chown -R 1000:1000 /data`) à exécuter lors de la bascule d'un volume existant.
  3. Pour les **nouveaux** volumes Docker vides, Docker initialise `/data` avec `1000:1000` automatiquement dès que `user: "0:0"` est retiré.

---

## 7. Point d'arrêt Étape 1 (LEARN) — historique

L'Étape 1 a été validée par le propriétaire le `2026-12-19` (« Go for Step 2 ») ; l'Étape 2 (scans + triage + liste finale ordonnée des correctifs) est documentée dans [S6_SCAN_REPORT.md](S6_SCAN_REPORT.md) et `data/phase5/s6/scans/`.

---

## 8. Arbitrage propriétaire Étape 3 (`2026-12-19`) — Risques résiduels acceptés, audit Pillow et ré-estimation GPU P5-S7

### 8.1 Risques résiduels acceptés par écrit (`2026-12-19`)

| ID | Décision | Date | Raison | Point de révision |
|---|---|---|---|---|
| **R-02c** | **ACCEPTÉ (risque résiduel)** | `2026-12-19` | Fuite inter-groupes réfutée empiriquement par `tests/test_security_s6_r02c.py` (`test_r02c_cross_group_corpus_sources_and_listing_fail_closed`, `2 passed`) ; seule l'absence d'appel `ContentGuard.inspect` sur `corpus_sources`/`listing` au sein d'un groupe déjà autorisé subsiste (`E=2, I=2, Score=4`). | **Phase 7** (avant toute ouverture multi-groupes / réseau) |
| **`filelock==4.2.4`** (`30` CVEs, fix `4.3.0`) | **ACCEPTÉ (risque résiduel)** | `2026-12-19` | Chemins vulnérables inutilisés (`ReadWriteLock`, `SoftReadWriteLock`, `StrictSoftFileLock`, `SoftFileLock`, `AsyncReadWriteLock`, répertoires POSIX partagés). Le dépôt utilise uniquement `FileLock` (`WindowsFileLock` via `msvcrt.locking`) dans des répertoires privés de confiance. | **Phase 7** ou lors d'un déploiement Linux / POSIX ou d'un upgrade contrôlé `4.3.0+` |
| **CVEs images Docker** (`minio`, `postgres`, `qdrant`, `keycloak`, `ocr-*`) | **ACCEPTÉ (risque résiduel)** | `2026-12-19` | Exposition strictement loopback (`127.0.0.1`) sous le profil P5-S4 actuel ; aucun port conteneur n'est exposé sur le réseau. | **Avant toute exposition réseau Phase 7** (rafraîchissement des images, migration hors MinIO communautaire archivé, rebuild OCR avec `pillow>=13` et `USER` non-root) |
| **Volumes MinIO existants en `0:0` (`R-07`)** | **ACCEPTÉ (risque résiduel)** | `2026-12-19` | Le propriétaire a décidé de ne pas sauvegarder ni migrer (`chown`) les volumes Docker existants (`29` volumes `maintidoc*objects`, tous `0:0 755 /data`). Ils continuent de tourner en `user: "0:0"` via l'override explicite `docker/minio-legacy-root.override.yaml` ; le non-root `1000:1000` s'applique uniquement aux **nouveaux** volumes. | **Phase 7, avant toute exposition réseau** (sauvegarde + migration `chown -R 1000:1000` ou recréation sur nouveaux volumes) |

### 8.2 Audit des 42 CVEs `pillow==12.3.0` visant les décodeurs JPEG / PNG / WEBP

Source : `data/phase5/s6/scans/pip-audit-venv.json` (`pillow==12.3.0`, correctif amont `13.0.0`). **Aucune mise à niveau de Pillow effectuée sans décision propriétaire.**

- **WEBP :** **0 CVE** sur le décodeur WEBP (`libwebp` / `WebPImagePlugin`).
- **JPEG / PNG / métadonnées EXIF atteignables (3 CVEs sur décodeurs/parsing d'entrée JPEG/PNG + 1 encodeur JPEG + 1 FlashPix JPEG) :**
  1. **`CVE-2026-112399` (`GHSA-5xm2-6676-qcp9`, PNG/APNG — décodeur)** : `PngImageFile._seek()` (APNG background disposal) alloue le canevas complet *avant* le contrôle `decompression_bomb_check` dès `Image.open()` (126 octets déclarant `22000×22000` -> ~1,9 Go). **Atteignable** via `Photos.put` tant que Pillow `12.3.0` est installé, car `formats=('JPEG','PNG','WEBP')` autorise PNG/APNG.
  2. **`CVE-2026-96643` / `PYSEC-2026-4342` (`GHSA-g4qv-2jxx-769h`, PNG eXIf / `Exif.load()` — parsing EXIF)** : `PngImagePlugin` accepte un chunk `eXIf` non borné ; `Exif.load()` effectue des copies quadratiques, atteignable via `getexif()` / `exif_transpose()`. (Non appelé par `Photos.put` aujourd'hui, mais présent si appelé ailleurs).
  3. **`CVE-2026-112403` / `PYSEC-2026-4332` (`GHSA-8g5g-8vmr-9782`, JPEG — décodeur `draft()`/`thumbnail()`)** : `ImagingJpegDecode` écrit une scanline pleine largeur dans un tampon dimensionné pour `draft()` sur un JPEG SOF3 8-bit lossless avec `libjpeg-turbo 3.x`. **Non atteint directement par `Photos.put`** si `draft()`/`thumbnail()` n'est pas appelé (à vérifier dans le code — voir rapport Étape 3).
  4. **`CVE-2026-96778` (`GHSA-g7cr-3p24-7wf7`, JPEG — *encodeur* `ImagingJpegEncode`)** : dépassement tampon lors de l'écriture d'un commentaire JPEG après un profil ICC saturant le tampon 64 Ko. **Encodeur uniquement**, non atteignable tant que `save()` ne recopie pas `icc_profile` + `comment` non fiables.
  5. **`CVE-2026-112398` / `PYSEC-2026-4330` (`GHSA-5x8w-8jj5-q52h`, FlashPix JPEG-tile)** : décodeur FPX/OLE2 — **bloqué** par `formats=('JPEG','PNG','WEBP')`.
- **Autres 37 CVEs** : formats TIFF (`_decodeTile`, `TiffDecode.c`, `TiffImagePlugin`, encodeur libtiff), GIF, PDF (`PdfParser`), EPS/Ghostscript, BMP (`BmpRleDecoder`), WMF/EMF, MSP, XBM, PPM/PGM, Spider, MPO/DCX/MIC/PSD, TarIO, Arrow export, FreeType stroker, `Image.merge()`, `ImagingScaleAffine`, `P;2L`/`P;4L` raw decoders, OpenJPEG (`GHSA-78g4-xqwv-q3g8`, JPEG2000). **Bloquées** sur `Photos.put` par `formats=('JPEG','PNG','WEBP')` ou non utilisées.
- **Décision en attente :** comme au moins **1 CVE décodeur PNG/APNG (`CVE-2026-112399`)** est atteignable avec `formats=('JPEG','PNG','WEBP')` (et `CVE-2026-96643` / `CVE-2026-112403` concernent PNG EXIF / JPEG `draft()`), un essai séparé de `pillow==13.0.0` (régression hors-ligne + `photo-control` live GPU) est proposé avant toute montée de version.

### 8.3 Ré-estimation des coûts P5-S7 en rejeux GPU live (mesures réelles I13 `data/phase6/s4/delivery-p6s4-i13/`)

Références mesurées (`data/phase6/s4/delivery-p6s4-i13/**/benchmark.json`) :
- `candidate` (50 cas) : `1293,9 s` total (`~783,7 s` overhead/boot + `510,2 s` cas, médiane warm `9,6 s/cas`)
- `fresh-24` (24 cas) : `931,5 s` total (`~733,2 s` overhead + `198,3 s` cas, médiane warm `8,4 s/cas`)
- `holdout` (12 cas) : `347,7 s` total (`~227,7 s` overhead + `120,0 s` cas, médiane warm `10,7 s/cas`)
- `cross-document` (6 cas) : `277,7 s` total (`~223,2 s` overhead + `54,5 s` cas, médiane warm `8,3 s/cas`)
- `multimodal` (8 cas) : `455,5 s` total (`~342,1 s` overhead + `113,4 s` cas, médiane warm `15,7 s/cas`)
- `photo-control` (2 cas) : **`443,0 s` total** (`~157,6 s` overhead + `13,1 s` cas 1 + **`272,3 s` cold uploaded-photo** cas 2)
- `residency` (6 cas) : `325,4 s` total (`~233,7 s` overhead + `91,7 s` cas, médiane warm `14,6 s/cas`)
- Suite complète I13 (7 lancements, 108 cas) : **`4074,7 s` (~68 min)**.

| ID | Impact P6 | Ce qui doit être rejoué sur GPU live (cold start + cas) | Coût estimé P5-S7 (GPU live) |
|---|---|---|---|
| **R-02a** | **Oui** | Cold start + sous-jeu ciblé `actuation` / questions légitimes interrogatives (`~4–6` cas) pour vérifier 0 faux refus avant modèle | **~5–7 min** (1 cold start ~4 min + 4–6 cas × ~10 s) |
| **R-02b** | **Oui** | Cold start + suites `candidate` (50 cas) + `multimodal` (8 cas) pour vérifier 0 faux positif `ContentGuard` sur questions/passages/réponses P6 | **~29–30 min** (~21,6 min `candidate` + ~7,6 min `multimodal` ; ou ~68 min si suite I13 complète `fresh-24`/`holdout`/`cross-document`/`residency` rejouée) |
| **R-08** | **Oui** | Cold start + `photo-control` (2 cas incluant cold photo `272 s`) + contrôle `is_repaired` sur les 17 PDF du corpus P6 (CPU/ingestion) | **~8–10 min** (`photo-control` `7,4 min` mesuré + vérif 17 PDF `~1–2 min`) |
| **R-04** | **Oui** | Cold start + 1 documentary question end-to-end smoke test verifying default `local-v1` allows Qdrant, PostgreSQL, MinIO, Ollama, OCR workers, and Keycloak | **~4–5 min** |
| **R-09** | **Oui** *(uniquement si `MAINTIDOC_VLM_DIGEST` activé)* | `OFF` par défaut -> **0 min GPU** si désactivé ; si activé en P5-S7 : 1 cold start + 1 cas Ollama `/api/tags` | **0 min** (défaut OFF) / **~4–5 min** (si activé) |
| **R-02c** | *(Accepté résiduel)* | Non corrigé en Étape 3 | **0 min** |

*(Remarque : en regroupant `R-02a` + `R-02b` + `R-04` + `R-08` dans une même campagne P5-S7, une passe I13 complète + `photo-control` représente **~68 min** mesurées sur GPU local ; ne pas compter `~1–2 min` de tests unitaires comme coût P5-S7.)*

### 8.4 Audit des connexions `R-04` sous profil par défaut `local-v1` & politique volumes `R-07`

| Service | Hôte / Port(s) observés | Autorisé sous `local-v1` par défaut ? | Site de code / remarque |
|---|---|---|---|
| **Qdrant** | `127.0.0.1:6337` (S1/défaut), `16390` (ui-local), `16347..16354` (S4 slots 0..7) | **Oui** (`PORTS`) | `vectors.py:27`, `manual_processing.py:137`, `s4_runtime.py:17` |
| **Qdrant (P6 qualif)** | `127.0.0.1:26390` | **Oui (patché par runner)** | `run_p6s4_qualification.py:127` ajoute `{25490, 29190, 26390}` à `outbound.PORTS` |
| **PostgreSQL** | `127.0.0.1:55431` (S1), `15490` (ui-local), `15441..15448` (S4 slots 0..7) | **Oui** (`POSTGRES_PORTS`) | `demo_s1.py:16`, `manual_processing.py:31`, `s4_runtime.py:17` |
| **PostgreSQL (P6 qualif)** | `127.0.0.1:25490` | **Oui (patché par runner)** | `run_p6s4_qualification.py:120-122` remappe `25490` vers `15490` |
| **MinIO** | `127.0.0.1:59001` (S1), `19190` (ui-local), `19101..19171` pas 10 (S4 slots 0..7) | **Oui** (`PORTS`) | `demo_s1.py:17`, `manual_processing.py:131`, `s4_runtime.py:17` |
| **MinIO (P6 qualif)** | `127.0.0.1:29190` | **Oui (patché par runner)** | `run_p6s4_qualification.py:127` ajoute `{25490, 29190, 26390}` à `outbound.PORTS` |
| **Ollama** | `127.0.0.1:11435` | **Oui** (`PORTS`) | `assistant_service.py:58,518` |
| **Keycloak** | `127.0.0.1:18507` | **Oui** (`PORTS`) | `prepare_s2.py:18,59` |
| **OCR workers** | `stdin`/`stdout` + fichiers temporaires locaux | **Sans socket TCP** | `ingestion/worker.py`, `assistant/worker.py` (`helper_offline()` sous `offline-v1`) |

- **Volumes Docker MinIO (`R-07`) :** journal dry-run archivé dans `data/phase5/s6/r07-minio-dryrun.log` (SHA-256 : `380cc00a217f5e89362fa3646411169a67fd4780f61c9b277c5eb328ba99316f`). **Aucun `chown` exécuté** (décision propriétaire du `2026-12-19` : pas de sauvegarde ni de migration sur les 29 volumes existants ; risque résiduel accepté jusqu'en Phase 7 avant toute exposition réseau). Le non-root `1000:1000` s'applique aux **nouveaux** volumes uniquement.
  - **Démarrer `maintidoc-p6s4-qualification` avec l'override explicite `0:0` :**
    ```powershell
    # Cas 1 : redémarrer les conteneurs existants (conservent déjà Config.User="0:0")
    docker start maintidoc-p6s4-qualification-postgres-1 maintidoc-p6s4-qualification-minio-1 maintidoc-p6s4-qualification-qdrant-1

    # Cas 2 : (re)créer via Docker Compose sur un volume existant 0:0
    docker compose -p maintidoc-p6s4-qualification `
      -f docker/s4.yaml `
      -f docker/minio-legacy-root.override.yaml `
      up -d
    ```

