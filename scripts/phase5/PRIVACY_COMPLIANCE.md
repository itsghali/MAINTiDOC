# Phase 5 (P5-S5) — Dossier Confidentialité et Conformité (Loi 09-08 / CNDP / RGPD)

> **Avertissement / Disclaimer (`PROPOSED / GOVERNANCE`):** Ce document est un travail d'ingénierie et de gouvernance documentaire préparé dans le cadre du sprint P5-S5 ([extension sécurité](SECURITY_EXTENSION.md), issue `#28`). **Il ne constitue pas un avis juridique (*not a lawyer's opinion*).** Aucune certification réglementaire, conformité légale définitive ni dépôt officiel auprès de la CNDP n'est revendiqué ou effectué par ce dossier.

**Ouverture du sprint :** Accord propriétaire exact `« J'ouvre P5-S5 »` (`CHG-0334`, `data/phase5/s5/opening-approval.json`).  
**Sources primaires projet :** `Projet IA Générative Multi Modale V2.pdf` (§2 p. 1–2 : utilisateurs/tickets fictifs, expurgation/anonymisation des données personnelles ; §3 p. 2 ; §6 p. 5 ; §9 p. 6–7).  
**Sources juridiques officielles consultées le `2026-12-19` :**
- **Loi marocaine n° 09-08** relative à la protection des personnes physiques à l'égard du traitement des données à caractère personnel (Dahir n° 1-09-15 du 18 février 2009) et **décret d'application n° 2-09-165** du 21 mai 2009.
- **CNDP (Commission Nationale de Contrôle de la Protection des Données à Caractère Personnel) :** portail formalités et conditions — [cndp.ma/formalites](https://www.cndp.ma/formalites/) et [cndp.ma/conditions](https://www.cndp.ma/conditions/) (consultés le `2026-12-19`).
- **RGPD — Règlement (UE) 2016/679 :** texte officiel EUR-Lex — [eur-lex.europa.eu/eli/reg/2016/679/oj](https://eur-lex.europa.eu/eli/reg/2016/679/oj), notamment l'**Article 3** (champ d'application territorial : établissement dans l'UE ou offre de biens/services / suivi du comportement de personnes situées dans l'UE) (consulté le `2026-12-19`).

---

## 1. Inventaire des données et cartographie des flux (*DERIVED / MANDATORY* depuis SEC-001, SEC-006–008, DATA-005–007)

```mermaid
flowchart LR
    U["Technicien / Responsable (Fictif en démo)"] -->|"HTTPS / Loopback HTTP + Cookie BFF opaque"| API["FastAPI BFF & API (src/maintidoc/security/)"]
    API -->|"OIDC Code+PKCE / Introspection"| KC["Keycloak 26.8.2 (Identités, Groupes, Rôles)"]
    API -->|"Cookies/Login state (Fernet)"| WDB["web_sessions.sqlite"]
    API -->|"Quotas/Jobs/Audit (HMAC actor)"| GDB["governance.sqlite3"]
    API -->|"Sessions/Checkpoints (Fernet)"| SDB["documentary-v3/sessions.sqlite"]
    API -->|"Photos EXIF-stripped (Fernet)"| PDB["photos.sqlite3"]
    API -->|"Questions minimisées + ACL"| CORE["LangGraph + Retrieval + VLM Qwen3.5 (Local)"]
    CORE -->|"Lecture vecteurs / métadonnées / PDF"| STORES["PostgreSQL + Qdrant + MinIO"]
    CORE -->|"Spans filtrés (HMAC subject_ref)"| OBS["Observabilité (off par défaut / local JSONL / LangSmith EU opt-in)"]
    STORES -->|"Snapshots / WAL / Volumes"| BKP["Sauvegardes locales (Recovery / Backup-LocalState.ps1)"]
    U -.->|"Phase 7 PROPOSE (hors code S5)"| P7M["Caméra / Micro / Voix / Vidéo / Avatar (LiveKit local)"]
    U -.->|"Phase 7 PROPOSE (hors code S5)"| P7T["Telegram Bot API (Externe si retenu en Phase 7)"]
```

| Catégorie de données | Finalité | Lieu de stockage | Rétention | Accès autorisé |
|---|---|---|---|---|
| **Identité & droits (`Keycloak`)** : `sub`, rôles (`technicien`, `responsable_maintenance`), groupes documentaires, `jti`, `policy_stamp` | Authentification OIDC, contrôle d'accès documentaire et révocation (*FROM PDF §9 p. 6 ; DERIVED ADR-030*) | Volume Keycloak + export `authority_file` JSON + `web_sessions.sqlite` (chiffré Fernet) | Session web `3600 s` (configurable `Policy.retention_seconds`), `login_states` `300 s`, jeton Bearer `≤ 300 s` | Serveur FastAPI uniquement (aucun JWT exposé au navigateur BFF) |
| **Manuels PDF & extractions OCR** : PDF source, pages rendues, paragraphes, tableaux, figures, texte OCR | Base documentaire technique de maintenance (*FROM PDF §2, §4.1*) | MinIO (objets + SHA-256), PostgreSQL (`s1_documents`, `s1_generations`, `s1_pages`, `s1_elements`), Qdrant (vecteurs texte/visuels) | Durée de vie du corpus autorisé (hors purge automatique des données utilisateur) | Lecture filtrée côté serveur selon `authorized_groups` |
| **Passages RAG & prompts versionnés** | Sélection d'extraits prouvés et génération bornée (*FROM PDF §3, §4.2*) | `prompts/*.yaml` (versionnés Git), contexte en mémoire durant la requête | Éphémère en mémoire ; jamais journalisé en clair quand `mode=off` | Cœur applicatif Python et worker local offline |
| **Sessions documentaires & checkpoints LangGraph** | Reprise d'une demande ou pause d'approbation humaine (*DERIVED ADR-025/032*) | `documentary-v3/sessions.sqlite` (payloads et métadonnées de checkpoints chiffrés Fernet, `PRAGMA secure_delete=ON`) | `3600 s` par défaut (`Policy.retention_seconds`), purgé périodiquement (`60 s`) | Propriétaire authentifié (`owner` HMAC) après revalidation des droits et révision |
| **File de travaux, quotas & audit technique** | Admission bornée (202), quotas persistants, traçabilité fermée (*DERIVED ADR-032/033*) | `governance.sqlite3` (`jobs`, `usage`, `reservations`, `audit`, `erased_subjects`) | `jobs`: `3600 s` ; `usage`, `reservations`, `audit`: `86400 s` (`Policy.audit_seconds`) | Serveur uniquement (`actor` pseudonymisé par HMAC-SHA256) |
| **Photos déposées** | Analyse visuelle d'anomalie sur équipement (*FROM PDF §2 p. 1–2*) | `photos.sqlite3` (EXIF supprimé, JPEG re-encodé ≤ 1600 px, chiffré Fernet) | `3600 s` (`Policy.retention_seconds`) | Propriétaire authentifié uniquement (`owner` HMAC) |
| **Logs & traces d'observabilité** | Diagnostic de latence/pannes sans contenu métier (*DERIVED P3-LS / P5-S3*) | `data/observability/traces-*.jsonl` (mode `local`) ou LangSmith EU (mode `langsmith`, opt-in explicite) ; `off` par défaut | Mode `off` : `0` octet écrit ; mode `local` : borné à `10 Mo` / `10 000` événements, purge selon politique (`≤ 86400 s` recommandé) | Administrateur local ; identifiants pseudonymisés par HMAC (`MAINTIDOC_OBSERVABILITY_HMAC_KEY`) |
| **Sauvegardes & journaux WAL** | Reprise après incident matériel (`Recovery.backup()`, `scripts/ops/Backup-LocalState.ps1`, SQLite `-wal`) | Disque local / destination sauvegarde externe (`docs/`, `data/`, volumes Docker, `D:\models`) | Rotation manuelle opérateur (hors purge applicative automatique) | Opérateur / propriétaire du poste uniquement |
| **Preuves historiques & archives Streamlit** | Audit scientifique et traçabilité des phases livrées (`data/phase*/`, `data/presentation/`, `data/benchmarks/`) | Arborescence locale `data/` (ignorée par Git) | Conservée (hors périmètre de purge automatique) | Propriétaire / auditeur |
| **Médias futurs Phase 7 (`PROPOSED / TARGET`)** : caméra, micro, voix, vidéo, avatar | Appel vocal/vidéo interactif en atelier (`CHG-0189`, `CHG-0201`) | Flux WebRTC LiveKit self-hosted en mémoire ; **enregistrement désactivé par défaut** ; aucune persistance brute en P5-S5 | À fixer en cadrage Phase 7 (objectif : frames limitées au tour courant, audio transitoire supprimé dès transcription) | Utilisateur authentifié et agent serveur de salle |
| **Canal Telegram (`PROPOSED / OPTIONAL-CANDIDATE`)** | Canal complémentaire asynchrone (`CHG-0189`) | Serveurs tiers Telegram + table de liaison serveur (`telegram_user_id ↔ subject`) en Phase 7 | Côté Telegram : hors contrôle MAINTiDOC (révocation locale ne supprime pas la copie Telegram) | Utilisateur lié + serveurs Telegram (risque transfert documenté) |

---

## 2. Matrice juridique sourcée (Loi 09-08 / CNDP / RGPD) — *Not a lawyer's opinion*

| Obligation / Thème | Régime | Statut | Justification / Portée MAINTiDOC | Question ouverte (si `UNKNOWN`) |
|---|---|---|---|---|
| **Données fictives uniquement en prototype** | PDF §2 p. 2 & 09-08 art. 1 | **NOT APPLICABLE (tant que 100 % fictif)** | Les jeux de test et démos actuels utilisent exclusivement des utilisateurs et tickets fictifs (`TEST_ONLY`) sans données personnelles réelles identifiables. | Confirmer avant tout pilote réel la date de passage éventuel sur des techniciens réels. |
| **Licéité, loyauté, finalité déterminée, proportionnalité** | Loi 09-08 art. 3–4 ; RGPD art. 5 | **APPLICABLE (en cas d'usage réel)** | Tout déploiement avec comptes nominatifs de techniciens doit limiter la collecte à l'assistance documentaire et à la traçabilité de maintenance. | — |
| **Base légale du traitement** | Loi 09-08 art. 4 ; RGPD art. 6 | **UNKNOWN / À CONFIRMER** | Pour des salariés d'un site industriel : exécution du contrat de travail / intérêt légitime de sécurité industrielle / obligation légale de maintenance ; consentement libre souvent inadapté en relation employeur-employé. | **Question au propriétaire / à l'école :** Qui est le responsable de traitement cible (école en démo vs entreprise cliente) et quelle base légale retenir ? |
| **Responsable de traitement & sous-traitants** | Loi 09-08 art. 1 ; RGPD art. 4(7)-(8), 28 | **APPLICABLE (en cas d'usage réel)** | Prototype local : propriétaire/établissement académique agit en responsable ; en exploitation : l'entreprise industrielle est responsable, l'hébergeur/fournisseur éventuel (ex. LangSmith EU, Telegram si activé) est sous-traitant ou destinataire tiers. | Confirmer la liste définitive des sous-traitants avant Phase 7. |
| **Formalités CNDP (Déclaration préalable / Autorisation préalable)** | Loi 09-08 art. 12–13 ; Décret 2-09-165 ; CNDP F211/F214 | **APPLICABLE si données réelles au Maroc** | Une application nominative de gestion/assistance au Maroc relève d'une déclaration préalable (ou autorisation préalable si données biométriques/vidéo continue ou interconnexion). **Aucun dépôt CNDP effectué par ce sprint.** | **Question :** Le pilote restera-t-il purement académique/fictif (hors formalité) ou destiné à un déploiement réel nécessitant dépôt CNDP ? |
| **Transfert à l'étranger (CNDP F118 / RGPD Chap. V)** | Loi 09-08 art. 43–44 ; CNDP | **APPLICABLE uniquement si un service tiers externe est activé** | En mode local (`offline-v1` / `local-v1`, Ollama + BGE + CLIP + Keycloak locaux), **zéro donnée ne quitte le poste**. Si LangSmith Cloud ou Telegram est activé en Phase 7, un transfert hors Maroc/UE intervient. | Décider en cadrage Phase 7 si Telegram et LangSmith Cloud restent désactivés ou font l'objet d'une demande F118. |
| **Champ territorial RGPD (Art. 3)** | RGPD art. 3(1)–(2) | **NOT APPLICABLE en usage purement local Maroc fictif ; APPLICABLE si établissement UE ou ciblage UE** | Art. 3(1) : s'applique si le responsable/sous-traitant est établi dans l'UE ; Art. 3(2) : s'applique si l'outil offre des services à des personnes situées dans l'UE ou suit leur comportement. | Confirmer si le projet ou son hébergement implique des utilisateurs ou un établissement dans l'UE. |
| **Sécurité & confidentialité** | Loi 09-08 art. 23 ; RGPD art. 32 | **APPLICABLE** | Chiffrement Fernet des sessions/photos/jobs, `PRAGMA secure_delete=ON`, HMAC-SHA256 des acteurs/traces, cookies `HttpOnly`, BFF, quotas. | — |
| **AIPD / DPIA & DPO** | RGPD art. 35, 37 ; Loi 09-08 (analyse de risque) | **UNKNOWN (recommandé si appel vidéo/voix réel en entreprise)** | Le traitement vidéo/vocal en atelier (caméra + micro) et l'assistance IA peuvent présenter un risque élevé justifiant une AIPD avant mise en production réelle ; un DPO dépend de la taille/statut de l'organisme. | Confirmer avec le responsable de traitement si une AIPD formelle est requise pour la soutenance ou un déploiement réel. |
| **Droits d'information, d'accès, de rectification, d'effacement, d'opposition** | Loi 09-08 art. 5, 7–9 ; RGPD art. 12–21 | **APPLICABLE (en cas d'usage réel)** | Couverts documentairement ci-dessous et outillés techniquement sur les surfaces runtime (`export_subject_data`, `erase_subject_data`). | — |

---

## 3. Registre des traitements simplifié (*PROPOSED / GOVERNANCE*)

| ID Traitement | Intitulé | Finalité | Catégories de personnes | Catégories de données | Destinataires | Transfert hors Maroc | Durée de conservation | Mesures de sécurité |
|---|---|---|---|---|---|---|---|---|
| **TR-01** | Authentification & gestion des accès | Contrôler l'identité et les groupes documentaires | Techniciens, responsables (fictifs) | `sub`, rôles, groupes, sessions web chiffrées | Serveur FastAPI, Keycloak local | Non (local) | Session web `3600 s`, état login `300 s` | OIDC Code+PKCE, cookie opaque `HttpOnly`, CSRF, Fernet |
| **TR-02** | Assistance documentaire RAG & photo | Répondre avec citations vérifiées et analyser une photo d'équipement | Techniciens, responsables | Questions minimisées, sessions/checkpoints, photos sans EXIF | Cœur Python, VLM local, Qdrant/PG/MinIO | Non (local) | `3600 s` après création/fin | Chiffrement Fernet, stripping EXIF, cloisonnement `owner` HMAC |
| **TR-03** | Gestion des tickets de maintenance (MCP) | Consulter l'historique et créer un ticket après approbation humaine exacte | Techniciens, responsables | Identifiant d'équipement, brouillon, signature/révision d'approbation | Serveur MCP local (GMAO démo) | Non (local) | Durée de vie base GMAO démo | Autorisation par appel, liaison sujet+contenu+idempotence |
| **TR-04** | Audit technique, quotas & observabilité | Prévenir les abus et mesurer la latence | Acteurs authentifiés | `actor` HMAC, horodatage, code opération, statut HTTP, durées | Administrateur local (LangSmith EU opt-in désactivé par défaut) | Non par défaut (`mode=off`/`local`) | `86400 s` (`Policy.audit_seconds`) | HMAC-SHA256 (`MAINTIDOC_OBSERVABILITY_HMAC_KEY`), zéro contenu brut |
| **TR-05** | Interactions voix/vidéo/avatar & Telegram *(Phase 7 — Futur)* | Appel vidéo temps réel (`EXT-INT-010`) et canal complémentaire | Techniciens, responsables | Flux audio/image temporaires, transcripts, lien `telegram_user_id` | Serveur média local LiveKit ; Telegram API si activé | Oui si Telegram activé | Enregistrement OFF par défaut ; flux éphémères | Révocation immédiate, masquage tracks, challenge d'appairage unique |

---

## 4. Notice de confidentialité (Français — *PROPOSED / DRAFT*)

> **Protection de vos données personnelles dans MAINTiDOC (Version prototype)**
> 1. **Responsable du traitement :** Projet MAINTiDOC (cadre académique / démonstrateur local — à compléter par l'entité exploitante avant mise en production).
> 2. **Données traitées :** Identifiant de session authentifiée (Keycloak), droits d'accès documentaires, questions techniques posées, photographies d'équipements importées (métadonnées EXIF supprimées automatiquement), brouillons/tickets approuvés explicitement et journaux techniques pseudonymisés. **Aucune donnée personnelle réelle ne doit être saisie dans la version de démonstration.**
> 3. **Finalités :** Fournir une aide documentaire sourcée sur les manuels de maintenance autorisés, préparer des brouillons de tickets GMAO validés par l'utilisateur et assurer la sécurité/disponibilité du service (quotas et audit technique).
> 4. **Base légale :** Exécution des missions de maintenance / intérêt légitime de sécurité opérationnelle (à confirmer par le responsable avant usage réel ; consentement explicite requis pour tout enregistrement ou canal optionnel futur).
> 5. **Durées de conservation :** Sessions web, sessions documentaires, files de travaux et photos déposées : **1 heure (`3600 s`)** par défaut. Journaux d'audit technique et compteurs de quotas : **24 heures (`86400 s`)**. Mode trace d'observabilité désactivé par défaut.
> 6. **Destinataires & transferts :** Traitement exécuté localement (aucun transfert vers des services tiers par défaut). En Phase 7, l'usage éventuel d'un canal externe (ex. Telegram) sera facultatif et signalé explicitement avant activation.
> 7. **Vos droits :** Conformément à la loi n° 09-08 (art. 7 à 9) et, le cas échéant, au RGPD, vous disposez des droits d'accès, de rectification, d'effacement et d'opposition pour motif légitime. Pour exercer vos droits : contacter l'administrateur local (outil d'export/effacement DSAR `scripts/phase5` / `maintidoc.security.privacy`). Vous disposez également du droit d'introduire une réclamation auprès de la **CNDP** ([www.cndp.ma](https://www.cndp.ma)).

---

## 5. Politique de rétention, effacement logique vs physique, WAL et hors périmètre

| Surface | Politique de conservation | Purge automatique (`privacy.purge_runtime`) | Effacement logique vs physique | Hors périmètre |
|---|---|---|---|---|
| **Sessions documentaires & checkpoints (`documentary-v3/sessions.sqlite`)** | `3600 s` (`Policy.retention_seconds`) | Oui (`dry_run=True` par défaut) | `DELETE` SQLite avec `PRAGMA secure_delete=ON` écrase les pages libérées ; `PRAGMA wal_checkpoint(TRUNCATE)` vide le `-wal` en mode exécution | Preuves `data/phase*/` |
| **Sessions web & états login (`web_sessions.sqlite`)** | `3600 s` / `300 s` | Oui | `DELETE` SQLite + suppression des verrous expirés | — |
| **File de travaux, quotas, réservations & audit (`governance.sqlite3`)** | `jobs`: `3600 s` ; `usage`/`reservations`/`audit`: `86400 s` | Oui | `DELETE` SQLite avec `PRAGMA secure_delete=ON` | — |
| **Photos déposées (`photos.sqlite3`)** | `3600 s` | Oui | `DELETE` des blobs Fernet avec `PRAGMA secure_delete=ON` + checkpoint | — |
| **Brouillons de tickets (`MAINTIDOC_TICKET_DATABASE`, P7-S3, CHG-0501)** | `3600 s` après création (`Policy.retention_seconds`) | Oui (`ticket_drafts`) | `DELETE` SQLite des brouillons, approbations et reçus avec `PRAGMA secure_delete=ON` ; titre et description chiffrés Fernet depuis P7-S4 (CHG-0520), ancien brouillon en clair refusé | Ticket créé après approbation : conservé, sans identifiant du sujet |
| **Traces d'observabilité (`data/observability/traces-*.jsonl`)** | `mode=off` par défaut ; sinon `≤ 86400 s` | Oui (`unlink` des fichiers expirés) | Suppression de fichier OS (non-forensique sur SSD avec wear-leveling) | — |
| **Journaux WAL & sauvegardes externes (`-wal`, Docker volumes, `Backup-LocalState.ps1`)** | Jusqu'au checkpoint WAL / rotation manuelle de sauvegarde | Non (WAL checkpointé lors de la purge/DSAR active ; sauvegardes gérées par l'opérateur) | Les copies hors ligne antérieures conservent les octets jusqu'à `store_backup.py expire` ou suppression par l'opérateur ; depuis P7-S4 (CHG-0524), les dossiers `private` (sessions, photos, brouillons, clés) n'y sont plus copiés par défaut | Sauvegardes opérateur |
| **Preuves historiques, archives Streamlit & corpus (`data/phase*/`, `data/presentation/`, `data/benchmarks/`)** | Conservation scientifique/audit | **JAMAIS purgées automatiquement** (garde explicite dans le code) | — | **Protégé explicitement** pour préserver la traçabilité des phases 1–6 |

---

## 6. Procédures d'exercice des droits des personnes (DSAR)

- **Droits couverts :** Accès (copie structurée JSON via `export_subject_data`), Rectification (mise à jour du profil Keycloak/autorité côté IdP + ré-authentification), Effacement / Pseudonymisation (`erase_subject_data` sur les surfaces runtime + révocation immédiate des sessions), Opposition (désactivation du compte dans `authority_file` / révocation Keycloak).
- **Vérification d'identité :**
  - En ligne / en atelier : authentification forte Keycloak active ou validation administrative directe par le responsable habilité (jamais sur simple identifiant déclaratif ou nom affiché).
  - En CLI admin (`python -m maintidoc.security.privacy`) : accès restreint à l'opérateur local habilité.
- **Responsable de traitement & délai de réponse :**
  - Traitement par l'administrateur / référent confidentialité désigné.
  - Délai cible de réponse : **≤ 30 jours** calendaires (aligné RGPD art. 12(3) ; à confirmer selon les modalités internes de réponse rapide exigées au Maroc sous la loi 09-08).
  - Preuve conservée : horodatage et compte-rendu anonymisé de l'opération DSAR (sans conserver les données effacées).

---

## 7. Procédure de gestion d'incident / violation & exercice sur table

### Procédure et arbre de décision
1. **Détection & confinement immédiat (< 1 h) :** Alerte anomalie (fuite de logs, accès hors groupe, perte de support `D:`, compromission clé Fernet/OIDC). Couper l'accès concerné (`authority_file` `active=false`, révocation Keycloak, arrêt du service/conteneur, rotation des secrets).
2. **Triage & qualification (`1–24 h`) :** Identifier les surfaces touchées (fictives vs réelles), l'existence d'un chiffrement fort (Fernet / `secure_delete`), et évaluer le risque pour les droits et libertés des personnes.
3. **Escalade & notification :**
   - Données 100 % fictives (`TEST_ONLY`) → Journal interne d'incident et correction technique (pas de notification autorité).
   - Données réelles non chiffrées ou risque avéré → Escalade au responsable de traitement : **notification CNDP / autorité compétente (RGPD art. 33 : dans les 72 h si applicable) et information des personnes concernées si risque élevé**.
4. **Remédiation & clôture :** Correctif + test de non-régression + entrée `CHANGELOG.md`.

### Exercice sur table (`S5-TT-01` — données fictives, `2026-12-19`)
- **Scénario simulé :** Un testeur fictif (`tech_demo_01`) signale qu'une trace locale `data/observability/traces-9999.jsonl` aurait été générée pendant un essai avec clé HMAC absente et qu'un support USB de diagnostic non chiffré a été temporairement égaré avant restitution.
- **Déroulé vérifié :**
  1. Confinement : désactivation immédiate du profil `tech_demo_01` dans l'autorité locale (`active=false`) + invocation de `erase_subject_data("tech_demo_01")` + rotation de `MAINTIDOC_OBSERVABILITY_HMAC_KEY` et `MAINTIDOC_WEB_ENCRYPTION_KEY`.
  2. Vérification d'impact : `traces-*.jsonl` ne contient aucun texte de question, aucune image ni jeton (enveloppe `content-free` uniquement), et les sessions/photos runtime sur le serveur sont chiffrées Fernet. Le support égaré ne contenait que des données fictives.
  3. Décision arbre : données fictives uniquement + chiffrement actif → aucune notification externe requise ; purge exécutée et accès ultérieur de `tech_demo_01` vérifié refusé (`401/403`).

---

## 8. Contrat de confidentialité pour les médias et canaux Phase 7 *(DESIGN ONLY — Aucun code client)*

Ce contrat fixe les garde-fous obligatoires que `P7-S1` à `P7-S7` devront respecter (complète [INTERACTION_INTEGRATION_REVIEW.md](../phase7/INTERACTION_INTEGRATION_REVIEW.md)) :

1. **Caméra & microphone (Web, Desktop Tauri, Android) :**
   - Demandes de permission OS/navigateur **à la demande uniquement** (au clic vocal/appel), jamais au démarrage de l'application.
   - Information claire en français avant activation : usage exclusif pour la question/inspection en cours.
   - **Enregistrement OFF par défaut** (aucun enregistrement audio/vidéo persistant côté client ni côté serveur LiveKit).
   - Arrêt matériel effectif des pistes (`MediaStreamTrack.stop()`) dès la fin d'appel ou la révocation (extinction du voyant caméra/micro).
2. **Voix, vidéo & avatar (`P7-S4..S6`) :**
   - Seules les frames échantillonnées strictement nécessaires au tour actif (`turn_id`) sont transmises au cœur documentaire ; suppression immédiate après réponse vérifiée.
   - Fichiers audio temporaires ASR/TTS supprimés dès la fin du tour et couverts par le job de purge `P5-S5`.
   - L'avatar anime uniquement la réponse finale **vérifiée** (jamais de texte ou flux non vérifié).
3. **Canal Telegram (`P7-S7`, si maintenu au cadrage) :**
   - Appairage serveur par défi unique généré depuis une session MAINTiDOC authentifiée (`telegram_user_id ↔ subject`) ; révocation et déconnexion possibles à tout moment.
   - **Information explicite sur les transferts :** tout message, photo ou réponse envoyé vers Telegram transite et demeure chez Telegram ; la révocation locale dans MAINTiDOC **n'efface pas les copies déjà stockées par Telegram**. Aucune approbation ni création de ticket directement depuis Telegram.
