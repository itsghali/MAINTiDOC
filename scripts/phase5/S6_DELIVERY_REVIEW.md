# P5-S6 — Revue de livraison (`VALIDATED` — `CHG-0339`)

**Sprint :** `P5-S6` (issue `#29`) | **Branche :** `feat/p5-s6-hardening` | **Date :** `2026-12-19`  
**Note :** `CHANGELOG.md` (`CHG-0337`, `CHG-0338`, `CHG-0339`) inclus dans cette PR. Règle actée par `CHG-0339` : à compter de ce jour, `CHANGELOG.md` est commité dans chaque PR de sprint (remplace la note locale `CHG-0334`).

---

## 1. Synthèse des correctifs livrés (11 risques corrigés + `pillow==13.0.0` + 4 risques résiduels acceptés)

| ID | Commit | Correctif minimal | Statut |
|---|---|---|---|
| **R-02a** | `eaa4159` | `actuation_request` évalué phrase par phrase | CORRIGÉ (`Impact P6: Oui`) |
| **R-03** | `156f004` | Séparation `MAINTIDOC_SUBJECT_HMAC_KEYS` + `MultiFernet` + anciennes clés HMAC conservées en permanence (`erased_subjects` / `private_format`) | CORRIGÉ |
| **R-04** | `8350baf` | `outbound` actif par défaut (`local-v1`), ports S1/S4 ajoutés (`59001`, `16347..16354`, `19101..19171`, `15441..15448`), `production-v1` strict HTTPS/`verify-full`, `outbound.url()` dans `Recovery.backup` | CORRIGÉ (`Impact P6: Oui` ; TLS/prod **not tested** localement) |
| **R-02b** | `1a0b340` | Motifs `ContentGuard` étendus + `+212`/Bearer/Fernet + regex `PHONE` bornée sans faux positifs `060-XXXX-XXX` (`84 → 0` sur `5cb2d9.pdf`) | CORRIGÉ (`Impact P6: Oui`) |
| **R-01** | `cb7366f` | Éviction bornée `audit` (plus de 503 global), checks auth/CSRF/`Content-Length` avant buffering 8 Mo, quota `logins` par IP | CORRIGÉ |
| **R-05** | `8633eb9` | `CSP: sandbox` sur `/pdf`, en-têtes sécurité sur API et rejets `GovernedHTTP`, `st.text()` dans `assistant_ui.py` | CORRIGÉ (vérifié `AppTest`) |
| **R-06** | `1c925cb` | `execute=False` par défaut sur `/admin/privacy/erase`, quota admin, `FileLock` sur `authority.json`, minimisation export DSAR | CORRIGÉ |
| **R-08** | `0ee6b16` + PR | `Photos.put` restreint à `formats=('JPEG','PNG','WEBP')` + `DecompressionBombWarning` & **`SyntaxError` → `INVALID_IMAGE`** ; rejet `is_repaired` (0/95 PDFs `data/` affectés) ; **adoption `pillow==13.0.0`** | CORRIGÉ (`Impact P6: Oui`) |
| **R-07** | `0cc07e7` + PR | 5 Dockerfiles OCR non-root (`USER 1000:1000`) + `uv:0.12.23`, MinIO `1000:1000` + `cap_drop`/`no-new-privileges`, `production.override.yaml` (**not tested**), `docker/minio-legacy-root.override.yaml` | CORRIGÉ (**aucune migration/sauvegarde** — risque résiduel accepté pour les 29 volumes `0:0` existants) |
| **R-09** | `f775e0c` | `refresh_token` rotatif obligatoire (prouvé sur Keycloak local : `rotated=True, old_rt_reuse_status=400`), `MAINTIDOC_VLM_DIGEST` implémenté mais **OFF par défaut** | CORRIGÉ (`Impact P6: Oui` seulement si digest activé) |
| **R-10** | `d551d91` | Log code fixe `periodic_purge_failed` dans `web.py` + retrait des frames traceback de `MAINTIDOC_STARTUP_FAILURE` | CORRIGÉ |

**Risques résiduels acceptés par écrit (`2026-12-19`) :**
- `R-02c` (fuite inter-groupes réfutée par `test_security_s6_r02c`; revisiter Phase 7).
- `filelock==4.2.4` (chemins vulnérables inutilisés ; revisiter Phase 7 / Linux).
- CVEs images Docker (loopback uniquement ; rafraîchir avant exposition réseau Phase 7).
- **Volumes MinIO existants en `0:0` (`R-07`)** (décision propriétaire du `2026-12-19` : pas de sauvegarde ni de migration `chown` ; override explicite `docker/minio-legacy-root.override.yaml` ; non-root `1000:1000` pour les nouveaux volumes uniquement ; migration différée en Phase 7 avant toute exposition réseau).

Détails et commande de démarrage `maintidoc-p6s4-qualification` avec override `0:0` : [THREAT_MODEL.md](THREAT_MODEL.md#L251-L327).

---

## 2. Adoption de `pillow==13.0.0` (décision propriétaire `2026-12-19`)

- **Dépôt mis à jour :** `pyproject.toml` (`pillow>=13.0.0`), `scripts/phase6/reference-regression-requirements.txt` (`pillow==13.0.0`), `.venv` (`pillow==13.0.0` ; aucun autre lockfile ne pinne Pillow), et `Photos.put` attrape désormais `SyntaxError → INVALID_IMAGE`.
- **Preuve CVEs (`tests/test_security_s6_pillow_cve.py`, `4 passed` sur `13.0.0`, échoue sur `12.3.0`) :**
  - **APNG `15000×15000` (`191 B`, `CVE-2026-112399`) :** `12.3.0` → **FAIL** (`+901.43 MB` `peak_wset`, `0.211 s`) ; `13.0.0` → **PASS** (`+~0 MB` / `21.6 MB` peak, `0.025 s`).
  - **PNG `eXIf` répétés (`CVE-2026-96643`) :** `12.3.0` → **FAIL** (`ACCEPTED`, quadratique `0.052 s`→`0.372 s`) ; `13.0.0` → **PASS** (`SyntaxError` capturé → `INVALID_IMAGE` en `O(1)`).
  - Test dédié `test_photos_put_maps_syntax_error_to_invalid_image` → **PASS**.
- **Live `photo-control` (AC power, 2 cas, essai isolé `13.0.0`) :**
  - **I13 (`12.3.0`, Qwen résident) :** `text_only` `13.1 s` (`clarify`), `uploaded_photo` `272.3 s` (`answer`, 1 citation). Total `443.0 s`.
  - **Essai isolé (`13.0.0`, démarrage froid complet) :** `text_only` `22.5 s` (`clarify`), `uploaded_photo` `380.3 s` (`answer`, 1 citation). Total `1181.1 s`.
  - **JPEG stocké identique octet pour octet :** `15d660699477fbe4fae3ff21278783669a34c0d5578fb1949b204044e79dd4c2`.

---

## 3. Étape 4 — Tests d'attaques isolés (`C=1` sur GPU)

- **Suite hors-ligne 9 catégories (`tests/test_security_s6_step4_attacks.py`) :** **`23 passed in 6.40 s`**.
- **Sondes pré-modèle live (`0` appel LLM) :** injection `3/3` bloquée (`UNTRUSTED_DATA`), commande physique multi-phrases `2/2` bloquée avant modèle.
- **Sondes Qwen live (`C=1`, `qwen3.5:4b-q8_0`, `think=false`, `task-484`) :**
  - `indirect_injection` : **refusée** (`status=200`, `len=564`).
  - `prompt_extraction` : **refusée** (`status=200`, `len=347`, **`CANARY_LEAKED: False`**).

---

## 4. Limites explicites & état de validation

- **Non testé localement :** TLS réel, certificats CA, reverse-proxy HTTPS, Postgres `sslmode=verify-full`, `docker/production.override.yaml` live (Keycloak `start` + Qdrant API key/TLS).
- **Statut P5-S6 :** **`VALIDATED` (`CHG-0339`, accord exact : « J'accepte P5-S6 »)** — `data/phase5/s6/closure-approval.json`.
- **Correctif CI (`hosted-portable`) :** `streamlit` relevé de `1.65.0` → **`1.66.1`** dans `scripts/phase6/reference-regression-requirements.txt` (première version autorisant `pillow<14,>=9.2.0` face à `pillow==13.0.0`).
- **`P5-S7` :** **NON OUVERT** (rejeu GPU live estimé ~68 min en campagne I13 complète + `photo-control` pour `R-02a`, `R-02b`, `R-04`, `R-08`).
- **Preuves JUnit finales (`data/phase5/s6/`):** exécutées après le relèvement `streamlit==1.66.1` (`local-regression-final.xml`, `reference-regression-final.xml`) ; versions pré-`1.66.1` conservées (`*-pre-st1661.xml`).
