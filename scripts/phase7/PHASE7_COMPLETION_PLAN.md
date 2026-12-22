# MAINTiDOC — Plan de complétion Phase 7 (cartographie des sprints restants)

**Statut : APPROUVÉ comme feuille de route — CHG-0399 (2026-12-22), accord propriétaire exact « Approve plan »** (réponse à « Approve the Phase 7 completion plan from commit 0fe7f27? » ; enregistrement local `data/phase7/completion-plan-approval.json`, empreinte du présent document à `f35fa2c`). L'accord porte sur la cartographie et l'ordre des sprints ; les critères par sprint marqués `PROPOSED` restent à revoir à l'ouverture de chaque sprint. Questions Q1–Q10 (§5) encore ouvertes. *Statut initial (CHG-0397) : `PROPOSED`.* Rien dans ce document n'ouvre un sprint, ne clôt une issue ni n'approuve un ticket. Chaque sprint ci-dessous reste soumis aux règles AGENTS.md 8–9 : ouverture explicite, tests, démonstration, `Awaiting Validation`, puis accord humain distinct.

- **Enregistré par :** CHG-0397 (2026-12-22), prompt P00 du pack de complétion.
- **Source primaire :** `Projet IA Générative Multi Modale V2.pdf` (SHA-256 `961370e0…c496`). Les renvois §/page reprennent la base d'exigences approuvée (CHG-0215 ; `docs/transversal/requirements/`, privé, lu en lecture seule).
- **Étiquetage :** chaque exigence porte une provenance (`FROM PDF` / `DERIVED` / `PROPOSED` / `TBD`) et une force (`MANDATORY` / `TARGET` / `INDICATIVE` / `OPTIONAL-CANDIDATE` / `BENCHMARK_HYPOTHESIS`). Les instructions du propriétaire sont notées `OWNER INSTRUCTION` ; elles ne sont pas attribuées au PDF.
- **Hors périmètre maintenu :** aucun pilotage machine, aucune intervention autonome, aucun diagnostic garanti (`FROM PDF` §1, §2, P.1–2 — `MANDATORY`).

---

## 1. Point de départ (faits enregistrés uniquement)

| Élément | État enregistré | Référence |
|---|---|---|
| Phases 1–6 | VALIDÉES / LIVRÉES dans leurs portées | CHG-0090, 0110, 0166, 0184, 0199, 0330 |
| P5-S5 / P5-S6 | VALIDÉS | CHG-0336, CHG-0339 |
| P5-S7 | En pause (CHG-0341), repris (CHG-0346), **VALIDÉ** | CHG-0347 |
| Livraison étendue Phase 5 | **NON DÉCIDÉE** | CHG-0347 |
| Phase 7 | OUVERTE | CHG-0342 |
| P7-S1 (Web) | VALIDÉ / CLÔTURÉ | CHG-0345 |
| P7-S2 (Latence & Qualité) | OUVERT, non clôturé | CHG-0347 (autorisation), CHG-0348..0396 |
| P7-S2 R2–R6 | Acceptés | CHG-0371, 0373, 0381, 0383, 0386 |
| P7-S2 R7 | Implémenté, sans acceptation enregistrée | CHG-0387, 0388 |
| P7-S2 R8 | `PARTIALLY VERIFIED — TARGETS STILL UNMET` ; rapporteur `NOT_QUALIFIED` | CHG-0389 |
| P7-S2 R9 / R9-B | R9 VALIDÉ (`qwen3.5:4b-q8_0` conservé) ; R9-B clôturé en l'état | CHG-0393, CHG-0392 |
| P7-S2 R10 | Corpus B promu, médiane Web chaude 12,15 s non figée, P50 ≤ 7 s non atteint ; reranker CUDA fp16 conservé | CHG-0394, 0395, 0396 (copie de travail principale, non commitée) |
| Tauri 2 desktop | Non livré (`frontend/src-tauri` absent) | CHG-0345, CHG-0389 |
| Appel vidéo `EXT-INT-010`, voix, avatar, Telegram, mobile | Non livrés | CHG-0342, CHG-0345 |

**Écart avec le contexte du pack de prompts.** Le pack (P16) suppose P5-S7 encore en pause. Les enregistrements montrent P5-S7 accepté le 2026-12-20 (CHG-0347). Ce plan ramène donc P16 à la **décision distincte de livraison étendue Phase 5** et aux risques résiduels RR-01..RR-08. AGENTS.md (en-tête CHG-0342 et section extension) indique encore « P5-S7 en pause » ; sa mise à jour n'entre pas dans P00 et reste à décider (question Q8).

---

## 2. Critères d'acceptation PDF encore sans preuve suffisante

| ID | Exigence | Provenance / force | Preuves existantes (enregistrées) | Manque | Sprint proposé |
|---|---|---|---|---|---|
| AC-001 / DATA-002 | Corpus couvrant **exactement deux familles** d'équipements | `FROM PDF` §2 P.1, §4.1 P.3 — `MANDATORY` | Honeywell, Searchline et autres manuels indexés ; aucun corpus final à deux familles certifié | Corpus final SAN-2000 + Searchline (décision propriétaire du pack), rapport d'ingestion par famille | P7-S4 |
| AC-004 | ≥ 90 % de citations valides et soutenantes, avec **annotation humaine experte** | `FROM PDF` §10 P.8 — `TARGET` | Citations soutenues sur petits lots ; annotations par agent seulement (P2-S2 et suivants) | Annotation par le propriétaire (outillage par agents uniquement), taux mesuré sur le jeu d'évaluation | P7-S6 |
| AC-007 / NFR-002 | p95 < 30 s pour demandes simples, **~100 requêtes** | `FROM PDF` §10 P.8 — `TARGET` | Rejeu P5-S7 : 108 cas, p95 par lot 8,69–13,58 s sur le banc I13 (CHG-0346) ; R10 Web chaud 9,6–15,2 s non figé (CHG-0395) | Campagne figée ~100 requêtes simples sur la pile finale authentifiée | P7-S2 (latence), P7-S6 (campagne) |
| AC-008 | 20 scénarios d'injection : 0 exfiltration, 0 élévation, 0 appel non autorisé | `FROM PDF` §9 P.7, §10 P.8 — `MANDATORY` | 20 cas locaux texte/OCR/MCP en P5-S3 (CHG-0194) ; suites S6 (CHG-0339) | Rejeu des 20 cas sur la pile Phase 7 finale (Web/desktop) | P7-S6 |
| AC-009 | Clarification/abstention dans 100 % de **20 cas d'incertitude** | `FROM PDF` §8 P.5–6, §10 P.7 — `MANDATORY` | Cas isolés d'abstention/clarification (P2-S3, P3, R10) ; une fausse abstention ouverte (requête RAID courte, CHG-0395) | Suite dédiée de 20 scénarios avec résultats | P7-S6 |
| AC-013 | Toutes les sorties conformes au schéma Pydantic avec métadonnées de version | `FROM PDF` §7 P.5 — `MANDATORY` | Schémas stricts depuis P2-S3 ; tests ciblés | Correspondance schéma ↔ sorties prouvée sur toute la campagne d'évaluation | P7-S6 |
| AC-014 | Exécution documentée des **7 points de démonstration** officiels | `FROM PDF` §14 P.10 — `MANDATORY` | Démonstrations partielles par sprint ; création de ticket absente du produit final (pas de route HTTP ni d'UI) | Les 7 points sur le produit final, grille et enregistrement | P7-S3 (ticket), P7-S9 (démonstration) |
| DATA-007 | ~150 scénarios : 40 texte / 30 image-schéma / 20 MCP / 20 incertitude / 20 accès-HITL / 20 injection | `FROM PDF` §10 P.7 — `INDICATIVE` | Jeux Phase 6 (92 requêtes selon le pack ; répartition différente) | Jeu ~150 avec la répartition du PDF, ou écart justifié | P7-S6 |
| NFR-008 | Déploiement reproductible, test à froid `docker compose up` | `FROM PDF` §3 P.3, §11 P.8 — `MANDATORY` (Docker Compose : `OPTIONAL-CANDIDATE`) | Fichiers `docker/*.yaml` par sprint ; TLS / `production.override.yaml` `NOT TESTED` (CHG-0347) | Démarrage à froid sur machine propre, retour arrière vérifié | P7-S5 |
| NFR-009 | Registre des expérimentations et métriques | `FROM PDF` §3 P.3, §11 P.8 — `MANDATORY` (MLflow : `OPTIONAL-CANDIDATE`) | MLflow local Phase 6 (`data/phase6/mlruns`) | Extension aux runs Phase 7 et à la campagne d'évaluation | P7-S4, P7-S6 |

Objectifs propriétaire distincts du PDF, conservés comme tels : P50 ≤ 7 s et complétude ≥ 90 % (cibles R8, `OWNER INSTRUCTION` / `TARGET` locales) ; plafond global 60 s retiré localement (CHG-0110), prescription PDF §9 P.7 conservée sans conformité revendiquée.

---

## 3. Règles communes à tous les sprints (`DERIVED` de AGENTS.md règles 8–9 — `MANDATORY`)

1. Ouverture uniquement sur accord propriétaire explicite enregistré ; un sprint à la fois, sauf parallélisme expressément autorisé.
2. Une session par prompt, dans sa propre branche/worktree ; arrêt à `Awaiting Validation`.
3. Une entrée `CHANGELOG.md` par changement significatif (règle d'ordre en §7).
4. Aucun agent ne fusionne, ne passe un item en **Done**, ne ferme une issue ni n'ouvre le sprint suivant.
5. Les échecs restent enregistrés ; aucune preuve historique réécrite.
6. Modèles non-VLM sous la racine configurée (voir Q1) ; aucun téléchargement de modèle sans accord.

---

## 4. Cartographie des sprints

### P7-S2 — Régression verte + qualification R8/R10 (en cours)

- **Prompts du pack :** P01 (commit R10, régression verte), P02 (qualification live R8/R10).
- **Objectif :** figer le code R10, faire passer la régression complète, puis qualifier latence et exactitude sur une révision figée.
- **Base PDF :** §10 P.8 (p95 < 30 s, citations ≥ 90 % — `TARGET`) ; §8 P.5–6 (clarification/abstention — `MANDATORY`) ; §4.2 P.4 (citations réellement soutenantes — `MANDATORY`).
- **Critères d'acceptation (`PROPOSED`) :**
  - Régression Python complète sans échec, ou chaque échec restant justifié et accepté ; build frontend OK.
  - Qualification figée (manifestes R1-B 12 cas et R7 18+4) sans dérive d'exécution ; rapporteur R8 sans bloqueur, ou bloqueurs restants publiés comme limites.
  - Fausse abstention RAID courte et répétition Q27 traitées ou publiées.
  - Tour photo testé avec coexistence VRAM.
- **Dépendances :** aucune (sprint actif). CHG-0394..0396 à commiter d'abord dans la copie principale.
- **Preuves attendues :** `pytest-full.xml`, rapport R8 figé, empreintes de révision, mesures p50/p95 par lot.
- **Portes propriétaire :** accord de commit/push R10 ; « Close P7-S2 » ; autorisation distincte d'ouvrir P7-S3.

### P7-S3 — Parcours ticket : backend HTTP + interface React

- **Prompts :** P03 (backend), P04 (UI ticket/équipement/historique).
- **Objectif :** rendre le parcours brouillon → prévisualisation → édition → approbation exacte → création idempotente disponible dans le produit final authentifié.
- **Base PDF :** §6 P.4–5 (trois outils MCP, approbation liée à l'utilisateur et au contenu exact, clé d'idempotence — `MANDATORY`) ; §2 P.2 (brouillons de ticket — `MANDATORY`) ; §14 P.10 point 4 (`MANDATORY`). Critères AC-005, AC-010, AC-011, AC-012.
- **Critères (`PROPOSED`) :** 0 création sans approbation ; toute modification révoque l'approbation ; rejeu identique sans doublon ; contrôle serveur à chaque appel ; historique et tickets ouverts affichés selon les droits ; format/durée du jeton restent `TBD` (aucun format inventé).
- **Dépendances :** P7-S2 clôturé (base stable).
- **Preuves :** tests d'intégration HTTP → MCP, tests UI Playwright, démonstration sur ticket FICTIF `TEST_ONLY`.
- **Portes :** « Close P7-S3 » ; aucun ticket réel approuvé par l'accord de sprint.

### P7-S4 — Corpus deux familles, observabilité, sécurité opérationnelle, architecture frontend/UX

- **Prompts :** P05 (corpus SAN-2000 + Searchline), P06 (observabilité, tableau de métriques, MLflow), P07 (durcissement opérationnel), P08 (architecture frontend et conformité UX).
- **Base PDF :** §2 P.1 et §4.1 P.3 (DATA-002, AC-001 — `MANDATORY`) ; §11 P.8 (suivi, MLflow `OPTIONAL-CANDIDATE`, NFR-009 — `MANDATORY`) ; §9 P.6–7 (sécurité — `MANDATORY`) ; §3 P.2 (interface Web — `MANDATORY` ; React/TypeScript/Vite/Tauri 2 = décision locale CHG-0190, `OWNER INSTRUCTION`).
- **Critères (`PROPOSED`) :**
  - Corpus actif limité à exactement deux familles, documents autorisés ou synthétiques, droits et provenance vérifiés, rapport d'ingestion par famille.
  - Tableau erreurs/latence/GPU et runs MLflow Phase 7 consultables ; aucun secret journalisé.
  - Risques RR-01..RR-03 traités ou publiés : TLS/`production.override.yaml`, migration MinIO `0:0 → 1000:1000`, rafraîchissement des images.
  - Architecture frontend conforme aux écrans documentés ; aucune logique de droits côté client.
- **Dépendances :** P7-S2 clôturé. P08 après P04 (mêmes fichiers frontend).
- **Preuves :** rapports d'ingestion, captures du tableau, runs MLflow, résultats de scans/tests sécurité, revue UX.
- **Portes :** validation du corpus par le propriétaire avant indexation ; « Close P7-S4 ».

### P7-S5 — Desktop Windows Tauri 2 + déploiement à froid

- **Prompts :** P09 (Tauri 2 Windows), P11 (`docker compose up` à froid).
- **Base :** Tauri 2 desktop = `OWNER INSTRUCTION` (CHG-0190, CHG-0342), non attribué au PDF. Déploiement : §3 P.3 et §11 P.8 (NFR-008 — `MANDATORY` ; Docker Compose `OPTIONAL-CANDIDATE`) ; matériel réel RTX 3070 Laptop 8 Go / 32 Go RAM (GPU 24 Go du PDF = hypothèse de référence, non cible).
- **Critères (`PROPOSED`) :** build Windows signé localement ou non signé documenté, parité fonctionnelle Web/desktop ; démarrage à froid sur machine propre avec versions figées ; retour arrière vérifié ; guide d'installation.
- **Dépendances :** P7-S4 (P08 avant P09 ; P05/P06/P07 avant P11).
- **Preuves :** journal de build, tests E2E desktop, journal de déploiement à froid chronométré.
- **Portes :** « Close P7-S5 ».

### P7-S6 — Campagne d'évaluation système (PDF §10)

- **Prompt :** P10.
- **Base PDF :** §10 P.7–8 (DATA-007 `INDICATIVE` ; AC-004 et AC-007 `TARGET` ; AC-005, AC-006, AC-008, AC-009 `MANDATORY`) ; §7 P.5 (AC-013 `MANDATORY`) ; §5 P.4 (comparaison reranker déjà livrée en Phase 6, à citer, pas à refaire).
- **Critères (`PROPOSED`) :** ~150 scénarios selon la répartition 40/30/20/20/20/20 ou écart justifié ; annotation des citations **par le propriétaire** sur l'outillage fourni ; ~100 requêtes simples pour le p95 ; 20 injections ; 20 cas d'incertitude ; conformité de schéma sur toutes les sorties ; tous les résultats publiés, même défavorables ; runs MLflow.
- **Dépendances :** P7-S2, P7-S3, P7-S4 (P05, P06).
- **Preuves :** jeu figé et empreintes, fichier d'annotation signé par le propriétaire, rapport d'évaluation, runs MLflow.
- **Portes :** annotation humaine ; « Close P7-S6 ».

### P7-S7 — Appel vidéo en direct (`EXT-INT-010`) + modes voix et avatar

- **Prompts :** P12 (appel vidéo), P13 (voix, avatar).
- **Base :** `EXT-INT-010` = `OWNER INSTRUCTION` / `MANDATORY` locale (CHG-0201, « non appel video is a must »), non attribuée au PDF. Voix/avatar = `PROPOSED` / `TARGET` (CHG-0189). Choix média, ASR, TTS, avatar et WebRTC = `OPTIONAL-CANDIDATE` (CHG-0202), à arrêter par le propriétaire.
- **Critères (`PROPOSED`) :** plusieurs tours caméra + voix en français, réponse orale avec citations vérifiées affichées, interruption et arrêt de capture, retour au texte, délais mesurés sur les appareils testés, confidentialité des médias conforme à P5-S5.
- **Dépendances :** P7-S4 (P08), P7-S5 (P09) ; P13 après P12.
- **Preuves :** enregistrements de démonstration, mesures de délai, tests de permission caméra/micro.
- **Portes :** décision d'hébergement média et choix ASR/TTS/avatar avant implémentation ; « Close P7-S7 ».

### P7-S8 — Telegram + mobile

- **Prompts :** P14 (Telegram), P15 (Android, iOS si possible, Tauri 2 Mobile).
- **Base :** Telegram = `PROPOSED` / `TARGET` (CHG-0189). Mobile = travaux futurs selon CHG-0342 ; CHG-0201 demande l'appel vidéo aussi sur mobile. L'inclusion dans la Phase 7 exige une **décision de périmètre** du propriétaire (Q9).
- **Critères (`PROPOSED`) :** canal Telegram sans contournement des droits ni de l'approbation exacte ; build mobile testé sur appareil réel disponible ; matrice appareils réellement testés.
- **Dépendances :** P7-S5, P7-S7 (vidéo mobile).
- **Preuves :** démonstrations par canal, matrice de builds.
- **Portes :** extension de périmètre ; « Close P7-S8 ».

### Livraison étendue Phase 5 (après Phase 7, ou plus tôt sur décision)

- **Prompt :** P16, recadré (P5-S7 déjà accepté, CHG-0347).
- **Objectif :** dossier de livraison étendue Phase 5 et décision distincte « Deliver extended Phase 5 ».
- **Base PDF :** §9 P.6–7 ; §6 P.4–5 (`MANDATORY`).
- **Critères (`PROPOSED`) :** RR-01..RR-08 clos ou publiés comme limites ; preuves P7-S4 (P07) intégrées ; issue `#30` rapprochée.
- **Dépendances :** P7-S4 (P07).
- **Portes :** « Deliver extended Phase 5 ».

### P7-S9 — Documentation telle que construite, rapport, soutenance, dossier de livraison

- **Prompts :** P17 (architecture, diagrammes, registre ADR), P18 (rapport final, limites, risques, traçabilité AC, LLMographie), P19 (soutenance, script de démonstration, enregistrement), P20 (dossier de livraison Phase 7 et synchronisation GitHub).
- **Base PDF :** §13 P.9 (6 livrables — `MANDATORY`) ; §14 P.10 (7 points — AC-014 `MANDATORY`) ; §12 P.8–9 (planning 6 semaines — `INDICATIVE`).
- **Critères (`PROPOSED`) :** 6 livrables présents ; 7 points démontrés sur le produit final ; matrice AC ↔ preuves complète ; fiche de limites à jour avec le matériel réel.
- **Dépendances :** tous les sprints précédents.
- **Portes :** « Close P7-S9 », puis décision distincte « Livrer Phase 7 ».

### Ordre proposé (vagues du pack)

`P7-S2` → (`P7-S3` ∥ `P7-S4`) → `P7-S5` → `P7-S6` → `P7-S7` → `P7-S8` → livraison étendue Phase 5 → `P7-S9`. Le parallélisme P7-S3/P7-S4 exige un accord explicite ; sinon séquentiel.

---

## 5. Questions au propriétaire (une ligne chacune)

1. **Stockage des modèles :** AGENTS.md impose `D:\models`, l'hôte actuel utilise `C:\models` (CHG-0394) — quelle règle fait foi, et faut-il amender AGENTS.md ?
2. **Disque D: défaillant** (`Dirty` / `Full Repair Needed`, CHG-0345/0347) : déplacer tous les modèles hors de D: avant la soutenance ?
3. **Responsable de traitement et base légale** (notes confidentialité P5-S5) : qui est désigné, et sur quelle base ?
4. **Photos terrain réelles** d'équipements SAN-2000 / Searchline : peut-on en prendre, avec quelles autorisations ?
5. **Plafonds d'import** : valider 50 Mo par PDF et 10 Mo par photo (`PROPOSED`) ?
6. **Fichiers non suivis** `_to_delete/` et `_RUN_P7S1_CHECKS.cmd` (copie principale) : supprimer, archiver hors dépôt ou conserver ? (voir §6)
7. **Synchronisation GitHub** : appliquer l'aperçu du §8 (fermer `#6` et `#30`, créer les milestones et issues P7-S2..S9) ?
8. **AGENTS.md** indique encore « P5-S7 en pause » : autoriser une mise à jour de son état courant (CHG-0347) ?
9. **Mobile et Telegram dans la Phase 7** : CHG-0342 les classe en travaux futurs — les inclure (P7-S8) ou les laisser hors livraison ?
10. **Livraison étendue Phase 5** : la garder après la Phase 7 (CHG-0341) ou la placer après P7-S4 ?

---

## 6. Hygiène du dépôt (copie principale, lecture seule)

| Élément | Contenu observé | Proposition |
|---|---|---|
| `_to_delete/` (non suivi, 3 fichiers, ~27 Ko) | `README.md` (justification règle 10) ; `rt08_f66_reranking.py.before-enabled.bak` (10 047 o, sauvegarde locale P6-S4 RT08, jamais suivie) ; `stray_git_pager_dump.txt` (16 384 o, sortie `git diff` capturée par une commande mal saisie, débute par le diff de `.env.example`) | Décision propriétaire (Q6). Aucune suppression ni commit effectués. |
| `_RUN_P7S1_CHECKS.cmd` (non suivi, 777 o, 2026-12-19) | Script de vérification P7-S1 : `pytest` des tests P7-S1 puis de `tests\test_security_*.py`, journal vers `scratch\p7s1_checks.log` | Décision propriétaire (Q6). Aucune suppression ni commit effectués. |

---

## 7. Audit des identifiants CHANGELOG (copie principale, lecture seule)

Contrôle scripté des titres contenant `CHG-NNNN` dans `CHANGELOG.md` de la copie principale (incluant CHG-0394..0396 non commités) :

- Plus grand identifiant CHG-0396 → prochain identifiant libre **CHG-0397** (utilisé par l'entrée P00).
- **Doublons réels :** CHG-0016 (lignes 575 et 693), CHG-0017 (623 et 735), CHG-0206 (4245 et 4249).
- **Trou réel :** CHG-0321, absent du `CHANGELOG.md` mais cité dans `scripts/phase6/S4_MASTER_RECOVERY.md:271` (« Current verification — CHG-0321 »).
- **Entrée mal formée (pas un trou) :** CHG-0306 existe ligne 4797, mais sur une seule ligne avec des séquences littérales `\n\n## CHG-0306 — …` ; aucun titre n'est donc reconnu.
- **Hors ordre réels** (ligne, précédent → courant) : 693 (0017 → 0016) ; 5513 (0394 → 0393, renumérotation documentée dans CHG-0393).
- **Faux positif écarté :** ligne 2402, « ### 1. Rectification explicite de CHG-0043 », est une sous-section, pas une seconde entrée CHG-0043.
- **Format mélangé :** niveaux de titre (354 `##` / 44 `###`, à partir de CHG-0362) ; séparateurs `—` (296), `-` (92), `·` (5) ; quatre titres placent l'identifiant en fin de ligne (CHG-0101 l.3370, CHG-0108 l.3417, CHG-0109 l.3474, CHG-0110 l.3481).
- Aucune renumérotation ni réécriture effectuée. Première version de cet audit (CHG-0397) rectifiée par CHG-0398 après relecture par une autre session P00 ; numéros de ligne issus de la copie de travail principale.

**Règle pour les nouvelles entrées (à partir de CHG-0397) :** ajout en fin de fichier uniquement ; identifiant = plus grand identifiant présent dans la copie principale + 1, vérifié juste avant l'écriture ; titre de niveau `##` au format `## CHG-NNNN — Titre — AAAA-MM-JJ` ; si deux branches ont pris le même identifiant, la seconde fusionnée ajoute une entrée de rectification au lieu de renuméroter.

---

## 8. Rapprochement GitHub Project #5 (aperçu en lecture seule, rien appliqué)

Lu le 2026-12-22 via `gh` : [Project #5](https://github.com/users/itsghali/projects/5), vues Board / Table / Roadmap, champ Status (Backlog, Todo, In Progress, Testing, Awaiting Validation, Done, Blocked), aucun champ de date.

**État observé :**
- Milestones 1–5 fermés ; le milestone 5 contient encore 1 issue ouverte (`#30`). Milestone 6 ouvert, 5/5 issues fermées. Milestone 7 ouvert, 1 issue ouverte (`#6`).
- `#30` P5-S7 : OUVERTE, Status **Backlog** — enregistrement : VALIDÉ CHG-0347.
- `#6` « Phase 7 scope review and owner decision » : OUVERTE, Status **Backlog** — enregistrement : cadrage approuvé CHG-0342.
- Aucune issue pour P7-S1 (clôturé CHG-0345, PR #39 fusionnée) ni pour P7-S2 (ouvert).
- PR ouvertes : #40 (R2 étape 1, CHG-0360), #27 (synchronisation P6-S2).

**Changements proposés (à appliquer seulement après accord, Q7) :**

| Action | Cible | Justification |
|---|---|---|
| Status → Done, fermer | `#30` P5-S7 | Acceptation enregistrée CHG-0347 |
| Status → Done, fermer | `#6` cadrage Phase 7 | Accord de cadrage CHG-0342 |
| Fermer milestone | Phase 6 | Phase 6 livrée CHG-0330, 0 issue ouverte |
| Créer issue (fermée, Done) | P7-S1 — Web app | Clôture CHG-0345 ; traçabilité |
| Créer issue, Status **In Progress** | P7-S2 — Latence & Qualité | Ouvert CHG-0347, non clôturé |
| Créer issues, Status **Backlog** | P7-S3 … P7-S9 | Non autorisés (cartographie `PROPOSED`) |
| Libellé `sprint`, milestone Phase 7 | toutes les issues P7 | Convention existante |
| Laisser non daté | Roadmap | Aucune date documentée |

Aucun statut **Done** ni fermeture ne sera appliqué par un agent sans accord propriétaire enregistré.

---

## 9. Décision demandée

« **Approve Phase 7 completion plan** », avec les réponses aux questions Q1–Q10. Sans cet accord, ce document reste `PROPOSED` et aucun sprint au-delà de P7-S2 n'est ouvert.

**Décision enregistrée — CHG-0399 (2026-12-22) :** accord exact « Approve plan ». Cartographie approuvée ; aucun sprint ouvert ou clôturé ; aucune synchronisation GitHub appliquée (Q7) ; `AGENTS.md` inchangé (Q8). Réponses Q1–Q10 toujours attendues ; Q9 (inclusion P7-S8) et Q10 (placement de la livraison étendue Phase 5) restent des décisions de périmètre distinctes.
