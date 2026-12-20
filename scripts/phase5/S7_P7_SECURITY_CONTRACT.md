# Contrat de sécurité et de confidentialité pour la Phase 7

**Statut :** `MANDATORY / PRE-CONDITION FOR PHASE 7` (`CHG-0340`, issue `#30`).  
Ce contrat consolide les exigences de P5-S5 ([PRIVACY_COMPLIANCE.md](PRIVACY_COMPLIANCE.md)), P5-S6 ([THREAT_MODEL.md](THREAT_MODEL.md), [S6_DELIVERY_REVIEW.md](S6_DELIVERY_REVIEW.md)) et P5-S7. **La Phase 7 reste soumise à son propre accord de cadrage propriétaire (CHG-0203) et à la livraison étendue Phase 5 acceptée séparément.**

---

## 1. Prérequis d'infrastructure hérités de P5-S6 / P5-S7 (bloquants avant toute exposition réseau)

1. **Migration différée des volumes MinIO existants (`R-07`) :**
   - État actuel : les `29` volumes Docker MinIO existants appartiennent à `0:0` et tournent via `docker/minio-legacy-root.override.yaml` (risque résiduel accepté en P5-S6 jusqu'en Phase 7).
   - **Obligation Phase 7 (avant toute exposition réseau) :** sauvegarde externe vérifiée (`scripts/ops/Backup-LocalState.ps1` vers un disque sain distinct de `C:`/`D:`), puis migration `chown -R 1000:1000` (`scripts/phase5/migrate_minio_volume_uid.ps1`) ou recréation sur nouveaux volumes non-root `1000:1000`. Retirer `minio-legacy-root.override.yaml` en profil production.
2. **Rafraîchissement des images Docker & abandon de MinIO communautaire archivé (`R-07`) :**
   - État actuel : CVEs images (`minio`, `postgres`, `qdrant`, `keycloak`, `ocr-*`) acceptées uniquement en loopback `127.0.0.1`.
   - **Obligation Phase 7 (avant toute exposition réseau) :** rafraîchir les images de base avec scan Trivy reproductible, reconstruire les images OCR avec `pillow>=13.0.0` (et `protobuf` épinglé proprement dans les images `ppocrv6*` isolées) et `USER 1000:1000`, et planifier la migration hors MinIO communautaire archivé (ou maintien sous isolation stricte documentée).
3. **Activation et qualification réelle du profil production (`R-04` / TLS) :**
   - Certificats TLS / CA réels, reverse-proxy HTTPS (`HSTS`, `CSP`, `X-Frame-Options`, `X-Content-Type-Options`), Keycloak `start` en HTTPS, PostgreSQL `sslmode=verify-full`, Qdrant avec clé API + TLS, `docker/production.override.yaml` testé de bout en bout.
   - `MAINTIDOC_VLM_DIGEST` activé et vérifié si un verrouillage cryptographique strict des poids Ollama est exigé en production.
4. **Révision des risques résiduels P5-S6 :**
   - Réévaluer `R-02c` (`ContentGuard.inspect` sur `corpus_sources`/`listing`) avant ouverture multi-groupes ou réseau.
   - Réévaluer `filelock==4.2.4` avant tout déploiement Linux/POSIX (upgrade contrôlé vers `4.3.0+`).
   - Résoudre l'état du volume `D:` (`exFAT`, `Full Repair Needed` / `Dirty`) via sauvegarde vérifiée sur support distinct avant toute opération de réparation ou migration.
   - Garder `paddlepaddle-gpu==2.6.2` hors du runtime applicatif Phase 7 (décision propriétaire `« no paddle in it »`).

---

## 2. Clients Web, Desktop (Tauri 2) et Mobile (React + TypeScript + Vite)

| Domaine | Exigence obligatoire Phase 7 |
|---|---|
| **Authentification & sessions** | OIDC Authorization Code + PKCE via BFF serveur pour Web ; stockage OS sécurisé (Keychain / Keystore / Credential Manager) pour tokens/secrets natifs Desktop/Mobile. **Aucun JWT brut en `localStorage`/`sessionStorage`.** Rotation obligatoire des `refresh_token` (`R-09`). |
| **Cookies, CSRF & CORS** | Cookies `HttpOnly`, `Secure` (HTTPS), `SameSite=Lax`/`Strict` ; protection CSRF sur toute mutation ; origine CORS stricte (zéro wildcard `*`). |
| **Isolation de groupe & ACL** | Toutes les recherches, citations, PDF, photos et lectures MCP sont re-filtrées **côté serveur** à partir de l'identité courante et des groupes autorisés. Jamais de confiance dans un `group`/`role`/`subject` envoyé par le client. |
| **Rendu sécurisé & XSS** | `CSP` stricte (dont `CSP: sandbox` sur `/pdf`, `R-05`), zéro `dangerouslySetInnerHTML` sur sorties LLM/OCR/MCP, échappement systématique du Markdown et des citations. |
| **Validation d'entrée & quotas** | Validation stricte des fichiers déposés (images `JPEG`/`PNG`/`WEBP` sous `pillow>=13.0.0`, PDF non réparés/corrompus refusés), `Content-Length` vérifié avant mise en mémoire, quotas par utilisateur/IP (`R-01`), aucun contournement client. |
| **Approbation humaine exacte** | Aucune création de ticket MCP ni action sensible sans **prévisualisation exacte**, liaison cryptographique `(utilisateur, contenu, révision, droits)` et geste explicite de l'utilisateur dans l'UI authentifiée. |

---

## 3. Médias temps réel : caméra, microphone, vidéo en direct, voix et avatar (`EXT-INT-010`)

1. **Permissions à la demande uniquement :** caméra et micro demandés uniquement au clic explicite sur appel vocal/vidéo, jamais au démarrage ni en arrière-plan.
2. **Information préalable en français :** banner clair indiquant que le flux sert exclusivement au tour d'assistance en cours.
3. **Confidentialité & non-enregistrement par défaut :** enregistrement audio/vidéo **OFF par défaut** côté client et côté serveur média (ex. LiveKit auto-hébergé). Tout enregistrement futur exigerait un consentement explicite, un chiffrement au repos, une notice dédiée et une durée de rétention bornée.
4. **Minimisation par tour (`turn_id`) :** seules les frames strictement nécessaires au tour oral courant sont transmises au VLM ; aucun stockage permanent de flux vidéo brut ; fichiers audio temporaires ASR/TTS supprimés dès la fin du tour et couverts par `privacy.purge_runtime`.
5. **Arrêt matériel effectif & révocation :** fin d'appel ou révocation de session appelle immédiatement `MediaStreamTrack.stop()` et ferme la salle média côté serveur (extinction vérifiée du voyant caméra/micro).
6. **Garde-fou avatar & synthèse vocale :** l'avatar et le TTS **ne prononcent/n'animent que la réponse finale vérifiée** (jamais de texte brut non vérifié ni de données issues de documents hors groupe).
7. **Abstention & commande physique :** le mode vocal/vidéo conserve intégralement la garde `actuation_request` (zéro commande machine) et l'abstention lorsque les preuves sont insuffisantes.

---

## 4. Canal complémentaire Telegram (`EXT-INT-*`, si maintenu au cadrage Phase 7)

1. **Appairage sécurisé :** liaison `telegram_user_id ↔ subject` uniquement via défi à usage unique émis depuis une session MAINTiDOC authentifiée (expiration courte, anti-rejeu) ; révocation immédiate à la demande.
2. **Transparence de transfert (Loi 09-08 / CNDP) :** avertissement explicite avant activation indiquant que les messages, photos et réponses transitent et restent stockés sur les serveurs tiers Telegram ; **la révocation locale dans MAINTiDOC n'efface pas les copies déjà présentes chez Telegram**.
3. **Restrictions de capacité :** **aucune approbation ni création directe de ticket MCP depuis Telegram** (lecture/brouillon uniquement, ou renvoi vers l'UI authentifiée). Aucun envoi automatique de PDF complets ni de secrets techniques.
4. **Filtrage et quotas :** même `ContentGuard`, même contrôle ACL serveur, même limite de taux par utilisateur lié.

---

## 5. Matrice des tests obligatoires sur appareils et canaux réels en Phase 7

Les scénarios ci-dessous sont marqués **`NOT TESTED` en P5-S7** (absence de clients Phase 7 et d'infrastructure TLS/mobile locale) et **doivent être exécutés sur appareils et canaux réels avant la livraison Phase 7** :

| Catégorie | Appareil / Canal réel | Scénario de vérification obligatoire | Preuve attendue |
|---|---|---|---|
| **TLS / Profil production** | Reverse-proxy HTTPS + Keycloak `start` + Postgres `verify-full` + Qdrant TLS | Rejet HTTP clair, certificat valide, HSTS/CSP actifs, rotation clé/certificat, redémarrage conteneurs non-root | Rapport curl/TLS + scan `testssl`/Trivy |
| **Desktop (Tauri 2)** | Poste Windows (et macOS/Linux si ciblés) | Stockage OS des jetons, Deep-link OIDC PKCE, permissions micro/caméra OS, `MediaStreamTrack.stop()` (voyant éteint), arrêt propre | Captures + log OS/réseau |
| **Mobile (Android / iOS si ciblé)** | Téléphone réel sur réseau Wi-Fi/4G distinct | Cycle permission micro/caméra refus/acceptation/révocation, mise en arrière-plan (coupure micro/caméra immédiate), lecture citations + zoom photo, reconnexion après coupure réseau | Vidéo/captures + log serveur |
| **Web (navigateurs)** | Chrome / Edge / Firefox récents | Cookie `Secure`/`HttpOnly`, CSRF refusé, CSP sandbox `/pdf`, XSS sur sortie Markdown/OCR hostile, renouvellement silencieux `refresh_token` | Trace navigateur + tests E2E Playwright |
| **Appel vidéo/voix temps réel** | Micro + caméra réels + LiveKit local | Synchronisation image caméra ↔ tour oral, réponse citée vérifiée, enregistrement OFF vérifié (0 fichier média résiduel), coupure session en cours d'appel = extinction immédiate | Audit disque post-appel + journal latence |
| **Telegram (si retenu)** | Compte de test fictif + bot de test isolé | Appairage défi unique, refus de rejeu, révocation locale (refus immédiat), refus de création directe de ticket MCP, vérification avertissement transfert | Journal serveur + capture bot fictif |
| **Migration MinIO `0:0 → 1000:1000`** | Volumes de test clonés depuis sauvegarde vérifiée | `Backup-LocalState.ps1` vers disque sain, migration `chown`, démarrage sans `minio-legacy-root.override.yaml`, intégrité SHA-256 des objets | Manifestes SHA-256 avant/après |

---

## 6. Vérification contre P7-S1 Web livré (`CHG-0345` / `CHG-0346`, révision `de94c11`)

| Exigence du contrat | État P7-S1 livré | Preuve / Écart |
|---|---|---|
| **Auth Web OIDC PKCE + cookies `HttpOnly` + sans JWT en `localStorage`** | **PASS** (loopback HTTP) | `keycloak-live/summary.json` (`13/13 PASS`, `demo-tech-a` fictif). Flag `Secure` HTTPS reste `NOT TESTED` (sans TLS local). |
| **CSRF + contrôle `Origin` strict sur mutations** | **PASS** | `csrf_missing_refused=403`, `bad_origin_refused=403`, `post_logout_refused_401` (`401`/`401`). |
| **CSP stricte UI + `CSP: sandbox` et `nosniff` sur `/pdf` (`R-05`)** | **PASS** | CSP exacte sur `/` et reload ; `/pdf` retourne `Content-Security-Policy: sandbox` + `X-Content-Type-Options: nosniff`. |
| **Isolation serveur / re-autorisation à chaque lecture (`Documentary.load`)** | **PASS** | Suite sécurité + P7-S1 (`895 passed`) + `verify_s1.py` (`18/18 PASS`) + Cas 3 reload live `PASS`. |
| **Grounding, citations exactes, Option B sans preuve orpheline** | **PASS** (mécanique) | `108/108` requêtes P6 `de94c11` (`100%` provenance, `100%` quotes exactes) ; limite sémantique critique 4B Cas 2 (`S2` vs `S5`) enregistrée (`CHG-0344`). |
| **Garde `actuation_request` pré-modèle** | **PASS** | `test_actuation_guard.py` + `I40` (`physical_control_request==True`, 0 appel modèle/MCP). |
| **Confidentialité `conversations.sqlite3` (chiffrement, HMAC, purge, DSAR)** | **PASS** (écart mineur export photo) | `S7-INC-01-resumed-de94c11` (`PASS`). Observation mineure : `export_subject_data` retourne `photos_count=0` vs `erase_subject_data` `photos_deleted=1`. |
| **Desktop (Tauri 2), Mobile (Android/iOS), médias temps réel (`EXT-INT-010`), Telegram** | **`NOT TESTED` / différés** | Hors périmètre Web P7-S1 (`CHG-0342`/`CHG-0345`). |
| **TLS / `docker/production.override.yaml` & migration MinIO `0:0 → 1000:1000`** | **`NOT TESTED` / différés** | Certificats CA/clés absents localement ; MinIO existant reste sous `minio-legacy-root.override.yaml`. |
