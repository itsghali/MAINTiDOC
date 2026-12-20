# P5-S7 — Revue des obligations du responsable de traitement et formalités CNDP

> **Avertissement / Disclaimer (`PROPOSED / GOVERNANCE`):** Cette revue synthétise les obligations préparées en P5-S5 ([PRIVACY_COMPLIANCE.md](PRIVACY_COMPLIANCE.md)) et vérifiées lors de la qualification P5-S7 (issue `#30`). **Aucune certification juridique, aucun avis d'avocat et aucun dépôt officiel auprès de la CNDP ne sont revendiqués ni effectués.**

**Date de revue :** `2026-12-19`  
**Sources officielles de référence (consultées le `2026-12-19`) :**
- Loi marocaine n° 09-08 (Dahir n° 1-09-15) et décret n° 2-09-165.
- CNDP — formalités et conditions : https://www.cndp.ma/formalites/ et https://www.cndp.ma/conditions/
- Règlement (UE) 2016/679 (RGPD), notamment art. 3, 5, 6, 12–21, 28, 32, 33, 35, 37, chap. V : https://eur-lex.europa.eu/eli/reg/2016/679/oj

---

## 1. État actuel (prototype local — données 100 % fictives)

| Critère | État vérifié en P5-S7 | Conséquence |
|---|---|---|
| Nature des données | Exclusivement fictives (`TEST_ONLY`) : comptes de démonstration, tickets fictifs, corpus PDF techniques autorisés | Pas de dépôt CNDP ni notification externe requis **tant que l'usage reste strictement fictif et local**. |
| Stockage & chiffrement | Sessions documentaires, sessions web, photos et jobs chiffrés Fernet ; `PRAGMA secure_delete=ON` ; acteurs/traces pseudonymisés HMAC-SHA256 ; mode observabilité `off` par défaut | Mesures techniques vérifiées sur révision figée (`data/phase5/s7/incident-simulation.json` = `PASS`). |
| Transferts externes | **Aucun** en profil `local-v1` / `offline-v1` (Keycloak, PostgreSQL, Qdrant, MinIO, Ollama, BGE, CLIP locaux) | Aucun flux transfrontalier actif aujourd'hui. |
| Surface de purge & DSAR | `purge_runtime` (`dry_run=True` par défaut), `export_subject_data`, `erase_subject_data` (`execute=False` par défaut), blocage post-effacement (`401/403`), archives historiques protégées | Outillage opérationnel prêt pour les surfaces applicatives runtime. |

---

## 2. Préparation avant tout usage réel (à décider/déposer par le responsable — *NON DÉPOSÉ*)

Les points suivants **bloquent tout passage sur données personnelles réelles** tant qu'ils ne sont pas tranchés par le responsable de traitement compétent :

| # | Obligation / Formalité | Dossier préparé (P5-S5 / P5-S7) | Action requise du responsable (non effectuée par l'IA) | Bloquant pour usage réel ? |
|---|---|---|---|---|
| **1** | **Désignation du responsable de traitement & base légale** | Matrice §2 et registre TR-01..TR-05 dans [PRIVACY_COMPLIANCE.md](PRIVACY_COMPLIANCE.md) | Nommer formellement le responsable (établissement académique vs entreprise cliente) et valider la base légale applicable (exécution contractuelle / intérêt légitime sécurité industrielle / obligation légale). | **OUI** |
| **2** | **Formalités CNDP (déclaration ou autorisation préalable)** | Formulaires de référence CNDP identifiés (F211/F214 ; analyse biométrie/vidéo continue pour Phase 7) | Vérifier l'assujettissement et, le cas échéant, **déposer** la déclaration/autorisation auprès de la CNDP avant mise en production nominative au Maroc. **Non déposé.** | **OUI** (si données réelles au Maroc) |
| **3** | **Transferts internationaux (CNDP F118 / RGPD Chap. V)** | Inventaire des flux externes potentiels (LangSmith Cloud EU opt-in, Telegram Bot API Phase 7) | Maintenir ces flux **désactivés** par défaut, ou obtenir l'autorisation de transfert préalable (F118 / clauses contractuelles types) avant activation. | **OUI** (si flux tiers activé) |
| **4** | **Champ territorial RGPD (Art. 3)** | Analyse art. 3(1) et 3(2) dans [PRIVACY_COMPLIANCE.md](PRIVACY_COMPLIANCE.md) | Confirmer si un établissement UE ou des personnes situées dans l'UE sont concernés. | **À confirmer** |
| **5** | **AIPD / DPIA & DPO (RGPD art. 35/37)** | Analyse préliminaire Phase 7 (caméra, microphone, vidéo en direct en atelier) | Réaliser une AIPD formelle si traitement vidéo/audio réel à risque élevé ; statuer sur la désignation d'un DPO selon l'organisme. | **OUI** (si appel vidéo/voix réel en entreprise) |
| **6** | **Notice d'information & exercice des droits (DSAR)** | Projet de notice FR (§4) et procédure DSAR (§6) dans [PRIVACY_COMPLIANCE.md](PRIVACY_COMPLIANCE.md) | Remplacer les mentions « prototype » par les coordonnées réelles du responsable, le canal de demande DSAR et le délai de réponse effectif. | **OUI** |
| **7** | **Notification d'incident / violation (72 h RGPD art. 33 / CNDP)** | Procédure §7 testée en `S7-INC-01` (données fictives) | Nommer l'astreinte sécurité/confidentialité habilitée à notifier la CNDP et les personnes concernées en cas de violation de données réelles. | **OUI** |
| **8** | **Contrats de sous-traitance (art. 28 RGPD / art. 23 Loi 09-08)** | Inventaire des composants et sous-traitants potentiels | Signer les accords de traitement de données avec tout hébergeur ou prestataire externe avant usage réel. | **OUI** (si sous-traitant externe) |

---

## 3. Ce qui n'est pas prétendu

- Aucune certification « conforme Loi 09-08 » ou « conforme RGPD ».
- Aucun dépôt, formulaire ou notification envoyé à la CNDP.
- Aucun traitement de données personnelles réelles réalisé ni autorisé dans ce sprint.
- Les obligations **réseau/TLS/production** (`docker/production.override.yaml`, certificats CA, Postgres `sslmode=verify-full`, reverse-proxy HTTPS) restent **not tested** localement et devront être vérifiées avant tout déploiement réel.

---

## 4. Actualisation post-P7-S1 (`CHG-0346`, révision `de94c11`, `2026-12-20`)

- **Nouvelle surface intégrée (`conversations.sqlite3`) :** ajoutée par P7-S1 (`CHG-0342`..`CHG-0345`), chiffrée Fernet (`StorageCodec`), `PRAGMA secure_delete=ON`, espace HMAC séparé `conversation-owner:`, couverte par `purge_runtime`, `export_subject_data` et `erase_subject_data`.
- **Re-vérification `S7-INC-01-resumed-de94c11` (`PASS`, `data/phase5/s7/resumed-de94c11/incident-simulation.json`) :** trace locale pseudonymisée HMAC sans sujet ni question bruts, export pré-confinement `conversations_count=1`, effacement `dry_run` puis exécution (`conversations_deleted=1`, `photos_deleted=1`, `erased_tombstone_recorded=true`), accès post-effacement refusé (`conversations_after=0`, `photo_read_refused=true`), séparation HMAC par domaine et rotation vérifiées, archive historique intacte, `0` hit canari.
- **Écart mineur observé (enregistré en risque faible dans `S7_README.md`) :** `export_subject_data` a retourné `photos_count=0` alors que `erase_subject_data` a supprimé `1` photo (cohérent avec le drill initial `b0c77c0`). À corriger avant tout usage sur données personnelles réelles.
- **Aucune certification juridique ni dépôt CNDP effectué.** Les 8 obligations bloquantes §2 restent applicables avant toute donnée personnelle réelle.
