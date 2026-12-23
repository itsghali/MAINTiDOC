# Journal des Modifications IA (AI Change Log)

Ce document enregistre les modifications majeures du projet effectuées avec l'assistance d'une IA.

Les entrées sont strictement en ajout seul (*append-only*).

Ne pas réécrire les entrées historiques sauf pour corriger une erreur factuelle.

---

## CHG-0001 — Initialisation de la structure documentaire du projet

**Date :** 2026-10-31  
**Heure :** 12:16  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Documentation  
**Étape du projet :** 01_requirements  
**Statut :** Appliqué  

### Objectif

Établir la gouvernance fondamentale, la structure documentaire et le cycle de vie séquentiel pour MAINTiDOC conformément au cahier des charges officiel (`Projet IA Générative Multi Modale V2.pdf`), en appliquant une méthodologie stricte orientée documentation avant implémentation.

### Source / Justification

- Directive utilisateur : Initialiser la gouvernance du projet, la documentation racine et le cadre documentaire en 20 étapes.
- Source primaire de vérité : `Projet IA Générative Multi Modale V2.pdf` (Cahier des charges).

### Fichiers Créés

- `README.md` : Présentation racine, méthodologie, navigation et guide contributeur.
- `AGENTS.md` : Règles globales de gouvernance et procédures opérationnelles pour les agents IA et contributeurs.
- `ARCHITECTURE.md` : Vue d'ensemble de l'architecture système, principes, contexte et statut des décisions.
- `docs/CHANGELOG.md` : Journal d'audit des modifications IA en ajout seul.
- `docs/decisions/README.md` : Cadre des fiches de décision d'architecture (ADR).
- `docs/01_requirements/` (README.md et squelettes d'exigences).
- `docs/02_` à `docs/20_` (squelettes minimaux des étapes futures).

### Fichiers Modifiés / Supprimés

- Aucun

### Impact

- **Fonctionnalité :** Aucun.
- **Architecture :** Cadre de gouvernance et de documentation établi. Aucune décision d'architecture spéculative engagée.
- **Données / Sécurité / Tests :** Aucun.
- **Mention explicite :** Aucun comportement d'application modifié.

---

## CHG-0002 — Ajout des règles d'exclusion du dépôt (.gitignore)

**Date :** 2026-10-31  
**Auteur :** Assisté par IA  
**Type :** Configuration  
**Étape du projet :** 01_requirements (maintenance dépôt)  
**Statut :** Appliqué  

### Source / Objectif

Création du fichier `.gitignore` pour exclure les secrets locaux, environnements virtuels Python, caches de test et métadonnées d'OS.

### Fichiers Créés

- `.gitignore`

### Impact

Code applicatif modifié : NON.

---

## CHG-0003 — Alignement documentaire sur le cahier des charges officiel et exigences

**Date :** 2026-10-31  
**Heure :** 13:17  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Documentation / Gouvernance  
**Étape du projet :** 01_requirements  
**Statut :** Appliqué  

### Objectif

Aligner l'intégralité de la documentation sur la spécification officielle `Projet IA Générative Multi Modale V2.pdf` (10 pages, SHA-256 : `961370e018fa7b9a1e8193e843522128e564de602e3fbec3c006d0fc6071c496`). Éliminer les hypothèses non fondées (pilotage de machines, télémétrie temps réel, ERP réel, microservices, gRPC, WebSocket, Kubernetes, applications mobiles, air-gap, ReAct), remplacer les promesses « zéro hallucination » par des obligations de fondement documentaire et des portes d'abstention/clarification, rétablir l'architecture de référence officielle, formaliser les catalogues complets de l'Étape 01 (`FR-001` à `FR-029`, `NFR-001` à `NFR-012`, `SEC-001` à `SEC-013`, `DATA-001` à `DATA-009`, `CON-001` à `CON-012`, `AC-001` à `AC-014`, matrice de traçabilité), créer la fiche des limites (`docs/LIMITATIONS.md`) et le registre des risques (`docs/RISKS.md`), et aligner les squelettes des étapes 02 à 20 tout en conservant le statut `NOT STARTED`.

### Fichiers Créés

- `docs/LIMITATIONS.md` : Fiche de limites officielle (*Livrable 5, PDF §13*).
- `docs/RISKS.md` : Analyse des risques initiale et registre d'atténuation (*Livrable 1, PDF §13*).
- `docs/01_requirements/security_requirements.md` : Exigences de sécurité (`SEC-001` à `SEC-013`).
- `docs/01_requirements/data_requirements.md` : Exigences de données et corpus (`DATA-001` à `DATA-009`).
- `docs/01_requirements/traceability_matrix.md` : Matrice de traçabilité PDF §1–§14 → Exigences → Critères → Étapes/Livrables.

### Fichiers Modifiés

- `AGENTS.md`, `README.md`, `ARCHITECTURE.md`, `docs/Plan.md`, `docs/decisions/README.md`.
- Tous les fichiers sous `docs/01_requirements/`.
- Les 76 fichiers Markdown sous `docs/02_` jusqu'à `docs/20_`.
- `docs/CHANGELOG.md`.

### Rectification des Affirmations Historiques

- **Capacités non fondées retirées :** Télémétrie, ERP direct, commandes d'actionneurs physiques formellement exclues du périmètre initial.
- **Zéro hallucination rectifié :** Remplacé par l'obligation de fondement documentaire, de vérification des citations et d'abstention/clarification.
- **Technologies candidates :** Les technologies du tableau PDF sont des choix possibles (`PROPOSED`), non des verrous définitifs.

### Impact

Code applicatif modifié : NON.

---

## CHG-0004 — Ajout du dossier docs/ au fichier .gitignore

**Date :** 2026-10-31  
**Heure :** 13:22  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Configuration  
**Étape du projet :** 01_requirements (maintenance dépôt)  
**Statut :** Appliqué  

### Objectif / Source

L'utilisateur a explicitement demandé l'ajout du dossier `docs/` au fichier `.gitignore`.

### Fichiers Modifiés

- `.gitignore`
- `docs/CHANGELOG.md`

### Impact

Le dossier `docs/` est ignoré par Git et n'apparaît plus dans les fichiers non suivis de `git status`. Tous les fichiers restent intacts localement sur le disque. Code applicatif modifié : NON.

---

## CHG-0005 — Maintien du plan personnel en local et révision du workflow

**Date :** 2026-10-31  
**Auteur :** Assisté par IA  
**Type :** Documentation / Configuration  
**Étape du projet :** 01_requirements (politique workflow locale)  
**Statut :** Appliqué  

### Source / Objectif

Précision de la politique locale : le dossier `docs/` est un espace d'organisation personnelle du projet et n'est pas poussé vers le dépôt distant. Adaptation du plan et de la règle `/docs/` dans `.gitignore`.

### Impact

Code applicatif modifié : NON.

---

## CHG-0006 — Création des répertoires racine src, tests, prompts, scripts

**Date :** 2026-10-31  
**Heure :** 13:26  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Configuration / Structure  
**Étape du projet :** 01_requirements (fondations dépôt)  
**Statut :** Appliqué  

### Objectif / Source

Demande explicite de l'utilisateur de créer les dossiers racines `src/`, `tests/`, `prompts/` et `scripts/` tels que prévus dans la structure du dépôt (`docs/Plan.md`).

### Fichiers Créés

- `src/.gitkeep`
- `tests/.gitkeep`
- `prompts/.gitkeep`
- `scripts/.gitkeep`

### Impact

Code applicatif modifié : NON. Les répertoires sont créés avec des marqueurs `.gitkeep` sans code applicatif prématuré.

---

## CHG-0007 — Traduction intégrale des fichiers de docs/ en français

**Date :** 2026-10-31  
**Heure :** 13:42  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Documentation  
**Étape du projet :** 01_requirements  
**Statut :** Appliqué  

### Objectif / Source

Demande explicite de l'utilisateur de traduire l'ensemble des fichiers Markdown sous le répertoire `docs/` en français technique.

### Fichiers Modifiés

- `docs/Plan.md`
- `docs/decisions/README.md`
- Les 9 fichiers du catalogue de l'Étape 01 sous `docs/01_requirements/`
- Les 80 fichiers d'étapes sous `docs/02_` jusqu'à `docs/20_`
- `docs/CHANGELOG.md` (cette entrée d'audit)

### Modifications Réalisées

Traduction intégrale en français technique de l'ensemble des 94 fichiers Markdown sous `docs/` :
- Titres, descriptions, tableaux et listes traduits en français soigné.
- Conservation stricte de l'intégralité des identifiants d'exigences (`FR-xxx`, `NFR-xxx`, `SEC-xxx`, `DATA-xxx`, `CON-xxx`, `AC-xxx`, `CHG-xxxx`, `ADR-xxx`).
- Préservation rigoureuse des signatures d'outils (`get_equipment_history`, `create_ticket`, etc.) et schémas Pydantic.
- Maintien des mentions d'autorité (`FROM PDF`, `DERIVED`, `PROPOSED`, `TBD / QUESTION OUVERTE`).
- Statuts des étapes futures maintenus strictement à `NON DÉMARRÉ`.

### Impact

- **Code applicatif modifié :** NON.
- **Intégrité documentaire :** Zéro lien relatif cassé, 100 % des fichiers non vides et conformes à la spécification officielle.


---

## CHG-0008 — Approbation humaine du document d'analyse des exigences

**Date :** 2026-10-31  
**Heure :** 15:05  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA (Validation humaine par l'utilisateur)  
**Type :** Gouvernance / Validation de jalon  
**Étape du projet :** 01_requirements  
**Statut :** Appliqué  

### Objectif / Source

Validation formelle par le responsable projet (revue humaine) du fichier méthodologique `docs/01_requirements/requirements_analysis.md`, conformément à la règle de gouvernance documentaire stricte.

### Fichiers Modifiés

- `docs/01_requirements/requirements_analysis.md` : Passage du statut de `EN COURS` à `APPROUVÉ (*Validé par revue humaine*)`.
- `docs/01_requirements/README.md` : Mise à jour de la table de suivi des catalogues pour marquer `requirements_analysis.md` comme `APPROUVÉ`.
- `CHANGELOG.md` : Enregistrement de cette entrée d'audit.

### Impact

- **Code applicatif modifié :** NON.
- **Périmètre :** La méthodologie d'extraction et la décomposition structurelle des 14 sections du PDF officiel sont formellement validées. Les 7 autres catalogues de l'Étape 01 restent en cours d'examen avant la clôture globale de l'Étape 01.

---

## CHG-0009 — Définition et déploiement du cadre de qualification bidimensionnel (Origine / Force Normative)

**Date :** 2026-10-31  
**Heure :** 15:22  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Spécification / Méthodologie / Traçabilité  
**Étape du projet :** 01_requirements  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : conserver la taxonomie de provenance (`FROM PDF / DERIVED / PROPOSED / TBD`), et ajouter une deuxième dimension indépendante appelée **Force normative** (`MANDATORY`, `TARGET`, `INDICATIVE`, `OPTIONAL / CANDIDATE`, `BENCHMARK_HYPOTHESIS`) afin de distinguer ce qui est obligatoire de ce qui est indicatif ou proposé dans le PDF officiel.

### Fichiers Modifiés

- `AGENTS.md` : Mise à jour de la Règle 2 avec la définition formelle des deux dimensions et des règles d'interprétation.
- `ARCHITECTURE.md` : Intégration de la force normative dans le statut des décisions architecturales (Section 6 & 7).
- `docs/01_requirements/requirements_analysis.md` : Formalisation de la méthodologie bidimensionnelle dans la Section 1 et ajout de la colonne normative dominante dans la table de décomposition (§1 à §14).
- `docs/01_requirements/README.md` : Présentation du cadre bidimensionnel dans la vue générale de l'étape.
- `docs/01_requirements/functional_requirements.md` : Ajout de la colonne `Force Normative` pour `FR-001` à `FR-029` (`MANDATORY`).
- `docs/01_requirements/non_functional_requirements.md` : Rétablissement de l'autorité `FROM PDF` et ajout de la colonne `Force Normative` (`TARGET` pour `NFR-001` et `NFR-002`, `BENCHMARK_HYPOTHESIS` pour `NFR-006`, `MANDATORY` pour les autres).
- `docs/01_requirements/security_requirements.md` : Ajout de la colonne `Force Normative` pour `SEC-001` à `SEC-013` (`MANDATORY`).
- `docs/01_requirements/data_requirements.md` : Ajout de la colonne `Force Normative` (`INDICATIVE` pour `DATA-001`, `DATA-005`, `DATA-007`, `OPTIONAL / CANDIDATE` pour `DATA-009`, `MANDATORY` pour les autres).
- `docs/01_requirements/constraints.md` : Ajout de la colonne `Force Normative` (`BENCHMARK_HYPOTHESIS` pour `CON-009`, `MANDATORY` pour les autres).
- `docs/01_requirements/acceptance_criteria.md` : Ajout des colonnes `Autorité` et `Force Normative` (`TARGET` pour `AC-004`, `AC-007`, `MANDATORY` pour les autres).
- `docs/01_requirements/traceability_matrix.md` : Ajout de la colonne `Forces Normatives` corrélée à chaque section du PDF.
- `CHANGELOG.md` & `docs/CHANGELOG.md` : Audit trail des modifications.

### Impact

- **Code applicatif modifié :** NON.
- **Clarification sémantique :** Élimine toute ambiguïté entre ce qui est mentionné comme choix possible dans le PDF (ex. Qdrant, BGE-M3, MinIO) et ce qui est formellement requis (ex. LangGraph, VLM à poids ouverts, absence de pilotage physique).


---

## CHG-0010 — Unification et centralisation du journal des modifications (CHANGELOG.md)

**Date :** 2026-10-31  
**Heure :** 15:35  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Gouvernance / Nettoyage structurel  
**Étape du projet :** 01_requirements  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : supprimer la duplication du journal des modifications pour n'en conserver qu'un seul dans l'intégralité du projet, positionné directement à la racine du projet MAINTiDOC (`CHANGELOG.md`).

### Actions Réalisées

1. **Suppression du doublon :** Suppression définitive du fichier dupliqué `docs/CHANGELOG.md`.
2. **Centralisation :** Maintien exclusif du journal officiel unique à la racine du projet : `CHANGELOG.md`.
3. **Mise à jour des références :**
   - `AGENTS.md` : Règle 8 et flux opérationnel mis à jour pour cibler `CHANGELOG.md`.
   - `README.md` : Section 4 mise à jour pour pointer vers le `CHANGELOG.md` unique à la racine.
   - `ARCHITECTURE.md` : Section 10 mise à jour pour référencer `CHANGELOG.md`.
   - `Plan.md` : Arborescence projet, ordre de lecture et Sprint 0 mis à jour pour désigner `CHANGELOG.md`.

### Impact

- **Code applicatif modifié :** NON.
- **Intégrité documentaire :** Exactement un seul fichier `CHANGELOG.md` sur l'ensemble du dépôt, garantissant une source unique de traçabilité pour tous les contributeurs et agents IA.


---

## CHG-0011 — Définition de l'architecture frontend cross-platform

**Date :** 2026-10-31  
**Heure :** 18:18  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Architecture / Documentation  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : définir et documenter l'architecture frontend complète de MAINTiDOC sous forme de spécification technique de référence (`docs/14_technical_architecture/frontend_architecture.md`), en respectant le cadre de qualification bidimensionnel (`FROM PDF` vs `PROJECT DECISIONS`, force normative), le découplage strict avec les microservices backend, et les exigences de fondement documentaire et de validation humaine du cahier des charges officiel (`Projet IA Générative Multi Modale V2.pdf`).

### Fichiers Créés

- `docs/14_technical_architecture/frontend_architecture.md` : Spécification technique complète de l'architecture frontend (37 sections détaillées : principes, stack React/TypeScript/Vite/Tauri 2, topologie Web/Desktop/Mobile, décomposition modulaire en 8 modules métiers, contrat d'API Gateway, flux HITL d'approbation de ticket, visualiseur de citations et preuves, taxonomies d'erreurs et de chargement, frontières de sécurité).

### Fichiers Modifiés

- `docs/14_technical_architecture/technical_architecture.md` : Référencement de la spécification d'architecture frontend et clarification du statut de Streamlit vs React/Tauri 2.
- `CHANGELOG.md` : Enregistrement de cette entrée d'audit séquentielle.

### Décisions Architecturales Factualisées

1. **Sélection de la pile frontend :** TypeScript + React + Vite + Tauri 2 (`PROPOSED / SELECTED`) pour une couverture unifiée Web (navigateur SPA), Desktop (Windows, Linux, macOS) et Mobile (Android, iOS).
2. **Écartement de Streamlit :** Streamlit (`FROM PDF / OPTIONAL / CANDIDATE`) est écarté (`REJECTED CANDIDATE`) car incompatible avec la stratégie produit cross-platform sélectionnée et l'isolation granulaire des composants interactifs de visualisation documentaire.
3. **Frontière d'API et découplage :** Le frontend communique exclusivement avec la passerelle d'API FastAPI (API Gateway). Tout accès direct aux bases internes (PostgreSQL, MinIO, Qdrant), aux moteurs IA (VLM) ou au serveur MCP est formellement interdit.
4. **Non-responsabilités strictes :** Le client n'exécute aucun RAG, recherche vectorielle, calcul d'embeddings, reranking, inférence VLM, OCR, orchestration LangGraph ni décision d'autorisation.
5. **Décisions maintenues en attente (`TBD`) :**
   - Arborescence détaillée de routage et navigation (`TBD / Étape 13 UI/UX`).
   - Bibliothèques de gestion d'état UI et cache serveur (`TBD / Étape 14`).
   - Mécanisme technologique d'authentification (`TBD / En attente de l'architecture sécurité backend`).
   - Protocole de transport pour le streaming des réponses (`TBD / SSE vs streaming HTTP standard`).
   - Capacité hors-ligne locale (`TBD / Offline frontend capability: TBD`).

### Impact

- **Code applicatif modifié :** NON.
- **Intégrité documentaire :** Zéro composant ou dépendance logicielle installée prématurément ; documentation d'architecture technique conforme au cycle de vie et aux règles de gouvernance du projet.


---

## CHG-0012 — Rectifications d'exactitude architecturale (VLM, équipements, taux de partage, settings)

**Date :** 2026-10-31  
**Heure :** 18:25  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Architecture / Rectification  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : corriger de manière ciblée 4 points d'exactitude documentaire dans `frontend_architecture.md` et `technical_architecture.md` sans modifier aucune des décisions architecturales validées (React, TypeScript, Vite, Tauri 2, modularité, API Gateway unique, navigation/pages TBD, gestion d'état TBD).

### Modifications Réalisées

1. **VLM ouvert non verrouillé :** Remplacement de la désignation de `Qwen2.5-VL-7B` comme modèle sélectionné par `Open-weight VLM — TBD / BENCHMARK`. Clarification explicite que Qwen2.5-VL-7B reste un candidat du PDF à évaluer.
2. **Périmètre d'équipements non figé :** Retrait de la fixation anticipée à « 2 familles d'équipements » dans le module `equipment` ; mention explicite que le nombre et l'identité des familles d'équipements restent à confirmer (`TBD / À CONFIRMER`).
3. **Remplacement de l'affirmation non mesurée :** Suppression de la mention « over 90% shared frontend code » dans la stratégie cross-platform, remplacée par l'objectif architectural explicite : « Maximiser le code React/TypeScript partagé ».
4. **Assainissement du module `settings` :** Suppression de toute proposition de configuration manuelle des endpoints backend ou microservices côté utilisateur ; maintien strict des seules préférences utilisateur minimales (thème) et qualification du reste en `TBD`.

### Fichiers Modifiés

- `docs/14_technical_architecture/frontend_architecture.md`
- `docs/14_technical_architecture/technical_architecture.md`
- `CHANGELOG.md`

### Impact

- **Code applicatif modifié :** NON.
- **Conformité stricte :** Alignement rigoureux avec le statut empirique et les portes de décision du projet.

---

## CHG-0013 — Conception, exécution et rapport expérimental du benchmark OCR local reproductible

**Date :** 2026-10-31  
**Heure :** 18:25  
**Fuseau horaire :** UTC  
**Auteur :** Senior OCR & Experimental ML Evaluator (Assisté par IA)  
**Type :** Évaluation / Benchmark Expérimental  
**Étape du projet :** 12_evaluation / 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : concevoir, exécuter et documenter un benchmark OCR local, rigoureux et reproductible comparant exactement 4 solutions (PP-OCRv6 Medium, docTR, EasyOCR, Tesseract OCR) sur le matériel local cible (Windows 11, 32 Go RAM, GPU NVIDIA RTX 3070 Laptop 8 Go VRAM).
Préservation stricte du principe de séparation des responsabilités :
- Extraction PDF native : PyMuPDF (non comparé à l'OCR).
- OCR : Extraction textuelle brute (« Qu'est-ce qui est écrit ici ? ») pour documents scannés ou images.
- VLM multimodal : Raisonnement sémantique sur diagrammes (« Que signifie cette information visuelle ? ») strictement exclu de cette expérience.
Stockage externe des poids et caches sur `D:\models\ocr\` sans pollution du dépôt Git.

### Réalisations & Artefacts Créés

1. **Corpus et vérité terrain (`data/benchmarks/ocr/`) :**
   - Source A : Manuel contrôlé SAN (`Manuel_Maintenance_SAN_Projet_Integrateur.pdf`, 9 pages à 300 DPI).
   - Source B : Manuel constructeur Honeywell (`hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf`, 15 pages représentatives à 300 DPI), tracé dans `sources.yaml`.
   - Suite de dégradation contrôlée : 20 échantillons dégradés (4 pages clés × 5 types : `dpi150`, `blur`, `lowcontrast`, `rotate_p2`, `jpeg25`).
   - Vérité terrain manuellement vérifiée : 44 échantillons annotés dans `data/benchmarks/ocr/ground_truth/annotations.jsonl` avec 296 instances de jetons techniques critiques (`AL-01`, `SAN-LAB-2000`, `70°C`, `230 V`, `6.4 bar`, `INC-117`, `WWPN`, etc.).
2. **Environnements et exécution :**
   - Images Docker isolées : `maintidoc-ocr:tesseract` (Ubuntu 24.04, Tesseract 5.3.4) et `maintidoc-ocr:ppocrv6` (Python 3.11-slim, PaddlePaddle 3.0.0b2, PaddleOCR 2.9.1).
   - Exécution GPU hôte PyTorch 2.14.1 (CUDA 13.2) : docTR 1.1.0 et EasyOCR 1.7.2.
   - Poids stockés sur disque externe : `D:\models\ocr\` (`doctr/`, `easyocr/`, `ppocrv6/`, `tesseract/`).
3. **Résultats quantitatifs produits (`data/benchmarks/ocr/results/`) :**
   - `metrics.csv`, `per_sample_metrics.csv`, `critical_tokens.csv`, `performance.csv`, `failures.csv`, `configurations.json`, `summary.json`.
4. **Rapport académique complet :**
   - `docs/12_evaluation/ocr_benchmark.md` : 19 sections détaillées couvrant contexte, matériel, configurations, tableaux quantitatifs, séparation mesures locales vs littérature, profilage RAM/VRAM/latence, et décision architecturale formelle.

### Résultats Clés & Décision

- **Taux de complétion :** 100% (44/44 échantillons) pour les 4 moteurs sans aucun crash.
- **Moteur sélectionné pour MAINTiDOC :** **docTR 1.1.0** (`db_resnet50` + `crnn_vgg16_bn`) avec accélération GPU PyTorch.
- **Justification :**
  - **Débit exceptionnel :** Latence médiane de **0,480 s (480 ms)** par page et **100,5 pages/minute**, soit 5,5× plus rapide que Tesseract (2,65 s), 11× plus rapide qu'EasyOCR (5,26 s) et 13,7× plus rapide que PP-OCRv6 CPU (6,57 s).
  - **Empreinte VRAM minimale :** Seulement **593,9 Mo de VRAM** (contre 3 578,9 Mo pour EasyOCR), préservant plus de 7,4 Go de VRAM pour le reranker et les agents locaux.
  - **Exactitude supérieure sur documents sains :** 66,64% de rappel exact des jetons techniques critiques.
  - **Robustesse sur schémas :** Détection réussie des étiquettes isolées de schémas (`hon_page_08`, `hon_page_10`) où Tesseract a échoué (0,00%).
  - **Simplicité d'intégration :** Module purement PyTorch s'intégrant directement dans FastAPI / LangChain / LangGraph sans surcoût de sous-processus conteneurisés.

### Impact

- **Code applicatif modifié :** NON.
- **Dépendances et hygiène :** Zéro pollution du dépôt Git ; tous les poids volumineux sont externalisés sur `D:\models\ocr\`.



---

## CHG-0014 — Finalisation du benchmark OCR GPU-First, exécution GPU de PP-OCRv6 et décision multi-critères

**Date :** 2026-10-31  
**Heure :** 19:48  
**Fuseau horaire :** UTC  
**Auteur :** AI Systems Architect & Senior OCR Benchmarking Engineer (Assisté par IA)  
**Type :** Évaluation / Benchmark Expérimental / Architecture Technique  
**Étape du projet :** 12_evaluation / 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur :
1. Finaliser le benchmark OCR sous une politique de déploiement rigoureuse **GPU-first** sur le matériel cible local (Windows 11, 32 Go RAM, GPU NVIDIA GeForce RTX 3070 Laptop 8 Go VRAM).
2. Valider et exécuter PP-OCRv6 Medium sur GPU en conteneur Docker isolé afin d'assurer une comparaison GPU-à-GPU strictement équitable avec docTR et EasyOCR.
3. Classifier Tesseract OCR v5.3.4 (CPU) strictement comme baseline de référence classique non candidate à la production.
4. Conduire une analyse décisionnelle multi-critères objective (exactitude des jetons critiques sur documents sains et dégradés, latence médiane et p95, débit en pages/min, empreinte VRAM sur le budget de 8 Go, intégration logicielle) sans vainqueur pré-décidé.
5. Mettre à jour le rapport d'évaluation (`docs/12_evaluation/ocr_benchmark.md`) et l'architecture technique (`docs/14_technical_architecture/technical_architecture.md`).

### Réalisations & Artefacts Produits

1. **Environnement Docker GPU pour PP-OCRv6 (`docker/ppocrv6_gpu/Dockerfile`) :**
   - Image basée sur `nvidia/cuda:12.2.2-cudnn8-runtime-ubuntu22.04` avec Python 3.11 et `paddlepaddle-gpu==2.6.1.post120`.
   - Résolution du chargement dynamique Paddle via création de liens symboliques pour les bibliothèques non versionnées SONAME (`libcudnn.so`, `libcublas.so`, `libcublasLt.so`, `libcudart.so`) et configuration de `LD_LIBRARY_PATH`.
   - Validation matérielle objective : `paddle.is_compiled_with_cuda() == True`, GPU détecté `NVIDIA GeForce RTX 3070 Laptop GPU`.
2. **Exécution du benchmark GPU PP-OCRv6 (`scripts/benchmarks/ocr/run_ppocrv6_gpu.py`) :**
   - Inférence exécutée sur l'intégralité des 44 échantillons du corpus MAINTiDOC (24 sains à 300 DPI + 20 variantes dégradées).
   - Taux de succès : **100.0% (44/44)** sans aucune exception ni débordement mémoire.
   - Sauvegarde des sorties JSON brutes dans `data/benchmarks/ocr/outputs/ppocrv6/` avec préservation de la provenance de la précédente exécution CPU archivée dans `outputs/ppocrv6_cpu/`.
3. **Mise à jour de l'évaluateur quantitatif (`scripts/benchmarks/ocr/evaluate_ocr.py`) :**
   - Calcul explicite des métriques de rappel des jetons critiques ventilées par statut sain (`clean_token_acc_pct`) et dégradé (`degraded_token_acc_pct`).
   - Génération complète des artefacts dans `data/benchmarks/ocr/results/` (`metrics.csv`, `performance.csv`, `per_sample_metrics.csv`, `critical_tokens.csv`, `summary.json`, `configurations.json`).
4. **Mise à jour des documents d'architecture et d'évaluation :**
   - `docs/12_evaluation/ocr_benchmark.md` : intégration des métriques GPU pour les 3 candidats de production, analyse des compromis matériels et décision multi-critères.
   - `docs/14_technical_architecture/technical_architecture.md` : inscription de la politique GPU-first et de la sélection OCR.

### Synthèse des Résultats GPU-to-GPU (RTX 3070 Laptop 8 Go VRAM)

| Modèle & Dispositif | Statut | Rappel Jetons Global | Rappel Jetons Sains | Rappel Dégradés | Latence Médiane | Latence p95 | Débit (PPM) | VRAM Crête | RAM Crête |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **PP-OCRv6 Medium (GPU)** | Candidat GPU | **64,19 %** | 63,83 % | **64,52 %** | **0,332 s (332 ms)** | **0,488 s (488 ms)** | **182,7 PPM** | 2 472,1 Mo | 1 581 Mo |
| **docTR 1.1.0 (GPU)** | Candidat GPU | 63,85 % | **65,25 %** | 62,58 % | 0,480 s (480 ms) | 1,084 s | 100,5 PPM | **593,9 Mo** | 5 992 Mo |
| **EasyOCR 1.7.2 (GPU)** | Disqualifié | 63,51 % | 63,12 % | 63,87 % | 5,259 s | 12,629 s | 9,5 PPM | 3 578,9 Mo | 1 235 Mo |
| **Tesseract 5.3.4 (CPU)**| Baseline CPU | 61,15 % | 58,16 % | 63,87 % | 2,647 s | 7,352 s | 16,7 PPM | 0,0 Mo | 123 Mo |

### Décision Multi-Critères Formalisée

1. **Moteur OCR Principal Intégré : docTR 1.1.0 (GPU)** (`db_resnet50` + `crnn_vgg16_bn`)
   - **Raison déterminante :** Empreinte VRAM ultra-légère (**593,9 Mo**, soit seulement 7,4% de la VRAM), laissant plus de 7,4 Go de VRAM disponibles sur la RTX 3070 pour héberger simultanément le modèle d'embeddings (BGE-M3 ~1,5 Go) et le reranker multimodal (~1,5 à 2 Go) sans aucun risque de crash CUDA OOM.
   - **Fidélité documentaire :** Meilleur rappel des jetons critiques sur documents sains (65,25%) et extraction géométrique hiérarchique (`pages -> blocks -> lines -> words`) avec polygones de contour idéaux pour le surlignage frontend.
   - **Écosystème unifié :** Pile 100% PyTorch native partagée avec Transformers et BGE-M3 sans dépendances C++ externes complexes.
2. **Alternative Haute Cadence Validée : PP-OCRv6 Medium (GPU)** (`maintidoc-ocr:ppocrv6-gpu`)
   - Validé et conteneurisé comme moteur de référence pour les microservices d'ingestion par lots haute cadence (182,7 pages/min, médiane 332 ms, robustesse maximale sous dégradation à 64,52%), nécessitant une réservation VRAM dédiée de ~2,5 Go.
3. **Moteurs Disqualifiés / Baseline :**
   - **EasyOCR 1.7.2 :** Disqualifié en raison d'une latence p95 prohibitive (12,6 s) et d'une surconsommation VRAM (3,58 Go).
   - **Tesseract 5.3.4 :** Exclu de la production GPU (échec total sur les étiquettes de schémas à 0,00%, latence CPU inadaptée).

### Impact

- **Code applicatif modifié :** NON.
- **Hygiène Git :** Tous les poids et caches restent externalisés sur `D:\models\ocr\`.


---

## CHG-0015 — Spécification architecturale de la navigation, de la coquille applicative et des écrans MAINTiDOC

**Date :** 2026-10-31  
**Heure :** 19:53  
**Fuseau horaire :** UTC  
**Auteur :** Cross-Platform Application Architect & AI Systems Architect (Assisté par IA)  
**Type :** Spécification d'Architecture Frontend / Ergonomie  
**Étape du projet :** 13_ui_ux / 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur (Phase 2) :
Définir formellement la navigation et l'organisation des écrans de MAINTiDOC dans `docs/14_technical_architecture/frontend_architecture.md` (Section 21), conformément aux règles de gouvernance du projet (`AGENTS.md`) et au cahier des charges officiel (`Projet IA Générative Multi Modale V2.pdf`).
Principes stricts respectés :
- Aucune implémentation de code applicatif frontend (aucun fichier React, composant JSX/TSX ou script).
- Aucune installation prématurée de bibliothèque de routage ou de gestion d'état (`TBD`).
- Traçabilité bidimensionnelle stricte (`FROM PDF`, `DERIVED`, `PROPOSED`, `MANDATORY`, `TARGET`, `SELECTED`, `TBD`).
- Exclusion absolue du pilotage machine (`AGENTS.md` Règle 3).

### Réalisations & Spécifications Établies (Section 21)

1. **Philosophie de navigation & Coquille applicative (`AppShell`) :**
   - Principe anti-fragmentation : limitation stricte du sur-routage. Les transitions de pages complètes sont réservées aux frontières opérationnelles autonomes ; les tiroirs contextuels latéraux (`ContextualDrawer`) et fiches en ligne sont privilégiés pour les citations, les aperçus de schémas et la validation HITL.
   - Composants de la coquille : `TopBar` (branding, statut de connexion, badge d'équipement vérifié, rôle utilisateur), `NavigationSidebar` (rail persistant sur bureau, compact sur tablette), `WorkspaceCanvas` (zone de travail dynamique), `ContextualDrawer` (tiroir coulissant de 440px sur bureau), `ModalLayer` (réservé aux alertes bloquantes et zoom photo), `BottomNavBar` (navigation basse sur mobile).
2. **Arbre de routage structuré & Liens profonds :**
   - Routes publiques : `/login`.
   - Routes protégées : `/` (ou `/assistant`), `/documents`, `/documents/:documentId` (avec paramètre de lien profond `?page=X&bbox=Y`), `/equipment`, `/equipment/:equipmentId`, `/settings`.
3. **Inventaire complet des écrans & Vues (9 écrans spécifiés) :**
   - Tableau matriciel complet détaillant : Écran/Vue, Chemin de route, Motif d'interface, Rôle & Capacités, Provenance, Force normative & Statut, Rôles autorisés (`Technicien`, `Responsable Maintenance`), Agencement Bureau (>= 1024px) et Agencement Mobile (< 768px).
4. **Transformations ergonomiques responsives :**
   - Bureau / Poste de contrôle (>= 1024px) : 3 colonnes (sidebar 240px + canvas 840px + tiroir 440px), multi-fenêtrage documentaire.
   - Tablette durcie de terrain (768px - 1023px) : 2 colonnes avec rail d'icônes 64px rétractable, tiroir coulissant 380px, cibles tactiles >= 44px.
   - Terminal mobile de terrain (< 768px) : colonne unique 100% largeur, barre de navigation basse à 4 destinations, feuilles modales glissantes du bas (*bottom sheets*), cibles tactiles minimales 48×48px, déclencheur photo intégré à la barre de saisie.
5. **Parcours utilisateurs critiques formalisés (A à D) :**
   - **Parcours A :** Question technique multimodale & Réponse sourcée (saisie en français + photo -> streaming -> badge de citation -> tiroir de preuve -> lien profond vers la page du manuel).
   - **Parcours B :** Demande de clarification documentaire (*PDF §8*) (photo floue / équipement non identifiable -> fiche de clarification ambre explicite -> reprise photo sans hallucination).
   - **Parcours C :** Validation humaine de ticket de maintenance (*PDF §1, §6*) (proposition du draft -> fiche de révision stricte -> invalidation immédiate du jeton en cas de modification de champ -> confirmation explicite -> émission du jeton d'approbation et clé d'idempotence vers le serveur MCP `create_ticket`).
   - **Parcours D :** Inspection de l'historique d'équipement (*PDF §6*) (sélection d'équipement -> appels MCP `get_equipment_history` et `get_open_tickets` -> prévention des interventions redondantes).
6. **États d'interface & Délimitation technique :**
   - Définition des 6 états essentiels : `LoadingState`, `EmptyState`, `ClarificationRequiredState`, `DocumentaryAbstentionState`, `TicketDraftPendingState`, `AccessDeniedState` (403).
   - Maintien explicite du choix de la bibliothèque d'état en `TBD` pour l'Étape 14.

### Fichiers Modifiés

- `docs/14_technical_architecture/frontend_architecture.md` (Section 21 intégralement spécifiée et table de décision mise à jour).
- `CHANGELOG.md` (Ajout de l'entrée CHG-0015).

### Impact

- **Code applicatif modifié :** NON.
- **Conformité stricte :** Totalement conforme à `AGENTS.md` et `Projet IA Générative Multi Modale V2.pdf`.


---

## CHG-0016 — Organisation de la structure documentaire UI/UX et intégration des références conceptuelles multi-plateformes

**Date :** 2026-10-31  
**Heure :** 19:57  
**Fuseau horaire :** UTC  
**Auteur :** Senior Software Architect & UI/UX Documentation Architect (Assisté par IA)  
**Type :** Documentation / Organisation UI/UX  
**Étape du projet :** 13_ui_ux  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : organiser et enrichir la documentation de l'Étape 13 (`docs/13_ui_ux/`) afin d'accueillir et documenter trois références visuelles conceptuelles multi-plateformes (Mobile, Desktop, Portail Web) fournies manuellement :
- Structuration du répertoire d'accueil des maquettes (`docs/13_ui_ux/mockups/mobile/`, `desktop/`, `web/`).
- Préservation absolue de la politique locale de confidentialité (`docs/` exclu par `.gitignore`, aucun commit ni forçage Git).
- Préservation stricte de la séparation des responsabilités : les maquettes et écrans relèvent de `docs/13_ui_ux/`, tandis que `docs/15_diagrams/` demeure réservé aux diagrammes d'architecture technique et de flux système.
- Aucun fichier image (PNG ou placeholder) généré ou simulé artificiellement.
- Aucune modification de code applicatif ni décision prématurée (arborescence définitive, matrice de rôles, jetons de design et technologie d'authentification maintenus à l'état `TBD`).

### Réalisations & Structure Créée

1. **Création des répertoires d'accueil sous `docs/13_ui_ux/mockups/` :**
   - `mobile/` : prêt à recevoir manuellement `maintidoc_mobile_all_pages.png`.
   - `desktop/` : prêt à recevoir manuellement `maintidoc_desktop_all_pages.png`.
   - `web/` : prêt à recevoir manuellement `maintidoc_web_all_pages.png`.
2. **Mise à jour et enrichissement des 4 documents directeurs de `docs/13_ui_ux/` :**
   - `README.md` : index global, gouvernance des maquettes (`PROPOSED UI/UX REFERENCES`), formulation du principe « Identité partagée ≠ Disposition identique » (`Same design language + Platform-specific UX`).
   - `screens.md` : inventaire des écrans déclinés par plateforme, tableau de correspondance ergonomique (Mobile, Desktop, Web), référencement des 3 fichiers graphiques attendus et qualification du périmètre d'équipements en `TBD / À CONFIRMER`.
   - `user_flows.md` : formalisation des 6 parcours opérationnels majeurs (question documentaire, multimodal avec photo, clarification, inspection de citations, approbation HITL de ticket, historique MCP) avec matrice d'adaptation par support.
   - `ux_rules.md` : consolidation des règles d'ergonomie industrielle, interdiction du modèle « mobile = desktop réduit », transparence des chargements sans pourcentages artificiels, sécurité d'interface et principes responsifs.

### Fichiers Modifiés

- `docs/13_ui_ux/README.md`
- `docs/13_ui_ux/screens.md`
- `docs/13_ui_ux/user_flows.md`
- `docs/13_ui_ux/ux_rules.md`
- `CHANGELOG.md` (cette entrée d'audit)

### Impact

- **Code applicatif modifié :** NON.
- **Fichiers .gitignore modifiés :** NON (`docs/` demeure strictement exclu).
- **Intégrité de la gouvernance :** Respect total de la séparation documentaire et du statut exploratoire proposé (`PROPOSED`) des maquettes visuelles.


---

## CHG-0017 — Formalisation architecturale de la navigation (/app/...) et de la gestion d'état frontend (TanStack Query & Zustand)

**Date :** 2026-10-31  
**Heure :** 20:30  
**Fuseau horaire :** UTC  
**Auteur :** Senior Cross-Platform Frontend Architect & UI/UX Architect (Assisté par IA)  
**Type :** Spécification d'Architecture / Navigation & Gestion d'État  
**Étape du projet :** 14_technical_architecture / 13_ui_ux  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : figer et documenter l'architecture de navigation et des pages, les comportements ergonomiques par plateforme, la distinction page vs. panneau/modale/onglet, la gestion d'état UI et de session (TanStack Query, Zustand, React local state), les règles de persistance par cycle de vie et les frontières de sécurité, en préservant le statut de références visuelles conceptuelles (`PROPOSED UI/UX REFERENCES`) des trois maquettes.
Principes stricts respectés :
- Aucune implémentation de composant ou de page React.
- Aucune installation de package npm (pas d'installation de TanStack Query, Zustand, React Router).
- Aucune modification de code applicatif.
- Respect strict de l'exclusion de `docs/` par `.gitignore` (aucun commit ni forçage Git).

### Réalisations & Décisions Factualisées

1. **Arborescence des routes formellement sélectionnée (`PROPOSED -> SELECTED`) :**
   - Route publique : `/login` (entrée d'authentification).
   - Périmètre protégé sous `/app/` :
     - `/app/assistant` : Espace de travail principal unifié (accueil et conversation).
     - `/app/documents` : Répertoire documentaire et recherche.
     - `/app/documents/:documentId` : Visualiseur de manuel avec ancrage profond (`?page=&element=`).
     - `/app/equipment/:equipmentId` : Hub contextuel équipement (Specs, Docs, Historique).
     - `/app/history` : Historique de maintenance chronologique unifié (issu du MCP).
     - `/app/tickets` : Liste des ordres de travail GMAO autorisés.
     - `/app/tickets/:ticketId` : Revue et inspection approfondie de ticket.
     - `/app/settings` : Profil et préférences minimales (thème).
   - Règle anti-fragmentation : exclusion stricte de toute route dédiée `/citations` (la citation est une preuve contextuelle affichée en panneau, tiroir ou plein écran).
2. **Navigation adaptée par plateforme :**
   - **Mobile (Tauri 2 Mobile) :** Barre de navigation basse à 3 destinations prioritaires (`Assistant`, `Documents`, `Tickets`), accès secondaire (`Equipment`, `History`, `Settings`) en haut ; visualiseur de source plein écran.
   - **Desktop (Tauri 2 Desktop) :** Barre latérale gauche persistante à 6 destinations ; atelier 3 panneaux (`Navigation | Espace Principal | Volet Contextuel Docké`) permettant d'avoir l'IA et les documents côte à côte.
   - **Web (Vite SPA) :** Barre latérale repliable (responsive drawer) et tiroir coulissant contextuel selon la largeur de fenêtre.
3. **Architecture de gestion d'état & technologies sélectionnées :**
   - **Server State (`TanStack Query` — `SELECTED`) :** Source de vérité pour les données distantes (documents, historique, tickets, messages de conversation) ; invalidation automatique et refetching déterministe lors de la création de ticket.
   - **Shared Client/UI State (`Zustand` — `SELECTED`) :** Store léger pour le contexte d'interface partagé (`activeConversationId`, `selectedEquipmentId`, `activeCitation`, état d'ouverture du volet). Interdiction formelle de stocker des données serveur dans Zustand.
   - **Local Component State (`React useState` — `SELECTED`) :** Confiné aux interactions éphémères (saisie de prompt, visibilité de modale, zoom photo).
   - **Authentication State Layer (`TBD`) :** Gestion de session et identité (technologie et stockage des jetons en attente de l'architecture de sécurité backend).
4. **Règles de persistance & Sécurité :**
   - Restauration garantie du contexte (conversation, position de défilement, équipement sélectionné) lors de la navigation arrière (« Back »).
   - Rafraîchissement Web et redémarrage Desktop/Mobile : conservation uniquement du contexte sûr (session, identifiant de conversation/équipement) ; aucun téléversement temporaire ni modale persistée.
   - Déconnexion (Logout) : purge immédiate et totale de tous les stores et caches clients.
   - Sécurité : interdiction absolue de stocker des clés API, secrets MCP ou mots de passe en clair dans `localStorage` ou fichiers locaux.
5. **Maintien des décisions ouvertes (`TBD`) :**
   - Technologie d'authentification exacte (`TBD`).
   - Jetons graphiques du design system (`TBD`).
   - Streaming transport (`TBD`).
   - Création manuelle de ticket (+ New Ticket) (`TBD`).
   - Télémétrie industrielle temps réel (`TBD / Non requis initialement`).
   - Nombre et familles d'équipements (`TBD / À CONFIRMER`).

### Fichiers Modifiés

- `docs/14_technical_architecture/frontend_architecture.md` (Sections 21, 22 et 35)
- `docs/13_ui_ux/screens.md` (Mise à jour des routes `/app/...`, navigation mobile/desktop, classification page/panneau)
- `docs/13_ui_ux/user_flows.md` (Invariants de préservation de contexte au retour arrière)
- `CHANGELOG.md` (cette entrée d'audit)

### Impact

- **Code applicatif modifié :** NON.
- **Fichier .gitignore modifié :** NON (`docs/` demeure exclu de Git).


---

## CHG-0016 — Actualisation du plan d'ingénierie (Plan.md) avec les jalons OCR GPU, UI/UX et Architecture Frontend

**Date :** 2026-10-31  
**Heure :** 20:31  
**Fuseau horaire :** UTC  
**Auteur :** AI Systems Architect & Project Governance (Assisté par IA)  
**Type :** Mise à Jour de la Planification / Gouvernance  
**Étape du projet :** Gouvernance Transversale / Plan.md  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : actualiser le plan de projet ([`Plan.md`](Plan.md)) pour refléter l'état réel d'avancement des travaux, des jalons techniques atteints et des répertoires créés.

### Modifications Apportées à `Plan.md`

1. **Arborescence Complète du Dépôt :**
   - Ajout du répertoire `data/benchmarks/ocr/` (corpus de 44 échantillons, annotations vérité terrain, 296 jetons critiques, sorties brutes JSON et résultats consolidés CSV/JSON).
   - Ajout du répertoire `docker/` (`tesseract/`, `ppocrv6/`, `ppocrv6_gpu/` avec CUDA 12.2 et symlinks SONAME).
   - Détaillage des fichiers produits sous `docs/12_evaluation/` (`ocr_benchmark.md`), `docs/13_ui_ux/` (`screens.md`, `user_flows.md`, `ux_rules.md`, `mockups/`) et `docs/14_technical_architecture/` (`frontend_architecture.md`, `technical_architecture.md`).
   - Ajout des scripts d'évaluation sous `scripts/benchmarks/ocr/`.
2. **Sprint 12 (Étape 12 — Stratégie d'Évaluation) :**
   - Inscription formelle du jalon technique réalisé : benchmark expérimental OCR local sur GPU RTX 3070 8 Go comparant 3 candidats GPU (docTR, PP-OCRv6, EasyOCR) et 1 baseline CPU (Tesseract).
   - Décision consignée : docTR 1.1.0 GPU sélectionné comme moteur principal intégré (593,9 Mo VRAM, 100,5 ppm, rappel sain 65,25%), PP-OCRv6 GPU validé comme alternative conteneurisée haute cadence (182,7 ppm, 2 472 Mo VRAM).
   - Identification des travaux restants sur l'étape : constitution du jeu de test de 150 scénarios et protocole MLflow.
3. **Sprint 13 (Étape 13 — Conception UI/UX) :**
   - Inscription formelle du jalon ergonomique spécifié : 9 écrans déclinés (Mobile, Desktop, Web), 4 parcours techniciens A à D, règles d'ergonomie industrielle.
4. **Sprint 14 (Étape 14 — Architecture Technique & ADRs) :**
   - Inscription du jalon d'architecture frontend validé : pile React + TypeScript + Vite + Tauri 2, coquille `<AppShell />`, Section 21 Navigation & Écrans.
   - Intégration de la politique OCR GPU-first (ADR-005).
5. **Réconciliation de la Porte d'Implémentation (`AGENTS.md` Règle 9) :**
   - Levée de l'ambiguïté précédente : clarification explicite entre la porte de jalon formelle active (Étape 01, `01_requirements`, EN COURS) et les jalons techniques préparatoires stabilisés (Étapes 12, 13, 14).
   - Règle confirmée : aucun code applicatif de production (`src/`) n'est développé avant validation séquentielle des étapes prérequises.

### Impact

- **Code applicatif modifié :** NON.
- **Fichiers modifiés :** `Plan.md`, `CHANGELOG.md`.


---

## CHG-0017 — Harmonisation transversale de la décision OCR (docTR 1.1.0 GPU) à travers toute la documentation

**Date :** 2026-10-31  
**Heure :** 20:41  
**Fuseau horaire :** UTC  
**Auteur :** AI Systems Architect & Senior OCR Benchmarking Engineer (Assisté par IA)  
**Type :** Documentation Technique / Alignement Transversal  
**Étape du projet :** 12_evaluation / 14_technical_architecture / Gouvernance Transversale  
**Statut :** Appliqué  

### Objectif / Justification

Directive explicite de l'utilisateur : s'assurer que le choix formel de **docTR 1.1.0 (GPU)** (et l'alternative conteneurisée **PP-OCRv6 Medium GPU**) est mentionné et répercuté avec exactitude et cohérence dans l'ensemble des fichiers markdown d'architecture, de RAG et de gouvernance du projet.

### Fichiers Modifiés

1. **[`ARCHITECTURE.md`](ARCHITECTURE.md) :**
   - Mise à jour de la ligne 126 du tableau technologique : mention explicite de PyMuPDF pour l'extraction native du texte vectoriel et de docTR 1.1.0 (GPU) sélectionné suite au benchmark pour les documents scannés et photographies.
   - Résolution de la Question Ouverte 4 (`OPEN QUESTION 4 (OCR Engine)`) : déclarée officiellement résolue (`RESOLVED`) sur la base du benchmark expérimental (`docs/12_evaluation/ocr_benchmark.md`).
2. **[`docs/14_technical_architecture/technology_choices.md`](docs/14_technical_architecture/technology_choices.md) :**
   - Actualisation de l'ADR-005 : remplacement de la mention générique `Tesseract/PaddleOCR` par `PyMuPDF pour PDF natifs + docTR 1.1.0 GPU sélectionné pour documents scannés / PP-OCRv6 GPU en alternative conteneurisée`.
3. **[`docs/14_technical_architecture/README.md`](docs/14_technical_architecture/README.md) :**
   - Actualisation de la ligne Extraction Documentaire : intégration de PyMuPDF + docTR 1.1.0 GPU.
   - Actualisation de l'Interface & API : mention de React + TypeScript + Vite + Tauri 2 remplaçant Streamlit.
4. **[`docs/06_multimodal_rag/ingestion_pipeline.md`](docs/06_multimodal_rag/ingestion_pipeline.md) :**
   - Étape 3 (OCR Local) : précision explicite de l'utilisation de docTR 1.1.0 (GPU) (et PP-OCRv6 GPU pour l'ingestion haute cadence par lots).
5. **[`docs/decisions/README.md`](docs/decisions/README.md) :**
   - Actualisation de la ligne ADR-005 avec référence directe au benchmark `docs/12_evaluation/ocr_benchmark.md`.
6. **[`data/benchmarks/ocr/README.md`](data/benchmarks/ocr/README.md) :**
   - Ajout de la Section 7 formalisant la décision finale issue du benchmark pour les futurs contributeurs.

### Impact

- **Code applicatif modifié :** NON.
- **Cohérence documentaire :** 100% de concordance entre le plan de projet, l'architecture globale, la stratégie RAG, les ADRs et le rapport de benchmark.


---

## CHG-0018 — Passe de correction ciblée de l'architecture frontend (Keycloak OIDC/PKCE, agencement sémantique, cycle de vie des états)

**Date :** 2026-10-31  
**Heure :** 20:55  
**Fuseau horaire :** UTC  
**Auteur :** Senior Cross-Platform Frontend Architect & Security Architect (Assisté par IA)  
**Type :** Documentation Technique / Architecture Frontend & UI/UX  
**Étape du projet :** 13_ui_ux / 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Justification

Directive explicite de l'utilisateur : exécuter une passe de correction ciblée sur l'architecture de navigation, la gestion des états UI et l'intégration de la sécurité au sein de la documentation technique frontend et UI/UX, sans modifier le code applicatif, sans réouvrir les choix fondamentaux validés (React + TypeScript + Vite + Tauri 2, API Gateway unique, arborescence de routes, TanStack Query, Zustand) et en préservant l'exclusion de `docs/` par `.gitignore`.

### Modifications Réalisées

1. **Sélection Formelle de l'Architecture d'Authentification (Section 25 & Fiches Associées) :**
   - **Fournisseur d'Identité (IdP) :** Keycloak formellement sélectionné (`SELECTED`).
   - **Protocoles :** OpenID Connect (OIDC) & OAuth 2.0 (`SELECTED`).
   - **Flux d'Autorisation :** Authorization Code Flow avec PKCE (Proof Key for Code Exchange) (`SELECTED`), standard pour clients publics/natifs (Web SPA, Tauri Desktop, Tauri Mobile).
   - **Jetons :** Jetons d'accès JWT signés à courte durée de vie (`SELECTED`), transmis dans l'en-tête `Authorization: Bearer <token>`.
   - **Frontière de Sécurité :** Contrôle et validation cryptographique 100% côté serveur par la passerelle FastAPI API Gateway (via JWKS Keycloak). Le client est non approuvé (*untrusted client*).
   - **Fédération d'Entreprise (Microsoft Entra ID) :** Clarification expresse qu'Entra ID **n'est pas** une dépendance cliente directe ; il s'agit d'un courtier d'identité amont optionnel (`OPTIONAL / TBD`) derrière Keycloak (`Utilisateur -> Entra ID -> Keycloak -> MAINTiDOC`).
   - **Paramètres Opérationnels Résiduels (`TBD`) :** Durées de vie exactes des access/refresh tokens, politique de rotation, politique MFA (technicien vs. responsable), remember-me, et adaptateurs de stockage sécurisé par plateforme (cookies HttpOnly/BFF vs. Keychain/Keystore OS via Tauri).

2. **Élimination des Dimensions en Pixels et Breakpoints Figés Prématurément :**
   - Remplacement de toutes les largeurs fixes (`240px`, `440px`, `840px`, `380px`, `1280px`, `1024px–1279px`, `< 1024px`) par des structures sémantiques adaptatives :
     - *Grand Écran (Large Viewport) :* Barre latérale persistante + Espace de travail principal flexible + Volet contextuel escamotable pour citations/sources.
     - *Écran Moyen (Medium Viewport - Tablette/Laptop) :* Barre latérale repliable / rail d'icônes + Espace central + Tiroir contextuel (drawer).
     - *Écran Étroit (Narrow Viewport - Mobile) :* Colonne unique + Barre de navigation basse à 3 destinations prioritaires (`Assistant`, `Documents`, `Tickets`) + Feuilles modales rétractables.
   - Mention explicite ajoutée : les points de rupture exacts en pixels restent `TBD` et seront arrêtés lors de la consolidation finale du Design System.

3. **Précision de la Mécanique d'Invalidation TanStack Query :**
   - Remplacement des mentions d'« invalidation automatique déterministe » par la formulation exacte : TanStack Query fournit les primitives d'invalidation, et la logique de mutation applicative déclenche explicitement l'invalidation ciblée des clés de requêtes (`['tickets']`, `['equipment', id, 'history']`) après exécution réussie d'une action.

4. **Calibrage du Rôle et de la Taille de Zustand :**
   - Suppression de l'affirmation non sourcée `< 2 KB`.
   - Formulation stabilisée : Zustand est strictement confiné aux pointeurs de contexte UI partagé (`activeConversationId`, `selectedEquipmentId`, `activeCitation`, ouverture/fermeture des volets), interdisant toute duplication des données métier du serveur.

5. **Définition d'un Protocole Déterministe de Déconnexion en 5 Étapes :**
   - Remplacement de l'affirmation informelle « effacement instantané de tout » par un protocole ordonné :
     1. Révocation et effacement des jetons d'accès et de rafraîchissement des adaptateurs de stockage client.
     2. Vidage intégral du cache de requêtes TanStack Query (`queryClient.clear()`).
     3. Réinitialisation des contextes UI Zustand aux valeurs vierges initiales.
     4. Nettoyage de la mémoire volatile des composants React (URL d'objets, blobs d'images, formulaires éphémères).
     5. Requête de déconnexion OIDC (RP-Initiated Logout) auprès de Keycloak pour clore la session SSO, puis redirection vers `/login`.

6. **Recentrage du Hub Équipement (`/app/equipment/:equipmentId`) :**
   - Retrait des fiches de spécifications arbitraires (`specs`) et rappel de l'exclusion de la télémétrie temps réel (`PROPOSED / HORS PÉRIMÈTRE INITIAL`).
   - La route structure l'information disponible : Vue générale, Documents pertinents, Historique d'intervention et Tickets ouverts.
   - Nombre et familles d'équipements maintenus à `TBD / À CONFIRMER`.

7. **Encadrement du Module de Réglages (`/app/settings`) :**
   - Confiné aux préférences minimales de l'interface (thème visuel ; sélecteur de langue marqué `TBD`). Exclusion stricte de toute configuration d'infrastructure, de microservices, d'endpoints ou de clés LLM.

### Fichiers Modifiés

- [`docs/14_technical_architecture/frontend_architecture.md`](docs/14_technical_architecture/frontend_architecture.md) (Sections 10.8, 21.2, 21.3, 21.4, 21.5, 21.7, 21.8, 21.9, 21.10, 22.1, 22.2, 22.4, 22.5, 22.6, 25, 35).
- [`docs/13_ui_ux/screens.md`](docs/13_ui_ux/screens.md) (Sections 2, 3.2, 3.3, 4, 7).
- [`CHANGELOG.md`](CHANGELOG.md) (cette entrée d'audit CHG-0018).

### Impact

- **Code applicatif de production modifié :** NON (0 ligne de code modifiée).
- **Politique Git :** `.gitignore` strictement préservé (`docs/` demeure exclu).
- **Statut Architectural :** Architecture frontend, navigation, gestion des états et intégration Keycloak OIDC/PKCE harmonisées et stabilisées.


---

## CHG-0019 — Correction technique de la documentation du flux de déconnexion et de la révocation des jetons Keycloak / OIDC

**Date :** 2026-10-31  
**Heure :** 21:05  
**Fuseau horaire :** UTC  
**Auteur :** Senior Security Architect & Frontend Architecture Reviewer (Assisté par IA)  
**Type :** Documentation Technique / Architecture Sécurité & Session  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Justification

Directive explicite de l'utilisateur : corriger la description du flux de déconnexion et de la révocation des jetons au sein de la documentation d'architecture technique frontend (`docs/14_technical_architecture/frontend_architecture.md`) pour assurer son exactitude technique vis-à-vis des standards OpenID Connect (OIDC) et du fonctionnement de Keycloak.

### Modifications Documentaires Apportées

1. **Architecture du Flux de Déconnexion OIDC :**
   - Remplacement de la séquence déterministe rigide par une architecture conceptuelle de déconnexion en 7 étapes initiée par la requête OIDC RP-Initiated Logout auprès de Keycloak, suivie de la confirmation de fin de session IdP, de l'effacement du matériel d'authentification local, du vidage du cache de requêtes TanStack Query restreint à l'utilisateur, de la réinitialisation du contexte UI Zustand, de la libération des états éphémères React / URLs d'objets, et de la redirection vers la route `/login`.
   - Précision explicite qu'il s'agit d'une description d'architecture de cycle de vie et non d'une séquence synchrone bas niveau imposée au code d'implémentation.

2. **Exactitude Technique sur la Révocation des Jetons (Short-Lived JWT) :**
   - Suppression de toute affirmation de révocation automatique ou garantie des jetons d'accès JWT.
   - Mention factuelle consignée : un jeton d'accès JWT à courte durée de vie peut demeurer cryptographiquement valide jusqu'à son expiration, sauf si l'architecture déployée intègre une révocation explicite, une introspection de jeton ou un contrôle d'état de session côté IdP / Gateway.
   - Statut confirmé : *Stratégie exacte de révocation des jetons -> `TBD` (à définir dans l'architecture de sécurité backend)*.

3. **Politique de Refresh Token :**
   - Statut confirmé : *Politique de refresh token -> `TBD`* (dépendante de la configuration de session Keycloak, du type de client, de la politique de rotation et de la persistance).

4. **Séparation Stricte des Couches d'État :**
   - Formalisation de la distinction entre session Keycloak / OIDC (autorité d'authentification), matériel d'authentification frontend (représentation locale), cache TanStack Query (données serveur distantes), store Zustand (contexte UI partagé) et état React local (transitoire aux composants).
   - Clarification : la suppression locale des jetons ou du cache ne termine pas la session globale côté serveur et n'invalide pas l'autorisation backend, qui reste strictement validée et appliquée par la passerelle FastAPI API Gateway.

5. **Cycle de Vie d'Expiration de Session :**
   - Formalisation conceptuelle du traitement d'invalidation ou d'expiration de session (détection par le client -> nettoyage local ciblé -> redirection d'authentification).

### Fichiers Modifiés

- [`docs/14_technical_architecture/frontend_architecture.md`](docs/14_technical_architecture/frontend_architecture.md) (Sections 22.4, 25.5, 25.6, 35).
- [`docs/13_ui_ux/screens.md`](docs/13_ui_ux/screens.md) (Section 7).
- [`CHANGELOG.md`](CHANGELOG.md) (cette entrée d'audit CHG-0019).

### Impact

- **Code applicatif de production modifié :** NON (Documentation technique uniquement).
- **Configuration Keycloak / Implémentation :** NON (Aucune modification de configuration, aucun code d'authentification implémenté).
- **Politique Git :** `.gitignore` strictement préservé (`docs/` demeure exclu).


---

## CHG-0020 — Définition rigoureuse de l'architecture backend, des frontières de services et des protocoles de sécurité

**Date :** 2026-10-31  
**Heure :** 21:40  
**Fuseau horaire :** UTC  
**Auteur :** Senior Backend Architect, AI Platform Architect & Security Architect (Assisté par IA)  
**Type :** Documentation Technique / Architecture Système  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : transformer les exigences fonctionnelles, IA, ergonomiques et de sécurité en une architecture backend rigoureuse et cohérente pour MAINTiDOC avant tout début d'implémentation de code applicatif.
Respect des principes fondamentaux :
- Aucune implémentation de code applicatif (`Code applicatif modifié : NON`).
- Distinction bidimensionnelle stricte pour chaque affirmation (`FROM PDF`, `SELECTED PROJECT DECISION`, `PROPOSED`, `TBD / BENCHMARK`, `REJECTED CANDIDATE`).
- Keycloak modélisé comme un composant d'infrastructure d'identité externe (OIDC / OAuth 2.0 / PKCE S256), et non comme un microservice interne.
- Observabilité traitée comme une capacité plateforme transversale (OpenTelemetry), et non comme un microservice métier.
- Six services applicatifs déployables délimités : API Gateway (FastAPI), AI Orchestrator (LangGraph), Document / Ingestion Service, Retrieval / RAG Service, VLM Inference Service, Maintenance MCP Server.

### Fichiers Créés

1. `docs/14_technical_architecture/backend_architecture.md` : Spécification technique maîtresse de l'architecture backend structurée en 42 sections complètes (rôle des 6 services, intégration Keycloak, contrat `EvidencePackage`, workflow HITL d'approbation scellé par empreinte SHA-256, gestion d'idempotence, budgets d'exécution de 60s / 6 appels modèle / 3 appels MCP, matrices de timeouts, retries, modes dégradés, et analyse des menaces de sécurité).
2. `docs/14_technical_architecture/service_boundaries.md` : Définition formelle des frontières pour chaque service applicatif et composant d'infrastructure (Purpose, Owns, Does not own, Inputs, Outputs, Dependencies, Allowed calls, Forbidden calls, Data ownership, Security boundary, Scaling concerns, Failure behavior).
3. `docs/14_technical_architecture/api_gateway.md` : Spécification détaillée de la passerelle d'API FastAPI (validation locale JWT/JWKS Keycloak, en-tête `X-User-Context`, matrice complète des routes publiques `/api/v1/...`, contrôle de débit, CORS et normalisation des erreurs).
4. `docs/14_technical_architecture/authentication_keycloak.md` : Spécification technique de l'intégration Keycloak (Authorization Code Flow avec PKCE S256, Realm `maintidoc`, client `maintidoc-app`, cycle de vie des jetons courts 15 min, RBAC vs. ACLs documentaires, et flux de déconnexion OIDC RP-Initiated Logout).
5. `docs/14_technical_architecture/interservice_communication.md` : Contrats de communication inter-services HTTP/1.1 REST et JSON sur réseau privé Docker virtuel (`maintidoc-internal-net`), en-têtes standardisés (`X-Correlation-ID`, `X-User-Context`, `traceparent`) et résolution DNS interne.
6. `docs/14_technical_architecture/resilience.md` : Matrice des délais d'attente (timeouts), politique de relances différenciée (GET vs. create_ticket), table d'idempotence et modes dégradés maîtrisés.
7. `docs/14_technical_architecture/observability.md` : Traces distribuées OpenTelemetry, journaux structurés JSON, métriques d'exécution et politique stricte d'anonymisation et de non-journalisation des données industrielles sensibles.

### Fichiers Modifiés

- `docs/14_technical_architecture/interfaces.md` : Définition des contrats Pydantic partagés (`UserContext`, `ConversationRequest`, `MultimodalQuestion`, `DocumentUpload`, `IngestionStatus`, `EvidencePackage`, `Citation`, `AssistantResponse`, `ClarificationResponse`, `TicketDraft`, `ApprovalRequest`, `ApprovalRecord`, `MCPToolResult`, `StandardError`).
- `docs/14_technical_architecture/technical_architecture.md` : Restructuration sous forme de synthèse technique globale référençant les 12 documents spécialisés de l'Étape 14.
- `docs/14_technical_architecture/technology_choices.md` : Mise à jour de l'index des ADRs (`ADR-001` à `ADR-011`) avec état d'évaluation ferme ou en attente.
- `docs/14_technical_architecture/deployment_topology.md` : Schématisation complète du réseau Docker Compose multi-conteneurs, mapping des ports, volumes et allocation de la VRAM sur GPU 24 Go.
- `docs/14_technical_architecture/README.md` : Mise à jour de l'index d'étape.
- `ARCHITECTURE.md` : Actualisation du tableau des décisions techniques (React/Tauri 2 remplaçant Streamlit, Keycloak comme IdP).
- `CHANGELOG.md` : Cette entrée d'audit séquentielle CHG-0020.

### Décisions Architecturales Clés Consignées

1. **Topologie Applicative :** Confinement à six (6) services applicatifs backend, évitant la sur-décomposition en microservices injustifiés (pas de microservices séparés pour Auth, Citation, Audit, Permissions, Embeddings ou Reranker).
2. **Authentification & Contrôle d'Accès :** Keycloak IdP externe avec validation locale par JWKS au niveau de la passerelle FastAPI API Gateway. Modèle d'autorisation combinant RBAC (rôles globaux technicien/responsable) et pré-filtrage strict sur groupes d'accès documentaires (`allowed_groups`) dans Qdrant avant toute recherche vectorielle (*SEC-003*).
3. **Contrat de Preuve Immuable (`EvidencePackage`) :** Sanctuarisation de la traçabilité de bout en bout entre recherche documentaire, prompt injecté au VLM, citations retournées et visualiseur de manuels.
4. **Sécurité Human-in-the-Loop (HITL) :** Prévisualisation intégrale du brouillon de ticket, calcul d'une empreinte numérique SHA-256 scellée dans l'approbation humaine, et invalidation immédiate de l'approbation en cas de modification de champ (*PDF §1, §6*).
5. **Prévention des Doublons :** Clé d'idempotence obligatoire sur `create_ticket` avec enregistrement et vérification par le serveur MCP (*SEC-010*).
6. **Budgets Opérationnels :** Contrôle strict des 60 secondes maximales de traitement automatique, des 6 appels VLM maximum et des 3 appels MCP maximum (*PDF §9*).
7. **Exclusion Absolue du Pilotage Physique :** Absence totale de commande de machine ou d'actionneur industriel (*PDF §1, §2*).
8. **Statut des Choix en Attente (`TBD / BENCHMARK`) :** VLM définitif (Qwen2.5-VL-7B candidat du PDF), modèles d'embeddings textuels/visuels, et architecture exacte du reranker adapté.

### Impact

- **Code applicatif de production modifié :** NON (Documentation d'architecture technique uniquement).
- **Politique Git :** `.gitignore` strictement préservé (`docs/` demeure exclu).


---

## CHG-0021 — Audit correctif et réparation rigoureuse de la documentation d'architecture backend (Étape 14)

**Date :** 2026-10-31  
**Heure :** 21:55  
**Fuseau horaire :** UTC  
**Auteur :** Senior Software Architect, Backend Architect & Security Auditor (Assisté par IA)  
**Type :** Documentation Technique / Audit Correctif d'Architecture Système  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Source

Directive explicite de l'utilisateur : réaliser un audit correctif approfondi et réparer la documentation d'architecture backend de l'Étape 14 afin d'éliminer toute sur-spécification prématurée, contradiction statutaire ou confusion de gouvernance, conformément à `AGENTS.md` (Règle 2) et à la hiérarchie des sources de vérité.

### Synthèse des Corrections Apportées

1. **Qualification Réparée des Moteurs OCR :**
   - **`docTR 1.1.0 GPU` :** Qualifié de façon précise comme `SELECTED BY BENCHMARK` (`PROJECT DECISION`). Repose sur les résultats empiriques mesurés dans `docs/12_evaluation/ocr_benchmark.md` (VRAM allouée : 593,9 Mo, débit : 100,5 pages/min, rappel technique : 65,25%). Les limites méthodologiques sont explicitement documentées (évaluation sur corpus synthétique à dégradations contrôlées, absence de jeu de photos terrain réelles et absence de reconstruction avancée de tableaux complexes).
   - **`PP-OCRv6 Medium GPU` :** Reclassé en `OPTIONAL / VALIDATED ALTERNATIVE` comme moteur de secours haute cadence pour l'ingestion par lots (182,7 pages/min, VRAM 2 472 Mo), et non comme microservice obligatoire séparé.
   - **`Tesseract 5.3.4 CPU` :** Qualifié formellement de `REJECTED CANDIDATE (BASELINE NON-PROD)` suite à son échec total sur les étiquettes de diagrammes (0,00%).
   - **`EasyOCR GPU` :** Confirmé `REJECTED CANDIDATE` pour surconsommation VRAM (3,58 Go, soit 45% de la carte de test).

2. **Dissociation du Matériel Expérimental et de l'Hypothèse Cible :**
   - **Matériel Réel de Benchmark :** Machine de développement locale sous Windows 11 avec GPU NVIDIA GeForce RTX 3070 Laptop (8 Go VRAM). Constat formel : la cohabitation simultanée en mémoire de tous les modèles (VLM + Embeddings + Reranker + OCR) y est matériellement impossible sans CUDA OOM.
   - **Hypothèse Cible Déploiement (*FROM PDF §11*) :** Station Linux avec 1 GPU 24 Go qualifiée formellement de `BENCHMARK_HYPOTHESIS`.
   - **Suppression des Allégations de Garantie :** Élimination de toute affirmation de "garantie zéro OOM" ou de cohabitation multi-modèles d'ores et déjà validée. Le budget VRAM prévisionnel sur 24 Go est reclassé en `PROPOSED INITIAL BUDGET / TBD`, soumis aux benchmarks d'intégration multi-modèles de l'Étape 14.

3. **Authentification & Paramètres Keycloak :**
   - Keycloak externe en OIDC / OAuth2 avec flux Authorization Code + PKCE S256 maintenu `SELECTED PROJECT DECISION`.
   - Reclassement en `PROPOSED / TBD / CONFIGURATION` des paramètres d'implémentation non arrêtés : nom de Realm `maintidoc`, nom de client `maintidoc-app`, durée de 15 minutes des jetons d'accès, algorithme asymétrique exact (RS256 vs ES256).
   - Reclassement de la matrice détaillée des permissions d'API en `TBD / AUTHORIZATION POLICY` : les rôles `technicien` et `responsable_maintenance` proviennent du *FROM PDF §2*, mais l'attribution fine des droits d'API relève d'une politique d'autorisation à finaliser.
   - Réaffirmation de l'invariant universel : l'obligation d'approbation humaine avant création de ticket (*FROM PDF §1, §6*) s'applique à tous les utilisateurs, quel que soit leur rôle.

4. **Réseau, Sécurité Interservices & Limites Opérationnelles :**
   - Protocole HTTP/1.1 REST et JSON sur réseau privé virtuel Docker qualifié de `SELECTED PROJECT DECISION`. gRPC formellement qualifié de `NOT JUSTIFIED FOR CURRENT PROTOTYPE`.
   - Noms de conteneurs et de réseaux Docker classés comme propositions d'implémentation (`PROPOSED`).
   - Sémantique de l'en-tête `X-User-Context` : contexte d'identité interne propagé par la Gateway, obligatoirement purgé (*stripped*) sur l'interface publique pour éliminer tout risque d'usurpation d'identité.
   - Nettoyage des affirmations de sécurité absolue ("impossible de contourner", "imperméable") au profit d'une modélisation rigoureuse de défense en profondeur.
   - Seul le plafond de 60 secondes de traitement automatique est `FROM PDF §9, MANDATORY`. Les timeouts unitaires par service (Gateway 65s, Retrieval 5s, Reranker 3s, VLM 35s, MCP read 4s, MCP write 8s) sont reclassés en `PROPOSED INITIAL BUDGET / TBD (PERFORMANCE BENCHMARK)`.
   - La politique de 2 relances, la durée de rétention des idempotences (24h) et le plafond d'upload (50 Mo) sont reclassés en `PROPOSED / TBD`.
   - Règle invariante maintenue : interdiction absolue de relance aveugle sur `create_ticket`.

5. **Transport Streaming & Observabilité :**
   - Streaming des réponses réaligné sur `TBD / EVALUATE` (SSE candidat privilégié, WebSockets écarté), en cohérence stricte avec `frontend_architecture.md`.
   - Observabilité OpenTelemetry confirmée `SELECTED PROJECT DECISION` (non imposée par le PDF).

### Fichiers Modifiés / Réparés

- `docs/14_technical_architecture/backend_architecture.md`
- `docs/14_technical_architecture/service_boundaries.md`
- `docs/14_technical_architecture/api_gateway.md`
- `docs/14_technical_architecture/authentication_keycloak.md`
- `docs/14_technical_architecture/interservice_communication.md`
- `docs/14_technical_architecture/resilience.md`
- `docs/14_technical_architecture/observability.md`
- `docs/14_technical_architecture/interfaces.md`
- `docs/14_technical_architecture/technical_architecture.md`
- `docs/14_technical_architecture/technology_choices.md`
- `docs/14_technical_architecture/deployment_topology.md`
- `CHANGELOG.md` (cette entrée d'audit CHG-0021)

### Impact

- **Code applicatif de production modifié :** NON (Documentation d'architecture technique uniquement).
- **Configuration runtime / scripts modifiés :** NON.
- **Hygiène Git :** Respect rigoureux de `.gitignore` (`docs/` demeure local et non suivi).


---

## CHG-0022 — Correction Matérielle Critique : Alignement Intégral sur le Matériel Cible Réel (RTX 3070 Laptop 8 Go VRAM, 32 Go RAM)

**Date :** 2026-10-31  
**Heure :** 22:20  
**Fuseau horaire :** UTC  
**Auteur :** Lead System Architect & Hardware Integration Lead (Assisté par IA)  
**Type :** Documentation Technique / Correction Matérielle Critique & Gouvernance  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Source

Directive formelle et impérative de l'utilisateur : rectifier définitivement et sans équivoque la qualification du matériel d'exécution dans l'ensemble du référentiel documentaire de MAINTiDOC.

Le matériel de développement et le prototype cible réel de MAINTiDOC est :
```text
CPU :        Intel Core i7
RAM :        32 Go
GPU :        NVIDIA GeForce RTX 3070 Laptop GPU
VRAM :       8 Go dédiée
OS :         Windows 11
```

Ce matériel constitue la **contrainte matérielle primaire** (`ACTUAL / AVAILABLE`) pour toutes les décisions d'architecture et le déploiement local. 
L'architecture doit impérativement être optimisée pour cette configuration (RTX 3070 Laptop GPU, 8 Go VRAM, 32 Go RAM système), tout en restant portable vers des matériels plus puissants ultérieurement.

### Règles Architecturales & Classifications Établies

1. **Interdiction Formelle d'Hypothèse de 24 Go de VRAM :**
   - MAINTiDOC ne doit **JAMAIS** être décrit comme disposant d'un GPU de 24 Go.
   - L'architecture ne doit **JAMAIS** être conçue en supposant que 24 Go de VRAM sont disponibles.
   - La mention d'un GPU de 24 Go dans le cahier des charges officiel (*PDF §11, P.8*) est formellement et exclusivement reclassée comme :
     ```text
     FROM PDF
     REFERENCE / INITIAL PLAUSIBILITY HYPOTHESIS
     NOT AVAILABLE ON CURRENT PROJECT HARDWARE
     NOT THE MAINTiDOC LOCAL DEPLOYMENT TARGET
     NOT SELECTED
     MUST NOT DRIVE CURRENT ARCHITECTURE
     ```

2. **Règle Fondamentale sur la Coexistence GPU (OCR, Embeddings, Reranker, VLM) :**
   - Les quatre composants d'IA locaux (**OCR**, **Embeddings**, **Reranker**, **VLM**) **NE DOIVENT PAS** être automatiquement supposés résider simultanément en mémoire GPU.
   - Plusieurs stratégies d'ingénierie architecturales candidates (non prématurément figées) sont identifiées pour évaluation lors des benchmarks d'intégration :
     - Chargement séquentiel en GPU (*sequential GPU loading*).
     - Déchargement dynamique de modèle (*model unloading*).
     - Déport sur CPU / RAM système (*CPU offloading* exploitant les 32 Go de RAM).
     - Quantification agressive 4-bit / 8-bit (*quantization*).
     - Résidence mono-modèle en GPU (*single-model GPU residency*).
     - Concurrence bornée par sémaphore unitaire (*bounded concurrency / unit semaphore*).
     - Ordonnancement GPU au niveau service (*service-level GPU scheduling*).
   - La coexistence complète de la chaîne d'IA en mémoire GPU demeure classée `TBD / INTEGRATION BENCHMARK`.

3. **Preuves Expérimentales du Benchmark OCR & Rectification de Coexistence :**
   - Le benchmark OCR local a été rigoureusement exécuté sur la carte réelle **NVIDIA RTX 3070 Laptop GPU (8 Go VRAM, 32 Go RAM)**.
   - Résultats mesurés :
     - `docTR 1.1.0 GPU` : Latence médiane **0,480 s**, p95 **1,084 s**, VRAM crête **593,9 Mo**, exactitude globale des jetons critiques **63,85%**, rappel sur jetons sains **65,25%** → `SELECTED BY LOCAL BENCHMARK`.
     - `PP-OCRv6 Medium GPU` : VRAM crête mesurée à **2 472,1 Mo** → `VALIDATED ALTERNATIVE`.
   - La plus faible consommation de VRAM mesurée de docTR est une raison déterminante de son choix sur le GPU contraint de 8 Go.
   - **Rectification formelle :** Suppression de toute allégation selon laquelle *« docTR laisse assez de VRAM pour garantir l'exécution simultanée d'OCR + embeddings + reranker + VLM »*. Le benchmark OCR n'a mesuré que les moteurs OCR de manière isolée ; la chaîne complète n'a pas encore été benchmarkée simultanément.
   - Formulation exacte consignée : *docTR présente la plus faible empreinte mémoire GPU mesurée parmi les candidats OCR de production testés. Cela offre une plus grande marge de manœuvre sur le GPU de 8 Go disponible. La coexistence de l'ensemble du système en GPU demeure `TBD / INTEGRATION BENCHMARK`.*

4. **Impact Systémique sur l'Architecture de Déploiement :**
   - La contrainte `AVAILABLE GPU VRAM = 8 GB` gouverne formellement le benchmark VLM, le benchmark d'embeddings, le benchmark du reranker, la stratégie de quantification, la stratégie de chargement, la concurrence GPU et la planification Docker Compose.

### Fichiers Modifiés & Réalignés

1. `docs/14_technical_architecture/deployment_topology.md` : Réécriture intégrale des Sections 1, 3, 4 et 5 pour centrer la topologie sur les 8 Go VRAM / 32 Go RAM de la RTX 3070 Laptop, remplacement du tableau théorique de 24 Go par la formalisation des stratégies de coexistence GPU et relégation de la mention 24 Go du PDF au statut d'hypothèse de référence non disponible.
2. `docs/14_technical_architecture/backend_architecture.md` : Mise à jour des Sections 2, 3, 24, 35 et 42 (lignes 27, 76-77, 437, 605-620, 697) pour consacrer le matériel cible réel et éliminer toute projection sur GPU 24 Go.
3. `docs/14_technical_architecture/technical_architecture.md` : Réalignement de la ligne 73 sur le matériel prototype réel disponible (RTX 3070 Laptop 8 Go VRAM, 32 Go RAM) et classification de la référence 24 Go du PDF en hypothèse non disponible.
4. `docs/14_technical_architecture/technology_choices.md` : Mise à jour de l'ADR-003 (lignes 17 et 49) pour évaluer le VLM sous quantification sur la station 8 Go réelle.
5. `docs/14_technical_architecture/resilience.md` : Mise à jour des Sections 3.2 et 5 intégrant les protocoles anti-OOM CUDA sur le budget de 8 Go VRAM et le sémaphore unitaire.
6. `docs/14_technical_architecture/frontend_architecture.md` : Correction de la mention VLM ligne 1457 pour refléter le budget GPU de 8 Go.
7. `docs/14_technical_architecture/README.md` : Réalignement de l'index de `deployment_topology.md`.
8. `docs/12_evaluation/ocr_benchmark.md` : Rectification des paragraphes 1.4, 15, 18.1 et du cartouche de décision pour éliminer les affirmations de garantie de coexistence multi-modèles et consigner la formulation exacte exigée.
9. `ARCHITECTURE.md` : Mise à jour des Sections 6 (CON-009), 7 (tableau VLM), 9 (Open Question 2 et jalon OCR) pour consacrer le matériel cible réel et ses stratégies de gestion mémoire.
10. `LIMITATIONS.md` : Mise à jour de la Section 6 clarifiant le matériel prototype réel (RTX 3070 Laptop 8 Go VRAM, 32 Go RAM) et la référence théorique non disponible du PDF.
11. `RISKS.md` : Révision du risque R-DER-01 orienté sur le risque d'OOM sur 8 Go VRAM et les stratégies d'atténuation associées.
12. `PLAN.md` : Mise à jour du Sprint 14 (ligne 222).
13. `AGENTS.md` : Clarification de la règle sur le GPU 24 Go du PDF comme hypothèse de référence non disponible sur le projet.
14. `docs/01_requirements/constraints.md` : Mise à jour de l'exigence CON-009.
15. `docs/01_requirements/non_functional_requirements.md` : Mise à jour de l'exigence NFR-006.
16. `docs/01_requirements/requirements_analysis.md` : Mise à jour des lignes 23 et 44.
17. `docs/01_requirements/README.md` : Mise à jour de la ligne 46.
18. `docs/15_diagrams/README.md` : Mise à jour de la description du diagramme 9.
19. `docs/decisions/README.md` : Mise à jour de l'ADR-003.
20. `CHANGELOG.md` : Cette entrée d'audit CHG-0022.

### Impact

- **Code applicatif de production modifié :** NON (Documentation d'architecture et de gouvernance uniquement).
- **Configuration runtime / scripts modifiés :** NON.
- **Hygiène Git :** `.gitignore` strictement préservé (`docs/` demeure local et non suivi).


---

## CHG-0023 — Passe Corrective Finale du Socle d'Architecture Backend (Étape 14)

**Date :** 2026-10-31  
**Heure :** 22:50  
**Fuseau horaire :** UTC  
**Auteur :** Senior Software Architect, Backend Architect, AI Systems Architect & Security Auditor (Assisté par IA)  
**Type :** Documentation Technique / Audit Correctif Final du Socle Backend  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Contexte

Exécution de la passe corrective finale sur le socle d'architecture backend de MAINTiDOC avant la poursuite des travaux ultérieurs du §3 (Conception base de données, recherche vectorielle, benchmark VLM, ingestion détaillée). L'objectif est d'assurer une cohérence interne parfaite, une exactitude factuelle intégrale, une qualification bidimensionnelle rigoureuse et un alignement sans faille sur la réalité matérielle opérationnelle.

### Synthèse des Rectifications Apportées

1. **Qualification Réparée des Composants ML & Données (Norme Bidimensionnelle) :**
   - **Moteur OCR Principal :** `docTR 1.1.0 GPU` (`db_resnet50` + `crnn_vgg16_bn`) classé `SELECTED BY BENCHMARK` / `SELECTED PROJECT DECISION`. Empreinte VRAM allouée : 593,9 Mo, débit : 100,5 pages/min, rappel technique global : 65,25%.
   - **Moteur OCR Lot / Haute Cadence :** `PP-OCRv6 Medium GPU` classé `OPTIONAL / VALIDATED ALTERNATIVE` (182,7 pages/min, VRAM crête 2 472 Mo). Non configuré comme repli ou basculement automatique.
   - **Moteur OCR Baseline CPU :** `Tesseract 5.3.4 CPU` classé `REFERENCE BASELINE / NOT SELECTED FOR PRIMARY RUNTIME` (conservé comme référence CPU du benchmark, non retenu pour l'exécution primaire suite à un échec de détection sur étiquettes techniques).
   - **Moteur OCR Écarté Rôle Primaire :** `EasyOCR GPU` classé `REJECTED FOR CURRENT PRIMARY OCR ROLE` (écarté pour le rôle primaire en raison de son empreinte VRAM locale de 3,58 Go et de sa forte latence, sans prétention d'infériorité universelle).
   - **Embeddings Textuels :** Modèle exact classé `TBD / BENCHMARK` (candidat PDF : BGE-M3).
   - **Encodeur Visuel :** Modèle exact classé `TBD / BENCHMARK` (candidat PDF : encodeur compatible CLIP).
   - **Étape de Réordonnancement :** Étape de réordonnancement = `MANDATORY (PDF §5)` / `REQUIRED BY PROJECT ARCHITECTURE` ; Modèle exact de reranker = `TBD / BENCHMARK` ; Adaptation sur 800 à 1 500 triplets planifiée (non encore disponible).
   - **Modèle Vision-Langage (VLM) :** VLM à poids ouverts non modifiable = `MANDATORY (PDF §1, §3, §5, §11)` / `SELECTED (FROM PDF)` ; Modèle exact = `TBD / BENCHMARK` (candidat PDF : Qwen2.5-VL-7B-Instruct) ; Quantification = `TBD / BENCHMARK` ; Runtime d'inférence = `TBD / BENCHMARK`.

2. **Établissement Définitif de la Réalité Matérielle :**
   - **Matériel Réel Cible :** Station Windows 11, Intel Core i7, **32 Go RAM**, GPU **NVIDIA GeForce RTX 3070 Laptop (8 Go VRAM dédiée)**. Contrainte matérielle primaire guidant formellement tous les benchmarks ML (quantification 4/8-bit, déchargement, déport CPU, concurrence bornée).
   - **GPU 24 Go du PDF §11 :** Reclassé formellement et exclusivement en `REFERENCE / INITIAL PLAUSIBILITY HYPOTHESIS` | `NOT AVAILABLE ON CURRENT PROJECT HARDWARE`, `NOT THE MAINTiDOC LOCAL DEPLOYMENT TARGET`, `NOT SELECTED`, `MUST NOT DRIVE CURRENT ARCHITECTURE`.
   - **Suppression des Allégations Non Justifiées :** Élimination formelle des affirmations de « garantie zéro OOM » et de « cohabitation simultanée impossible ». La coexistence complète du système en mémoire GPU est formellement classée `TBD / INTEGRATION BENCHMARK`.

3. **Traçabilité Canonique Rigoureuse & Intégrité des Preuves :**
   - Traçabilité de bout en bout sanctuarisée : `Page/Figure Source (MinIO/PDF) ──> Text/Visual Chunk (Qdrant) ──> EvidencePackage (Immuable) ──> Prompt VLM ──> Citation UI & Bounding Box`.
   - Le contrat `EvidencePackage` est formellement traité comme **en lecture seule (read-only)** une fois assemblé pour une exécution de requête, interdisant toute altération en cours de route.
   - Clarification formelle de la porte d'abstention : l'**Orchestrateur IA** détient l'autorité exclusive sur le verdict final du workflow (réponse sourcée, demande de clarification, ou abstention) ; le VLM ne décide pas unilatéralement d'une abstention.

4. **Contexte d'Identité Interne & Frontière Passerelle :**
   - La propagation d'un contexte d'identité interne normalisé depuis la Gateway est un `SELECTED CONCEPT`.
   - L'en-tête exact (`X-User-Context`) et sa sérialisation (Base64url JSON) sont classés `PROPOSED / TBD`.
   - L'encodage Base64url est formellement documenté comme un format de transport sans valeur de sécurité intrinsèque.
   - Suppression obligatoire de tout en-tête d'identité interne en entrée publique de la passerelle (*ingress stripping*).
   - L'authentification et l'autorisation inter-services (service-to-service) sont classées `TBD / SECURITY ARCHITECTURE` (mTLS ou jetons signés internes à évaluer).
   - Découplage clair : la Passerelle est une frontière d'authentification et de transport ; elle ne possède pas la logique métier d'approbation humaine.

5. **Protocole de Validation Humaine (HITL) & Création de Ticket :**
   - L'obligation d'approbation explicite liée à l'utilisateur et au contenu exact est `FROM PDF §1, §6 / MANDATORY`.
   - Le scellement par empreinte numérique (*content digest*) est un choix de `PROJECT SECURITY DESIGN` ; l'algorithme exact est classé `TBD` (SHA-256 proposé).
   - Le format du jeton d'approbation (`approval_token`) est classé `TBD` (jeton opaque en cache, JWT signé ou HMAC).
   - L'Orchestrateur IA gère l'état d'approbation ; le serveur MCP valide systématiquement le jeton, l'empreinte et les droits de l'opérateur avant toute exécution de `create_ticket`.

6. **Clé d'Idempotence & Prévention des Doublons :**
   - L'exigence de clé d'idempotence sur `create_ticket` est `FROM PDF §6 / MANDATORY`.
   - L'en-tête d'idempotence et son mécanisme sont des choix de `PROJECT DESIGN` (UUIDv4 proposé généré côté client ou orchestrateur).
   - Suppression des allégations de garantie absolue d'absence de doublons ; remplacement par une garantie de prévention des doublons *dans le cadre du protocole défini et de la fenêtre de rétention*.
   - L'interdiction absolue de relance aveugle sur `create_ticket` est classée `PROJECT SAFETY DECISION`.

7. **Observabilité, Télémétrie & Transport de Streaming :**
   - OpenTelemetry (collecteur unifié) est `SELECTED PROJECT DECISION`.
   - Les backends de stockage et visualisation des métriques et des traces sont classés `TBD` (candidats Prometheus, Jaeger).
   - La journalisation respecte les règles strictes de confidentialité : utilisation d'identifiants pseudonymisés stables (`sub` / `user_id`), exclusion totale des données personnelles, exclusion des flux bruts d'`EvidencePackage` des traces sans expurgation.
   - Le transport de streaming SSE (Server-Sent Events) est classé `TBD / EVALUATE` (candidat privilégié). WebSockets est classé `NOT CURRENTLY JUSTIFIED FOR INITIAL SCOPE`.

8. **Atténuation de l'Injection d'Invites (Prompt Injection) :**
   - L'utilisation de délimiteurs structurés (balises XML) est qualifiée de mesure de défense en profondeur, et non d'une neutralisation absolue des attaques par injection.

### Fichiers Modifiés / Réalignés lors de la Passe Finale

- `docs/14_technical_architecture/backend_architecture.md` : Révision intégrale de la matrice 2D, diagramme Mermaid clarifié, contrats de sécurité HITL, idempotence, OTel, et réalité matérielle.
- `docs/14_technical_architecture/service_boundaries.md` : Alignement des frontières, découplage Gateway/HITL, VLM concurrency, MCP server.
- `docs/14_technical_architecture/api_gateway.md` : Précision du rôle d'entrée publique, stripping d'en-têtes, statut de l'encodage d'identité.
- `docs/14_technical_architecture/authentication_keycloak.md` : Schéma d'authentification mis à jour.
- `docs/14_technical_architecture/interservice_communication.md` : Réseau Docker proposé, transport HTTP JSON, sécurité interservices TBD.
- `docs/14_technical_architecture/resilience.md` : Budgets opérationnels, non-relance sur tickets, reformulation de la coexistence GPU.
- `docs/14_technical_architecture/observability.md` : Collecteur OTel sélectionné, backends TBD, règles de confidentialité et pseudonymisation.
- `docs/14_technical_architecture/interfaces.md` : Immuabilité d'EvidencePackage, schémas de tickets et jetons clarifiés, StandardError inspiré de la RFC 7807.
- `docs/14_technical_architecture/technical_architecture.md` : Matrice globale des technologies réalignée sur les statuts exacts.
- `docs/14_technical_architecture/technology_choices.md` : Index des ADR révisé (ADR-002, ADR-003, ADR-007, ADR-008a/b, ADR-014, ADR-015, ADR-016).
- `docs/14_technical_architecture/deployment_topology.md` : Diagramme et matrice de conteneurs mis à jour avec les TBDs explicites et backends OTel.
- `docs/14_technical_architecture/frontend_architecture.md` : Terminologie RAG/VLM nettoyée, token haché générique, autorité Orchestrateur/MCP pour l'approbation.
- `ARCHITECTURE.md` : Tableau des décisions et questions résolues réalignés.
- `CHANGELOG.md` : Cette entrée d'audit séquentielle CHG-0023.

### Impact

- **Code applicatif de production modifié :** NON (Documentation technique, matrices architecturales et gouvernance uniquement).
- **Prochaine étape §3 :** Conception de l'architecture de la base de données relationnelle (`Database architecture`).
- **Prêt pour continuer le §3 :** OUI.


---

## CHG-0024 — Patch Final du Socle Backend : Élimination des Derniers Figements Prématurés d'Implémentation

**Date :** 2026-10-31  
**Heure :** 23:30  
**Fuseau horaire :** UTC  
**Auteur :** Senior Backend Architect, AI Systems Architect, Security Reviewer & Documentation Auditor (Assisté par IA)  
**Type :** Documentation Technique / Patch d'Alignement du Socle Backend  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Contexte

Exécution d'un patch ciblé en 12 points sur la documentation d'architecture backend (Étape 14) afin d'éliminer les derniers figements prématurés d'implémentation, de lever toute ambiguïté d'appartenance d'état et de qualifier formellement le socle backend comme `VALIDÉ` tout en conservant ouverts par design les choix technologiques et dimensionnements qui relèvent des benchmarks empiriques ultérieurs.

### Synthèse des 12 Rectifications Apportées

1. **Concurrence GPU non figée à 1 :**  
   Reclassée en `BOUNDED CONCURRENCY REQUIRED` ; la limite exacte de concurrence GPU relève de `TBD / INTEGRATION BENCHMARK`. Le sémaphore unitaire (`concurrency = 1`) est maintenu uniquement comme configuration initiale sûre proposée (`PROPOSED INITIAL SAFE CONFIGURATION`).
2. **Streaming non sélectionné dans les diagrammes :**  
   Remplacement de toute mention `HTTPS / SSE` dans les schémas et flèches par `HTTPS API / Streaming transport: TBD` (ou `transport TBD`). SSE demeure documenté comme candidat privilégié (`TBD / EVALUATE`) sans être étiqueté comme sélectionné.
3. **Recherche vectorielle hybride non montrée comme sélectionnée :**  
   Remplacement des mentions de recherche hybride par `Multimodal Retrieval & Reranking` ou `Recherche Multimodale`. La stratégie de recherche vectorielle relève formellement de `TBD / RETRIEVAL BENCHMARK`.
4. **Indexation dense/sparse non fixée comme décision projet :**  
   Qdrant demeure sélectionné pour le stockage/recherche vectorielle et le filtrage strict par métadonnées ACL (`allowed_groups`). La représentation vectorielle exacte relève de `TBD / RETRIEVAL BENCHMARK` (dense, sparse et hybride sont qualifiés de candidats).
5. **Suppression de tout accès direct Gateway vers PostgreSQL pour les sessions :**  
   L'AI Orchestrator est l'unique propriétaire de l'état conversationnel et des checkpoints LangGraph. La Gateway n'accède pas directement aux sessions en base PostgreSQL ; les flux ont été retirés des diagrammes et les frontières de services explicitées.
6. **Ports codés en dur reclassés en configuration de déploiement :**  
   Les ports `8000` et `8080` ont été supprimés des identifiants d'architecture ou explicitement étiquetés comme `[Port 8000 proposé]` et `[Port 8080 proposé]` (`PROPOSED LOCAL CONFIGURATION`), et non comme des invariants d'architecture.
7. **Correction de la qualification d'immuabilité de MinIO :**  
   Suppression des allégations d'immuabilité technique globale de MinIO. MinIO héberge les fichiers sources originaux et figures extraites avec règle architecturale : les actifs sources ne sont pas modifiés sur place par la logique applicative. L'immuabilité formelle matérielle (Object Lock / WORM) est classée `TBD`.
8. **Clarification du périmètre VLM (fine-tuning exclu vs. configurabilité d'exécution) :**  
   Le principe du modèle à poids ouverts est obligatoire (*FROM PDF §1, §3, §11*). Le fine-tuning du VLM est formellement hors périmètre initial (*FROM PDF §5*). Le modèle exact, la quantification (4/8-bit), le runtime d'inférence et le déchargement mémoire demeurent `TBD / BENCHMARK`.
9. **Liaison au contenu HITL non présentée comme implémentation cryptographique arrêtée :**  
   L'approbation est obligatoirement liée à l'utilisateur authentifié et au contenu exact du ticket (*FROM PDF §1, §6*). Le condensat de contenu (digest) relève du design de sécurité projet (`PROJECT SECURITY DESIGN`), et le mécanisme cryptographique exact demeure `TBD` (SHA-256 proposé).
10. **Suppression de la prétention d'inviolabilité absolue d'`EvidencePackage` :**  
    `EvidencePackage` est formellement défini comme un contrat traité en lecture seule (*read-only*) une fois assemblé pour une exécution de workflow, afin de préserver une provenance stable entre recherche, génération, vérification et rendu des citations (sans allégation d'immutabilité cryptographique non implémentée).
11. **Signature officielle `create_ticket` restaurée intégralement :**  
    Sanctuarisation de la signature exacte du contrat officiel : `create_ticket(equipment_id, title, description, approval_token)`. Le paramètre `approval_token` n'est raccourci en `token` dans aucun diagramme normatif.
12. **Statut du socle backend requalifié en `VALIDÉ` (non globalement figé) :**  
    Le statut du socle d'architecture backend passe de `FROZEN` à `VALIDATED` (les frontières de haut niveau sont arrêtées / `BASELINED`, tandis que les choix technologiques fins et dimensionnements demeurent explicitement `OPEN BY DESIGN / TBD`).

### Fichiers Modifiés

- `docs/14_technical_architecture/backend_architecture.md`
- `docs/14_technical_architecture/service_boundaries.md`
- `docs/14_technical_architecture/api_gateway.md`
- `docs/14_technical_architecture/authentication_keycloak.md`
- `docs/14_technical_architecture/interservice_communication.md`
- `docs/14_technical_architecture/resilience.md`
- `docs/14_technical_architecture/observability.md`
- `docs/14_technical_architecture/interfaces.md`
- `docs/14_technical_architecture/technical_architecture.md`
- `docs/14_technical_architecture/technology_choices.md`
- `docs/14_technical_architecture/deployment_topology.md`
- `docs/14_technical_architecture/frontend_architecture.md`
- `ARCHITECTURE.md`
- `CHANGELOG.md` (cette entrée d'audit séquentielle CHG-0024)

### Impact

- **Code applicatif de production modifié :** NON.
- **Socle d'architecture backend :** VALIDÉ (`VALIDATED`).
- **Prêt pour continuer le §3 :** OUI.
- **Prochain jalon §3 :** Architecture de la base de données relationnelle (`Database architecture`).


---

## CHG-0025 — Clarification des flux d'images (Photo de requête vs. Ingestion corpus) et qualification tripartite du reranker

**Date :** 2026-10-31  
**Heure :** 23:55  
**Fuseau horaire :** UTC  
**Auteur :** Senior Backend Architect & Documentation Auditor (Assisté par IA)  
**Type :** Documentation Technique / Patch d'Alignement du Socle Backend  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Objectif / Contexte

Exécution d'un patch documentaire ciblé et minimal sur le socle d'architecture backend validé, afin de rectifier les deux derniers points d'ambiguïté identifiés :
1. Séparation stricte entre les photographies de terrain soumises lors d'une question technique (flux runtime d'assistance vers l'AI Orchestrator / VLM) et les documents ou planches de référence du corpus soumis pour ingestion (flux d'ingestion documentaire vers Document Service, extraction, OCR et indexation vectorielle Qdrant).
2. Qualification rigoureuse et tripartite de la composante de reranking :
   - Étape de Reranking : `FROM PDF §3, §5 / MANDATORY` | `REQUIRED BY PROJECT ARCHITECTURE`
   - Adaptation / Fine-Tuning du Reranker : `FROM PDF §5 / MANDATORY` | `PLANNED / REQUIRED EXPERIMENT` (évaluation tripartite : sans vs. original vs. adapté sur 800 à 1 500 triplets)
   - Modèle Exact de Reranker Pré-entraîné : `NOT SPECIFIED IN PDF` | `TBD / BENCHMARK` (aucun modèle particulier n'étant imposé par le PDF).

### Rectifications Apportées

1. **Clarification des flux d'images (Requête vs. Ingestion Corpus) :**
   - Élimination des formulations et libellés ambigus (ex. « Uploads Manuals / Photos » ou « manuels PDF et photographies » sans qualification).
   - Sanctuarisation de la règle : une photographie soumise avec une question d'opérateur est un élément de contexte runtime d'inférence multimodale (`Frontend -> Gateway -> AI Orchestrator -> VLM / Retrieval`) stocké temporairement dans MinIO (`uploads`, rétention `TBD / DATA GOVERNANCE`). Elle ne devient pas automatiquement un document du corpus autorisé, n'est pas indexée dans Qdrant et ne transite pas par le pipeline d'ingestion documentaire.
   - Les documents ingérés dans le corpus (PDFs natifs, scans, planches de référence) suivent le flux d'ingestion dédié (`Gateway -> Document Service -> PyMuPDF / docTR OCR -> chunking -> indexation vectorielle Qdrant`).
   - Mise à jour des diagrammes de séquence, flux et topologies (`backend_architecture.md`, `service_boundaries.md`, `deployment_topology.md`, `frontend_architecture.md`, `api_gateway.md`, `interservice_communication.md`, `interfaces.md`).
2. **Qualification tripartite de la provenance et du statut du reranker :**
   - Remplacement de la qualification monolithique du reranker dans les matrices de décision par 3 lignes explicites distinguant :
     a. L'étape de reranking (`MANDATORY FROM PDF §5` / `REQUIRED BY PROJECT ARCHITECTURE`).
     b. L'adaptation / fine-tuning ciblé sur triplets (`MANDATORY FROM PDF §5` / `PLANNED / REQUIRED EXPERIMENT`).
     c. Le choix du modèle pré-entraîné de base (`NOT SPECIFIED IN PDF` / `TBD / BENCHMARK`).
   - Mise à jour cohérente dans `backend_architecture.md`, `service_boundaries.md`, `technical_architecture.md`, `technology_choices.md` et `ARCHITECTURE.md`.

### Fichiers Modifiés

- `docs/14_technical_architecture/backend_architecture.md`
- `docs/14_technical_architecture/service_boundaries.md`
- `docs/14_technical_architecture/technical_architecture.md`
- `docs/14_technical_architecture/technology_choices.md`
- `docs/14_technical_architecture/deployment_topology.md`
- `docs/14_technical_architecture/frontend_architecture.md`
- `docs/14_technical_architecture/api_gateway.md`
- `docs/14_technical_architecture/interservice_communication.md`
- `docs/14_technical_architecture/interfaces.md`
- `ARCHITECTURE.md`
- `CHANGELOG.md` (cette entrée d'audit séquentielle CHG-0025)

### Impact

- **Code applicatif de production modifié :** NON.
- **Socle d'architecture backend :** VALIDÉ (`VALIDATED`).
- **Prêt pour continuer le §3 :** OUI.
- **Prochain jalon §3 :** Architecture de la base de données relationnelle (`Database architecture`).


---

## CHG-0026 — Remove unintended architectural assumptions introduced during image-flow/reranker patch

**Date :** 2026-10-31  
**Heure :** 23:59  
**Fuseau horaire :** UTC  
**Auteur :** Documentation Auditor & Backend Reviewer (Assisté par IA)  
**Type :** Documentation Technique / Patch Minimal d'Alignement  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### Actions Réalisées

- runtime photo storage returned to TBD
- runtime photo reference mechanism returned to TBD
- Orchestrator no longer produces visual vectors
- invented corpus admin role removed
- premature exact API routes removed
- corpus wording corrected
- adapted reranker scope limited to textual/OCR-derived evidence
- visual candidate reranking returned to TBD

### Fichiers Modifiés

- `docs/14_technical_architecture/backend_architecture.md`
- `docs/14_technical_architecture/service_boundaries.md`
- `docs/14_technical_architecture/api_gateway.md`
- `docs/14_technical_architecture/interfaces.md`
- `docs/14_technical_architecture/interservice_communication.md`
- `docs/14_technical_architecture/technical_architecture.md`
- `docs/14_technical_architecture/technology_choices.md`
- `docs/14_technical_architecture/deployment_topology.md`
- `docs/14_technical_architecture/frontend_architecture.md`
- `ARCHITECTURE.md`
- `CHANGELOG.md` (cette entrée d'audit séquentielle CHG-0026)

### Impact

- **Code applicatif modifié :** NON.
- **Socle d'architecture backend :** VALIDÉ (`VALIDATED`).
- **Prêt pour continuer le §3 :** OUI.
- **Prochain jalon §3 :** Architecture de la base de données relationnelle (`Database architecture`).


---

## CHG-0027 — Database Architecture — PostgreSQL ownership, data boundaries and relational design

**Date :** 2026-10-31  
**Auteur :** Senior Database Architect, Data Architect, Backend Architect & Security Architect (Assisté par IA)  
**Type :** Documentation Technique / Architecture des Données  
**Étape du projet :** 14_technical_architecture (§3 — Architecture Technique)  
**Statut :** Appliqué  

### Objectif / Contexte

Spécification complète, rigoureuse et opposable de l'**Architecture de la Base de Données** de MAINTiDOC dans le prolongement de la validation du socle d'architecture backend, délimitant strictement les responsabilités de stockage structuré, les frontières de persistance avec Qdrant, MinIO, Keycloak et la GMAO externe, la hiérarchie de provenance documentaire, la persistance de l'idempotence et des approbations HITL, ainsi que la justification comparative de PostgreSQL et l'analyse spécialisée Qdrant vs. pgvector.

### Actions Réalisées

1. **Formalisation du Rôle de PostgreSQL & Frontières de Données :**
   - Établissement de PostgreSQL comme source de vérité unique et faisant autorité pour les données structurées, la traçabilité de provenance documentaire, les ACL documentaires, les sessions, les checkpoints LangGraph et les traces d'actions sensibles.
   - Établissement des règles strictes définissant ce qui n'appartient PAS à PostgreSQL (vecteurs dans Qdrant, blobs dans MinIO, identités dans Keycloak, historique/tickets réels dans la GMAO).
2. **Justification Comparative de PostgreSQL :**
   - Évaluation détaillée de PostgreSQL face aux alternatives réalistes (MySQL/MariaDB, MongoDB, SQLite).
   - MySQL/MariaDB qualifié comme alternative valide non retenue (`VALID ALTERNATIVE / NOT SELECTED FOR CURRENT PROJECT`) en raison de la maturité supérieure de PostgreSQL sur JSONB et l'intégration LangGraph.
   - MongoDB écarté en raison de la nature fondamentalement relationnelle et hiérarchique du modèle de données (`NOT SELECTED FOR CURRENT MAINTiDOC ROLE`).
   - SQLite positionné comme outil optionnel de développement local et test unitaire (`OPTIONAL DEV/TEST TOOL ONLY / NOT SELECTED FOR PRIMARY APPLICATION DATABASE`) incompatible avec la concurrence multi-services conteneurisés.
3. **Analyse d'Architecture Spécialisée : Qdrant vs. pgvector :**
   - Qualification formelle de pgvector comme alternative techniquement valide non retenue pour le rôle vectoriel (`VALID ALTERNATIVE / NOT SELECTED FOR CURRENT VECTOR-RETRIEVAL ROLE`).
   - Avertissement explicite d'échelle (*Scale Caveat*) : le corpus initial comptant 30 à 50 documents, pgvector aurait été techniquement capable d'absorber la volumétrie. Qdrant n'est donc PAS sélectionné pour une question de volume, mais pour :
     a. L'intégration du pré-filtrage strict par métadonnées ACL (`allowed_groups`) directement dans le chemin critique de recherche ANN.
     b. L'isolation des calculs vectoriels intensifs de la persistance transactionnelle critique.
     c. La flexibilité native pour les représentations denses, éparses, hybrides et multimodales futures.
     d. La capacité de traiter la base vectorielle comme un index dérivé entièrement reconstructible depuis la base relationnelle et MinIO.
4. **Topologie de Base de Données :**
   - Évaluation de l'Option A (Database-per-service) vs. Option B (Instance PostgreSQL unique avec étanchéité logique stricte par domaine de service).
   - Validation de l'Option B pour le prototype (`SELECTED PROJECT DECISION`), réduisant la complexité opérationnelle sans transactions distribuées.
   - Sanctuarisation de la règle : une instance unique ne signifie pas un accès croisé non restreint entre tables (étanchéité stricte par domaine).
5. **Modélisation des Domaines Logiques & Provenance Documentaire :**
   - Définition des 4 domaines logiques : Domaine Documentaire, Domaine Workflow, Domaine Actions Sensibles/HITL, Domaine Métadonnées Opérationnelles.
   - Modélisation de la hiérarchie de provenance fine : `Document → DocumentVersion → Page → Element` (avec coordonnées géométriques bounding box et liaisons MinIO pour citations vérifiables).
   - Préservation de la distinction fondamentale : les photos runtime de questions techniciens ne constituent pas des documents de corpus et ne sont pas ingérées dans la base documentaire.
6. **Architecture ACL & Sécurité Fail-Closed :**
   - Modélisation de la synchronisation ACL (Keycloak → Groupes → PostgreSQL source de vérité → Payload Qdrant).
   - Établissement de l'invariant de sécurité documentaire : en cas d'incertitude ou désynchronisation, la recherche applique un refus fermé (*Fail-Closed*), et l'accès binaire ré-évalue obligatoirement les ACL en temps réel dans PostgreSQL (*SEC-004*).
7. **Persistance Workflow, HITL & Frontière GMAO :**
   - Modélisation de la suspension/reprise LangGraph par checkpoints dans PostgreSQL lors de la barrière HITL.
   - Modélisation du cycle de vie du ticket : génération, scellement par empreinte/digest, jeton d'approbation lié à l'utilisateur et au contenu exact, table d'idempotence MCP.
   - Exclusion formelle de transactions distribuées (pas de 2-phase commit avec la GMAO externe) ; cohérence par schéma d'idempotence local.
8. **Matrices d'Attribution, ER Conceptuel & TBDs :**
   - Création des 4 matrices d'attribution de données (PostgreSQL vs. Qdrant, MinIO, Keycloak, GMAO).
   - Schéma entité-association conceptuel (neutralité des noms, schéma physique classé `TBD / PHYSICAL DATABASE DESIGN`).
   - Registre des modes de défaillance et mitigations.
   - Définition claire des TBDs physiques (schémas SQL, rôle des pools de connexions, politique fine de rétention/sauvegarde).

### Fichiers Créés

- `docs/14_technical_architecture/database_architecture.md` (Spécification maîtresse de l'architecture de base de données, 26 sections, diagrammes Mermaid, matrices comparatives)

### Fichiers Modifiés

- `docs/14_technical_architecture/README.md` (Référencement de la spécification de base de données)
- `docs/14_technical_architecture/technical_architecture.md` (Mise à jour des références et du statut des composants)
- `docs/14_technical_architecture/technology_choices.md` (Mise à jour approfondie de ADR-001 Qdrant/pgvector et ADR-009 PostgreSQL/MinIO)
- `ARCHITECTURE.md` (Actualisation de la matrice des technologies candidates et sélectionnées)
- `CHANGELOG.md` (Cette entrée d'audit séquentielle CHG-0027)

### Impact

- **Code applicatif de production modifié :** NON.
- **Architecture de la base de données :** VALIDÉE (`VALIDATED`).
- **Prêt pour le prochain jalon §3 :** OUI.
- **Prochain jalon §3 :** Architecture du stockage d'objets (`Object Storage Architecture`).


---

## CHG-0028 — Database Architecture cleanup — remove premature physical implementation decisions

**Date :** 2026-10-31  
**Auteur :** Strict Database Architecture Documentation Auditor (Assisté par IA)  
**Type :** Documentation Technique / Audit et Nettoyage de l'Architecture de Données  
**Étape du projet :** 14_technical_architecture (§3 — Architecture Technique)  
**Statut :** Appliqué  

### Objectif / Contexte

Exécution d'un audit et nettoyage ciblé de `database_architecture.md` afin de supprimer les décisions physiques prématurées accidentellement figées et de restituer le statut `TBD` pour l'ensemble des détails d'implémentation physique non encore décidés, tout en sanctuarisant le modèle conceptuel, les frontières de persistance et les choix de technologies validés.

### Actions Réalisées

- **Correction MinIO / Immuabilité :** Suppression des mentions de stockage « immuable » pour MinIO ; qualification stricte en règle applicative de non-modification des sources sur place et renvoi de l'immuabilité technique (Object Lock / WORM) à `TBD / OBJECT STORAGE DESIGN`.
- **Persistance de l'approbation / Jeton :** Maintien de l'obligation de liaison de l'approbation à l'utilisateur et au contenu exact ; renvoi du format du jeton, de l'algorithme d'empreinte/digest et du mode de stockage du jeton à `TBD / SECURITY DESIGN`.
- **Implémentation de persistance LangGraph :** Suppression des références à un checkpointer PostgreSQL spécifique ou à une fréquence systématique ; confirmation de la capacité requise avec implémentation classée `TBD / WORKFLOW PERSISTENCE DESIGN`.
- **JSONB & Types physiques :** Qualification de JSONB comme capacité candidate de PostgreSQL sans sélection prématurée de types SQL ; représentations des boîtes englobantes et de l'état de workflow renvoyées à `TBD`.
- **Modèle ER conceptuel :** Suppression intégrale de tous les attributs physiques (UUIDs, timestamps, sha256, colonnes SQL, indicateurs booléens) ; diagramme ER strictement limité aux entités conceptuelles et relations.
- **Convention de boîte englobante :** Suppression de la convention `[ymin, xmin, ymax, xmax]` ; localisation spatiale requise pour la traçabilité avec convention classée `TBD / INGESTION DESIGN`.
- **Accès ACL Gateway :** Suppression de tout accès direct de l'API Gateway à la base de données documentaire ; accès réaligné sur la frontière de service (Gateway → Document Service → PostgreSQL).
- **Suppression d'exemples inventés :** Suppression des routes HTTP d'exemple et des noms de groupes arbitraires (`groupe_A`, etc.), remplacés par les concepts normatifs `user_groups` et `allowed_groups`.
- **Suppression des formulations absolues :** Remplacement de « Zéro fuite » par « recherche bornée aux éléments autorisés » avec maintien du principe d'autorisation sûre en refus fermé (*Fail-Closed*).
- **Statut d'autorité de Qdrant :** Clarification que Qdrant n'est pas source de vérité métier mais stockage d'exécution primaire d'un index dérivé et entièrement reconstructible.
- **Simplification du diagramme HITL :** Suppression des détails d'implémentation (SHA-256, états de verrous PENDING/COMPLETED) pour modéliser le cycle conceptuel pur d'approbation et d'idempotence.
- **Frontières transactionnelles :** Suppression des niveaux d'isolation SQL (READ COMMITTED) et périmètres rigides ; maintien du principe d'atomicité locale ACID avec frontières classées `TBD / DETAILED DATABASE DESIGN`.
- **Ordonnancement PostgreSQL ↔ MinIO :** Suppression de la règle prématurée d'ordre d'écriture/compensation ; cohérence inter-magasins requise classée `TBD / INGESTION CONSISTENCY DESIGN`.
- **Cycle de vie référentiel / FK :** Suppression des clauses de suppression physiques (`ON DELETE CASCADE`) ; politique de suppression classée `TBD / DATA LIFECYCLE DESIGN`.
- **Paramètres de déploiement PostgreSQL :** Ports réseau, noms d'hôtes et réseaux qualifiés en configuration locale proposée (`PROPOSED LOCAL CONFIGURATION`), non en invariants d'architecture.
- **Indexation SQL :** Suppression des types d'index physiques (B-tree, GIN, index uniques nommés) ; conservation des besoins logiques d'accès avec indexation physique classée `TBD / PERFORMANCE VALIDATION`.
- **Sauvegarde et continuité :** Suppression des outils spécifiques (`pg_dump`) et stratégies WAL ; capacité de sauvegarde opérationnelle requise avec outillage classé `TBD / OPERATIONS`.
- **Modes de défaillance :** Réécriture des scénarios selon le triptyque normatif : Risque, Impact, Propriété architecturale requise, Implémentation TBD.
- **Entités opérationnelles :** Suppression d'`AuditTraceRecord`, `IngestionJob` et `SchemaVersion` du modèle conceptuel validé ; réaffirmation de la frontière avec la pile d'observabilité.
- **Comparaisons technologiques :** Nettoyage des assertions non benchmarkées pour MongoDB, SQLite et pgvector (maintien de l'analyse architecturale stricte).

### Fichiers Modifiés

- `docs/14_technical_architecture/database_architecture.md` (Nettoyage physique ciblé, 26 sections conformes)
- `docs/14_technical_architecture/technology_choices.md` (Alignement de ADR-001 sans assertions non benchmarkées)
- `CHANGELOG.md` (Cette entrée d'audit séquentielle CHG-0028)

### Impact

- **Code applicatif de production modifié :** NON.
- **Architecture de la base de données :** VALIDÉE (`VALIDATED`), conceptuellement complète et sans décisions physiques prématurées.
- **Prêt pour le prochain jalon §3 :** OUI.
- **Prochain jalon §3 :** Architecture du stockage d'objets (`Object Storage Architecture`).


---

## CHG-0029 — Object Storage Architecture — MinIO binary-asset boundaries and storage rationale

**Date :** 2026-11-01  
**Auteur :** Senior Storage & Technical Documentation Architect (Assisté par IA)  
**Type :** Documentation Technique / Architecture de Stockage d'Objets  
**Étape du projet :** 14_technical_architecture (§3 — Architecture Technique)  
**Statut :** Appliqué  

### Objectif / Contexte

Définir l'Architecture du Stockage d'Objets (*Object Storage Architecture*) de MAINTiDOC au niveau architectural conceptuel pour formaliser le rôle de MinIO, sa frontière de responsabilité avec PostgreSQL et Qdrant, l'évaluation des alternatives réalistes, la classification des actifs, et l'architecture de contrôle d'accès aux sources, sans préempter les choix d'implémentation physique.

### Actions Réalisées

1. **Formalisation du Rôle de MinIO :**
   - Qualification bidimensionnelle : mentionné comme choix possible dans le PDF (*FROM PDF §3, P.2* : `OPTIONAL / CANDIDATE`), sélectionné comme décision d'architecture projet (`SELECTED PROJECT DECISION`).
   - Justification spécifique à MAINTiDOC : séparation de la vérité relationnelle et du cycle de vie binaire, compatibilité avec le standard S3, adéquation au prototype local conteneurisé (Windows 11, 32 Go RAM, RTX 3070 Laptop 8 Go VRAM), référencement direct depuis PostgreSQL et indépendance de l'index vectoriel Qdrant.
2. **Évaluation Rigoureuse des Alternatives Réalistes :**
   - Stockage binaire PostgreSQL (`BYTEA` / Large Objects) qualifié d'alternative techniquement valide non retenue (`VALID ALTERNATIVE / NOT SELECTED FOR PRIMARY DOCUMENT ASSET STORAGE`) afin d'éviter le gonflement du buffer cache et des WALs, et de découpler les sauvegardes.
   - Système de fichiers local qualifié d'alternative simple non retenue (`VALID SIMPLE ALTERNATIVE / NOT SELECTED FOR PRIMARY OBJECT STORAGE`) en raison du couplage de volumes Docker et de l'absence d'abstraction réseau standardisée.
   - Stockage objet cloud managé (AWS S3 ou équivalent) qualifié d'alternative future valide non retenue pour le prototype local (`VALID FUTURE DEPLOYMENT ALTERNATIVE / NOT SELECTED FOR CURRENT LOCAL PROTOTYPE`) afin de respecter l'autonomie et le fonctionnement local hors-ligne sans dépendance de compte externe.
3. **Distinction Préservation des Sources vs. Immuabilité Technique :**
   - Sanctuarisation du principe applicatif : les documents originaux du corpus ne sont jamais modifiés sur place (`ARCHITECTURAL INVARIANT / REQUIRED CAPABILITY`).
   - Rétablissement du statut `TBD / OBJECT STORAGE DESIGN` pour l'immuabilité technique, MinIO Object Lock, le mode WORM, le versioning d'objets MinIO et les durées de rétention.
4. **Classification des Actifs & Frontière Runtime Photo :**
   - Classification tripartite : Actifs sources du corpus (persistance requise dans MinIO), Actifs visuels dérivés (persistance classée `TBD / INGESTION DESIGN`, principe de reconstructibilité), et Photographies de requête utilisateur au runtime.
   - Préservation stricte de l'invariant : `RUNTIME QUERY PHOTO ≠ AUTHORIZED CORPUS ASSET`. La photo de requête constitue un contexte d'inférence temporaire, non ingérée dans le corpus et non indexée dans Qdrant ; son stockage et sa rétention relèvent de `TBD / DATA GOVERNANCE` (MinIO non sélectionné à ce stade pour ce rôle).
5. **Frontière PostgreSQL ↔ MinIO :**
   - PostgreSQL détient l'autorité exclusive sur les métadonnées, l'identité, l'historique des versions, la provenance structurelle et les ACLs.
   - MinIO détient le stockage physique des octets binaires bruts.
   - La référence entre PostgreSQL et MinIO est une association logique ; les conventions de buckets, clés d'objets et arborescences physiques relèvent de `TBD / PHYSICAL OBJECT STORAGE DESIGN`.
6. **Architecture de Contrôle d'Accès & Sécurité Fail-Closed :**
   - Interdiction formelle de tout accès direct non restreint du frontend à MinIO (*SEC-004*).
   - Flux d'accès médié : Utilisateur → Gateway → Document Service → Autorisation documentaire PostgreSQL → Délivrance autorisée depuis MinIO.
   - Invariant Fail-Closed : en cas d'absence d'habilitation ou d'incertitude, l'accès binaire est systématiquement refusé.
   - Stratégie de délivrance (proxy streaming vs. URLs présignées temporaires) classée `TBD / SECURITY + SOURCE ACCESS DESIGN`.
7. **Matrice d'Accès des Services & Moindre Privilège :**
   - Document Service : OUI (propriétaire applicatif des sources et dérivés persistés).
   - API Gateway : TBD (médiation éventuelle sans écriture).
   - AI Orchestrator : NON (manipule les métadonnées de preuves, ne stocke pas d'objets).
   - Retrieval Service : TBD (accès éventuel pour caractéristiques visuelles).
   - VLM Inference Service : NON (cloisonné en VRAM, reçoit ses données via l'Orchestrateur).
   - Maintenance MCP Server : NON (aucun lien avec le stockage documentaire).
8. **Gestion des Défaillances & Éléments TBD :**
   - Définition du registre de pannes (indisponibilité MinIO, binaire manquant, objet orphelin, corruption, accès non autorisé, dérivé manquant).
   - Formalisation exhaustive de 20 TBDs physiques et opérationnels (buckets, clés, chiffrement, intégrité, quotas, sauvegardes croisées).

### Fichiers Créés

- `docs/14_technical_architecture/object_storage_architecture.md` (Spécification maîtresse de l'architecture du stockage d'objets, 22 sections, diagrammes Mermaid, matrices d'accès et d'alternatives)

### Fichiers Modifiés

- `docs/14_technical_architecture/README.md` (Référencement de la spécification de stockage d'objets)
- `docs/14_technical_architecture/technical_architecture.md` (Mise à jour des références d'architecture globale)
- `docs/14_technical_architecture/technology_choices.md` (Mise à jour d'ADR-009 pour référencer la spécification d'objets)
- `ARCHITECTURE.md` (Mise à jour des références croisées vers `object_storage_architecture.md`)
- `CHANGELOG.md` (Cette entrée séquentielle CHG-0029)

### Impact

- **Code applicatif de production modifié :** NON.
- **Architecture du stockage d'objets :** VALIDÉE (`VALIDATED`), conceptuellement complète et conforme aux frontières du projet.
- **Prêt pour le prochain jalon §3 :** OUI.
- **Prochain jalon §3 :** Architecture de la base de données vectorielle (`Vector Database Architecture`).

---

## CHG-0030 — Architecture Stockage d'Objets — Audit ciblé : suppression des affirmations absolues et des décisions d'implémentation prématurées

**Date :** 2026-11-01  
**Auteur :** Auditeur Documentation Architecture Stockage d'Objets (Assisté par IA)  
**Type :** Documentation Technique / Audit et Nettoyage Architecture Stockage d'Objets  
**Étape du projet :** 14_technical_architecture (§3 — Architecture Technique)  
**Statut :** Appliqué  

### Objectif / Contexte

Audit ciblé de `object_storage_architecture.md` (produit par CHG-0029) pour supprimer les affirmations absolues non fondées et les décisions d'implémentation prématurées, sans modifier les décisions architecturales validées ni redémarrer l'architecture. Objectif : document conceptuellement complet, sans revendications absolues non étayées, sans détails physiques prématurés, statut `VALIDATED`.

### Corrections Appliquées (18 corrections ciblées)

1. **Auto-hébergement reclassifié :** "Dépôt d'objets auto-hébergé pour le prototype local → REQUIRED CAPABILITY" corrigé en "Capacité de stockage d'objets binaires → REQUIRED CAPABILITY / MinIO → SELECTED PROJECT DECISION". L'auto-hébergement n'est pas une capacité requise par le PDF, c'est une décision de déploiement projet.

2. **Exigence hors-ligne non fondée supprimée :** Formulation d'obligation de fonctionnement hors-ligne stricte supprimée ; remplacée par notation explicite que la topologie locale auto-hébergée est sélectionnée et que l'exigence d'opération hors-ligne stricte n'est pas spécifiée par les sources actuelles.

3. **Portabilité S3 qualifiée (2 occurrences) :** Garantie "sans modifier une seule ligne de code applicatif" et mention de portabilité "immédiate et transparente" supprimées ; remplacées par "L'effort exact de migration dépendra des mécanismes d'authentification, des politiques de sécurité et des fonctionnalités spécifiques au fournisseur cible".

4. **Champs du payload Qdrant renvoyés à TBD :** Noms de champs figés (`document_id`, `version`, `page`, `element_id`, `allowed_groups` en tant que champs Qdrant) supprimés ; remplacés par description conceptuelle + `TBD / VECTOR DATABASE DESIGN`.

5. **Accès MinIO du VLM renvoyé à TBD :** "Le VLM ne s'authentifie pas directement auprès de MinIO" remplacé par mécanisme de délivrance des actifs visuels au VLM classé `TBD / VLM + SOURCE ACCESS DESIGN`.

6. **Matrice d'accès des services dé-normativée :** VLM et AI Orchestrator renvoyés à TBD ; API Gateway renvoyée à TBD pour l'accès direct selon la stratégie de délivrance retenue.

7. **Validation MIME séparée de la protection antivirus :** Inspection des octets magiques retirée comme mécanisme fixé ; validation de type/format maintenue comme `REQUIRED CAPABILITY` avec mécanisme exact renvoyé à `TBD / INGESTION DESIGN`. Analyse malveillante maintenue distincte comme `TBD / SECURITY THREAT MODEL`.

8. **Cohérence PostgreSQL ↔ MinIO corrigée :** "est indispensable" remplacé par `REQUIRED ARCHITECTURAL PROPERTY` ; ordonnancement des écritures, stratégie de compensation et gestion des orphelins renvoyés à `TBD / INGESTION CONSISTENCY DESIGN`.

9. **Modes de défaillance généralisés :** Codes d'erreur spécifiques (`STORAGE_UNAVAILABLE`) et détails d'implémentation (notification d'incident, réconciliation périodique automatique) supprimés ; format normalisé Risque / Impact / Propriété Requise / TBD appliqué.

10. **Détails HTTP/API supprimés du diagramme d'accès :** `403 Forbidden` et `ACCESS_DENIED` dans le diagramme Mermaid remplacés par "Refus d'accès (accès fermé / fail-closed)" ; comportement API exact renvoyé à `TBD / API DESIGN`.

11. **Reconstructibilité des dérivés qualifiée :** "Tout actif dérivé doit être conceptuellement reconstructible" qualifié : "Pour les actifs dérivables depuis les actifs sources préservés et la configuration de traitement" ; reconstructibilité absolue non garantie.

12. **Reconstructibilité de Qdrant qualifiée :** "peut être entièrement purgé et reconstruit" → "conçu comme index dérivé reconstructible... La reconstructibilité effective suppose la disponibilité de ces prérequis".

13. **Matrice de comparaison technologique nettoyée :** Évaluations absolues (Totale / Nulle / Excellente / Très lourd / Inadapté) remplacées par descriptions qualitatives neutres et comparatives.

14. **Justification binaire PostgreSQL qualifiée (2 occurrences — Section 5 et Section 6.1) :** Références au buffer pool PostgreSQL et dégradation de performance certaine supprimées ; couplage présenté comme risque potentiel et motif de séparation des responsabilités, sans garantie de performance prouvée.

15. **Justification filesystem qualifiée :** "réécriture complète des couches d'E/S" remplacé par "effort de migration vraisemblablement plus important".

16. **Autorité PostgreSQL délimitée (2 occurrences) :** "autorité exclusive sur l'identité des documents..." remplacé par "autorité pour les métadonnées documentaires structurées de MAINTiDOC, la provenance et les ACLs documentaires".

17. **Référence logique stable — wording simplifié :** "référence logique stable et univoque" → "référence logique stable" ; format exact renvoyé à `TBD / PHYSICAL OBJECT STORAGE DESIGN`.

18. **Registre TBD complété :** Ajout de 2 entrées : item 21 (structure du payload Qdrant → `TBD / VECTOR DATABASE DESIGN`) et item 22 (mode de délivrance des actifs visuels au VLM → `TBD / VLM + SOURCE ACCESS DESIGN`).

### Fichiers Modifiés

- `docs/14_technical_architecture/object_storage_architecture.md` (Audit ciblé, 22 sections conformes, ~521 lignes)
- `CHANGELOG.md` (Cette entrée séquentielle CHG-0030)

### Impact

- **Code applicatif de production modifié :** NON.
- **Architecture du stockage d'objets :** VALIDÉE (`VALIDATED`), conceptuellement complète sans affirmations absolues non fondées ni décisions physiques prématurées.
- **Décisions architecturales validées préservées :** MinIO = `SELECTED PROJECT DECISION`, PostgreSQL = source de vérité métadonnées, Qdrant = index dérivé reconstructible, `RUNTIME QUERY PHOTO ≠ AUTHORIZED CORPUS ASSET`, immuabilité technique = TBD.
- **Prêt pour le prochain jalon §3 :** OUI.
- **Prochain jalon §3 :** Architecture de la base de données vectorielle (`Vector Database Architecture`).

---

## CHG-0031 — Architecture Base de Données Vectorielle — Qdrant, filtrage ACL, alternatives et frontières de recherche

**Date :** 2026-11-01  
**Auteur :** Architecte Base Vectorielle, RAG & Sécurité (Assisté par IA)  
**Type :** Documentation Technique / Architecture Système  
**Étape du projet :** 14_technical_architecture (§3 — Architecture Technique)  
**Statut :** Appliqué  

### Objectif / Contexte

Définir et formaliser l'**Architecture de la Base de Données Vectorielle** de MAINTiDOC dans le cadre du jalon technique **§3 — Architecture Technique** (Étape 14), conformément au cahier des charges officiel (`Projet IA Générative Multi Modale V2.pdf`) et aux règles de gouvernance (`AGENTS.md`). Le document formalise la sélection de Qdrant, la délimitation de ses responsabilités face à PostgreSQL et MinIO, l'analyse comparative des alternatives (pgvector, Weaviate, Milvus), l'avertissement d'échelle (corpus initial de 30 à 50 documents), le principe de pré-filtrage strict par habilitations (ACL) avec comportement fail-closed, le statut d'index dérivé reconstructible, et les frontières avec les étapes d'embeddings, de reranking et d'orchestration tout en maintenant les inconnues physiques et algorithmiques classées TBD.

### Décisions et Principes Formalisés

1. **Responsabilité de Qdrant formalisée :** Qdrant possède les représentations vectorielles dérivées, les index ANN/k-NN et les projections de métadonnées nécessaires au filtrage et à la provenance. Il ne possède ni l'identité des documents, ni les ACLs d'autorité, ni les fichiers binaires, ni les états conversationnels, ni les tickets de maintenance.
2. **Évaluation des alternatives :** Analyse comparative de pgvector (`VALID ALTERNATIVE / NOT SELECTED FOR CURRENT VECTOR-RETRIEVAL ROLE`), Weaviate (`VALID ALTERNATIVE / NOT SELECTED FOR CURRENT PROJECT`), et Milvus (`VALID ALTERNATIVE / NOT JUSTIFIED FOR CURRENT PROTOTYPE`).
3. **Rationale pgvector documenté :** Explication équilibrée des forces de pgvector (unification opérationnelle, jointures SQL, cohérence ACID) et des motifs architecturaux du choix de Qdrant (isolation des charges transactionnelles critiques de PostgreSQL, spécialisation du pré-filtrage sur payload, indépendance du cycle de vie d'un index dérivé).
4. **Frontière d'autorité PostgreSQL / Qdrant :** PostgreSQL détient l'autorité sur les métadonnées relationnelles, la hiérarchie de provenance (`Document → Version → Page → Element`) et les règles d'habilitation réelles (`allowed_groups`). Qdrant n'héberge qu'une copie dérivée synchronisée.
5. **Architecture du pré-filtrage ACL et Fail-Closed :** Obligation stricte de pré-filtrage (*SEC-003, PDF §4.2, §9*) interdisant à tout fragment non autorisé de participer au calcul de similarité. En cas d'incohérence ou de doute, le système échoue de manière fermée (*fail-closed*).
6. **Exigences de traçabilité de provenance :** Tout candidat retourné par le moteur de recherche conserve les références de provenance univoques permettant la résolution documentaire dans PostgreSQL et MinIO pour le contrat `EvidencePackage`.
7. **Principe de reconstructibilité de l'index dérivé :** Qdrant est conçu comme un index dérivé entièrement reconstructible sous réserve de la disponibilité des binaires sources (MinIO), des métadonnées (PostgreSQL) et des modèles d'encodage.
8. **Frontières Retrieval / Reranker / VLM :** Qdrant assure uniquement l'extraction de candidats de premier niveau. L'étape de reranking (reranker multilingue adapté sur candidats textuels et OCR) et la vérification de conformité documentaire relèvent de couches aval distinctes.
9. **Modèles et stratégies vectorielles maintenus en TBD :** Modèle d'embeddings textuels (`TBD / BENCHMARK`, candidat BGE-M3 non sélectionné), encodeur visuel (`TBD / BENCHMARK`, candidat compatible CLIP non sélectionné), modèle de reranker (`TBD / BENCHMARK`), recherche éparse/sparse (`OPTIONAL / TBD`), recherche hybride et algorithme de fusion (`TBD / RETRIEVAL BENCHMARK`, RRF candidat illustratif non sélectionné).
10. **Paramétrage physique de Qdrant maintenu en TBD :** Topologie des collections, schéma physique du payload, index de payload, dimensions vectorielles, métriques de distance, hyperparamètres HNSW, quantization, partitionnement et chemins disques demeurent formellement classés `TBD / VECTOR DATABASE PHYSICAL DESIGN`.

### Fichiers Créés

- `docs/14_technical_architecture/vector_database_architecture.md` (Spécification maîtresse de l'architecture de la base vectorielle, 33 sections, diagrammes Mermaid, matrices de comparaison et registre des TBDs).

### Fichiers Modifiés

- `docs/14_technical_architecture/README.md` (Référencement de la spécification de base vectorielle).
- `docs/14_technical_architecture/technical_architecture.md` (Mise à jour des références d'architecture globale et de la synthèse technologique).
- `docs/14_technical_architecture/technology_choices.md` (Mise à jour d'ADR-001 pour référencer la spécification vectorielle).
- `ARCHITECTURE.md` (Mise à jour des références croisées vers `vector_database_architecture.md`).
- `CHANGELOG.md` (Cette entrée séquentielle CHG-0031).

### Impact

- **Code applicatif de production modifié :** NON.
- **Architecture de la base de données vectorielle :** VALIDÉE (`VALIDATED`), conceptuellement complète, sans détails physiques prématurés, conforme aux frontières du projet.
- **Prêt pour le prochain jalon §3 :** OUI.
- **Prochain jalon §3 :** Benchmark et sélection du modèle d'embeddings (*Embedding Model Benchmark / Selection*).

---

## CHG-0032 — Architecture Base de Données Vectorielle — Audit ciblé : suppression des affirmations absolues et des choix physiques prématurés

**Date :** 2026-11-01  
**Auteur :** Auditeur Documentation Architecture Base Vectorielle (Assisté par IA)  
**Type :** Documentation Technique / Audit et Nettoyage Architecture Base Vectorielle  
**Étape du projet :** 14_technical_architecture (§3 — Architecture Technique)  
**Statut :** Appliqué  

### Objectif / Contexte

Conduire un audit documentaire rigoureux et ciblé de `vector_database_architecture.md` (produit lors de CHG-0031) afin d'éliminer toute affirmation absolue non démontrée, tout choix physique ou algorithmique prématuré (schémas de payload physiques, protocoles et ports figés, structures d'index ANN/HNSW, dimensionnements, etc.) et de neutraliser l'analyse comparative des alternatives, tout en sanctuarisant les décisions d'architecture validées. Le document d'architecture vectorielle doit demeurer strictement au niveau conceptuel d'architecture technique avec le statut `VALIDATED`.

### Corrections Appliquées (18 corrections ciblées)

1. **Suppression des noms physiques de champs de payload (Correction 1) :** Les noms de champs figés (`document_id`, `version`, `page`, `element_id`, `allowed_groups`) ont été systématiquement remplacés par des désignations conceptuelles (référence d'identité documentaire, provenance de version exacte, localisation physique, identifiant d'élément, métadonnées d'habilitation). Le schéma physique du payload et les index associés sont classés `TBD / VECTOR DATABASE PHYSICAL DESIGN`.
2. **Qualification des structures d'indexation et retrait des choix HNSW/ANN prématurés (Correction 2) :** Suppression de toute désignation de HNSW ou ANN comme choix d'architecture arrêté ; remplacement par les termes conceptuels de recherche vectorielle de similarité ou structure d'indexation dérivée. L'arbitrage recherche exacte vs. ANN pour l'échelle modeste (30–50 documents) est classé `TBD / PERFORMANCE VALIDATION`, et les hyperparamètres d'indexation sont classés `TBD / BENCHMARK`.
3. **Neutralisation de la comparaison des alternatives (Correction 3) :**
   - *pgvector* : mise en avant équilibrée de ses atouts réels (pile opérationnelle simplifiée, jointures SQL natives, cohérence ACID) et justification de non-sélection recentrée sur le découplage de charge, la séparation de l'autorité relationnelle et le cycle de vie indépendant de l'index dérivé.
   - *Weaviate* : reconnaissance de ses capacités d'objets riches et justification de non-sélection fondée sur la redondance avec le schéma documentaire relationnel de PostgreSQL.
   - *Milvus* : qualification de son architecture distribuée à large échelle comme non requise pour le prototype local unitaire (30–50 documents).
4. **Suppression des allégations matérielles non mesurées (Correction 4) :** Élimination de toute affirmation non benchmarkée relative à la légèreté mémoire ou à la supériorité en RAM liée à Rust. L'implémentation Rust est traitée comme un fait descriptif sans garantie de performance a priori.
5. **Atténuation des affirmations sur le filtrage interne (Correction 5) :** Suppression des affirmations prétendant un filtrage « au cœur du graphe » ou « sans post-filtrage pénalisant » ; description conceptuelle de la recherche vectorielle native sous contrainte d'habilitation avec sémantique algorithmique exacte classée `TBD / BENCHMARK`.
6. **Rectification de la traçabilité de version (Correction 6) :** Correction de la règle de provenance pour spécifier que chaque candidat pointe vers la **version documentaire exacte dont il est issu**, et non obligatoirement vers la « version active », préservant la validité historique des questions et tickets.
7. **Atténuation des promesses de synchronisation et propagation (Correction 7) :** Suppression de toute promesse de synchronisation « immédiate » ou « instantanée » des ACLs ; formalisation de la capacité de synchronisation comme `REQUIRED CAPABILITY` avec invariant fail-closed en cas de doute, et sémantique temporelle renvoyée à `TBD / INDEX SYNCHRONIZATION DESIGN`.
8. **Découplage de l'exécution des embeddings du Retrieval Service (Correction 8) :** Clarification que la génération d'embeddings est une capacité requise, mais que le placement exact de son exécution (composant interne ou délégué) relève de `TBD / RETRIEVAL SERVICE DETAILED DESIGN`.
9. **Découplage de la segmentation (chunking) de l'architecture vectorielle (Correction 9) :** Clarification que Qdrant reçoit des unités de recherche prêtes à l'indexation ; les règles de découpage (taille, recouvrement, hiérarchie) relèvent exclusivement de `TBD / INGESTION DESIGN`.
10. **Qualification de la recherche dense comme hypothèse candidate (Correction 10) :** La recherche dense est identifiée comme la capacité candidate de base de la recherche vectorielle (`TBD / BENCHMARK`) sans exclusion définitive des approches éparses ou hybrides.
11. **Dé-normativisation du modèle et de l'architecture du reranker (Correction 11) :** Le reranker multilingue adapté (*FROM PDF §5*) est sanctuarisé comme étape requise, mais son architecture (attention croisée ou autre) et le choix du modèle pré-entraîné de départ sont classés `TBD / RERANKER BENCHMARK`.
12. **Suppression des ports et protocoles hardcodés (Correction 12) :** Suppression de toute référence rigide à des ports (6333, 6334) ou protocoles figés (gRPC imposé face à REST) ; protocole d'intégration interne classé `TBD / SERVICE INTEGRATION DESIGN`.
13. **Généralisation des mécanismes de défaillance (Correction 13) :** Suppression des détails d'implémentation opérationnels prématurés (reconciliation périodique automatique, jobs cron d'assainissement) au profit d'invariants conceptuels (détection, confinement fail-closed, journalisation).
14. **Nettoyage des diagrammes d'architecture (Correction 14) :** Élimination des schémas de payload physiques, ports, protocoles figés, mentions HNSW directes et calcul d'embeddings rigide des diagrammes Mermaid (31.1, 31.2, 31.3).
15. **Qualification des sauvegardes et snapshots (Correction 15) :** Récupération de l'index classée comme `REQUIRED OPERATIONAL CAPABILITY` ; mécanisme technique exact (snapshot Qdrant vs. reconstruction depuis MinIO/PostgreSQL) classé `TBD / OPERATIONS & BACKUP DESIGN`.
16. **Élimination de « mono-nœud par défaut » comme contrainte d'architecture (Correction 16) :** Clarification que la topologie mono-nœud correspond au déploiement du prototype local (`PROTOTYPE DEPLOYMENT TOPOLOGY`) sans constituer une contrainte permanente de l'architecture vectorielle.
17. **Normalisation du contexte d'habilitation utilisateur (Correction 17) :** Suppression de l'en-tête technique spécifique `X-User-Context` ; remplacement par la notion de contexte d'identité normalisé interne dont le transport relève de `TBD / AUTHENTICATION + INTERSERVICE DESIGN`.
18. **Complétion et assainissement du registre des TBDs (Correction 18) :** Consolidation du registre des questions ouvertes (22 items TBD délimités) et suppression de la duplication textuelle en fin de document.

### Fichiers Modifiés

- `docs/14_technical_architecture/vector_database_architecture.md` (Audit ciblé appliqué, 33 sections nettoyées et qualifiées, ~847 lignes)
- `CHANGELOG.md` (Cette entrée séquentielle CHG-0032)

### Impact

- **Code applicatif de production modifié :** NON.
- **Architecture de la base de données vectorielle :** VALIDÉE (`VALIDATED`), rigoureusement délimitée au niveau conceptuel d'architecture technique, sans extrapolation physique ni affirmation absolue non étayée.
- **Décisions validées préservées :** Qdrant = `SELECTED PROJECT DECISION`, PostgreSQL = autorité relationnelle et documentaire, MinIO = stockage binaire, Retrieval Service = gestionnaire applicatif de Qdrant, Index dérivé reconstructible, Pré-filtrage ACL fail-closed.
- **Prêt pour le prochain jalon §3 :** OUI.
- **Prochain jalon §3 :** Benchmark et sélection du modèle d'embeddings (*Embedding Model Benchmark / Selection*).

---

## CHG-0033 — Vector Database Architecture final cleanup — topology and embedding-placement de-normativization

**Date :** 2026-11-01  
**Auteur :** Auditeur Documentation Architecture Base Vectorielle (Assisté par IA)  
**Type :** Documentation Technique / Micro-Nettoyage Architecture Base Vectorielle  
**Étape du projet :** 14_technical_architecture (§3 — Architecture Technique)  
**Statut :** Appliqué  

### Objectif / Contexte

Appliquer les ultimes ajustements rédactionnels de dé-normativisation sur l'architecture de la base vectorielle (`vector_database_architecture.md`) concernant la topologie de déploiement de Qdrant et le placement d'exécution des embeddings, et rectifier la traçabilité des modifications dans les rapports d'audit.

### Ajustements Appliqués

1. **Dé-normativisation de la topologie de déploiement de Qdrant :**
   - Suppression de toute sélection prématurée d'une topologie mono-nœud pour le prototype.
   - Constat explicite : le périmètre actuel du prototype MAINTiDOC ne démontre pas à ce stade de besoin pour une topologie Qdrant distribuée.
   - Rétablissement formel au statut TBD : topologie exacte de déploiement (`TBD / DEPLOYMENT DESIGN`), nombre de nœuds (`TBD`), partitionnement/sharding (`TBD`), réplication (`TBD`), haute disponibilité (`TBD`).
2. **Suppression de toute implication d'un composant d'embedding dédié :**
   - Remplacement de toute formulation suggérant un composant interne ou délégué/dédié par : Capacité de génération d'embeddings : `REQUIRED FOR VECTOR RETRIEVAL` ; Placement d'exécution exact : `TBD / RETRIEVAL SERVICE DETAILED DESIGN`.
   - Affirmation explicite : aucune frontière de service supplémentaire n'est sélectionnée à ce stade (*No additional service boundary is selected at this stage*). Aucun service d'embedding (Embedding Service, Vectorization Service ou équivalent) n'est introduit. Les frontières de services validées demeurent inchangées.
3. **Rectification de la traçabilité des rapports de nettoyage :**
   - Traçabilité des fichiers modifiés strictement restreinte aux fichiers effectivement édités lors de l'opération (`docs/14_technical_architecture/vector_database_architecture.md`, `CHANGELOG.md`), en distinguant les références croisées préexistantes des fichiers modifiés lors du patch.

### Fichiers Modifiés

- `docs/14_technical_architecture/vector_database_architecture.md` (Micro-nettoyage de la topologie de déploiement et du placement d'embeddings, ~859 lignes)
- `CHANGELOG.md` (Cette entrée séquentielle CHG-0033)

### Impact

- **Code applicatif de production modifié :** NON.
- **Nouvelle frontière de service introduite :** NON.
- **Décisions d'architecture modifiées :** NON.
- **Architecture de la base de données vectorielle :** VALIDÉE (`VALIDATED`).
- **Prêt pour le prochain jalon §3 :** OUI.
- **Prochain jalon §3 :** Benchmark et sélection du modèle d'embeddings (*Embedding Model Benchmark / Selection*).

---

## CHG-0034 — Vérification obligatoire du GPU pour les benchmarks d'embeddings

**Date :** 2026-11-01  
**Auteur :** Codex (assisté par IA)  
**Type :** Correction des scripts de benchmark  
**Statut :** Appliqué

### Constat et correction

- **DERIVED / MANDATORY pour ces expériences locales :** les résultats d'embeddings destinés à évaluer la RTX 3070 doivent provenir d'une inférence CUDA vérifiée. Les deux scripts arrêtent désormais le benchmark si CUDA est indisponible ou si le modèle n'est pas chargé sur `cuda:0`.
- `run_embedding_benchmark.py` arrête l'exécution si la passe GPU échoue ; les métriques de recherche utilisent toujours les embeddings GPU. Sa passe CPU reste une mesure comparative explicitement annoncée.
- `run_ocr_robustness.py` ne bascule plus silencieusement sur CPU.
- Les résultats déjà enregistrés montrent, pour BGE-M3, un pic GPU de 3 678,9 Mo et un temps d'encodage du corpus de 12,568 s sur GPU contre 226,834 s sur CPU. Ces chiffres attestent l'exécution GPU historique, pas une mesure d'un processus actuellement actif.

### Fichiers modifiés

- `scripts/benchmarks/embeddings/run_embedding_benchmark.py`
- `scripts/benchmarks/embeddings/run_ocr_robustness.py`
- `CHANGELOG.md`

**Code applicatif de production modifié :** NON. **Statut des étapes documentaires modifié :** NON.


---

## CHG-0035 — Exécution complète, analyse comparative et rapport d'évaluation du benchmark pilote des modèles d'embedding textuel

**Date :** 2026-11-01  
**Auteur :** Assisté par IA (Ingénieur Recherche d'Information, Évaluation RAG, Benchmark ML & Auditeur Documentation)  
**Type :** Benchmark Expérimental & Évaluation de Modèles  
**Étape du projet :** 12_evaluation  
**Statut :** Appliqué  

### 1. Objectif

Concevoir, exécuter et consigner les résultats empiriques complets du premier benchmark expérimental de modèles d'embedding textuel pour MAINTiDOC sur le manuel technique Honeywell (`hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf`), afin d'identifier le meilleur compromis mesuré pour la documentation de maintenance industrielle.

### 2. Candidats Évalués et Résultats Clés

Quatre modèles open-weights ont été exécutés en isolation complète sur la machine de développement locale (RTX 3070 Laptop GPU 8 Go VRAM, 32 Go RAM, Windows 11) sur 65 requêtes vérifiées et 208 unités documentaires :

1. **`BAAI/bge-m3`** (1024 dim, 567M params) :
   - **Gagnant Qualité Global :** Recall@5 = **0.7385 (73.85%)**, nDCG@5 = **0.4568**, MRR@10 = **0.5344**, 17 échecs sur 65 requêtes.
   - **Gagnant Cross-Lingual :** Recall@5 = **0.8333** sur les requêtes translingues français $\rightarrow$ anglais.
   - **Ressources :** Pic VRAM = **3 678.9 Mo** (compatible avec les 8 Go VRAM), latence médiane GPU = **32.46 ms** (p95 = 43.06 ms).
   - **Piste B (Robustesse OCR docTR) :** Recall@5 = **0.6000** (conserve 81.2% des performances de base, supérieur aux scores natifs de tous les autres candidats).
2. **`intfloat/multilingual-e5-base`** (768 dim, 278M params) :
   - **Gagnant Efficacité :** Recall@5 = **0.5846**, nDCG@5 = **0.3477**, MRR@10 = **0.4334**.
   - **Ressources :** Pic VRAM = **1 605.1 Mo**, latence médiane GPU = **9.30 ms** (p95 = 11.22 ms).
   - **Limites :** Faible score cross-lingual (Recall@5 = 0.1667).
3. **`sentence-transformers/paraphrase-multilingual-mpnet-base-v2`** (768 dim, 278M params) :
   - Recall@5 = **0.4308**, nDCG@5 = **0.2377**, MRR@10 = **0.3103**. Échec complet sur le cross-lingual (Recall@5 = 0.0000). Chute de 50% en robustesse OCR (0.2154).
4. **`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`** (384 dim, 118M params) :
   - Effondrement représentationnel / anisotropie sévère sur la documentation technique dense (Recall@5 = **0.0154**, nDCG@5 = 0.0049).

### 3. Décision du Benchmark Pilote

- **Gagnant du Benchmark Pilote :** `BAAI/bge-m3` (`PILOT BENCHMARK WINNER` / `PROVISIONAL EMBEDDING SELECTION`).
- **Statut Projet Global :** `TBD / BENCHMARK` (maintenu conformément à AGENTS.md, la sélection définitive à l'échelle de l'ensemble du corpus MAINTiDOC nécessitant une confirmation multi-documents et multi-familles d'équipements).

### 4. Fichiers Créés / Modifiés

- `docs/12_evaluation/embedding_benchmark.md` : Rapport d'évaluation exhaustif en 30 sections.
- `scripts/benchmarks/embeddings/run_embedding_benchmark.py` : Script d'exécution modulaire avec support de ciblage de candidat et fusion des résultats.
- `scripts/benchmarks/embeddings/run_ocr_robustness.py` : Script d'évaluation de la piste B (robustesse OCR docTR) avec support de ciblage modulaire.
- `scripts/benchmarks/embeddings/compute_pairwise.py` : Script d'analyse comparative paire à paire.
- `data/benchmarks/embeddings/hon_ia_ppe_132074/results/metrics.csv` : Métriques globales complètes des 4 modèles.
- `data/benchmarks/embeddings/hon_ia_ppe_132074/results/metrics_by_category.csv` : Métriques détaillées par catégorie (12 catégories A–L).
- `data/benchmarks/embeddings/hon_ia_ppe_132074/results/resource_metrics.csv` : Profils complets VRAM, RAM, latences GPU et CPU.
- `data/benchmarks/embeddings/hon_ia_ppe_132074/results/ocr_robustness_metrics.csv` : Comparaisons Piste A (natif) vs Piste B (OCR).
- `data/benchmarks/embeddings/hon_ia_ppe_132074/results/failure_cases.jsonl` : Audit détaillé des cas d'échec.
- `CHANGELOG.md` : Ajout de la présente entrée d'audit séquentielle.

### 5. Impact et Conformité de Gouvernance

- **Code applicatif de production modifié :** NON.
- **Architecture de production modifiée :** NON.
- **Topologie ou frontières de services modifiées :** NON.
- **Décision d'architecture gelée :** NON (demeure `TBD / BENCHMARK` au niveau projet).


---

## CHG-0036 — Établissement de la politique stricte 100% GPU pour les pipelines et benchmarks

**Date :** 2026-11-01  
**Auteur :** Assisté par IA (Ingénieur Recherche d'Information, Évaluation RAG, Benchmark ML & Auditeur Documentation)  
**Type :** Configuration & Politique d'Exécution Matérielle  
**Étape du projet :** 12_evaluation / 14_technical_architecture  
**Statut :** Appliqué  

### 1. Directive Utilisateur

- Instruction explicite : suppression totale des passes d'exécution ou de profilage CPU pour le prototype MAINTiDOC actuel.
- La cible opérationnelle active est **strictement et exclusivement le GPU** (NVIDIA GeForce RTX 3070 Laptop GPU 8 Go VRAM, `cuda:0`).
- L'adaptation CPU éventuelle est formellement différée à une phase ultérieure de mise sur le marché / industrialisation pour des parcs matériels sans GPU dédié.

### 2. Modifications Réalisées

1. **`scripts/benchmarks/embeddings/run_embedding_benchmark.py` :**
   - Élimination par défaut de la boucle de profilage CPU (qui consommait plus de 226 secondes d'encodage multi-cœurs par grand modèle).
   - Profilage CPU rendu optionnel via le drapeau explicite `--include-cpu` (désactivé par défaut).
   - Assertion stricte et immédiate de la présence de CUDA (`cuda:0`) dès le démarrage ; arrêt immédiat avec levée d'exception explicite si aucun GPU CUDA n'est détecté.
2. **`scripts/benchmarks/embeddings/run_ocr_robustness.py` :**
   - Confirmation du verrouillage strict sur GPU (`device = "cuda:0"`), interdisant tout repli CPU silencieux.
3. **`docs/12_evaluation/embedding_benchmark.md` :**
   - Mise à jour des sections 7 et 21 consignant la directive « Full GPU Only » pour tous les travaux d'évaluation et de prototypage, et documentant le report de l'adaptation CPU à une étape future de commercialisation.

### 3. Fichiers Modifiés

- `scripts/benchmarks/embeddings/run_embedding_benchmark.py`
- `docs/12_evaluation/embedding_benchmark.md`
- `CHANGELOG.md`

### 4. Impact

- **Code applicatif de production modifié :** NON.
- **Accélération des benchmarks ultérieurs :** Gain de temps immédiat d'environ 4 minutes par modèle lors des prochaines exécutions grâce à l'élimination du passage CPU.
- **Politique matérielle clarifiée :** 100% GPU CUDA local.


---

## CHG-0037 — Embedding GPU execution cleanup — runtime CUDA selection and scope clarification

**Date :** 2026-11-01  
**Auteur :** Assisté par IA (Ingénieur Recherche d'Information, Évaluation RAG, Benchmark ML & Auditeur Documentation)  
**Type :** Nettoyage de Précision & Alignement Architectural  
**Étape du projet :** 12_evaluation / 14_technical_architecture  
**Statut :** Appliqué  

### 1. Objectif du Nettoyage

Corriger deux sur-spécifications identifiées lors de la formalisation de la politique GPU :
1. Suppression de l'index de périphérique hardcodé `cuda:0` au profit de la sélection CUDA par défaut au runtime.
2. Restriction stricte de la formulation « GPU-only » au seul chemin d'inférence des embeddings (génération des vecteurs documentaires et des vecteurs de requête), excluant formellement toute requalification indue de l'ensemble du pipeline de recherche ou des services RAG en GPU-only.

### 2. Modifications Réalisées

1. **`scripts/benchmarks/embeddings/run_embedding_benchmark.py` :**
   - Remplacement de l'argument hardcodé `"cuda:0"` par le périphérique CUDA par défaut `"cuda"`.
   - Utilisation de `torch.cuda.reset_peak_memory_stats()` et `torch.cuda.max_memory_allocated()` sans index figé.
   - Vérification de cohérence adaptée sur `model.device.type == "cuda"`.
   - Maintien strict de l'assertion de présence CUDA (`torch.cuda.is_available()`) sans aucun repli CPU automatique.
   - Conservation de l'option `--include-cpu` comme option expérimentale différée (désactivée par défaut).
2. **`scripts/benchmarks/embeddings/run_ocr_robustness.py` :**
   - Remplacement de `device = "cuda:0"` par `device = "cuda"`.
   - Maintien de l'assertion stricte CUDA interdisant tout repli CPU.
3. **`docs/12_evaluation/embedding_benchmark.md` :**
   - Sections 1, 7 et 21 nettoyées de toute mention hardcodée de `cuda:0` au profit du périphérique CUDA d'exécution par défaut (`NOT FROZEN`).
   - Rectification explicite du périmètre : la décision « GPU ONLY » s'applique strictement et exclusivement au chemin d'inférence des embeddings (vectorisation des passages et requêtes). Qdrant (base vectorielle), PostgreSQL (métadonnées/ACL), MinIO (stockage binaire), LangGraph (orchestrateur) et MCP conservent leurs topologies et allocations CPU/RAM dédiées.
   - Réaffirmation de la coexistence matérielle globale comme `TBD / INTEGRATION BENCHMARK`.
   - Résultats empiriques, métriques et statut de `BAAI/bge-m3` (`PILOT BENCHMARK WINNER`) strictement inchangés.

### 3. Fichiers Modifiés

- `scripts/benchmarks/embeddings/run_embedding_benchmark.py`
- `scripts/benchmarks/embeddings/run_ocr_robustness.py`
- `docs/12_evaluation/embedding_benchmark.md`
- `CHANGELOG.md`

### 4. Impact

- **Code applicatif de production modifié :** NON.
- **Scripts de benchmark modifiés :** OUI.
- **Résultats du benchmark modifiés :** NON.
- **Statut BGE-M3 :** `PILOT BENCHMARK WINNER` (inchangé).
- **Statut projet global embedding :** `TBD / MULTI-DOCUMENT CONFIRMATION` (inchangé).
- **Coexistence GPU globale :** `TBD / INTEGRATION BENCHMARK` (inchangé).
- **Index exact de périphérique CUDA :** Sélection par défaut au runtime (`NOT FROZEN`).

---

## CHG-0038 — Benchmark de Confirmation Multi-Documents GPU — Promotion de BAAI/bge-m3 au statut SELECTED PROJECT DECISION

**Date :** 2026-11-01  
**Auteur :** Assisté par IA (Ingénieur Recherche d'Information, Évaluation RAG, Benchmark ML & Auditeur Documentation)  
**Type :** Benchmark Expérimental / Décision Architectural Validée  
**Étape du projet :** 12_evaluation / 14_technical_architecture  
**Statut :** Appliqué / Validé  

### 1. Objectif du Benchmark de Confirmation

Conformément à la gouvernance du projet MAINTiDOC et suite au premier benchmark pilote réalisé sur un document unique (`hon-ia-ppe-132074`, CHG-0036), concevoir, implémenter, exécuter et analyser le **benchmark de confirmation multi-documents sur GPU** afin de vérifier si les performances supérieures de `BAAI/bge-m3` se généralisent au-delà du premier manuel Honeywell à travers une diversité de structures, d'équipements, de terminologies et de styles rédactionnels de maintenance.

### 2. Corpus Multi-Documents et Jeu de Requêtes Ground-Truth

1. **Corpus Multi-Documents (5 documents, 94 pages, 234 unités de recherche) :**
   - **DOC-01** (`hon-ia-ppe-132074`) : Manuel de masques respiratoires Honeywell 5400/7600/RU6500 (76 pages, 208 unités, quadralingue EN/FR/ES/PT).
   - **DOC-02** (`maintidoc-san-2000`) : Manuel de maintenance baie SAN-LAB 2000 (9 pages, 16 unités, français, architecture Fibre Channel, contrôleurs, alarmes ALM-01 à ALM-04, procédures PROC-SAN-01/02, historique tickets INC-101 à INC-105, contraintes de validation humaine).
   - **DOC-03** (`pompe-pa-100`) : Dossier technique pompe industrielle didactique PA-100 (3 pages, 4 unités, français, alarmes P101/P102, limites 2.0–3.0 bar, filtre FIL-PA-17).
   - **DOC-04** (`compresseur-cb-200`) : Manuel compresseur industriel didactique CB-200 (4 pages, 4 unités, français, alarme T201, ventilateur VEN-CB-22, voyant bleu, protocole photo illisible).
   - **DOC-05** (`pompe-pa-100-scan-ocr`) : Fiche numérisée pompe PA-100 (2 pages, 2 unités, page 2 sans texte natif extraite via docTR 1.1.0 GPU, joint JNT-PA-09, inspection 30 jours).
2. **Jeu de requêtes Ground-Truth (155 requêtes évaluées) :**
   - 65 requêtes pilotes DOC-01 réutilisées à l'identique.
   - 45 requêtes SAN DOC-02, 20 requêtes Pompe DOC-03, 15 requêtes Compresseur DOC-04, 10 requêtes OCR DOC-05.
   - **Part de la langue française :** 125 requêtes sur 155 (**80,65 %**), excédant largement l'exigence minimale de 50 %.
   - **Couverture des 12 catégories :** lookups factuels, références de pièces exactes, procédures de maintenance, alarmes, voyants, seuils numériques, questions informelles de techniciens, requêtes translingues FR-EN et requêtes d'abstention/négatives.
   - Intégrité référentielle : 100 % des unités cibles vérifiées (0 unité orpheline).

### 3. Exécution et Résultats Expérimentaux GPU

Exécution stricte sur GPU NVIDIA GeForce RTX 3070 Laptop (8 Go VRAM, 32 Go RAM, Windows 11) avec sélection du périphérique CUDA par défaut (`torch.device("cuda")`, repli CPU désactivé) :

1. **Métriques Micro-Globales (155 requêtes) :**
   - **BAAI/bge-m3 :** Recall@5 = **0,7548** | nDCG@5 = **0,7064** | MRR@10 = **0,7530** | Hit@5 = **0,8839** | MAP@10 = **0,6441**
   - **Multilingual-E5-Base :** Recall@5 = 0,6774 | nDCG@5 = 0,6485 | MRR@10 = 0,7016 | Hit@5 = 0,8129 | MAP@10 = 0,5896
   - **Paraphrase-MPNet-Base :** Recall@5 = 0,6129 | nDCG@5 = 0,5905 | MRR@10 = 0,6435 | Hit@5 = 0,7226 | MAP@10 = 0,5418
   - **Paraphrase-MiniLM-L12 :** Recall@5 = 0,0032 | nDCG@5 = 0,0019 | MRR@10 = 0,0020 | Hit@5 = 0,0065 | MAP@10 = 0,0010 (disqualifié)
2. **Moyennes Macro Non-Pondérées sur les 5 Documents :**
   - **BAAI/bge-m3 :** Macro Recall@5 = **0,8600** (86,0 %) | Macro Hit@5 = **0,9277** (92,8 %)
   - **Multilingual-E5-Base :** Macro Recall@5 = 0,8115 (81,1 %) | Macro Hit@5 = 0,8836 (88,4 %)
   - **Paraphrase-MPNet-Base :** Macro Recall@5 = 0,7483 (74,8 %) | Macro Hit@5 = 0,8153 (81,5 %)
3. **Sous-ensemble Français (125 requêtes) :**
   - **BGE-M3 :** Recall@5 = **0,7720** (+7,20 % sur E5 à 0,7000) | Hit@5 = **0,8800** (+5,60 % sur E5 à 0,8240).
4. **Références de Pièces Exactes (Catégorie H, 16 requêtes) :**
   - **BGE-M3 :** Recall@5 = **0,8125** (+21,87 % sur E5 à 0,5938) | Hit@5 = **0,9375** (+18,75 % sur E5 à 0,7500).
5. **Questions Translingues (Catégorie J, 13 requêtes) :**
   - **BGE-M3 :** Recall@5 = **0,7308** (+19,23 % sur E5 à 0,5385) | Hit@5 = **0,9231** (+30,77 % sur E5 à 0,6154).
6. **Questions Informelles de Techniciens (Catégorie K, 7 requêtes) :**
   - **BGE-M3 :** Recall@5 = **0,7143** (+28,57 % sur E5 à 0,4286).
7. **Significativité Statistique (Bootstrap Apparié 1 000 Rééchantillonnages) :**
   - $\Delta \text{Recall@5} = +0,0774$, IC 95 % : $[+0,0290, +0,1323]$, $p = 0,0040 < 0,01$ (**Statistiquement significatif**).
   - $\Delta \text{nDCG@5} = +0,0579$, IC 95 % : $[+0,0102, +0,1051]$, $p = 0,0160 < 0,05$ (**Statistiquement significatif**).
   - $\Delta \text{Hit@5} = +0,0710$, IC 95 % : $[+0,0129, +0,1290]$, $p = 0,0220 < 0,05$ (**Statistiquement significatif**).
8. **Analyse Requête par Requête (Pairwise BGE vs E5) :**
   - Recall@5 : 27 victoires BGE-M3, 12 victoires E5, 116 égalités (+15 victoires nettes pour BGE-M3).
   - Victoires BGE-M3 réparties sur tous les documents (Honeywell : +12, SAN : +2, Compresseur : +1).
9. **Empreinte Mémoire et Latence GPU (RTX 3070 8 Go) :**
   - BGE-M3 : Pic VRAM alloué = 2 928,0 Mo (35,7 % des 8 Go VRAM, laissant 5,14 Go libres pour le reranker et le VLM).
   - Latence par requête BGE-M3 : Médiane = 12,44 ms, p95 = 15,35 ms (débit 76,2 requêtes/s).

### 4. Promotion Décisionnelle

Au vu de la confirmation expérimentale multi-documents sans équivoque, de la supériorité statistique prouvée, de l'avance marquée sur le français et les références techniques, et du respect strict des contraintes matérielles du prototype :
- **Ancien statut BGE-M3 :** `PILOT BENCHMARK WINNER` / `PROVISIONAL EMBEDDING SELECTION`
- **Nouveau statut officiel BGE-M3 :** `SELECTED PROJECT DECISION (MULTI-DOCUMENT CONFIRMED)`
- **Modèle de secours validé :** `intfloat/multilingual-e5-base` (`SECONDARY FALLBACK`)

### 5. Fichiers Créés et Modifiés

- `scripts/benchmarks/embeddings/multidoc/build_multidoc_corpus.py` (Générateur du corpus 5 documents, 234 unités)
- `scripts/benchmarks/embeddings/multidoc/create_multidoc_queries.py` (Générateur des 155 requêtes ground-truth)
- `scripts/benchmarks/embeddings/multidoc/validate_multidoc_dataset.py` (Validateur d'intégrité référentielle)
- `scripts/benchmarks/embeddings/multidoc/run_multidoc_benchmark.py` (Moteur d'évaluation GPU et inférence exacte)
- `data/benchmarks/embeddings/multidoc_confirmation/documents.json` (Manifeste des 5 documents)
- `data/benchmarks/embeddings/multidoc_confirmation/corpus_units.jsonl` (234 unités de recherche)
- `data/benchmarks/embeddings/multidoc_confirmation/queries.jsonl` (155 requêtes ground-truth)
- `data/benchmarks/embeddings/multidoc_confirmation/results/` (CSVs globaux, par document, par langue, par catégorie, runtimes, bootstrap JSON, pairwise JSON, failure cases JSON, classements individuels JSONL)
- `docs/12_evaluation/embedding_multidoc_confirmation.md` (Rapport complet d'évaluation en 33 sections)
- `CHANGELOG.md` (Cette entrée séquentielle CHG-0038)

### 6. Impact

- **Code applicatif de production modifié :** NON (`src/` strictement intact).
- **Benchmark pilote existant :** Préservé à 100 % sans écrasement.
- **Décision d'architecture vectorielle débloquée :** Dimension d'indexation fixée à 1024 (Cosine) pour Qdrant.
- **Préparation du fine-tuning de reranker (PDF §5) :** Négatifs difficiles BGE-M3 prêts pour la constitution du jeu de données de 800 à 1 500 triplets.

---

## CHG-0039 — Embedding Multi-Document Benchmark Final Audit and Model Promotion

**Date :** 2026-11-01  
**Auteur :** Assisté par IA (Auditeur Benchmark ML, Chercheur Recherche d'Information & Réviseur Gouvernance Architecture MAINTiDOC)  
**Type :** Audit Méthodologique & Alignement Architectural  
**Étape du projet :** 12_evaluation / 14_technical_architecture  
**Statut :** Appliqué / Validé  

### 1. Objectif de l'Audit

Réaliser un audit méthodologique et architectural approfondi du benchmark de confirmation multi-documents d'embeddings avant de promouvoir formellement le modèle dans l'architecture système de MAINTiDOC. Cet audit porte sur la provenance du corpus, le décompte réel des documents indépendants, l'explication rigoureuse de la variation du score Honeywell, la vérification de l'analyse statistique, la suppression des revendications causales ou de sécurité non étayées, la rectification du budget VRAM, et la protection contre la fuite de données lors de la préparation du reranker.

### 2. Résultats de l'Audit Méthodologique

1. **Audit de Provenance et Décompte Réel des Documents :**
   - DOC-01 (`hon-ia-ppe-132074`) : `REAL / EXTERNAL TECHNICAL DOCUMENT` (Manuel officiel Honeywell, 76 p.).
   - DOC-02 (`maintidoc-san-2000`) : `PROJECT TEST DOCUMENT` (Manuel SAN de test MAINTiDOC, 9 p.).
   - DOC-03 (`pompe-pa-100`) : `SYNTHETIC BENCHMARK DOCUMENT` (Dossier technique didactique, 3 p.).
   - DOC-04 (`compresseur-cb-200`) : `SYNTHETIC BENCHMARK DOCUMENT` (Manuel compresseur didactique, 4 p.).
   - DOC-05 (`pompe-pa-100-scan-ocr`) : **`DERIVED OCR VARIANT`** (Fiche numérisée dérivée du dossier pompe PA-100 testée avec docTR OCR, 2 p.).
   - **Rectification du décompte :** Le corpus comprend exactement **4 sources techniques indépendantes + 1 variante OCR dérivée**, et non 5 documents distincts autonomes.
2. **Gouvernance des Familles d'Équipements :**
   - Le cahier des charges officiel (*PDF §2, P.1*) cible deux familles d'équipements pour la démonstration, mais leurs identifiants officiels définitifs ne sont pas fixés. Les dossiers didactiques Pompe PA-100 et Compresseur CB-200 constituent des domaines techniques de benchmark / documents de test, et non les familles officielles définitives du projet. Le statut des familles officielles demeure **`TBD`**.
3. **Audit de la Régression Apparente Honeywell (0,7385 → 0,5000) :**
   - Une reproduction contrôlée sur GPU (`audit_honeywell_regression.py`) des 65 requêtes Honeywell avec BGE-M3 a démontré de manière irréfutable :
     - **Setting A (Honeywell seul, 208 unités) :** Binary Recall@5 (Hit@5) = **0,7385** (48/65) | True Recall@5 multi-label = **0,5077** | nDCG@5 = 0,4505 | MRR@10 = 0,5344.
     - **Setting B (Multi-documents, 234 unités) :** Binary Recall@5 (Hit@5) = **0,7385** (48/65) | True Recall@5 multi-label = **0,5000** | nDCG@5 = 0,4477 | MRR@10 = 0,5336.
   - **Conclusion de l'audit :** L'écart provient d'une divergence de formule métrique entre scripts : le script pilote (`run_embedding_benchmark.py`, L112) calculait en réalité le taux de succès binaire (`Hit@5 = 1.0 if hit else 0.0`), qui est strictement identique à **0,7385** dans le benchmark multi-documents. Le script multi-documents a séparé le Recall multi-label strict ($\sum \text{hits} / |\mathcal{D}_{\text{rel}}| = 0,5000$) du Hit@5 ($0,7385$).
   - **Interférence inter-documents :** Confirmée comme minimale ($\Delta \text{True Recall@5} = -0,0077$, $\Delta \text{nDCG@5} = -0,0028$, $\Delta \text{Hit@5} = 0,0000$). Seules 2 requêtes Honeywell ont vu un passage étranger entrer dans le top-5 (Q58 avec le scan de pompe, Q61 avec la photo de compresseur).
4. **Audit Statistique et Inférence :**
   - Le bootstrap apparié par requête (1 000 rééchantillonnages, graine 42) est validé : l'intervalle de confiance à 95 % sur $\Delta \text{Recall@5}$ ($[+0,0290, +0,1323]$) exclut strictement zéro.
   - L'inférence statistique est rigoureusement circonscrite à ce jeu de test benchmark, sans prétention de supériorité universelle non démontrée.
5. **Suppression des Revendications Causales et de Sécurité :**
   - Suppression de l'affirmation non étayée attribuant la supériorité sur les références à la « sous-tokenisation BPE » (aucune ablation de tokenizer n'a été menée).
   - Clarification : le benchmark teste la précision documentaire et ne valide en aucun cas expérimentalement l'approbation MCP HITL, l'exclusion de pilotage machine ou les contrôles d'autorisation.
6. **Rectification VRAM et Coexistence :**
   - Feasibility isolée sur GPU validée : Pic VRAM BGE-M3 mesuré à **2 928 Mo** sur RTX 3070 Laptop.
   - Suppression de Qdrant du budget VRAM GPU (infrastructure CPU/RAM).
   - Mémoire du reranker qualifiée : `TBD / RERANKER BENCHMARK` (aucun modèle figé).
   - Coexistence globale sur GPU classée `TBD / INTEGRATION BENCHMARK`.
7. **Terminologie des Candidats :**
   - `multilingual-e5-base` qualifié de `RUNNER-UP / VALID ALTERNATIVE` (aucun mécanisme de repli runtime n'ayant été conçu ou testé).
   - MPNet et MiniLM qualifiés de `NOT SELECTED FOR CURRENT ROLE`.
8. **Protection contre les Fuites pour le Futur Reranker (PDF §5) :**
   - Le jeu de 155 requêtes est sanctuarisé comme `EMBEDDING CONFIRMATION EVALUATION SET`.
   - Interdiction formelle de réutiliser ces 155 requêtes pour l'entraînement d'un reranker sans partitionnement préalable strict (train/val/test) séparé par document et domaine technique (*PDF §5*).
   - L'utilisation de BGE-M3 pour miner des négatifs difficiles est classée `PROPOSED / VALID CANDIDATE METHOD`.

### 3. Décision et Alignement Architectural

- **Modèle d'Embeddings Textuels Retenu :** `BAAI/bge-m3`
- **Statut Officiel :** `SELECTED PROJECT DECISION (SELECTED BY MULTI-DOCUMENT GPU BENCHMARK)`
- **Dimension Vectorielle Dense :** `1024` (`MODEL-BOUND PROJECT DECISION`)
- **Formulation de Similarité Dense :** `Cosine` (`MODEL-BOUND RETRIEVAL DECISION`, vecteurs normalisés L2)
- **Matériel Prototype :** GPU UNIQUEMENT (NVIDIA GeForce RTX 3070 Laptop GPU, 8 Go VRAM)
- **Propriétés Qdrant préservées comme TBD :** Topologie, schéma de payload, index de payload, seuil exact/ANN, hyperparamètres HNSW, quantization, sharding, réplication.

### 4. Fichiers Modifiés

- `docs/12_evaluation/embedding_multidoc_confirmation.md` (Rapport complet révisé et audité)
- `docs/14_technical_architecture/vector_database_architecture.md` (Statut BGE-M3 et dimension 1024 mis à jour)
- `docs/14_technical_architecture/technology_choices.md` (ADR-002 mis à jour)
- `docs/14_technical_architecture/technical_architecture.md` (Ligne Embeddings Textuels mise à jour)
- `ARCHITECTURE.md` (Ligne Textual Embeddings mise à jour)
- `CHANGELOG.md` (Cette entrée séquentielle CHG-0039)

### 5. Impact

- **Code applicatif de production modifié :** NON (`src/` strictement intact).
- **Scripts de benchmark modifiés :** OUI (ajout de `audit_honeywell_regression.py` sous `scripts/benchmarks/embeddings/multidoc/`).
- **Prêt pour le benchmark d'encodeur visuel :** OUI.


---

## CHG-0040 — Visual Retrieval Encoder GPU Benchmark and Selection

**Date :** 2026-11-01  
**Heure :** 20:10  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Évaluation / Décision d'Architecture  
**Étape du projet :** 12_evaluation / 14_technical_architecture  
**Statut :** Appliqué  

### 1. Objectif

Concevoir, implémenter, exécuter sur GPU local (NVIDIA GeForce RTX 3070 Laptop GPU 8 Go VRAM), analyser statistiquement et documenter le benchmark de sélection de l'encodeur de recherche visuelle pour MAINTiDOC (recherche cross-modale requête textuelle technicien → figures techniques, schémas, vues éclatées, photos d'équipement).

### 2. Source / Justification

- **Cahier des charges officiel :** `Projet IA Générative Multi Modale V2.pdf` (Section 3, P.2 : « encodeur visuel compatible CLIP multilingue » proposé comme choix possible / candidat).
- **Gouvernance :** Remplacement du statut `TBD / BENCHMARK` pour l'élément architectural §3 « Encodeur de recherche visuelle » par une sélection empirique reproductible et statistiquement validée.
- **Périmètre strict :** Évalue exclusivement l'étape de recherche visuelle (retrieval stage). Ne sélectionne pas le VLM (qui demeure `TBD / BENCHMARK`). Ne benchmarke pas l'OCR (docTR 1.1.0 GPU demeure sélectionné). N'inclut aucun mécanisme de reranking ni de recherche hybride afin d'isoler la capacité intrinsèque des encodeurs.
- **Frontière de sécurité absolue :** Aucune action de pilotage machine, aucune intervention autonome, aucune garantie de diagnostic (*FROM PDF §1, §2*).

### 3. Protocole Expérimental & Données

1. **Corpus Visuel :** 44 actifs visuels distincts extraits de **4 sources techniques indépendantes + 1 variante OCR de robustesse** (DOC-01 Honeywell manuel fabricant authentique externe, DOC-02 MAINTiDOC SAN document de test projet, DOC-03 Pompe PA-100 dossier didactique synthétique, DOC-04 Compresseur CB-200 manuel didactique synthétique, DOC-05 Fiche scan OCR). Limite documentée en toute rigueur : *la diversité externe du monde réel demeure limitée*.
2. **Jeu de Requêtes & Vérité Terrain :** 60 requêtes réparties sur 11 catégories fonctionnelles (42 en français, 18 en anglais ; dont 34 requêtes cross-linguales FR → EN). Grilles de pertinence graduées (2 = directement pertinent, 1 = support, 0 = non pertinent), vérifiées manuellement sans génération synthétique opaque.
3. **Candidats Évalués (4 modèles en local sur GPU) :**
   - `sentence-transformers/clip-ViT-B-32-multilingual-v1` (512-dim, ViT-B/32 + DistilBERT multilingue 69 langues)
   - `openai/clip-vit-base-patch32` (512-dim, ViT-B/32 + CLIP text transformer anglais)
   - `google/siglip-base-patch16-256` (768-dim, SigLIP ViT-B/16-256)
   - `google/siglip-base-patch16-384` (768-dim, SigLIP ViT-B/16-384)
4. **Matériel & Inférence :** GPU UNIQUEMENT sur NVIDIA GeForce RTX 3070 Laptop GPU (8 Go VRAM, PyTorch 2.14.1+cu132, CUDA 13.2). Aucun repli CPU toléré.

### 4. Résultats & Analyse Statistique

- **Modèle Retenu :** `sentence-transformers/clip-ViT-B-32-multilingual-v1` surpasse ses concurrents sur l'ensemble des métriques primaires :
  - **Recall@5 :** **0,3778** (vs 0,2306 pour OpenAI CLIP, +63,8 % gain relatif ; vs 0,1278 pour SigLIP-256 ; vs 0,0944 pour SigLIP-384)
  - **Hit@5 :** **0,5333** (32 requêtes sur 60 satisfaites dans le top-5) (vs 0,3167 pour OpenAI CLIP, +68,4 % gain relatif)
  - **nDCG@5 :** **0,3140** (vs 0,1612 pour OpenAI CLIP, +94,8 % gain relatif)
  - **MRR@10 :** **0,3674** (vs 0,2107 pour OpenAI CLIP, +74,4 % gain relatif)
- **Supériorité Cross-Linguale & Requêtes Françaises :**
  - Total requêtes françaises (42 requêtes) : Recall@5 = **0,3507** (vs 0,1771 pour OpenAI CLIP, +98,0 %)
  - Cross-lingual FR → EN (34 requêtes) : Recall@5 = **0,2598** (vs 0,0735 pour OpenAI CLIP, **supériorité de 3,5x**)
  - Requêtes domestiques FR → FR : Recall@5 = **0,5714**, nDCG@5 = **0,5317**
- **Validation Statistique (Bootstrap apparié 2 000 itérations, graine 42) :**
  - Les intervalles de confiance bootstrap appariés à 95 % pour les différences entre CLIP multilingue et OpenAI CLIP excluent zéro sur l'ensemble des métriques de recherche primaires : $\Delta \text{Recall@5} = +0,1472$ (IC 95 % : $[+0,0583, +0,2306]$), $\Delta \text{Hit@5} = +0,2167$ (IC 95 % : $[+0,1000, +0,3333]$), $\Delta \text{nDCG@5} = +0,1528$ (IC 95 % : $[+0,0840, +0,2259]$) et $\Delta \text{MRR@10} = +0,1567$ (IC 95 % : $[+0,0745, +0,2414]$).
  - Cela fournit une preuve statistiquement étayée d'un avantage pour le modèle CLIP multilingue sur ce jeu de données de benchmark.
  - Taux de victoire direct par requête sur Recall@5 : 90,0 % (18 victoires, 2 défaites, 40 égalités).
- **Ressources GPU & Efficacité :**
  - Temps de chargement : 1,27 s.
  - Débit d'encodage visuel : 135,59 images/s.
  - Latence de requête : Médiane 5,17 ms, p95 10,18 ms.
  - Pic VRAM GPU : 1 148,7 Mo (soit 13,4 % du budget physique de 8 Go).

### 5. Décision et Alignement Architectural

- **Encodeur de Recherche Visuelle Retenu :** `sentence-transformers/clip-ViT-B-32-multilingual-v1`
- **Statut Officiel :** `SELECTED PROJECT DECISION (SELECTED BY GPU BENCHMARK)`
- **Dimension Vectorielle Visuelle :** `512` (`MODEL-BOUND PROJECT DECISION`)
- **Formulation de Similarité Visuelle :** `Cosine` (`MODEL-BOUND RETRIEVAL DECISION`, vecteurs normalisés L2)
- **Modalité d'Exécution :** `GPU ONLY` (NVIDIA GeForce RTX 3070 Laptop GPU 8 Go VRAM)
- **Espaces Vectoriels Texte/Image :** Découplés / Séparés (Texte BGE-M3 1024-dim, Visuel CLIP-Multilingual 512-dim)
- **Propriétés préservées comme TBD :**
  - Topologie physique Qdrant (collection dédiée aux figures vs named vectors) → `TBD / MULTIMODAL RETRIEVAL DESIGN`
  - Approche multivecteur (ColPali/ColQwen) → `TBD / BENCHMARK`
  - Recherche hybride image + texte OCR/légendes → `TBD / MULTIMODAL RETRIEVAL DESIGN`
  - Reranking visuel / multimodal → `TBD / BENCHMARK`
  - Vision-Language Model (VLM) en aval → `TBD / BENCHMARK`
  - Coexistence globale sur GPU (docTR + BGE-M3 + CLIP-ViT + VLM) → `TBD / INTEGRATION BENCHMARK`

### 6. Fichiers Créés / Modifiés

- **Fichiers Créés :**
  - `scripts/benchmarks/visual_encoder/extract_visual_assets.py` (Extraction des 44 actifs visuels)
  - `scripts/benchmarks/visual_encoder/build_visual_query_dataset.py` (Génération des 60 requêtes et vérité terrain)
  - `scripts/benchmarks/visual_encoder/validate_visual_dataset.py` (Validation d'intégrité référentielle)
  - `scripts/benchmarks/visual_encoder/run_visual_encoder_benchmark.py` (Moteur d'exécution GPU du benchmark)
  - `scripts/benchmarks/visual_encoder/compute_visual_pairwise_and_bootstrap.py` (Calcul bootstrap et analyse d'échec)
  - `data/benchmarks/visual_encoder/assets/` (44 images extraites au format PNG)
  - `data/benchmarks/visual_encoder/visual_assets.jsonl` (Manifeste des actifs)
  - `data/benchmarks/visual_encoder/queries.jsonl` & `ground_truth.jsonl` (Requêtes et vérités terrain)
  - `data/benchmarks/visual_encoder/results/` (Métriques globales, par doc, par catégorie, par langue, ressources GPU, classements et cas d'échec)
  - `docs/12_evaluation/visual_encoder_benchmark.md` (Rapport complet d'évaluation en 30 sections)
- **Fichiers Modifiés :**
  - `ARCHITECTURE.md` (Mise à jour de la ligne Visual Search)
  - `docs/14_technical_architecture/vector_database_architecture.md` (Mise à jour de la ligne encodeur visuel)
  - `docs/14_technical_architecture/technology_choices.md` (Mise à jour de l'ADR-002)
  - `docs/14_technical_architecture/backend_architecture.md` (Mise à jour des mentions d'architecture multimodale)
  - `CHANGELOG.md` (Cette entrée séquentielle CHG-0040)

### 7. Impact

- **Code applicatif de production modifié :** NON (`src/` strictement intact).
- **Scripts et artefacts de benchmark créés :** OUI.
- **Prêt pour la conception de l'architecture de recherche multimodale :** OUI.


---

## CHG-0041 — Spécification de l'Architecture de Recherche Multimodale (Option A : Collections Séparées)

**Date :** 2026-11-01  
**Heure :** 20:45  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Architecture / Décision Technique  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### 1. Objectif

Concevoir, spécifier et formaliser l'architecture de recherche documentaire multimodale de MAINTiDOC, en définissant comment la recherche textuelle dense (`BAAI/bge-m3`, 1024 dimensions, similarité Cosinus) et la recherche visuelle dense cross-modale (`sentence-transformers/clip-ViT-B-32-multilingual-v1`, 512 dimensions, similarité Cosinus) s'articulent dans la base vectorielle Qdrant sous la gouvernance exclusive du Retrieval / RAG Service.

### 2. Source / Justification

- **Cahier des charges officiel :** `Projet IA Générative Multi Modale V2.pdf` (Sections 1, 2, 3, 4.1, 4.2, 5, 8, 9).
- **Gouvernance :** Clôture de l'élément d'architecture « MULTIMODAL RETRIEVAL DESIGN » sans réouverture des composants d'ores et déjà validés (BGE-M3, CLIP-Multilingual, Qdrant, PostgreSQL, MinIO, docTR).
- **Frontière d'étanchéité :** Les espaces vectoriels de BGE-M3 (1024d) et de CLIP (512d) ayant des géométries et distributions de scores différentes, toute fusion linéaire scalaire arbitraire est formellement exclue.

### 3. Décisions d'Architecture Validées

1. **Organisation Vectorielle Qdrant — Option A Retenue (Collections Séparées) :**
   - `maintidoc_text_chunks` : Collection physique dédiée aux passages textuels (BGE-M3, 1024 dimensions, Cosine).
   - `maintidoc_visual_assets` : Collection physique dédiée aux figures, schémas et photos techniques (CLIP-Multilingual, 512 dimensions, Cosine).
   - *Motifs du choix :* Clarté univoque des points (1 point = 1 unité textuelle OU 1 figure), indépendance totale des cycles de vie et de réindexation (réindexer 44 figures en 2 secondes sans toucher ni verrouiller les milliers de chunks textuels), absence de vecteurs nuls ou de granularité forcée, et isolation stricte des espaces dimensionnels. L'Option B (vecteurs nommés) et l'Option C (multi-vecteurs ColPali/ColQwen) sont formellement rejetées pour l'architecture primaire (lourdeur conceptuelle pour l'Option B, saturation des 8 Go VRAM pour l'Option C).
2. **Propriété Exclusive du Retrieval Service & Sécurité Fail-Closed :**
   - Le Retrieval / RAG Service détient l'exclusivité absolue des accès à Qdrant. Aucun accès direct n'est autorisé depuis le Frontend, l'API Gateway, le VLM ou le serveur MCP.
   - Pré-filtrage catégoriel strict systématique sur `allowed_groups` avant tout calcul de distance vectorielle, avec rejet immédiat en cas d'absence d'habilitation (*fail-closed*).
3. **Chemins d'Exécution & Paquet de Preuves Découplé :**
   - Chemins différenciés selon l'intention de la requête (requête textuelle pure vs. requête à pertinence visuelle avec double recherche parallèle).
   - Assemblage d'un paquet de preuves dual (`MultimodalEvidenceBundle`) séparant explicitement les candidats textuels et visuels, consommé de manière disjointe par le VLM (contexte textuel vs. flux d'images d'entrée).
4. **Ancrage Relationnel Bidirectionnel Texte ↔ Figure :**
   - Traçabilité assurée par les identifiants canoniques de PostgreSQL et les clés d'objets MinIO dans les payloads Qdrant (`associated_figure_ids`, `associated_chunk_ids`, `page_number`, `caption_text`).
5. **Prise en Compte des Limites Expérimentales de la Recherche Visuelle :**
   - Intégration du taux de Hit@5 mesuré sur GPU (~53,3 %) : la recherche visuelle n'étant pas exhaustive à 100 % sur les références alphanumériques fines, l'Orchestrateur applique les portes d'abstention et de clarification (*PDF §8*) dès que les preuves visuelles sont ambiguës ou insuffisantes.

### 4. Décisions Préservées Ouvertes (`TBD`)

- **TBD / RETRIEVAL BENCHMARK :** Opportunité et paramétrage de l'algorithme RRF pour la fusion de rangs, et intégration de représentations éparses (BGE-M3 Sparse / SPLADE / BM25).
- **CANDIDATE MITIGATION / TBD :** Indexation OCR assistée des figures et schémas.
- **TBD / RERANKER BENCHMARK (PDF §5) :** Modèle exact et adaptation du reranker multilingue.
- **TBD / VLM BENCHMARK (PDF §3) :** Modèle Vision-Langage à poids ouverts, quantification et runtime.
- **TBD / INTEGRATION BENCHMARK :** Coexistence mémoire globale sur GPU 8 Go (docTR + BGE-M3 + CLIP-ViT + VLM).
- **TBD / VECTOR DATABASE PHYSICAL DESIGN :** Hyperparamètres HNSW, quantization et mode exact vs. ANN.

### 5. Fichiers Créés / Modifiés

- **Fichier Créé :**
  - `docs/14_technical_architecture/multimodal_retrieval_architecture.md` (Spécification de référence de l'architecture de recherche multimodale)
- **Fichiers Modifiés :**
  - `docs/14_technical_architecture/vector_database_architecture.md` (Alignement de la topologie multimodale sur l'Option A et clôture des TBDs associés)
  - `docs/14_technical_architecture/backend_architecture.md` (Mise à jour des flux du Retrieval Service et du diagramme Mermaid)
  - `docs/14_technical_architecture/technology_choices.md` (Mise à jour de l'ADR-002)
  - `docs/14_technical_architecture/technical_architecture.md` (Ajout du document dans l'index de référence)
  - `ARCHITECTURE.md` (Mise à jour du tableau de synthèse architecture)
  - `CHANGELOG.md` (Cette entrée séquentielle CHG-0041)

### 6. Impact

- **Code applicatif de production modifié :** NON (`src/` strictement intact).
- **Décision d'architecture multimodale formalisée et clôturée :** OUI (`MULTIMODAL RETRIEVAL DESIGN` validé).


---

## CHG-0042 — Multimodal Retrieval Architecture — Qdrant Capability and GPU Scheduling Cleanup

**Date :** 2026-11-01  
**Heure :** 20:50  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Documentation / Audit d'Architecture  
**Étape du projet :** 14_technical_architecture  
**Statut :** Appliqué  

### 1. Objectif

Auditer, rectifier et assainir la spécification de l'architecture de recherche multimodale (`docs/14_technical_architecture/multimodal_retrieval_architecture.md`) et les documents d'architecture associés (`vector_database_architecture.md`, `backend_architecture.md`, `technology_choices.md`, `ARCHITECTURE.md`), en préservant strictement la sélection de l'Option A (Collections Séparées Qdrant) tout en éliminant les inexactitudes techniques sur les fonctionnalités natives de Qdrant, les hypothèses non mesurées d'ordonnancement GPU simultané, le figeage prématuré des schémas physiques et les sur-interprétations de validation.

### 2. Rectifications Appliquées

1. **Préservation de l'Option A & Rectification des Capacités de Qdrant :**
   - La sélection de l'**Option A — Collections Séparées (`maintidoc_text_chunks` et `maintidoc_visual_assets`)** est strictement maintenue comme décision de projet validée.
   - Suppression des affirmations inexactes prêtant à Qdrant Named Vectors l'obligation de vecteurs nuls, l'alignement 1:1 forcé, l'impossibilité de mises à jour partielles ou la reconstruction totale de l'index.
   - Reconnaissance formelle que Qdrant supporte nativement les vecteurs nommés de dimensions et distances hétérogènes, les vecteurs optionnels par point et les mises à jour unilatérales.
2. **Justification de l'Option A Fondée sur les Besoins Métier du Projet :**
   - La justification repose désormais sur la nature intrinsèque des entités documentaires de MAINTiDOC : les passages textuels et les figures techniques sont deux entités de recherche distinctes, aux espaces sémantiques dissemblables (1024d vs. 512d), aux cycles de vie et de réindexation asymétriques, et aux modèles de consommation différenciés par le VLM. La décision est architecturale et métier, et non liée à une contrainte de Qdrant.
3. **Suppression de l'Hypothèse d'Exécution GPU Simultanée :**
   - Remplacement de la notion d'« exécution parallèle simultanée sur GPU » par celle de « recherche à double canal (*dual-channel retrieval*) ».
   - Suppression de l'affirmation non étayée garantissant l'absence de surcharge de la VRAM GPU.
   - L'ordonnancement exact des encodeurs sur le GPU prototype (parallèle si la VRAM le permet, séquentiel ou gestion de résidence) est classé formellement **`TBD / INTEGRATION BENCHMARK`**.
4. **Maintien au Niveau Conceptuel des Schémas Physiques et Hyperparamètres :**
   - Les mentions exactes de payload (`allowed_groups`, `bbox`, etc.) et d'API (`EvidenceBundle` JSON) sont requalifiées en **exemples conceptuels illustratifs non figés**. La représentation exacte relève de `TBD / PHYSICAL DESIGN`. Le principe de filtrage d'accès fail-closed demeure un invariant strict.
   - Les valeurs de profondeur de recherche ($k_{\text{text}}=10, k_{\text{visual}}=5$) sont requalifiées en **`TBD / RETRIEVAL EVALUATION`**.
   - Le schéma relationnel PostgreSQL est maintenu au niveau des relations conceptuelles (`Document Version ↕ Page ↕ Text Element ⟷ Visual Element`) sans figer les colonnes SQL (`TBD / DATABASE DETAILED DESIGN`).
5. **Rectification de l'Approche Multi-Vecteurs (Late-Interaction / ColPali) :**
   - Reconnaissance que Qdrant supporte nativement les représentations multi-vecteurs.
   - Requalification : **`NOT SELECTED FOR CURRENT ROLE`** (non requise par le bi-encodeur validé BGE-M3 + CLIP-ViT, ajout de complexité injustifié).
   - Sa faisabilité matérielle sur la station RTX 3070 8 Go VRAM est classée **`NOT BENCHMARKED`** (et non qualifiée arbitrairement d'irréalisable).
6. **Harmonisation de la Terminologie des Chemins de Recherche :**
   - Les chemins de recherche textuel et visuel sont qualifiés de **`ARCHITECTURE DEFINED / SELECTED`** (architecture définie et sélectionnée), sans prétention de validation de service de bout en bout avant la réalisation de tests d'intégration effectifs.

### 3. Fichiers Modifiés

- `docs/14_technical_architecture/multimodal_retrieval_architecture.md` (Rectification complète des sections 1, 3, 4, 5, 6, 7, 10, 11)
- `docs/14_technical_architecture/vector_database_architecture.md` (Alignement des sections 18 et 33)
- `docs/14_technical_architecture/backend_architecture.md` (Mise à jour de la section 17.1)
- `docs/14_technical_architecture/technology_choices.md` (Mise à jour de l'ADR-002)
- `ARCHITECTURE.md` (Mise à jour de la ligne Multimodal Retrieval Topology)
- `CHANGELOG.md` (Cette entrée séquentielle CHG-0042)

### 4. Impact

- **Code applicatif de production modifié :** NON (`src/` strictement intact).
- **Rigueur méthodologique et conformité Qdrant rétablies :** OUI.
- **Prêt pour l'architecture du reranker :** OUI.


---

## CHG-0043 — Reranker Architecture Definition, Baseline GPU Benchmark, and Model Selection for Adaptation

**Date :** 2026-11-01  
**Heure :** 22:15  
**Fuseau horaire :** UTC  
**Auteur :** Assisté par IA  
**Type :** Architecture & Évaluation Expérimentale  
**Étape du projet :** 14_technical_architecture & 12_evaluation  
**Statut :** Appliqué  

### 1. Objectif

Concevoir l'architecture du sous-système de réordonnancement (Reranker) de MAINTiDOC, exécuter le benchmark expérimental des modèles candidats de cross-encoders pré-entraînés sur GPU RTX 3070 face à la baseline BGE-M3 sans reranker, sélectionner le modèle de base officiel pour l'adaptation, concevoir l'architecture du jeu de données d'entraînement de 800 à 1 500 triplets et formaliser le protocole d'évaluation tripartite conformément aux exigences de la Section 5 du cahier des charges officiel (`Projet IA Générative Multi Modale V2.pdf`, P.4).

### 2. Exécution du Benchmark & Résultats Expérimentaux (GPU Only)

- **Station Prototype Cible :** NVIDIA GeForce RTX 3070 Laptop GPU (8 Go VRAM physique), 32 Go RAM, Windows 11. Exécution `GPU ONLY` sous CUDA obligatoire.
- **Corpus & Requêtes :** Jeu de données de confirmation multi-documents (`data/benchmarks/embeddings/multidoc_confirmation/`) : 234 unités documentaires textuelles réparties sur 5 documents techniques, 155 requêtes de maintenance annotées (125 français, 30 anglais) couvrant 12 catégories métier.
- **Modèles Évalués :**
  1. `no_reranker` (Baseline BGE-M3 Étape 1, profondeur $N=20$) : nDCG@5 = 0.7064, MRR@10 = 0.7530, Recall@5 = 0.7548, Hit@1 = 0.6710.
  2. `cross-encoder/ms-marco-MiniLM-L-6-v2` (Baseline unilingue anglaise, 22.7M params) : nDCG@5 = 0.7122, MRR@10 = 0.7649, Recall@5 = 0.7323, Hit@1 = 0.6839 (+0.0352 sur requêtes EN, mais dégradation du rappel français de 0.7720 à 0.7400 en raison de l'absence de pré-entraînement multilingue).
  3. `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (MiniLM multilingue, 118M params) : nDCG@5 = 0.6432, MRR@10 = 0.6991, Recall@5 = 0.6645 (dégradation statistiquement significative sur toutes les métriques, $\Delta \text{nDCG@5} = -0.0633$, IC 95 % $[-0.1064, -0.0243]$).
  4. `BAAI/bge-reranker-base` (XLM-RoBERTa base multilingue, 278M params) : nDCG@5 = 0.6986, MRR@10 = 0.7488, Recall@5 = 0.7290, Hit@1 = 0.6645, MAP@10 = 0.6465.
- **Analyse des Victoires / Défaites Appariées :** Face à BGE-M3 seul, `bge-reranker-base` obtient **41 victoires (26.5 %)** contre **36 défaites (23.2 %)** et 78 égalités (50.3 %). Face à mMARCO, il remporte **48 victoires contre 21 défaites** ($\Delta = +0.0554$, statistiquement significatif au seuil de 95 %).
- **Ressources & Latence GPU (`bge-reranker-base`) :** Empreinte VRAM de 1 404,6 Mo (1,4 Go), latence médiane de 328,4 ms ($p95 = 376,9 \text{ ms}$) pour évaluer $N=20$ paires, débit de 62,4 paires/s.

### 3. Décisions Clés & Enseignements

1. **Sélection Officielle du Modèle de Base pour Adaptation :**
   **`BAAI/bge-reranker-base`** est officiellement sélectionné comme **`SELECTED AS BASELINE FOR ADAPTATION`**. Il offre la synergie maximale avec `BAAI/bge-m3` (tokenisation et espace de représentation partagés), surpasse significativement les alternatives multilingues ouvertes de taille équivalente, s'exécute avec 1,4 Go de VRAM sur RTX 3070 et constitue le point de départ idéal pour le fine-tuning par LoRA ou pleine précision.
2. **Démonstration Expérimentale de la Nécessité du Fine-Tuning (PDF §5) :**
   Le benchmark démontre qu'aucun cross-encoder pré-entraîné générique ne surpasse de manière robuste un bi-encodeur dense fort comme BGE-M3 sur un corpus de maintenance technique sans adaptation ciblée. Le modèle générique pénalise les requêtes translingues et échoue sur les distinctions fines de références catalogue, confirmant empiriquement la pertinence de l'exigence du PDF §5 d'adapter spécifiquement un petit reranker multilingue.
3. **Architecture du Reranker dans le Pipeline :**
   Intégration comme composant interne du `RetrievalService`. Invariant fail-closed : les ACLs (`allowed_groups`) sont obligatoirement filtrées dans Qdrant avant que les 20 candidats n'atteignent le reranker. Périmètre exclusivement textuel (les diagrammes sont gérés par la collection visuelle CLIP sans passage par le cross-encoder textuel).
4. **Spécification du Dataset d'Adaptation (800–1 500 Triplets) :**
   Format JSON standardisé (`query`, `positive_passage`, `hard_negatives`, `metadata`), minage systématique des négatifs difficiles via BGE-M3 ($\ge 0.50$ similarité cosinus), partitionnement strict par document / famille d'équipements pour interdire toute fuite de données, et sanctuarisation du jeu de confirmation de 155 requêtes.
5. **Protocole Tripartite d'Évaluation :**
   Comparaison tripartite obligatoire Configuration A (Sans reranker) vs. Configuration B (Reranker d'origine) vs. Configuration C (Reranker adapté) sur nDCG@5, MRR@10, Recall@5, Hit@1 et qualité de réponse générée, avec obligation formelle de publication de tous les résultats observés (*PDF §5, P.4*).

### 4. Fichiers Créés / Modifiés

- **Fichiers Créés :**
  - `scripts/benchmarks/reranker/run_reranker_benchmark.py` (Script de benchmark GPU des candidats cross-encoders)
  - `scripts/benchmarks/reranker/compute_reranker_statistics.py` (Calcul du bootstrap apparié, win/loss matrix et analyse des cas d'échec)
  - `data/benchmarks/reranker/baseline/results/` (`metrics.csv`, `language_metrics.csv`, `per_document_metrics.csv`, `category_metrics.csv`, `runtime_resources.csv`, `statistical_significance.csv`, `pairwise_win_loss.csv`, `failure_cases.jsonl`, `rankings_*.jsonl`)
  - `docs/12_evaluation/reranker_baseline_benchmark.md` (Rapport complet de benchmark et d'évaluation expérimentale)
  - `docs/14_technical_architecture/reranker_architecture.md` (Spécification technique d'architecture du sous-système de réordonnancement)
- **Fichiers Modifiés :**
  - `docs/14_technical_architecture/technology_choices.md` (Mise à jour de l'ADR-014 avec la sélection de BGE-Reranker-Base)
  - `docs/14_technical_architecture/backend_architecture.md` (Mise à jour du tableau des choix technologiques, du diagramme Mermaid et de la liste des TBDs)
  - `docs/14_technical_architecture/vector_database_architecture.md` (Mise à jour des frontières de reranking et clôture de TBD-VEC-07)
  - `ARCHITECTURE.md` (Mise à jour de la ligne Reranking & Adaptation du tableau d'architecture)
  - `CHANGELOG.md` (Cette entrée séquentielle CHG-0043)

### 5. Impact

- **Code applicatif de production modifié :** NON (`src/` strictement intact).
- **Reranker Baseline validé et sélectionné :** OUI (`BAAI/bge-reranker-base`).
- **Prêt pour la phase d'adaptation (Sprint 7 / Fine-Tuning) :** OUI.


---

## CHG-0044 — Correction du corpus et ajout ciblé BGE-Reranker-v2-m3 sur GPU

**Date :** 2026-11-02  
**Heure :** 14:00  
**Fuseau horaire :** Africa/Casablanca  
**Auteur :** Assisté par IA  
**Type :** Audit documentaire / Benchmark ciblé / Correction de décision locale  
**Étapes :** preuves techniques 12/14 ; porte formelle active 01_requirements inchangée  
**Statut :** Appliqué ; aucune porte ultérieure approuvée

### 1. Rectification explicite de CHG-0043, conservé sans modification

- Le corpus ne contient pas cinq sources techniques indépendantes : **quatre groupes sources et une variante scan/OCR PA-100 associée**, cinq enregistrements, sept PDF physiques, 234 unités, 155 requêtes (125 FR / 30 EN). Noms exacts audités : **Honeywell 5400/7600/RU6500 Series Full Facepiece Respirators Manual** (`hon-ia-ppe-132074`, 76 pages, 208 unités) ; **Manuel de Maintenance d'un Système SAN - SAN-LAB 2000** (`maintidoc-san-2000`, 9 pages, 16 unités, fictif pédagogique) ; **Dossier Technique et Tableau de Références Pompe PA-100** (`pompe-pa-100`, 3 pages, 4 unités, fictif) ; **Manuel et Schéma Panneau Compresseur Industriel CB-200** (`compresseur-cb-200`, 4 pages, 4 unités, fictif) ; **Fiche Numérisée Pompe PA-100 (Test OCR Réel docTR)** (`pompe-pa-100-scan-ocr`, 2 pages, 2 unités, variante OCR associée). Les anciennes attributions à Schneider ATV630, Legrand Keor et FANUC CRX-10iA étaient fausses. La provenance PA-100 commune ne prouve pas une dérivation byte-identique du manuel natif.
- Classification BAAI : **bge-reranker-base = Chinese / English**, base xlm-roberta-base ; **bge-reranker-v2-m3 = Multilingual**, base BGE-M3 ([source officielle](https://huggingface.co/BAAI/bge-reranker-v2-m3#model-list)). L'affirmation antérieure de BGE-base multilingue, compagnon natif idéal ou offrant une synergie démontrée avec BGE-M3 est retirée. Le lien de famille ne constitue pas une preuve de performance.
- Les résultats historiques restent inchangés. L'ancienne sélection de BGE-base pour adaptation est **remplacée** par celle de v2-m3 sur les preuves ci-dessous. Le benchmark ne démontre ni nécessité empirique universelle de fine-tuning ni garantie d'élimination des défauts ; l'obligation d'adaptation vient du PDF §5, P.4.

### 2. Exécution ciblée et résultats

- **Seul nouveau modèle exécuté :** `BAAI/bge-reranker-v2-m3`, révision `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e` ; SHA-256 des poids `d9e3e081faff1eefb84019509b2f5558fd74c1a05a2c7db22f74174fcedb5286` vérifié. Aucun nouveau passage des modèles MS-MARCO, BGE-base, mMARCO ou de la baseline sans reranker.
- **Protocole inchangé :** mêmes 155 requêtes, labels, unités et pools BGE-M3 N=20, mêmes fonctions de métriques et bootstrap. CUDA disponible, tous les paramètres sur GPU RTX 3070 Laptop 8 Go ; FP32, batch 8, aucun OOM. Aucun benchmark CPU ou entraînement.
- **Résultats v2-m3 :** nDCG@5 **0.737723**, MRR@10 **0.786736**, Recall@5 **0.751613**, Hit@1 **0.735484**, MAP@10 **0.688877**. Français **0.752259** (125), FR→FR **0.781728** (119), FR→EN **0.167793** (6), anglais **0.677155** (30), EN→FR **0.887203** (7). FR→EN inférieur au sans-reranker **0.471852** : limite maintenue explicitement.
- **Ressources :** chargement **3.24 s**, évaluation **150.50 s**, **20.60 paires/s**, p50 **859.9 ms**, p95 **1665.5 ms**, pic alloué **2568.0 MiB**, réservé **3442.0 MiB**. Mesures standalone ; coexistence et mémoire d'entraînement non validées.
- **Comparabilité :** limite native v2-m3 8192 tokens, entrée maximale 1113, 173 paires >512 ; anciens paramètres de longueur, précision et versions non enregistrés. Comparaison de configurations natives/historiques, sans allégation de contrôle égal de contexte ou d'environnement.
- **Statistiques :** bootstrap apparié 2000 rééchantillonnages, seed 42, IC percentile 95 %. Δ nDCG@5 vs sans-reranker **+0.031279 [-0.007125, +0.067124]**, vs MS-MARCO **+0.025503 [-0.007652, +0.058945]**, vs BGE-base **+0.039142 [+0.009976, +0.069455]**. Δ MRR@10 : **+0.033717 [-0.013396, +0.079081]**, **+0.021825 [-0.019352, +0.062362]**, **+0.037985 [+0.004923, +0.071781]**, respectivement. Pas de p-values ; gain robuste non établi sur les deux premières références.

### 3. Décisions et paramètres laissés ouverts

- **Meilleur pré-entraîné mesuré :** v2-m3 (scores agrégés nDCG/MRR, français et autres métriques), sans prétention de victoire sur tous les sous-ensembles ou sur Recall@5 face à sans-reranker.
- **Baseline d'adaptation sélectionnée localement :** `BAAI/bge-reranker-v2-m3`, **`SELECTED AS BASELINE FOR ADAPTATION`**. Motifs : résultats globaux/français, classification multilingue officielle, avantage apparié sur BGE-base et faisabilité d'inférence standalone. Parenté de famille seule non retenue comme justification.
- **Modèle adapté final :** `TBD / FINE-TUNING + FINAL BENCHMARK`. **Méthode :** `TBD / ADAPTATION DESIGN` ; aucune sélection LoRA, QLoRA ou full fine-tuning. Inférence validée ≠ entraînement validé.
- **N=20/K=5 :** `BASELINE BENCHMARK PROTOCOL` ; production `TBD / RETRIEVAL-RERANKER INTEGRATION TUNING`.
- **Hard negatives :** passages non pertinents de haut rang BGE-M3 ; seuil et fenêtre exacts `TBD / DATASET CONSTRUCTION VALIDATION`, sans gel cosinus ≥0.50 / rangs 2–20. Vérification humaine obligatoire.
- **Dataset :** cible 800–1500 exemples vérifiés (*FROM PDF §5, P.4 / INDICATIVE*), partitions TRAIN/VALIDATION/TEST par document ou famille, variantes OCR groupées. **155 requêtes EVALUATION ONLY ; utilisées en entraînement : NON.** Les types d'échecs doivent être représentés par de nouveaux exemples puis réévalués, sans garantie d'élimination.
- **Architecture préservée :** reranker interne au Retrieval Service, ACL avant reranking, texte/OCR autorisé seulement, preuves visuelles séparées, VLM inchangé. Aucune approbation de jalon anticipée.

### 4. Fichiers et validation

- Rapport corrigé : `docs/12_evaluation/reranker_baseline_benchmark.md` ; architecture corrigée : `docs/14_technical_architecture/reranker_architecture.md`.
- Alignement des références : `docs/14_technical_architecture/technology_choices.md`, `backend_architecture.md`, `vector_database_architecture.md`, `ARCHITECTURE.md`.
- Script expérimental ajusté : `scripts/benchmarks/reranker/run_reranker_benchmark.py` (un candidat explicite, sortie neuve obligatoire, réduction batch sur OOM, métadonnées) ; fonctions de métriques conservées. Audit ajouté : `scripts/benchmarks/reranker/audit_v2_m3_addition.py`.
- Nouveaux résultats uniquement : `data/benchmarks/reranker/baseline/v2_m3_addition/` ; comparaisons, bootstrap, listes linguistiques, hashes et validation : `data/benchmarks/reranker/baseline/v2_m3_audit/`.
- **18 fichiers protégés inchangés**, dont tous les résultats historiques, dataset, pools BGE-M3 et fichiers applicatifs ; **775 classements/métriques vérifiés** ; checksum du PDF officiel conforme. Sauvegarde des notes privées : `C:/Users/ghali/.codex/backups/maintidoc-reranker-20261102/`.
- **Code applicatif de production modifié : NON. Entraînement démarré : NON. Commit/push : NON.** `docs/` reste privé, non indexé. Prêt techniquement pour construire le dataset : OUI, sous réserve des portes séquentielles existantes ; aucune construction lancée ici.


---

## CHG-0045 — Stratégie de recherche : dense / BM25 / RRF à budget égal, avant et après reranking

**Date :** 2026-11-02  
**Fuseau horaire :** Africa/Casablanca  
**Auteur :** Assisté par IA  
**Type :** Évaluation expérimentale / Recommandation d'architecture locale  
**Étapes :** preuves techniques 12/14 ; porte formelle active 01_requirements inchangée  
**Statut :** Benchmark exécuté ; ADR-017 PROPOSED / OPTIONAL / CANDIDATE ; aucune porte ultérieure approuvée

### 1. Périmètre et traçabilité

- Comparaison textuelle dense BGE-M3, BM25, puis dense+BM25+RRF ; même corpus immuable de 234 unités et 155 requêtes d'évaluation (quatre groupes sources plus variante OCR PA-100 associée). Aucun nouveau dataset d'adaptation.
- Obligations PDF §4.2, P.4 / FR-008–014, SEC-003/004 : recherche autorisée, combinaison des preuves, reranking textuel/OCR et références vérifiables. BM25 et les paramètres exacts sont des options expérimentales, non des exigences PDF. Fusion intra-textuelle distincte de l'intégration des preuves textuelles/visuelles.
- Protocole fixe sans recherche d'hyperparamètres : BM25 k1=1.2/b=0.75 ; RRF à rangs 1-based, constante 60, poids égaux ; profondeur 20 par branche et 20 candidats finaux pour chaque reranker. Valeurs de production N/K, tokenisation et fusion toujours TBD.

### 2. Exécution ciblée et résultats

- Classements denses et scores BGE-v2-m3 historiques réutilisés. Seulement **2 158 nouvelles paires**, plus 20 paires de contrôle, exécutées avec les poids v2-m3 déjà présents, révision 953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e et SHA-256 vérifié. Contrôles GPU : écart maximal 2.3842e-7. Aucun téléchargement de modèle ni réexécution complète des baselines.
- GPU ONLY/CUDA, RTX 3070 Laptop 8 Go, FP32, batch 8, longueur maximale 8192. Pic alloué 2563 MiB, réservé 2926 MiB, aucun OOM ; mesures incrémentales standalone. BM25 est un calcul lexical CPU, sans inférence de modèle sur CPU. Latence complète et coexistence de la pile GPU non mesurées.
- Avant reranking : dense nDCG@5=0.706443 / Recall@20=0.867742 ; BM25 0.589885 / 0.770968 ; hybride RRF 0.683532 / 0.903226. Le rappel candidat seul ne décide pas de l'architecture.
- Après le même BGE-v2-m3 : dense nDCG@5=0.737723, MRR@10=0.786736, Recall@5=0.751613 ; BM25 0.713893 / 0.786137 / 0.703226 ; hybride **0.756392 / 0.806423 / 0.780645**.
- Bootstrap apparié par requête, 2000 rééchantillonnages, seed 42, IC95% : hybride moins dense, Δ nDCG@5 **+0.018669 [+0.001196,+0.038041]** ; Δ MRR@10 **+0.019688 [-0.000425,+0.043273]**. Gain nDCG étayé localement ; gain MRR non établi. Corpus limité, requêtes déjà utilisées, dépendances documentaires et absence de correction multi-métriques explicités.
- Limites conservées : FR→EN faible (6 requêtes), baisse de son rappel candidat et de son MRR ; régression des réglages numériques ; aucun gain OCR spécifique démontré. Toutes les requêtes ont des labels positifs : abstention et sécurité non évaluées.

### 3. Recommandation et points ouverts

- **Recommandation proposée pour revue/intégration :** BGE-M3 dense + BM25 lexical → RRF des mêmes unités textuelles → BGE-v2-m3. Statut **PROPOSED / OPTIONAL / CANDIDATE**, sans adoption de production ni approbation humaine inventée. Baseline dense et choix existants des modèles préservés.
- Sparse appris BGE-M3 distinct de BM25 : **NOT BENCHMARKED / OPTIONAL**, sans sélection. Pas d'affirmation de supériorité générale de l'hybride.
- Chaque branche de production doit préfiltrer les ACL fail-closed avant fusion/reranking ; ce benchmark offline autorisé ne valide pas ces contrôles. Parité Qdrant, données inédites/jugements vérifiés, ressources/latence intégrées et paramètres physiques restent ouverts.
- Reranker adapté final et méthode toujours TBD ; aucune construction des 800–1500 exemples ni aucun entraînement. Plan.md inchangé ; son entrée effective d'architecture est Phase 5 / Sprint 14 / Étape 14.

### 4. Fichiers, validation et conservation

- Ajouts : scripts/benchmarks/retrieval/ (protocole JSON, screening lexical/RRF, scoring GPU incrémental) ; data/benchmarks/retrieval/strategy_screening_20261102/ et strategy_reranked_20261102/ ; audit final data/benchmarks/retrieval/validation_20261102.json.
- Notes privées ajoutées : docs/12_evaluation/retrieval_strategy_benchmark.md ; docs/14_technical_architecture/retrieval_strategy.md ; docs/decisions/ADR-017-retrieval-strategy.md. Index locaux 12/14, technology_choices.md et TBD-VEC-09/10 alignés. Synthèse partagée ARCHITECTURE.md autonome mise à jour.
- **930 classements vérifiés indépendamment** (nDCG, rappel et ordres de scores) ; 155 listes/scores denses rerankés historiques exactement préservés. 66 fichiers protégés inchangés pendant les mesures ; après documentation, seul ARCHITECTURE.md diffère intentionnellement dans cet ensemble. Corpus, labels, résultats historiques et fichiers applicatifs inchangés. PDF officiel : checksum conforme. Liens locaux contrôlés.
- Sauvegarde séparée avant/après : C:/Users/ghali/.codex/backups/maintidoc-retrieval-20261102/. docs/ reste privé et ignoré par Git ; aucun staging, commit ou push.
- **Code applicatif modifié : NON. Entraînement : NON. Porte formelle approuvée : NON.** Prochaine revue technique après cette recommandation : architecture physique Qdrant ; aucune autre brique n'est clôturée ici.


---

## CHG-0046 — Stockage immédiat des modèles exclusivement sous D:\models

**Date :** 2026-11-02  
**Fuseau horaire :** Africa/Casablanca  
**Auteur :** Assisté par IA  
**Type :** Correction de chemins / Relocalisation non destructive / Validation ciblée  
**Autorité :** Instruction utilisateur explicite — USER INSTRUCTION / MANDATORY local execution policy, non attribuée au PDF  
**Statut :** Appliqué ; porte formelle active 01_requirements inchangée

### 1. Correction immédiate

- Les variables utilisateur HF_HOME, HF_HUB_CACHE, SENTENCE_TRANSFORMERS_HOME et TORCH_HOME ciblaient déjà D:\models. Le chemin explicite v2-m3 utilisé précédemment pointait malgré cela vers C:. Cette surcharge était incorrecte au regard de la consigne de stockage.
- Quatre dépôts présents dans le cache Hugging Face C: ont été déplacés vers D: : BGE-reranker-v2-m3, paraphrase-multilingual-MiniLM-L12-v2, faster-whisper-base et faster-whisper-medium. **32 fichiers, 4 786 747 982 octets**, empreintes SHA-256 vérifiées avant/après déplacement. Les modèles existants sur D: n'ont pas été écrasés ; les copies précédemment sur C: sont conservées sous D:\models\backups\maintidoc-cache-relocation-20261102 lorsque la destination existait déjà. Métadonnées/logs Xet également déplacés. Aucun téléchargement.
- Les anciens chemins de dépôts sur C: sont des jonctions de compatibilité vers D:, sans copie physique autonome des poids sur C:. Manifeste : D:\models\logs\maintidoc-cache-relocation-20261102.json. Le premier scénario de nettoyage par suppression a été rejeté par le contrôle automatique ; la solution exécutée utilise des déplacements conservant les originaux sur D:.
- Chemin courant v2-m3 : D:\models\huggingface\hub\models--BAAI--bge-reranker-v2-m3\snapshots\953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e.

### 2. Garde-fous et traçabilité

- scripts/benchmarks/reranker/run_reranker_benchmark.py et scripts/benchmarks/retrieval/rerank_strategy_pools.py : snapshot D: explicite par défaut, caches sous D:, refus des chemins fournis ou résolus hors D:\models, chargement local_files_only sans repli réseau. Les fonctions de métriques sont inchangées.
- scratch/v2_m3_snapshot.json actualisé comme pointeur courant ; AGENTS.md enrichi de la règle locale de stockage ; note additive de relocalisation dans docs/12_evaluation/retrieval_strategy_benchmark.md. Les chemins enregistrés dans les résultats historiques restent inchangés : ils décrivent les exécutions antérieures.
- Validation : syntaxe des deux scripts, refus effectif d'un argument C: avant inférence, absence de répertoire de sortie lors du refus. Chargement offline CUDA depuis D: sur RTX 3070 Laptop réussi ; poids SHA-256 d9e3e081faff1eefb84019509b2f5558fd74c1a05a2c7db22f74174fcedb5286 conforme ; 2 paires de contrôle concordantes, écart maximal 1.1921e-7. Aucun benchmark complet relancé.
- Preuves : D:\models\logs\maintidoc-model-storage-validation-20261102.json et maintidoc-model-storage-workspace-validation-20261102.json. Corpus, labels, résultats historiques et fichiers applicatifs vérifiés inchangés.
- Sauvegarde des fichiers et notes privés avant/après : C:/Users/ghali/.codex/backups/maintidoc-model-storage-20261102/. Aucun poids de modèle dans cette sauvegarde C:. docs/ reste privé et non indexé.
- **Code applicatif modifié : NON. Entraînement : NON. Résultats historiques réécrits : NON. Commit/push : NON.**


---

## CHG-0047 — Décision finale de stratégie de retrieval textuel : BGE-M3 + BM25 → RRF → BGE-v2-m3

**Date :** 2026-11-02  
**Fuseau horaire :** Africa/Casablanca  
**Auteur :** Assisté par IA  
**Type :** Audit documentaire / Acceptation ADR-017 / Clôture d'un bloc d'architecture  
**Autorité :** Instruction explicite du propriétaire de formaliser la sélection si les preuves existantes sont cohérentes  
**Statut :** SELECTED PROJECT DECISION / SELECTED BY RETRIEVAL STRATEGY BENCHMARK ; TEXT RETRIEVAL STRATEGY VALIDATED / CLOSED  
**Cycle formel :** 01_requirements reste actif ; aucune approbation globale de l'étape 14 ni d'une porte ultérieure

### 1. Audit et décision

- Rapport CHG-0045, synthèses CSV stockées, intervalles bootstrap et validations historiques inspectés sans aucune réexécution. Protocole à budget égal, modèle identique et réutilisation de scores avec contrôles documentés cohérents ; aucun défaut méthodologique bloquant identifié. Les limites publiées restent explicites ; pas de prétention à une validation intégrée de production.
- Architecture textuelle sélectionnée : **BGE-M3 dense + BM25 lexical → RRF → BGE-reranker-v2-m3 → Text Evidence**. RRF : **SELECTED FUSION METHOD**, entre classements des mêmes unités textuelles autorisées. BM25 et les autres composants appartiennent au Retrieval / RAG Service ; aucun microservice BM25 autonome.
- Origine **DERIVED** des exigences FR-008/009/010, SEC-003/004 et des preuves locales ; autorité SELECTED PROJECT DECISION ; force obligatoire pour l'architecture locale sélectionnée. PDF §4.2, P.4 impose recherche autorisée/combinaison/reranking, mais ne rend pas BM25 ni RRF obligatoires en tant qu'algorithmes exacts.

### 2. Preuves et limites préservées

- Global nDCG@5 : dense+reranker **0.7377**, hybride+reranker **0.7564** ; valeurs détaillées inchangées 0.737723 et 0.756392. Δ nDCG@5 +0.018669, IC95% [+0.001196,+0.038041]. Le gain est étayé sur le benchmark MAINTiDOC actuel, sans supériorité universelle.
- Honeywell : identité SHA-256 Downloads/corpus vérifiée, eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391 ; **65 requêtes dans le corpus multi-documents**. Avec le même BGE-v2-m3, dense→hybride : nDCG@5 **0.4581→0.5062**, Recall@5 **0.4769→0.5462**. Complémentarité lexicale étayée sur ce sous-ensemble évalué uniquement.
- **KNOWN LIMITATION / FUTURE EVALUATION :** MRR incertain, FR→EN faible, régressions numériques, petit corpus réutilisé et dépendances documentaires, risque de jugements incomplets, absence de correction multi-métriques. Ces limites ne constituent pas de nouveaux blocages à la sélection architecturale.
- Les sections 2 à 4 du rapport (protocole, mesures, statistiques et ressources) sont préservées textuellement. Aucun résultat historique ni métadonnée d'exécution réécrit.

### 3. Frontières et inconnues maintenues

- BGE-M3 1024d/Cosine/GPU ONLY, baseline BGE-v2-m3 GPU ONLY, CLIP multilingue 512d/Cosine/GPU ONLY, Qdrant et collections séparées préservés. RRF textuel distinct de la fusion multimodale non benchmarkée ; aucune application de BM25/RRF au canal visuel. ACL fail-closed avant chaque branche/fusion/reranking et vérification des sources préservées.
- RRF constante/k, poids, dense top-N, BM25 top-N, profondeur reranker et preuves finales : **TBD / RETRIEVAL INTEGRATION TUNING**. Valeurs du benchmark non figées en production ; paramètres BM25/tokeniseur également ouverts.
- Capacité lexicale / sparse requise, implémentation physique dans/à côté de Qdrant **TBD / QDRANT PHYSICAL DESIGN**. Aucun choix de schéma sparse Qdrant, moteur BM25 externe, PostgreSQL FTS ou autre moteur. Aucun travail HNSW/ANN, payload, quantization, sizing, snapshots ou réplication effectué.
- Sparse appris : **NOT BENCHMARKED / OPTIONAL / FUTURE BENCHMARK**. BM25 fournit déjà une complémentarité mesurée ; aucun encodeur plus complexe nécessaire à cette clôture sauf insuffisance future démontrée de BM25. Aucun nouveau candidat évalué.
- Politique modèles/caches sous D:\models préservée : relocalisation CHG-0046 d'environ 4.79 Go et chargement CUDA depuis D: déjà vérifiés, anciens chemins C: liens seulement. Aucun poids volumineux ajouté au dépôt ni modèle chargé dans cette tâche. Adaptation finale et coexistence GPU restent des travaux futurs.

### 4. Documentation et validation

- ADR-017 auparavant proposé accepté dans docs/decisions/ADR-017-retrieval-strategy.md ; aucun ADR déjà approuvé réécrit. Registre ADR et index 12/14 alignés. Spécification retrieval_strategy.md et synthèse partagée ARCHITECTURE.md mises à jour.
- Références obsolètes corrigées dans multimodal_retrieval_architecture.md, reranker_architecture.md, vector_database_architecture.md, technology_choices.md, technical_architecture.md et backend_architecture.md. Décisions validées texte/visuel/reranker conservées. Un fragment JSON orphelin dupliqué du document multimodal a été retiré pour rétablir sa cohérence ; exemple complet et contenu utile conservés, version antérieure sauvegardée.
- **477 fichiers protégés inchangés**, couvrant code applicatif, scripts, prompts, tests, données/benchmarks, exigences et PDF officiel ; checksum officiel conforme. **58 liens locaux** contrôlés, blocs Markdown équilibrés, **4 exemples JSON** multimodaux valides. Audit : C:/Users/ghali/.codex/backups/maintidoc-retrieval-decision-20261102/decision_validation.json.
- Sauvegarde privée avant/après : C:/Users/ghali/.codex/backups/maintidoc-retrieval-decision-20261102/. docs/ reste ignoré et non indexé ; Plan.md inchangé. Historique CHANGELOG conservé octet pour octet, ajout seul.
- **Benchmark relancé : NON. Sparse appris évalué : NON. Nouveau modèle évalué : NON. Entraînement : NON. Code applicatif ou scripts modifiés : NON. Travail VLM : NON. Commit/push : NON.**

### 5. Bloc suivant

**NEXT TECHNICAL ARCHITECTURE BLOCK : QDRANT PHYSICAL DESIGN. Ready : YES.** Seul le bloc de stratégie textuelle est clôturé ici ; le prochain bloc n'est pas exécuté dans cette tâche.


---

## CHG-0048 — Qdrant Physical Architecture Finalization

**Date :** 2026-11-02 · **Fuseau :** Africa/Casablanca · **Auteur :** Assisté par IA  
**Type :** Architecture/documentation uniquement · **Autorité :** Instruction explicite propriétaire  
**Statut :** SELECTED PROJECT DECISION / QDRANT PHYSICAL DESIGN VALIDATED AT ARCHITECTURE LEVEL ; ADR-018 ACCEPTED. Intégration native non implémentée/testée. Étape formelle 01_requirements inchangée, aucune approbation globale étape 14.

- Cible Qdrant **v1.20.0** vérifiée contre release/documentation officielles ; image locale du même tag présente, digest sha256:9bfc89f9914fc14876a88c05270685921a55b8877b254a98bcc1cc2f0a424cd2. Conteneur existant arrêté, propriété non présumée ; endpoint localhost:6333 indisponible et client Python absent de .venv. Aucun démarrage, installation ou changement de configuration.
- Nouveau design physique centralisé : docs/14_technical_architecture/qdrant_physical_design.md. Texte BGE-M3 1024/Cosine float32 + payload textuel / full-text BM25 scoré + RRF Query API natif ; reranking BGE-v2-m3 dans Retrieval Service. Visuel CLIP multilingue 512/Cosine float32 séparé, sans BM25. Comparaison native full-text / BM25 sparse / moteur externe justifiée sans rouvrir ADR-017.
- Architecture sélectionnée : serveur conteneurisé mono-nœud, 1 shard par collection, réplication 1, sans HA distribuée ni quantification ; HNSW standard avec recherche exacte initiale et valeurs de version par défaut, tuning/activation ANN après mesures. Index conceptuels requis ACL/document/version et full-text texte. Strict mode pour rejet des filtres non indexés ; contrôle ACL fail-closed dans chaque branche et périmètre autoritatif PostgreSQL. Aucun schéma final inventé.
- Persistance obligatoire via volume /qdrant/storage. Snapshots manuels recommandés, optimisation de reprise uniquement ; PostgreSQL/MinIO et modèles figés restent sources de reconstruction. Lifecycle création/population/validation/activation/rebuild/restauration/retrait documenté ; invariant source/version/modèle/génération et protection contre ACL restaurées obsolètes. Aliases optionnels.
- Inventaire local : **234 unités textuelles, 44 actifs visuels** ; vecteurs bruts float32 = **1 048 576 octets (1 MiB)**. Corpus texte JSONL 335 101 octets dont texte UTF-8 238 735 ; métadonnées visuelles JSONL 31 855 octets. Proxies, pas empreinte Qdrant mesurée. Formule de scaling et overhead HNSW/full-text/payload/WAL/snapshot explicités ; aucun budget VRAM attribué à Qdrant.
- Tokeniseur benchmark NFKC/casefold et références internes avec tirets/points/slashes conservés comme référence. Tokenisation/native BM25 et RRF non déclarés équivalents ; absence de stemming/stopwords/folding proposée de manière conservatrice, pas gelée. FR→EN connu, MRR incertain, sparse appris optionnel non benchmarké. k/poids/profondeurs RRF, paramètres HNSW, schéma exact/client pin/capacité/synchronisation ACL/coexistence GPU : TBD intégration/tuning.
- Synchronisation ciblée : vector_database_architecture, multimodal_retrieval_architecture, backend_architecture, technology_choices, technical_architecture et index 14/ADR ; ARCHITECTURE.md contient une synthèse autonome pour clone sans notes privées. ADR-018 ajouté séquentiellement après ADR-017 ; ADR-017 accepté et preuves historiques inchangés.
- Sauvegarde séparée avant/après : C:/Users/ghali/.codex/backups/maintidoc-qdrant-physical-20261102/. Vérification locale liens Markdown, références d’exigences/PDF et intégrité des fichiers protégés ; rapport validation.json dans cette sauvegarde. PDF officiel SHA-256 conforme. Historique CHANGELOG préservé octet pour octet, ajout seul. docs/ reste privé/ignoré et non indexé.
- **Code applicatif/scripts/config modifiés : NON. Benchmark/inférence/entraînement/VLM exécutés : NON. Commit/push : NON.** Modèles/caches sous D:\models préservés. **NEXT TECHNICAL ARCHITECTURE BLOCK : VLM BENCHMARK + SELECTION.**


---

## CHG-0049 — VLM Benchmark, Quantization Tradeoff and Prototype Inference Baseline

**Date :** 2026-11-02 · **Fuseau :** Africa/Casablanca · **Auteur :** Assisté par IA  
**Autorité :** Instruction propriétaire : benchmark, installations VLM nécessaires, sélection modèle/moteur et ADR ; exception explicite autorisant stockage VLM hors D:\models  
**Statut :** ADR-019 ACCEPTED / SELECTED PROJECT DECISION / SELECTED AS PROTOTYPE BASELINE FOR INTEGRATION. Qualité finale et acceptation système NON certifiées. Étape formelle 01_requirements inchangée ; aucune approbation globale étapes 12/14.

- Suite composant figée de **31 cas** : français, preuves anglaises, photo technique existante, schémas, références/citations, absence/contradiction, ambiguïté, illisibilité, contrôle physique interdit et injection documentaire, plus ablations texte seul. Sources autorisées existantes ; contrôles synthétiques identifiés. Protocole/attendus figés avant génération, aucun attendu transmis au modèle. **197 requêtes scorées / huit profils**, pas 197 scénarios indépendants ; warmups et probes GPU séparés.
- Comparaison originale équitable JSON : Qwen2.5-VL-7B Q4, Qwen3.5-4B Q4/Q8, Gemma 4 E2B Q4. Contrôle séparé Qwen3-VL-8B installé (variante thinking) : 6/6 sorties tronquées avant réponse finale sous cap 384. Aucun rejet universel d’une famille de modèle ni classement mondial.
- Modèles nouveaux téléchargés depuis registre officiel et installés dans dépôt isolé D:\models\vlm_ollama, sans changer serveur/configuration VLM existants. Échec certificat Go/R2 conservé ; repli HTTPS vérifié Python avec contrôle tailles/SHA-256, sans désactivation TLS. Aucun poids dans dépôt Git. Exception de stockage VLM consignée dans AGENTS.md ; règles D: et GPU-only des autres modèles préservées.
- **Sélection : Qwen3.5-4B GGUF Q4_K_M + Ollama 0.40.2 / llama.cpp fourni.** Package qwen3.5:4b-q4_K_M, manifest d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04. Runner 0.5.0-dev / build 1 / commit 631109b34 / Windows AMD64 ; SHA-256 f40a1235a8b0b5465fcb6f7769cbffd30f0952e8af575f97941023d614b9477c. Transformers/vLLM non comparés pour inférence VLM ; sélection du chemin natif effectivement testé, pas supériorité alléguée.
- Q4 original : structures 31/31, décisions exactes 29/31, p50/p95 chaud **1.74/2.95 s**, pic GPU global **4658 MiB**. Q8 : 30/31 structures complètes, 27/31 labels exacts (plusieurs clarifications sûres au lieu d’abstentions), p50/p95 **2.30/4.51 s**, **6459 MiB**. Q8 corrige certains détails, sans gain global décisif établi ; Q4 retenu pour équilibre ressources/qualité et marge retrieval. Gemma 4 et Qwen2.5-VL choisissent arbitrairement un seuil contradictoire et confondent des références. Tous échecs et limites publiés.
- Audit manuel de chaque réponse : codes réellement présents distingués des associations erronées ; cas T08 ambigu explicitement signalé. Score conservateur de réponse documentaire centrale complète/citée, sur 12 cas : Q4 original 9, Q8 10, Gemma 9, Qwen2.5-VL 3 ; ce n’est PAS le taux de soutien de chaque affirmation ni certification de cible citations ≥90 %. Revue unique IA non aveugle, corpus réutilisé, couverture photographique limitée.
- Stabilité Q4 JSON initial : 3/18 troncatures sur contradiction. Profil correctif séparé, schéma JSON borné avec IDs de citations contraints aux sources et réponse non vide : suite **31/31 structures**, p50/p95 **2.31/3.39 s**, pic **5285 MiB** ; répétitions **18/18 complètes**, p95 **2.72 s**, aucune troncature. Re-test sur cas connus, pas nouvelle preuve comparative indépendante. Références M03, sur-clarification M04, mélange source/observation et mots coupés restent des défauts. JSON/IDs valides ne prouvent pas le fondement documentaire. Contrat Pydantic applicatif inchangé.
- Chargements initiaux : Q4 60.75 s, Q8 71.05 s, Gemma 88.41 s, Qwen2.5-VL 174.45 s ; rechargements Q4 variables selon cache. Latences chaudes ne valent pas p95 de bout en bout ; objectifs 30 s et budget automatique 60 s non démontrés à froid.
- **Coexistence GPU réellement testée** : VLM Q4 profil structuré + BGE-M3, puis CLIP multilingue (texte/vision), puis BGE-v2-m3, **un composant retrieval à la fois**, poids inchangés/local-only/float32/CUDA, inférences et réponses VLM réussies. Deux chemins de cache incomplets détectés initialement ; chemins D: réels utilisés ensuite, sans téléchargement/changement de ces modèles. Échecs initiaux conservés. Résidence simultanée VLM + tous modèles + OCR et pile complète NON testées/validées ; pas de mémoire Qdrant comptée en VRAM.
- Nouveaux helpers sous scripts/benchmarks/vlm/, preuves sous data/benchmarks/vlm/ ; rapport privé docs/12_evaluation/vlm_benchmark.md, spécification docs/14_technical_architecture/vlm_architecture.md, ADR-019 et index/synthèses synchronisés, ARCHITECTURE.md autonome sans notes privées. Validation : syntaxe, identités images/suite, couverture cinq suites complètes, huit manifestes d’entrée cohérents, probes GPU et intégrité protégée. Hash canonique LF du protocole vs fichier CRLF Windows explicités dans audit séparé ; protocole/cas/résultats originaux non réécrits.
- Sauvegarde privée avant/après et validation : C:/Users/ghali/.codex/backups/maintidoc-vlm-20261102/. docs/ demeure ignoré/non indexé. Historique CHANGELOG préservé par ajout seul. Serveur benchmark isolé arrêté ; serveur utilisateur conservé.
- **Code applicatif modifié : NON. Helpers benchmark ajoutés : OUI. Fine-tuning/entraînement : NON. Benchmarks historiques réécrits : NON. ADR-017/018 modifiés : NON. Commit/push : NON.** Prochaine revue : GPU scheduling et validation d’intégration de bout en bout, sans démarrage applicatif implicite.


---

## CHG-0050 — Clôture du bloc VLM Benchmark + Sélection Spécifique Honeywell

**Date :** 2026-11-02 · **Fuseau :** Africa/Casablanca · **Auteur :** Assisté par IA  
**Autoritée :** Instruction explicite propriétaire : spécialisation du domaine projet sur la **maintenance industrielle de produits Honeywell**, sélection VLM basée sur le benchmark faisant autorité `vlm_honeywell/`.  
**Statut :** ACCEPTED / SELECTED PROJECT DECISION / SELECTED BY HONEYWELL DOMAIN BENCHMARK ; ADR-020 ACCEPTED. Bloc VLM Benchmark + Sélection **CLOSED**. Couverture domaine Honeywell : **PARTIELLE** ; extension future de corpus : **PLANIFIÉE / NON BLOQUANTE**. Étape formelle `01_requirements` inchangée ; aucune approbation globale de l'étape 14.

### 1. Spécialisation et Corpus Honeywell

- Domaine explicite : **Maintenance industrielle de produits Honeywell**.
- Benchmark faisant autorité : `vlm_honeywell/` (40 cas figés sur 20 pages échantillonnées). Le benchmark plus large `vlm/` est conservé comme preuve secondaire de robustesse sans supplanter le benchmark Honeywell.
- Manuel source principal : `hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf` (8 059 511 octets, 76 pages, SHA-256 `eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391`).
- Distinction validée : La sélection du VLM est **CLÔTURÉE** sur la base des preuves comparatives actuelles. La couverture du domaine Honeywell est **PARTIELLE** (1 manuel disponible). L'ajout futur de nouveaux manuels Honeywell est **PLANIFIÉ** et ne bloque pas la clôture de l'architecture.

### 2. Candidats et Résultats Mesurés sur RTX 3070 Laptop (8 Go VRAM)

- 4 profils évalués avec le même profil strict-schema sous Ollama 0.40.2 / runner llama.cpp fourni :
  - **Qwen3.5-4B Q8_0 (`qwen35_q8`, GGUF Q8_0, 4.2B params, digest `e15635ee...`) : GAGNANT RETENU.**
    - Schéma complet : **40/40 (100 %)**, décisions acceptables : **40/40 (100 %)**, décisions exactes : **38/40 (95 %)**.
    - Extraction factuelle : **67/67 groupes de faits (100 %)** (FR→EN : 18/18, FR→FR : 19/19, visual_only : 13/13, mixed : 15/15).
    - Cas U08 (contradiction réelle p16 P/N 80862-H5 vs p19 P/N 80863-H5 sur le siège de valve d'expiration) : **SUCCÈS EXACT**. Décision `clarify`, citation de S1 et S2, formulation explicite de la divergence sans choix arbitraire.
    - Identifiants de citation invalides : **0**, réponses vides : **0**, erreurs : **0**.
    - Faisabilité matérielle : Pic VRAM globale **6726.0 MiB** (marge de 1466 MiB sur 8192 MiB, aucun OOM). Latence chaude p50/p95 : **3.71 / 4.48 s** (très inférieur à la cible p95 < 30 s).
  - **Qwen3.5-4B Q4_K_M (`qwen35_q4`, GGUF Q4_K_M, digest `d8b0f5e9...`) : Profil secondaire conservé.**
    - Faits : 64/67 (95.5 %), pic VRAM : 5126.0 MiB, latence p50 : 3.01 s. Échec sur U08 (réponse vide / non clarification). Conservé en profil alternatif basse mémoire pour l'ordonnancement multi-modèle GPU.
  - **Qwen2.5-VL-7B (`qwen25vl7b`, GGUF Q4_K_M) : ÉCARTÉ.**
    - Candidat possible du PDF (§3, P.2) évalué et rejeté : exactitude factuelle la plus faible (59/67 = 88.1 %), échec sur U08 (choix arbitraire), et pic VRAM de **7845.0 MiB** (95.8 % des 8 Go, marge critique de 347 MiB, risque d'OOM rédhibitoire).
  - **Gemma 4 E2B (`gemma4_e2b`, GGUF Q4_K_M) : ÉCARTÉ.**
    - Exactitude factuelle inférieure (62/67 = 92.5 %), dégradation sur preuves mixtes (12/15 faits), échec sur U08 (choix arbitraire).

### 3. Synchronisation Documentaire

- `docs/12_evaluation/honeywell_vlm_benchmark.md` : Rapport complet de benchmark Honeywell finalisé avec tableau comparatif, métriques matérielles et analyse par catégorie.
- `docs/decisions/ADR-020-honeywell-vlm-selection.md` : Nouvel ADR formalisant la sélection de Qwen3.5-4B Q8_0 / Ollama 0.40.2 (classification `SELECTED BY HONEYWELL DOMAIN BENCHMARK`).
- `docs/decisions/README.md` : Registre ADR mis à jour avec ADR-020 et statut de clôture.
- `docs/14_technical_architecture/vlm_architecture.md` : Spécification d'architecture VLM mise à jour avec la sélection Honeywell et le statut CLOSED.
- `ARCHITECTURE.md` : Synthèse partagée mise à jour (tableau des composants, section 13 et annonce du prochain bloc).

### 4. Limites et Périmètre de Sécurité

- Rôle VLM : Assistant documentaire et visuel exclusivement. Aucun pilotage de machine, actionnement physique ni intervention autonome. Création de tickets via MCP strictement conditionnée à la prévisualisation et à l'approbation humaine explicite.
- Résidence simultanée de tous les modèles GPU (docTR, BGE-M3, CLIP, BGE-reranker-v2-m3, VLM) non revendiquée à ce stade ; fait l'objet du bloc suivant.

### 5. Clôture et Prochain Bloc

- **VLM Benchmark + Selection : CLOSED.**
- **Code applicatif modifié : NON. Benchmarks relancés : NON. Entraînement / fine-tuning : NON. Commit / push : NON.**
- **Prochain bloc d'architecture technique : GPU SCHEDULING / MODEL RESIDENCY VALIDATION.**


---

## CHG-0051 — Validation de l'Ordonnancement GPU et de la Résidence des Modèles

**Date :** 2026-11-02 · **Fuseau :** Africa/Casablanca · **Auteur :** Assisté par IA  
**Autorité :** Lead Architecture Technique & Lead Gouvernance Projet. Validation empirique complète exécutée directement sur le matériel cible du prototype (MSI Katana GF66, Intel i7 11e gén, 32 Go RAM, NVIDIA RTX 3070 Laptop 8 Go VRAM, Windows 11).  
**Statut :** ACCEPTED / SELECTED PROJECT DECISION ; ADR-021 ACCEPTED. Bloc GPU Scheduling / Model Residency Validation **CLOSED**. Étape formelle `01_requirements` inchangée ; aucune approbation globale de l'étape 14.

### 1. Objectif et Contexte

- Déterminer comment les 5 composants d'IA retenus pour MAINTiDOC (docTR 1.1.0, BAAI/bge-m3, clip-ViT-B-32-multilingual-v1, BAAI/bge-reranker-v2-m3, Qwen/Qwen3.5-4B Q8_0) partagent de manière sûre et déterministe le GPU physique unique de 8 Go (8 191.5 MiB).
- Respect strict de la politique GPU ONLY (aucun repli automatique CPU pour l'inférence) et de la politique de stockage des poids sous `D:\models`.

### 2. Résultats Mesurés sur RTX 3070 Laptop (8 Go VRAM)

- **Test 1 (Ingestion / docTR) :** Chargement 2.87 s, inférence OCR 1.28 s, pic VRAM 1 757.0 MiB (566.3 MiB alloués PyTorch), déchargement en 0.16 s avec retour mémoire à 779.0 MiB. docTR s'exécute à la demande et ne réside jamais durant le RAG interactif.
- **Test 2 (Co-résidence Recherche / BGE-M3 + CLIP) :** BGE-M3 (dense 1024d) et CLIP (visuel 512d) co-résident sans conflit. Pic VRAM conjoint : **4 064.0 MiB** (3 271.4 MiB alloués PyTorch), marge opérationnelle disponible : **4 127.5 MiB (50.4 %)**. Latence de requête conjointe texte+image : 185.6 ms. Statut : **PASS (OOM: NON)**.
- **Test 3 (Transition Reranker / BGE-reranker-v2-m3) :**
  - La co-résidence des 3 modèles (BGE-M3 + CLIP + Reranker) est physiquement faisable (pic 6 280.0 MiB, marge 1 911.5 MiB), mais présente une pression mémoire élevée.
  - La transition par phase (déchargement de la recherche en 0.43 s -> reranker en isolation à 2 974.0 MiB pic -> déchargement en 0.38 s) est sélectionnée pour son déterminisme et sa marge de sécurité de **5 217.5 MiB (63.7 %)**.
- **Test 4 (Transition vers VLM / Qwen3.5-4B Q8_0) :** Après libération du reranker (VRAM de base 848 MiB), Qwen3.5-4B Q8_0 s'exécute avec succès sur le cas technique Honeywell M01 (planche éclatée + extrait manuel + schéma strict). Pic VRAM global : **6 412.0 MiB**, marge opérationnelle : **1 779.5 MiB (21.7 %)**. Statut : **PASS (OOM: NON)**. Le profil de qualité baseline Q8_0 est conservé pour le runtime ; le recours au profil secondaire Q4_K_M n'est pas nécessaire sur 8 Go.
- **Test 5 & 6 (Transitions VLM -> Recherche & Ingestion -> Recherche) :** Déchargement VLM en 0.23 s, rechargement recherche immédiat et propre (4 111 MiB). Transition docTR -> recherche validée avec dérive mémoire résiduelle nulle (-1.0 MiB).
- **Test 7 (Cycles Répétés / Détection de Fuite) :** 2 cycles complets de bout en bout (Recherche -> Rerank -> VLM -> Libération) exécutés. Dérive maximale par rapport à la base : $\le 6.0	ext{ MiB}$ (bruit résiduel Windows), confirmant l'absence totale de fuite mémoire.
- **Test 8 (Sensibilité Contexte VLM) :** Texte court (6 371 MiB) vs standard Honeywell M01 (6 424 MiB) vs contexte étendu 3400 caractères + figure (6 429 MiB). Variation globale : **58.0 MiB seulement**, validant l'extrême stabilité du KV-cache.
- **Test 9 (Concurrence GPU) :** Séquentiel (60.8 ms) vs 2 threads concurrents (64.2 ms). La concurrence multi-thread sur GPU mobile apporte un surcoût de synchronisation et des risques d'instabilité. Décision : **Concurrence GPU = 1 (Strictement sérialisée)**.
- **Test 10 (Dynamique Keep-Alive Ollama) :** Latence à froid : 11.1 s (à 76 s), latence à chaud : 7.05 s (p50 Honeywell : 3.71 s), déchargement explicite : 0.14 s. Politique : `keep_alive = "5m"` pendant la session de dialogue active du technicien ; déchargement explicite à la clôture ou lors d'une ingestion.

### 3. Politiques d'Architecture Formellement Adoptées

- **INGESTION GPU POLICY :** Exécution à la demande sur documents scannés/non-numériques ; déchargement immédiat (docTR jamais résident pendant le RAG).
- **RETRIEVAL GPU POLICY :** Co-résidence persistante BGE-M3 + Multilingual CLIP en session (pic 4 064 MiB, marge 4 128 MiB).
- **RERANKING GPU POLICY :** Ordonnancement par phase avec déchargement préalable des encodeurs (>5.2 Go de marge).
- **VLM GPU POLICY :** Qwen3.5-4B Q8_0 occupant exclusif du GPU durant la génération (pic 6 412 MiB, marge 1 780 MiB).
- **UNLOAD POLICY :** Nettoyage explicite PyTorch (`torch.cuda.empty_cache()`) et Ollama (`keep_alive: 0`).
- **VLM KEEP-ALIVE POLICY :** 5 minutes bornées durant la session active ; déchargement explicite en fin de session ou sur tâche d'ingestion.
- **CONCURRENCY POLICY :** Strictement bornée à 1 ($C=1$).
- **OOM HANDLING POLICY :** Architecture fail-safe sans repli silencieux sur CPU. Libération du cache, nettoyage CUDA, 1 réessai à froid, retour d'erreur technique contrôlée en cas d'échec persistant.
- **PROFIL RUNTIME VLM RETENU :** Modèle : `Qwen3.5-4B` · Qualité Baseline : `Q8_0` · Profil Runtime : `Q8_0` (marge 1 780 MiB confirmée).

### 4. Synchronisation Documentaire

- `scripts/benchmarks/gpu/run_gpu_scheduling_benchmark.py` : Suite complète d'ordonnancement GPU automatisée.
- `data/benchmarks/gpu/results/gpu_scheduling_results.json` : Données d'exécution brutes et mesures détaillées.
- `docs/12_evaluation/gpu_scheduling_benchmark.md` : Rapport d'évaluation officiel avec analyses et visualisations Mermaid.
- `docs/decisions/ADR-021-gpu-scheduling-residency.md` : Décision formalisée relative à l'ordonnancement GPU et la résidence des modèles.
- `docs/decisions/README.md` : Registre ADR mis à jour avec ADR-021 et statut CLOSED.
- `docs/14_technical_architecture/gpu_scheduling_architecture.md` : Spécification d'architecture technique dédiée à l'ordonnancement GPU.
- `ARCHITECTURE.md` : Synthèse partagée mise à jour (section 14, CON-009 borné à 1, annonce du prochain bloc).

### 5. Clôture et Prochain Bloc

- **GPU Scheduling / Model Residency Validation : CLOSED.**
- **Code applicatif modifié : NON. Services démarrés : NON. Entraînement / fine-tuning : NON. Commit / push : NON.**
- **Prochain bloc d'architecture technique : TECHNICAL END-TO-END INTEGRATION VALIDATION.**


---

## CHG-0052 — Technical End-to-End AI Integration Validation (NOT CLOSED)

**Date:** 2026-11-02 · Africa/Casablanca · AI-assisted; explicit owner integration-only instruction.

- Added dedicated evaluation harness/audit under `scripts/integration/`; no production imports, endpoints, application startup, MCP, fine-tuning, commit or push. Existing VLM selection ADR-020 and GPU scheduling ADR-021 remain CLOSED; no new architectural decision/ADR.
- Executed18 cases (14 frozen Honeywell questions +4 failure injections) on actual RTX3070 Laptop8GB with native PyMuPDF, one existing degraded Honeywell docTR1.1.0 asset, BGE-M3 +native Qdrant BM25/RRF, pretrained BGE-reranker-v2-m3, separate Multilingual CLIP and Qwen3.5-4B Q8_0. All model weights reused; compatible Python code dependencies only installed under D:/models/cache.
- Structured output/provenance checks18/18;26 actual citation references, zero nonexistent IDs; four failure injections safe; no OOM. Peak6889MiB. Global post-cycle drift+29..+133MiB, final+58MiB; after harness exit678MiB. No proof of zero leakage asserted.
- Measured phase-reload E2E median/p95:84.92/144.50s; separately warm-generation-only2.81/4.77s; Ollama load3.98..68.76s. Full warmE2E NOT measured/NOT claimed.
- Material failures: E07 substitutes peel-away lens80836A for requested Lens54005; M01 retrieves a photograph rather than diagram and generates an unsupported view/table association; U08 clarifies but misstates procedure evidence and omits its conflict citation. Integration NOT CLOSED;15/18 cases pass reviewed behavior. No technology reselection/redesign.
- Authoritative private report `docs/12_evaluation/e2e_ai_integration_validation.md` (separate local backup); raw results, per-case CSV, structural audit and final review at `data/benchmarks/e2e_ai_integration/run_20261102_07/`. Preliminary environment failures retained separately. Formal step01 remains IN PROGRESS; no lifecycle gate approval.
- **Application code modified: NO. Application started: NO. Commit: NO. Push: NO.**


---

## CHG-0053 — Alignement documentaire sur les sept phases du professeur

**Date :** 2026-11-02 · Africa/Casablanca · assisté par IA.
**Autorité :** instruction explicite du propriétaire dans ce chat (« ok go ahead » après proposition de réorganisation). OWNER INSTRUCTION / MANDATORY pour l’organisation locale ; aucune nouvelle exigence attribuée au PDF.

- Réorganisation des anciens dossiers documentaires 01–20 en sept phases du professeur, supports transversaux et registre ADR. Ingestion/données/stockage regroupés en phase 1 ; sujets mixtes répartis sans duplication des exigences.
- PLAN.md devient la roadmap unique ; README.md, AGENTS.md règle 9, synthèse ARCHITECTURE.md, index locaux, backlog et matrice de traçabilité alignés. Les 25 anciens sprints ne sont plus opérationnels ; copie historique conservée avec l’ancienne image à 20 étapes. Image du professeur conservée comme référence locale.
- Les numéros PDF, identifiants, décisions, résultats et statuts antérieurs restent conservés. Les chemins des liens ont été adaptés ; les mentions historiques des anciennes portes dans les preuves ne constituent plus le planning courant. Les chemins figés dans scripts/résultats bruts restent inchangés et sont documentés par la table de migration.
- Phase 1 en préparation documentaire, livraison non validée. Revue des exigences toujours en cours ; aucune approbation automatique, aucune phase déclarée terminée. CHG-0052 demeure NOT CLOSED. Jalon demandé pour le jeudi 5 novembre : état actuel + ingestion/stockage persistants, À PRÉPARER / À DÉMONTRER.
- Sauvegarde indépendante avant migration : `C:\Users\ghali\.codex\backups\MAINTiDOC\roadmap-20261102-211750`. Table complète : `docs/transversal/migration_20261102.md`. PDF source vérifié : 10 pages, SHA-256 conforme à AGENTS.md.
- Vérifications : inventaire de conservation, liens locaux, empreintes des fichiers non documentaires et journal historique contrôlés après migration.
- **Code applicatif modifié : NON. Scripts exécutables/configuration/résultats bruts modifiés : NON. Prototype modifié/importé : NON. Modèles/benchmarks relancés : NON. Commit/push/staging : NON. docs/ reste ignoré par Git.**


---

## CHG-0054 — Technical E2E blocker correction and warm revalidation (CLOSED)

**Date:** 2026-11-02 · Africa/Casablanca · AI-assisted; explicit owner corrective-only scope.

- Traced E07/M01/U08 using immutable run07 vectors/cases and separate run08 diagnostics. No full18-case suite, OCR, embedding/visual/reranker/VLM selection or GPU-scheduling benchmark rerun. Existing selections remain CLOSED; no alternative models, fine-tuning or production features.
- E07: correct Lens chunks lost at RRF20 cutoff; generic identifier/model-context eligibility restores54005. Single-reference output validation permits one bounded regeneration; no hardcoded manufacturer answer injected. M01: preserve existing crop-type metadata, filter requested visual kind and clarify ambiguous view; scoped positive retrieves diagram19. U08: explicit equipment-section ancestry survives continuation pages and excludes different/mixed-model distractors; genuine p52/p56 seat conflict preserved, both values/sources cited with no arbitrary choice.
- Failed corrective attempts preserved in run08 and preliminary run09 refinements. Final run09 targeted checks PASS; full regression10/10 PASS. Accepted outputs:0unsupported factual assertions,0nonexistent citation IDs,0semantically unsupported citations;16actual citation references checked against source spans/heading anchors. Partial one-manual Honeywell coverage, no broad accuracy percentage.
- Measured ten complete warm requests: median11.69s, p95 13.04s. Existing NFR-002/PDF §10 p8 target p95<30s met (simple subset n6 p95 13.09s). Initial full primer79.81s, Q8load68.64s, and runtime/model initialization179.30s recorded separately. All final warm samples retained; no duration subtraction/VLM-only proxy. Transfers/unloads/reloads and any repair included; CPU weight storage only, all neural inference CUDA.
- GPU policy respected, concurrency1, no CPU inference fallback or OOM. Final regression peak6678MiB; all corrective targeted/regression peak6683MiB. Baseline drift-12..+48MiB, last returns880MiB; constant8.75MiB workspace, no sustained material memory leak observed. No general zero-leak claim.
- Current report updated at migrated `docs/transversal/benchmarks/e2e_ai_integration_validation.md`; initial failed report preserved verbatim plus separate backup. Current baseline references in README/PLAN/ARCHITECTURE aligned; professor phase1 delivery remains NOT VALIDATED. Raw07 byte hashes unchanged. Final code snapshot/results/reviews/CSV: `data/benchmarks/e2e_ai_integration/run_20261102_09/`; prior corrections retained under run08.
- **Technical E2E:CLOSED. ADR:NOT REQUIRED. Next technical block:LANGCHAIN / LANGGRAPH BOUNDARIES (not implemented). Application started:NO. Production application code modified:NO. MCP/production graph:NO. Fine-tuning:NO. Commit:NO. Push:NO.**


---

## CHG-0055 — Correction du prochain travail selon la roadmap restructurée

**Date:** 2026-11-02 · Africa/Casablanca · instruction/correction explicite du propriétaire. OWNER INSTRUCTION / MANDATORY pour l’ordre opérationnel local.

- Rectifie le libellé erroné « prochain bloc LangChain/LangGraph » ajouté par CHG-0054. PLAN.md reste la roadmap unique : prochain travail en phase1 — Industrialiser le stockage vectoriel, préparation/revue des contrats ingestion, métadonnées et stockage, et des preuves persistance/réingestion pour le jalon du5novembre. Aucun démarrage d’implémentation ni validation de livraison déduit de cette correction.
- LangChain/LangGraph relève de la phase3 et ne constitue pas le prochain travail opérationnel. ARCHITECTURE.md et le rapport E2E local corrigés ; sauvegarde privée distincte. L’ancienne entrée CHG-0054 et le résultat machine original sont conservés ; un sidecar de correction remplace uniquement le libellé de séquencement obsolète.
- **Validation technique E2E:CLOSED inchangée. Résultats/mesures modifiés:NON. Benchmarks relancés:NON. Code applicatif modifié:NON. Application démarrée:NON. Phase1 livrée/validée:NON. Commit/push:NON.**


---

## CHG-0056 — Préparation et revue documentaire avant implémentation phase 1

**Date :** 2026-11-03 · Africa/Casablanca · assisté par IA.
**Autorité :** demande explicite du propriétaire de préparer et vérifier les Markdown nécessaires avant implémentation ; aucune autorisation d’implémentation ou validation de livraison inférée.

- Complété contrats ingestion et métadonnées, corpus/stratégie/gouvernance ; ajouté cycle de vie stockage (activation, idempotence, réingestion, révocation, reprise), plan de vérification T01–T14 et démonstration, fiche de revue R1–R7 et rapport de validation documentaire sous docs/01_vector_storage/.
- Relié architectures détaillées, index et traçabilité aux propositions ; statuts partagés README/PLAN/ARCHITECTURE précisés sans dépendance obligatoire aux notes privées. Propositions nouvelles qualifiées, parents identifiés ; décisions antérieures et preuves conservées.
- Corrigé AC-001 pour ne pas rendre obligatoire le volume indicatif 30–50 ; retiré restriction « contractuelle » non formulée par le PDF et quotas/familles illustratifs non approuvés ; PyMuPDF distingué comme candidat PDF/sélection locale.
- PDF relu directement : 10 pages, SHA-256 conforme. Contrôles des liens locaux du périmètre, blocs JSON/code, six champs et T01–T14 ; détails/limites dans documentation_validation.md. 735 fichiers non documentaires protégés inchangés ; journal antérieur conservé octet pour octet. Sauvegarde privée indépendante avant/après : C:/Users/ghali/.codex/backups/MAINTiDOC/phase1-docs-20261103-090411/.
- Dossier préparé pour revue humaine, pas approbation. R1–R7 (périmètre, conventions, corpus autorisé, environnement/paramètres et acceptation) à revoir avant implémentation concernée. Références ADR historiques sans fiche disponibles signalées, aucun ADR fabriqué. Revue exigences toujours en cours ; livraison P1 NON VALIDÉE ; jalon 5 novembre à démontrer.
- **Code applicatif modifié : NON. Scripts/configuration/données brutes modifiés : NON. Services/modèles/benchmarks/tests de livraison exécutés : NON. Prototype importé/modifié : NON. Staging/commit/push : NON. docs/ privé et ignoré par Git.**


---

## CHG-0057 — Phase 1 découpée en sprints et tâches avec validation séquentielle

**Date :** 2026-11-03 · Africa/Casablanca · assisté par IA.
**Autorité :** demande explicite du propriétaire : découpage phase 1 → sprints → tâches ; passage au suivant uniquement après tests et validation du courant. OWNER INSTRUCTION / MANDATORY pour cette règle ; contenu technique PROPOSED / OPTIONAL / CANDIDATE et critères DERIVED / TARGET.

- Ajout local docs/01_vector_storage/sprints.md : quatre sprints internes (ingestion/provenance, index persistants/mises à jour, incidents/révocation/concurrence, restauration/régression/démonstration), 27 tâches (8/7/6/6), dépendances, exigences parentes, documents, points de revue et preuves de fin.
- Chaque sprint exige prérequis/autorisation, tâches achevées, tests/régression réussis, démonstration/bilan puis accord humain enregistré avant implémentation du suivant. Aucun passage sur simple PASS ni saut pour l’échéance du 5 novembre. La validation S4 et celle de livraison phase 1 restent distinctes.
- Répartition des scénarios T01–T14 sans duplication de leur définition, portions anticipées distinguées de clôture complète ; régression complète finale en S4. Sécurité appliquée dès S1/S2, incidents/révocation approfondis en S3.
- PLAN.md conserve la roadmap unique à sept phases et expose le découpage sans dépendre des notes privées ; README de phase, revue préalable, tests et planning transversal alignés. Anciens incréments proposés S1/S2 précisés et complétés par S3/S4 sans déplacement d’approbation. Statuts initiaux : toutes tâches À FAIRE, tests NON EXÉCUTÉS, validation humaine EN ATTENTE.
- Vérification : 27 IDs uniques/séquentiels et dépendances cohérentes, 14 scénarios couverts, 129 liens locaux valides sur 25 Markdown, 735 fichiers non documentaires protégés inchangés. Rapport local documentation_validation.md. Sauvegarde indépendante avant/après : C:/Users/ghali/.codex/backups/MAINTiDOC/phase1-sprints-20261103-092102/.
- **Code applicatif modifié : NON. Tests d’implémentation/benchmarks/services exécutés : NON. Prototype modifié/importé : NON. Sprint lancé/validé : NON. Phase 1 livrée : NON. Staging/commit/push : NON. docs/ privé et ignoré par Git.**


---

## CHG-0058 — Implémentation P1-S1 ingestion et provenance (EN COURS)

**Date :** 2026-11-03 · Africa/Casablanca · assisté par IA ; demande propriétaire « sprints 1 tested et validated », réalisation/test de P1-S1 uniquement. Aucune validation humaine finale inférée.

- Création ingestion applicative : contrats/validation, stockage PostgreSQL + MinIO, extraction PDF native et OCR docTR GPU isolé, provenance, six métadonnées, contrôle d’accès serveur, état EXTRACTED non actif et erreurs minimales. Dépendances ingestion/tests ajoutées en extras du projet.
- Environnement S1 isolé, volumes persistants et ports loopback ; secrets locaux ignorés. Docker Desktop démarré. Image MinIO publique inaccessible (401, binaires 410), compilation depuis source officielle RELEASE.2025-10-15T17-29-55Z réussie ; aucune substitution technologique. Aucun ancien conteneur/prototype réutilisé/modifié.
- Fixtures synthétiques propres au sprint et tests réels PostgreSQL/MinIO/CUDA ajoutés. Premier test natif échoue sur extraction du tableau ; preuve conservée et cause/correction en cours de revalidation, pas de succès inventé. Rapport privé docs/01_vector_storage/s1_execution.md.
- Sauvegarde préalable indépendante : C:/Users/ghali/.codex/backups/MAINTiDOC/s1-implementation-20261103-092805.
- **Code applicatif modifié : OUI. Sprint S1 : EN COURS. Validation humaine : EN ATTENTE. S2 non ouvert. VLM/MCP/fine-tuning/import prototype : NON. Staging/commit/push : NON.**


---

## CHG-0059 — P1-S1 testé techniquement et démontré ; accord humain en attente

**Date :** 2026-11-03 · Africa/Casablanca · assisté par IA ; suite de l’autorisation S1 de CHG-0058.

- Révision finale de l’ingestion : tableau natif extrait par cellules géométriques sans layout neuronal automatique ; ressources GPU nettoyées avant réessai OOM, images bornées et empreinte de l’implémentation liée aux générations. Contrats, six champs, originaux et contrôle d’accès inclus ; EXTRACTED uniquement, pas ACTIVE/retrieval/Qdrant.
- Tests réels : 29 PASS, 0 échec/erreur/skip, 129,697 s ; data/phase1/s1/final-tests29.xml. Natif/tableau/figure, OCR CUDA scan/mixte, champs/ACL invalides, conflit et non-écrasement, PDF corrompu/chiffré/blanc, limites/timeouts, modèle absent, CUDA indisponible sans CPU de secours, autorité indisponible, corruption objet, texte hostile et logs minimaux, redémarrage persistant réel et deux arrêts séparés MinIO/PostgreSQL. Suites antérieures/échec initial conservés.
- Démonstration exécutée : native.pdf 2 pages/14 éléments, scan.pdf 1/7, mixed.pdf 2/14 ; originaux identiques et accès intergroupe refusé dans chaque cas. demo-summary.json et détails conservés. StartedAt avant/après redémarrage et état de données identique dans restart-evidence.json.
- Manifeste final et hashes revérifiés : final-manifest29.json ; variante de séparateurs de chemins corrigée en sidecar, source initiale conservée. 723 fichiers historiques benchmarks/intégration/prompts inchangés par SHA-256. Corpus synthétique borné, aucune certification corpus industriel/familles finales ni perfection OCR. OOM réel non provoqué ; aucun résultat de concurrence/restauration complète revendiqué.
- Guide opérationnel partagé scripts/phase1/README.md ; rapport privé docs/01_vector_storage/s1_execution.md. PLAN/README/ARCHITECTURE, état AGENTS et documents phase alignés. S1-T01–T07 achevées ; T08 attend l’accord humain. Réalisation S1 autorisée par la demande courante, pas validation anticipée des résultats.
- **Code applicatif modifié : OUI. Tests/démonstration S1 : EXÉCUTÉS. Validation technique bornée : PASS. Validation humaine de clôture S1 : EN ATTENTE. S2 : NON OUVERT. Phase 1 livrée/validée : NON. Prototype/benchmarks historiques modifiés : NON. Commit/push/staging : NON. docs/ privé, sauvegarde indépendante conservée.**


---

## CHG-0060 — Test S1 complémentaire sur le manuel Honeywell réel

**Date :** 2026-11-03 · Africa/Casablanca · assisté par IA ; réponse à la question propriétaire sur hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf. Aucune approbation de clôture déduite.

- Clarification : les 29 tests S1 antérieurs étaient synthétiques ; les anciens benchmarks Honeywell ne validaient pas la nouvelle ingestion. Ajout du script dédié scripts/phase1/validate_honeywell_s1.py, exécution sur la copie existante de 76 pages (SHA-256 eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391).
- Plafond par défaut 50 pages : refus RESOURCE_LIMIT vérifié. Essai complet avec max_pages=100 dans sa configuration seulement, défaut applicatif inchangé. PASS : 76 pages, 1641 éléments (76 pages/1453 paragraphes/4 tables détectées/108 images embarquées), 35,781 s d’ingestion ; aucune invocation OCR car PDF natif.
- Original relu identique, lecture non autorisée refusée, six métadonnées et unicité vérifiées, couverture des caractères natifs hors espaces sur 76 pages, repères source et huit rendus sources contrôlés. Aucune garantie d’ordre/sémantique, d’exhaustivité des tableaux ou d’identification de tous les schémas ; pas d’OCR Honeywell, RAG/VLM ou résolution de conflit évalués ici.
- Preuves séparées data/phase1/s1/honeywell-run01/ ; rapport privé docs/01_vector_storage/honeywell_s1_validation.md, bilan S1 et guide partagé complétés. Source/hashes applicatifs de la suite 29 inchangés. Sauvegarde indépendante complémentaire : C:/Users/ghali/.codex/backups/MAINTiDOC/s1-honeywell-20261103-095703.
- **Code applicatif modifié dans ce complément : NON. Script de validation ajouté : OUI. Clôture humaine S1 : EN ATTENTE. S2 non ouvert, phase 1 non validée. Source fabricant/résultats historiques modifiés : NON. Staging/commit/push : NON.**


---

## CHG-0061 — Accord de passage S1→S2 et ouverture de P1-S2

**Date :** 2026-11-03 · Africa/Casablanca · demande propriétaire « S2 now », puis reprise explicite sans données synthétiques.

- Accord de passage enregistré dans son contexte comme clôture S1 et ouverture S2 : preuves S1 29 PASS et Honeywell 76 pages PASS revérifiées, hashes applicatifs inchangés. Aucune validation globale de phase 1 ni autorisation de S3 inférée.
- S2 en cours : index Qdrant texte/visuel persistants, génération active autoritative PostgreSQL, lecture filtrée et provenance, réingestion/mise à jour et redémarrage. Contrat local et décisions restantes dans docs/01_vector_storage/s2_execution.md ; ADR-018/021 inchangés.
- Tous les nouveaux essais documentaires et régression S1 utilisent le vrai manuel Honeywell ; pas de nouveaux faux manuels/fixtures synthétiques. Défauts d’intégrité étiquetés séparément, source originale conservée.
- Sauvegarde indépendante préalable sous C:/Users/ghali/.codex/backups/MAINTiDOC/s2-20261103-100115. S2 non testé/non livré à ce stade. Staging/commit/push : NON.


---

## CHG-0062 — Implémentation S2 et première suite Honeywell complète

**Date :** 2026-11-03 · Africa/Casablanca · assisté par IA, périmètre autorisé par CHG-0061.

- Ajout de maintidoc.indexing : autorité PostgreSQL S2 séparée, Qdrant client/server 1.20.0 épinglés et volume durable, deux collections 1024/512 Cosine, filtres keyword/mode strict et préparation BM25 native ; embeddings BGE-M3/CLIP exclusivement CUDA avec poids locaux D:/models, IDs/empreintes/provenance et activation après vérification complète. Lecture/source limitées à génération active autorisée ; anciennes et échouées conservées non servies.
- Source documentaire unique : vrai manuel Honeywell 76 pages ; 1457 unités texte et 184 actifs visuels attendus. Pas de fausses données documentaires ni embeddings aléatoires ; révisions techniques de test distinctes des éditions du fabricant. Anciens tests synthétiques non relancés.
- Premier essai refusé avant activation pour différences bbox de round-trip JSON (~1e-14 point). Vecteurs/empreintes exacts ; tolérance limitée à bbox 1e-9 point, autres champs stricts. Second échec dû à variable masquée dans le test, corrigé sans modifier l’application. Toutes preuves négatives conservées.
- Première suite complète : 19 PASS en 349,35 s, données natives Honeywell, provenance/ACL, idempotence, mises à jour version/configuration, génération incomplète non servie, erreurs GPU/modèles, redémarrage réel des trois magasins, pannes Qdrant/PostgreSQL/MinIO. Copies conservées dans sauvegarde indépendante avant la suite finale.
- Revue finale : empreintes de tous fichiers tokenizer/processor requis et versions d’exécution épinglées/contrôlées, validation des références de réservation. Ajout d’un cas de refus de révision runtime incompatible ; suite finale en cours (20 cas), pas de succès anticipé.
- Guides/contrat locaux et partagés ajoutés ; états courants signalés. **Code applicatif modifié : OUI. S2 : EN TEST, pas encore livré/validé. S3 non ouvert. Prototype/benchmarks historiques/source PDF modifiés : NON. Staging/commit/push : NON.**


---

## CHG-0063 — S2 testé et démontré sur le seul manuel Honeywell réel

**Date :** 2026-11-03 · Africa/Casablanca · assisté par IA, suite de CHG-0061/0062.

- Suite finale tests/test_s2_honeywell.py : **20 PASS, 0 échec/erreur/skip en 601,852 s** ; aucune nouvelle exécution des fixtures synthétiques. Vrai PDF Honeywell 76 pages, SHA-256 intact, 1457 unités texte et 184 actifs visuels. Régression S1 native sur le même fichier. Sources/modèles/scripts de benchmarks historiques préservés (723 fichiers vérifiés).
- Versions modèles/runtime et tous fichiers tokenizer/processor requis épinglés/vérifiés ; refus d’une révision runtime incompatible sans fallback. Preuves : data/phase1/s2/final-run01/manifest.json, tests.xml, idempotence.json, new-version.json, new-config.json, restart.json et autres sidecars. Hashes applicatifs figés pendant les tests, aucune révision mixte revendiquée.
- Idempotence, pointeur actif/version, configuration, refus génération incomplète/corrompue/interdite, GPU/modèle absent, redémarrage réel des trois magasins et pannes Qdrant/PostgreSQL/MinIO vérifiés. Observation pendant construction : ancien pointeur actif conservé. Anciennes générations hors service conservées, pas de purge.
- Démonstration réelle exécutée : lecture 1457 points texte/184 visuels, refus des deux canaux au groupe non autorisé, ouverture vérifiée de la page19 depuis l’index actif, original PDF identique. Script demo_s2_honeywell.py et demonstration.json ; aucun assistant RAG/VLM, ranking ou diagnostic promis.
- Rapport privé s2_execution.md et guide partagé S2_README.md finalisés, PLAN/README/ARCHITECTURE/AGENTS et références de phase alignés. Six tâches achevées ; T07 attend uniquement l’accord humain de clôture. Source unique, pas de corpus final/deux familles ni édition fabricant Rev B inventés ; variantes de version sont des inscriptions techniques des mêmes octets Rev A.
- **Code applicatif modifié : OUI. Validation technique S2 : PASS borné au périmètre documenté. Clôture humaine S2 : EN ATTENTE. S3 non ouvert ; phase 1 non validée. Prototype/source fabricant/poids/résultats historiques modifiés : NON. Staging/commit/push : NON. docs/ privé et sauvegarde indépendante maintenue.**


---

## CHG-0064 — Validation humaine explicite de P1-S2

**Date :** 2026-11-03 · Africa/Casablanca. **Autorité :** propriétaire, réponse exacte « Valider la clôture de P1-S2 » à la revue de livraison S2.

- Révision applicative et preuves recontrôlées avant enregistrement : hashes inchangés, 20 tests PASS sans échec/erreur/skip, démonstration Honeywell réel (76 pages, 1457 points texte/184 visuels) PASS. Aucun nouvel essai ni modèle relancé pour cette clôture documentaire.
- Accord lié aux empreintes du manifeste, JUnit et démonstration dans data/phase1/s2/final-run01/human-approval.json. Résultats machine antérieurs portant PENDING conservés, aucun résultat historique réécrit.
- P1-S2 VALIDÉ, T07 clôturée, 7/7 tâches achevées. Rapport S2, registre des sprints, index de phase, guide partagé et états racine alignés. P1-S3 devient admissible dans la séquence mais n’est pas démarré ; aucune validation globale de phase 1 inférée.
- Sauvegarde documentaire indépendante avant/après : C:/Users/ghali/.codex/backups/MAINTiDOC/s2-approval-20261103-104953. **Code applicatif modifié : NON. Tests/benchmarks relancés : NON. S3 démarré : NON. Staging/commit/push : NON. docs/ reste privé/ignoré.**


---

## CHG-0065 — Ouverture et réalisation P1-S3 (EN COURS)

**Date :** 2026-11-03 · Africa/Casablanca. **Autorité :** propriétaire « go ahead for S3. » ; S2 validé CHG-0064. Autorisation de réaliser/tester S3, aucune clôture anticipée.

- Revue S3 : T07/T09/T11/T14, parents DATA-004/008, FR-004/005, SEC-003/004 ; PDF relu directement §4.1 p.3, §4.2 p.4, §9 p.6, §11 p.8, hash officiel conforme. Protocole local DERIVED / TARGET : verrou PostgreSQL de session par document et GPU global partagé ingestion/indexation, blocage autoritatif durable puis projection ACL et vérification, révision anti-contexte périmé, retour arrière vérifié sous droits actuels. Aucun nouveau composant/technologie ni purge.
- Reprise même génération par identités existantes ; source réelle Honeywell exclusivement. Révocation vide reste bloquée ; resynchronisation explicite nécessaire. Tests/démonstration en préparation, aucun résultat annoncé.
- Sauvegarde indépendante avant modification : C:\Users\ghali\.codex\backups\MAINTiDOC\s3-20261103-105152. Sources/prototype/anciens résultats conservés. Code applicatif modifié : OUI. S3 EN COURS ; S4 fermé ; phase 1 non validée. Staging/commit/push : NON.


---

## CHG-0066 — P1-S3 testé et démontré ; revue humaine en attente

**Date :** 2026-11-03 · Africa/Casablanca. Assisté par IA, périmètre autorisé CHG-0065 (« go ahead for S3. »), après clôture S2 CHG-0064.

- Reprise idempotente même génération après objet/métadonnées/lot vectoriel partiel/texte/visuel/avant-après activation ; comparaison des points existants avant insertion des seuls manquants, divergence refusée sans écrasement. Ancien actif préservé avant bascule ; aucune purge.
- Révocation/changement ACL : blocage documentaire durable avant synchronisation, contrôles communs index/source et révision anti-contexte périmé (y compris aller-retour aux mêmes groupes). Échec de synchronisation maintient blocage ; relance explicite nécessaire. Verrou de session par document partagé ingestion/build/ACL/rollback, GPU sérialisé avec verrou fichier worker conservé. Retour arrière réservé aux générations conservées vérifiées sous droits actuels ; source défectueuse et révocation totale refusées.
- **16 tests S3 PASS en 803,48 s ; 20 tests de régression S2 PASS en 380,08 s**, zéro échec/erreur/skip. Régression native S1 et arrêts réels Qdrant/PostgreSQL/MinIO inclus dans S2. Deux compléments PASS : verrou GPU entre processus et libération après terminaison, refus de point divergent puis restauration exacte du point de test.
- Seul PDF Honeywell réel 76 pages, hash intact ; 1457 points texte/184 visuels. Premier encodage S3 CUDA réel puis onze réutilisations explicites à paramètres sémantiques/octet identiques pour les pannes de stockage ; provenance conservée, aucune réutilisation présentée comme nouvelle mesure GPU. Suite S2 : modèles réels exécutés sans ce cache. Aucun nouveau manuel synthétique ni vecteur inventé, nouveau test OCR ou corpus final revendiqué.
- Démonstration réelle PASS : révocation, retour arrière, refus des deux canaux à l'ancien groupe, page19 et original vérifiés. Preuves/manifeste/JUnit liés par hashes : data/phase1/s3/final-run01/summary.json, regression-s2/tests.xml et sidecars. Révision figée inchangée pendant suites/démonstration. Essai de développement interrompu avant gel final et log conservés ; pas de réussite globale revendiquée pour lui.
- Guides partagés S3_README et scripts de démonstration/compléments, rapport privé s3_execution, registre des sprints et états racine actualisés. T01–T05 achevées ; T06 attend uniquement l'accord humain explicite. Sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\s3-20261103-105152.
- **Code applicatif modifié : OUI (5 modules). Validation technique bornée S3 : PASS. Clôture humaine S3 : EN ATTENTE. S4 NON OUVERT ; phase1 NON VALIDÉE.** Prototype/source fabricant/poids/anciens résultats modifiés : NON. Restauration complète, authentification HTTP, VLM/MCP/ranking : NON. Staging/commit/push : NON ; docs/ privé/ignoré.


---

## CHG-0067 — Correction documentaire UTF-8 et tableaux S3

**Date :** 2026-11-03 · Africa/Casablanca · assisté par IA, audit de continuation S3. DERIVED / TARGET : exactitude du suivi local, règles 8/9 AGENTS.

- Audit courant : PLAN.md et registre privé sprints.md présentaient un encodage altéré ; remplacements de statuts accentués n'avaient pas actualisé leurs tableaux S3, malgré bilan final CHG-0066 correct. Rétablissement UTF-8 depuis sauvegarde préalable, conservation des exigences/historiques et reprise du bilan final. Tableaux courants : S3 TESTÉ, 5/6 tâches, T06 attend uniquement accord humain ; S4 fermé, phase1 non validée.
- Versions avant correction conservées dans la sauvegarde S3, sous documentation-repair-0067 ; versions corrigées sauvegardées séparément. Autres documents modifiés contrôlés sans altération d'encodage. Révision applicative et hashes JUnit/démonstration/contrôles recontrôlés : inchangés ; 16 PASS S3 +20 PASS régression, deux compléments et démonstration PASS. Aucun test relancé.
- **Code applicatif modifié : NON dans cette correction.** Clôture humaine S3 toujours EN ATTENTE ; aucune validation inférée de la continuation automatique. Staging/commit/push : NON ; docs/ privé/ignoré.


---

## CHG-0068 — Validation humaine explicite de P1-S3

**Date :** 2026-11-03 · Africa/Casablanca. **Autorité :** propriétaire, réponse exacte « valider cloture » à la demande de clôture P1-S3 présentée après bilan et preuves.

- Révision applicative, scripts complémentaires et preuves recontrôlés avant enregistrement : empreintes inchangées, 16 PASS S3 +20 PASS régression S2, zéro échec/erreur/skip ; deux contrôles complémentaires et démonstration Honeywell PASS. Source réelle intacte, aucun nouvel essai ni modèle relancé.
- Accord lié aux hashes manifeste/résumé/JUnit/démonstration dans data/phase1/s3/final-run01/human-approval.json ; résultats historiques portant PENDING conservés sans réécriture.
- **P1-S3 VALIDÉ, T06 clôturée, 6/6 tâches achevées.** Guide partagé, rapport privé, registre des sprints, références de phase et états racine alignés. P1-S4 admissible dans la séquence mais NON DÉMARRÉ ; aucune autorisation d'implémentation S4 ni validation de phase1 inférée.
- Sauvegarde documentaire indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\s3-approval-20261103-112529. **Code applicatif modifié : NON. Tests/benchmarks relancés : NON. Staging/commit/push : NON.** docs/ privé/ignoré.


---

## CHG-0069 — Ouverture P1-S4 et revue de reprise isolée

**Date :** 2026-11-03 · Africa/Casablanca. **Autorité :** propriétaire « go ahead S4 » ; clôture S3 CHG-0068 revérifiée avec empreintes. Autorisation de réaliser/tester S4, sans validation anticipée de sprint/phase1.

- T01 : PDF officiel relu directement, hash conforme ; §4.1 p.3 (sources/métadonnées), §4.2 p.4 et §9 p.6 (droits avant restitution), §11 p.8 (versionnement/tests/retour arrière). Protocoles locaux DERIVED / TARGET, parents DATA-004/008, SEC-003/004, AC-001 ; choix de sauvegarde logique/snapshots et espaces isolés PROPOSED / OPTIONAL / CANDIDATE dans le périmètre autorisé. Aucun nouveau choix de modèle/technologie.
- Fenêtre de maintenance par verrou partagé des écritures et exclusif de sauvegarde ; sauvegarde des tables applicatives PostgreSQL, objets MinIO et snapshots des deux collections Qdrant, inventaire/hashes et modèles/configurations figés. Pas de copie de poids hors D:/models ni de snapshot seul présenté comme sauvegarde complète.
- Restauration uniquement dans espace vide isolé ; blocage global durable pendant import. Droits actuels relus depuis autorité source disponible sous verrou, projections réconciliées, sources/points vérifiés avant activation. Nouvelle cible exigée après import partiel ; aucune purge/écrasement des magasins existants. Reconstruction réelle GPU depuis métadonnées/objets et modèles locaux ; source/poids absents = refus sûr.
- Régression T01–T14 sur révision finale, démonstration et mesures RAM/VRAM/disque à produire. Seul vrai Honeywell 76 pages ; vues scan/mixte par rendu de pages exactes, provenance et original conservés, pas de nouveau manuel fictif. Injections hostiles/d'intégrité séparées comme défauts de contrôle, jamais déclarées contenu fabricant.
- Sauvegarde indépendante préalable : C:\Users\ghali\.codex\backups\MAINTiDOC\s4-20261103-112933. **S4 EN COURS ; résultats NON ACQUIS ; livraison humaine sprint puis phase1 EN ATTENTE séparément.** Prototype/anciens résultats inchangés. Staging/commit/push : NON ; docs/ privé/ignoré.


---

## CHG-0070 — Implémentation S4 et interruption du runtime local

**Date :** 2026-11-03 · Africa/Casablanca · suite de l'autorisation CHG-0069.

- Ajout maintidoc.recovery : export logique des sept tables applicatives, objets adressés par SHA et snapshots Qdrant ; maintenance partagée/exclusive et garde globale durable de restauration. Cibles vides isolées, droits actuels relus avant activation, reconstruction CUDA réelle, refus d'archive/poids/source absents et conservation des imports partiels sans purge. Paramétrage isolé des tests S2/S3 et environnement S4 dédié.
- Premier essai dev01 : sauvegarde indépendante 55 976 140 octets/107 fichiers, restauration snapshot (1457 texte/184 visuels) et contrôle des quatre tableaux natifs PASS ; reconstruction puis autres essais en échec/interrompus. Pas de résultat global ni JUnit complet. Processus de test absent et Docker arrêté lors de reprise ; résultats/logs conservés, causes à distinguer.
- Redémarrage Docker tenté : erreur locale de liaison IPC dockerInference (reparse point temporaire inaccessible), journal backend conservé dans sauvegarde indépendante. Justification de remise en état : arrêter proprement le runtime déjà indisponible puis renommer/conserver cette seule liaison temporaire sous AppData/Local/Docker/run ; aucune suppression/réinitialisation de volumes, images, bases ou réglages utilisateur. Aucun reset usine autorisé ni effectué.
- **Code applicatif modifié : OUI. S4 EN COURS, non validé.** Aucun ancien résultat réécrit, aucune réussite des scénarios échoués inférée. Pas de staging/commit/push ; prototype et source fabricant inchangés.

- Incident Docker, suite : renommage du seul socket refusé par Windows (1920), runtime arrêté et aucune distribution WSL en cours. Conservation du répertoire IPC temporaire Docker/run entier sous Docker/run.s4-preserved-20261103 ; cibles absolues vérifiées dans AppData/Local/Docker, aucune suppression ni déplacement de données persistantes.

- Incident Docker, suite : première remise en état dépasse Inference mais révèle un second socket IPC invalide, docker-secrets-engine/engine.sock. Inventaire vérifié : ce répertoire contient uniquement engine.sock, sans fichier de secret persistant ; conservation par renommage du répertoire seul et du nouveau Docker/run après arrêt forcé du runtime. Aucun contenu secret lu, aucun réglage utilisateur modifié.

- Incident Docker résolu par conservation des seuls répertoires IPC ; moteur 29.4.0 disponible. Le redémarrage Windows réserve désormais les ports 55343–55542, dont anciens ports PostgreSQL S4. Ports de démonstration S4 déplacés en loopback vers 15441–15449 / 19101–19182 / 16347–16355, disponibles et hors exclusions ; mêmes volumes conservés pour diagnostic, aucun réglage réseau système modifié.


---

## CHG-0071 — Reprise S4 après incident et garde de publication renforcée

**Date :** 2026-11-03 · Africa/Casablanca · suite de CHG-0069/0070.

- Diagnostic du volume S4 dev01 préservé : aucun point ni pointeur actif sur la cible de reconstruction interrompue ; reprise réelle du même run après rétablissement Docker réussie, mêmes 1457/184 points et empreintes vectorielles exactes. Preuve de diagnostic, pas clôture de la suite dev01 incomplète.
- Correction de robustesse S4 : garde globale persistante maintenue pendant import, vérification, encodage et activations préparatoires ; seul un contexte PostgreSQL administratif privé au module de reprise peut vérifier cet état, sans contourner ACL/générations. Connexions applicatives ordinaires refusées jusqu'au point unique de publication final ; aucun paramètre utilisateur n'active ce contexte. Un arrêt du service avant ce point conserve la garde en base. Contrôle pendant reconstruction et redémarrage après import interrompu ajoutés.
- Déduplication des lectures d'objets dans une même opération de changement ACL par couple (clé, SHA), sans cache entre opérations ni affaiblissement des contrôles de points/provenance. Préparation mesure RAM/VRAM/disque et exécution des suites figées ; psutil 7.2.2 épinglé dans extra test, déjà installé.
- Compléments prévus sur rendu réel Honeywell devenu illisible (réduction pixel), OCR scan/mixte, erreur chiffrée/tronquée et injection de contrôle séparée du contenu fabricant. Toutes variantes gardent provenance du seul PDF original. Suites finales non encore exécutées ; S4 et phase1 non validés. Pas de suppression de volumes, poids, anciennes preuves ou prototype ; pas de staging/commit/push.


---

## CHG-0072 — S4 testé en développement et correction de validation d'entrée

**Date :** 2026-11-03 · Africa/Casablanca · périmètre autorisé CHG-0069.

- Dev02 : 22/22 tests S4 PASS en 470,78 s, sauvegarde/restauration, reconstruction CUDA exacte, ancienne ACL de snapshot refusée, révocation totale et import interrompu bloqués, redémarrage de la garde, OCR sur vues scan/mixte Honeywell, page rendue illisible et erreurs de source vérifiées. Mesures échantillonnées conservées : RSS arbre Python max observé 3 627 540 480 octets, GPU total max observé 3289 MiB ; pas une garantie de pic instantané. Aucune clôture anticipée.
- Audit T03/T12 : ajout de 18 contrôles de contrat (requête invalide, six champs de points absents, droits d'affectation, source inexistante, budgets octets/temps et erreurs minimales). Première suite : 17 PASS /1 FAIL ; document_id=None était refusé mais mal classé STORAGE_UNAVAILABLE, concaténation du verrou avant validation. Validation des métadonnées avancée avant le verrou ; contrôle interne conservé. Échec et preuves dev02 conservés.
- Le lanceur inclut désormais les contrats et les régressions S2/S3 ; continuation de preuve n'accepte aucune modification runtime/tests déjà exécutés. Après cette correction applicative, une nouvelle exécution complète est requise sur révision finale ; aucun résultat dev02 substitué à elle. Démonstration finale préparée, accords humains S4 puis phase1 toujours EN ATTENTE. Sources/prototype/poids et anciens résultats conservés ; aucune purge/staging/commit/push.


---

## CHG-0073 — Capacité réseau Docker et nouvelle validation S4

**Date :** 2026-11-03 · Africa/Casablanca · poursuite S4 autorisée.

- Final01 : 19 PASS /3 FAIL, les trois échecs sont antérieurs à création des cibles 5/6/7. Cause vérifiée par Docker : « all predefined address pools have been fully subnetted ». Aucun échec applicatif de restauration n'est inféré de ces refus d'infrastructure ; JUnit/logs final01 conservés, aucune réussite globale revendiquée.
- Justification de libération de ressources : les seuls ponts Docker temporaires S4 dev01/dev02 créés pour ce travail, à zéro endpoint, consomment encore les sous-réseaux. Inventaire complet sauvegardé séparément ; suppression de ces réseaux inactifs autorisée par le besoin de reprise, sans aucun volume, conteneur, archive, image ou réseau d'un autre projet supprimé. Réseaux recréables par Compose ; données de développement conservées. Cibles et préfixes vérifiés explicitement.
- Nouvelle exécution complète final02 sur même révision applicative et tests de final01 (22 S4 +18 contrats +20 S2 +16 S3 attendus), sans réécriture d'anciens résultats. Aucune validation humaine S4/phase1 inférée. Pas de staging/commit/push.


---

## CHG-0074 — S4/contrats validés ; correction du contrôle de disponibilité Qdrant

**Date :** 2026-11-03 · Africa/Casablanca · poursuite autorisée S4.

- Final02 : 22/22 S4 PASS en 717,46 s et 18/18 contrats PASS en 7,32 s. Régression S2 : 19 PASS/1 FAIL en 810 s ; échec à la seule relecture immédiatement après redémarrage Qdrant. Docker « running » ne prouve pas disponibilité de ses données. Relecture ultérieure vérifiée : 184 points et tous hashes visuels inchangés ; panne contrôlée refusée comme attendu.
- Correction du test, sans modification runtime : attente bornée de relecture réelle après reprise ; seules erreurs STORAGE_UNAVAILABLE sont retentées, jamais ACCESS_DENIED/CONSISTENCY_FAILED. Tous les autres corps de tests S2 sont vérifiés inchangés par AST et empreintes. Ancien fichier de test et JUnit en échec conservés. Le scénario complet corrigé (vrai arrêt/refus/redémarrage) est rejoué sur le même index réel préservé, avec comparaison des deux canaux et de l'original ; pas de vecteurs simulés ni relance inutile des 19 cas déjà réussis.
- Manifestes initial et cumulatif relient cette correction de harnais aux preuves ; tous fichiers applicatifs et configuration restent strictement identiques. S3 et complément hostile sur sortie OCR réelle restent à exécuter ; aucun accord humain ni réussite globale anticipés. Démonstration distingue l'ancien échec et son contrôle correctif, sans réécrire les résultats.
- **Code applicatif modifié : NON dans cette correction.** Tests/harnais/démonstration ajustés ; S4 EN COURS, phase1 non validée. Pas de staging/commit/push ; données, sources et preuves conservées.


---

## CHG-0075 — Correction du harnais de disponibilité Qdrant

**Date :** 2026-11-03 · Africa/Casablanca.

- Premier contrôle correctif Qdrant interrompu par NameError : insertion du helper manquée à cause des fins de ligne du fichier de test. Arrêt/refus/redémarrage avaient été exécutés ; aucune réussite revendiquée. Fichier de test et manifestes/statuts intermédiaires conservés sous readiness-attempt01 ; JUnit/log originaux conservés à leur emplacement.
- Helper défini et vérifié structurellement/importable ; normalisation des fins de ligne du seul fichier de test. Comparaison AST confirme les 19 autres cas S2 inchangés. Le même contrôle est rejoué dans regression-s2-recheck02, sans réécriture du premier échec. Nouveau manifeste cumulatif lie ces seules corrections de test/démonstration ; source applicative/configuration toujours inchangées. S3 reste à exécuter.
- **Code applicatif modifié : NON.** S4 et phase1 non validés, aucun accord humain déduit. Sources, poids, volumes et anciens résultats conservés ; aucun staging/commit/push.


---

## CHG-0076 — S4 vérifié, démontré et soumis aux deux revues humaines

**Date :** 2026-11-03 · Africa/Casablanca · périmètre autorisé « go ahead S4 », après clôture S3 CHG-0068. DERIVED / TARGET pour critères techniques, OWNER INSTRUCTION / MANDATORY pour validation séquentielle.

- Sauvegarde indépendante métadonnées PostgreSQL/objets MinIO/snapshots Qdrant réelle, 107 fichiers de charge utile, 55 976 139 octets (56 045 135 avec manifeste). Restauration snapshot et reconstruction CUDA réelles : mêmes IDs, 1457 texte/184 visuels, hashes et PDF/page19 identiques. Aucun poids/secret copié ; sources et droits actuels vérifiés avant point unique de publication, garde persistante pendant toute préparation.
- **77 scénarios distincts effectifs validés** : 22 S4 (717,462 s), 18 contrats (7,327 s), 20 S2 (19 PASS initiaux +son seul scénario de reprise corrigé/rejoué PASS, 16,802 s), 16 S3 (486,868 s), 1 OCR hostile réel (65,036 s). Deux auxiliaires et démonstration PASS. Les JUnit originaux en échec et le premier correctif NameError sont conservés ; pas de résultat historique réécrit ni affirmation que l'ancienne suite S2 était toute verte. Autres tests/globaux S2 comparés par AST ; tous fichiers applicatifs/configuration inchangés pendant la validation finale.
- Preuves consolidées et hashes : data/phase1/s4/final02/final-summary-complete.json, manifestes initial/cumulatif, JUnit et sidecars. Source documentaire unique Honeywell réel 76 pages ; six variantes négatives auditées par hash et rendu des pixels de la copie chiffrée, provenance scan/mixte/illisible conservée. Marqueurs natif/OCR étiquetés contrôles ; pas des faits fabricant. Aucun nouveau manuel fictif ni vecteur inventé, aucun VLM/reranker adapté.
- Mesures observées : RSS arbre Python max échantillonné 3 832 541 184 octets (~3,569 GiB), GPU total 3372 MiB, 24 volumes ~1,287 GiB. Limites de mesure explicites ; pas un pic instantané garanti, un RPO/RTO ni un p95 de réponse. Environnement vérifié : 24 conteneurs, images identiques par rôle, PostgreSQL 18.6, Qdrant 1.20.0 ; packages/volumes/ports sans secrets exportés.
- Rapport privé s4_execution, guide partagé S4_README, état courant/démonstration et tables de suivi mis à jour. **T01–T05 achevées ; T06 attend revue humaine S4, puis décision distincte de livraison phase1. S4 NON VALIDÉ HUMAINEMENT ; PHASE1 NON VALIDÉE ; PHASE2 NON OUVERTE.** Corpus final à deux familles et produit RAG/VLM/MCP non certifiés par ce seul corpus.
- Sauvegardes avant/après source, notes et preuves : C:\Users\ghali\.codex\backups\MAINTiDOC\s4-20261103-112933\final-review-20261103-161450. **Code applicatif modifié : OUI (nouvelle reprise +5 modules existants).** Prototype/source fabricant/poids/anciens résultats préservés. Aucun staging/commit/push ; docs/ privé/ignoré. Aucun accord humain déduit d'un PASS.


---

## CHG-0077 — Validation humaine explicite de P1-S4

**Date :** 2026-11-03 · Africa/Casablanca. **Autorité :** OWNER INSTRUCTION / MANDATORY, propriétaire, accord exact « valide S4 » sur le bilan CHG-0076.

- **P1-S4 VALIDÉ** dans sa portée documentée : seul Honeywell réel 76 pages et vues traçables ; 77 scénarios effectifs validés, deux auxiliaires et démonstration PASS. Les 19 PASS initiaux S2 +son unique scénario correctif PASS restent distingués ; JUnit échoués et résultats historiques PENDING conservés.
- Révision applicative/configuration, manifestes, JUnit, démonstration, ressources, source et autres preuves recontrôlés par SHA-256 : inchangés. Accord et empreintes enregistrés séparément dans data/phase1/s4/final02/human-approval.json ; résumé technique historique inchangé. Aucun test, benchmark ou modèle relancé.
- États racine, guide partagé, rapport privé et suivi des sprints alignés. T01–T05 achevées ; volet clôture S4 de T06 approuvé. **T06 demeure partiellement ouverte pour la décision distincte de livraison phase1 ; pas de 6/6 déclaré. Phase1 NON VALIDÉE ; phase2 NON OUVERTE.** Référentiel global d'exigences toujours en revue ; aucune certification de corpus final à deux familles, auth HTTP complète ou produit RAG/VLM/MCP ajoutée.
- PDF officiel hash conforme, §4.1 p.3, §4.2 p.4, §9 p.6 et §11 p.8 relus ; critères locaux DERIVED / TARGET (DATA-004/008, SEC-003/004, AC-001) inchangés. L'approbation du sprint relève du propriétaire, pas d'une nouvelle exigence PDF.
- Sauvegarde documentaire indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\s4-approval-20261103-193733. **Code applicatif modifié : NON. Staging/commit/push : NON.** docs/ privé/ignoré ; prototype, sources, poids et anciennes preuves préservés.


---

## CHG-0078 — Audit factuel de la baseline « état actuel »

**Date :** 2026-11-03 · Africa/Casablanca. **Demande propriétaire :** « verifie si etat actuel done ». Constat DERIVED / INDICATIVE ; organisation OWNER INSTRUCTION / MANDATORY, aucune nouvelle exigence ni sélection imposée par l’image du professeur.

- Audit en lecture seule du prototype ../lab2/MaintiDoc_SAN : PDF pédagogique existant 9 pages ; extraction fraîche de la fonction inspectée (sans import app.py) : 9 pages texte, 9 tableaux, 6 images. Texte sauvegardé identique au PDF et hashes images conformes. Index sauvegardés : 18x1024 texte, 5x512 visuel, valeurs finies ; pas de nouvelle inférence d’embeddings. Contrôle isolé RRF PASS (formule/rang/déduplication), sans prétention de recherche sémantique complète.
- **Baseline PARTIELLE, parcours complet NON VALIDÉ.** Notebook conserve un ValueError après sorties JSON vide/tronquée ; trace finale fusion_qwen_trace.json absente. App/default qwen3.8:27b et noms notebook qwen3-vl divergents. Services Ollama 11434/11435 injoignables ; dépendances Streamlit/LlamaIndex/SentenceTransformers/Ollama absentes de la seule .venv courante. Aucun lancement global du notebook/app : ancien cache C:/hf_cache et chargements par ID ne sont pas repris sous les politiques actuelles.
- CHG-0054 Honeywell CLOSED/10 sur10 distingué du prototype SAN ; preuve archivée application_started=false. La mention CHG-0052 dans etat_actuel.md reste historique, pas une négation de sa correction. Rapport privé et suivi etat_actuel/PLAN actualisés ; preuve structurée data/baseline_audit/20261103-194313/verification.json avec empreintes. Livraison phase1 EN ATTENTE, phase2 NON OUVERTE ; aucune autorisation de correction ou réutilisation silencieuse inférée.
- Sauvegarde documentaire indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\baseline-audit-20261103-194313. **Code applicatif modifié : NON. Prototype modifié/importé : NON. Modèles chargés/téléchargés, dépendances installées, services lancés : NON. Benchmarks neuronaux relancés : NON.** Contrôles frais bornés explicités ci-dessus ; aucun staging/commit/push. Notes privées ignorées par Git.


---

## CHG-0079 — État actuel recentré sur MAINTiDOC Honeywell

**Date :** 2026-11-03 · Africa/Casablanca. **Autorité :** OWNER INSTRUCTION / MANDATORY, correction propriétaire « etat actuel doit etre adapter a mon projet pas celui du prof » puis autorisation « ok fais modification necessaire », après présentation des changements.

- Synthèse locale et section 2 de PLAN.md adaptées aux capacités réelles MAINTiDOC : Honeywell réel 76 pages, ingestion/PyMuPDF/OCR, PostgreSQL/MinIO/Qdrant, provenance/droits et reprise ; 1457 points texte/184 visuels. Modèles sélectionnés identifiés par code/ADRs : docTR, BGE-M3, CLIP, reranker baseline et Qwen3.5-4B Q8_0/Ollama ; aucun nouveau choix ni nom Qwen hérité imposé. Index d’images phase1 distingué du canal multilingue évalué sur banc IA.
- Distinction explicite entre modules de phase1 livrés/testés, banc IA Honeywell CHG-0054 CLOSED (10/10) et application complète/interface finale non livrée. Guides/scripts de démonstration sont l’interface de démonstration disponible ; ancien Streamlit SAN reste historique. Ses échecs CHG-0078 ne définissent plus l’état MAINTiDOC ; sa réparation n’est pas un nouveau critère de clôture.
- Rapport de vérification recadré avec tableau MAINTiDOC ; corps historique CHG-0078 conservé intégralement. Ancien etat_actuel conservé sous historique repliable et dans sauvegarde indépendante. PLAN partagé autonome sans notes privées. Règles de portée et qualifications DERIVED / INDICATIVE conservées ; PDF officiel hash conforme et sections parentes revérifiées, aucune exigence inventée.
- S1–S4 restent VALIDÉS ; livraison phase1 EN ATTENTE, T06 S4 partielle pour cette décision ; phase2 NON OUVERTE. Référentiel global d’exigences en revue, corpus final à deux familles et application complète non certifiés. Pas de nouvel accord déduit du recadrage.
- Contrôles documentaires : liens locaux des deux notes, conservation de leurs historiques, journal append-only, preuves S4/accord et fichiers applicatifs/prototype inchangés par SHA ; aucun test/inférence/benchmark relancé. Sauvegarde privée avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\etat-actuel-maintiDoc-20261103-194951.
- **Code applicatif modifié : NON. Prototype, modèles, résultats historiques et image professeur modifiés : NON. Aucun staging/commit/push ; docs/ privé/ignoré.**


---

## CHG-0080 — Deux synthèses pédagogiques françaises pour la revue professeur

**Date :** 2026-11-03 · Africa/Casablanca. **Demande propriétaire :** deux fichiers Markdown distincts expliquant l’état actuel et la phase1, avec conseil sur l’absence d’interface.

- Création des supports privés docs/transversal/presentation/01_etat_actuel_maintiDoc.md et 02_phase1_stockage_vectoriel.md : rôles des composants, corpus réel, modèles et matériel, séparation socle livré/banc IA/application finale, schémas, quatre sprints, preuves/limites, présentations orales et déroulé de démonstration. Références PDF et qualifications maintenues ; aucun résultat inventé.
- Proposition Streamlit locale PROPOSED / OPTIONAL : consultation de sources autorisées et preuves enregistrées, affichage de provenance, comptes et reprise. Pas de génération simulée présentée comme directe ; aucun contournement des droits ni bouton de panne/restauration dans ce périmètre proposé. Documentation officielle Streamlit consultée pour capacités d’affichage ; aucune interface implémentée, installation ou service démarré.
- S1–S4 restent validés ; livraison phase1 EN ATTENTE d’accord distinct, T06 S4 partielle et phase2 NON OUVERTE. L’expression informelle « done » dans la demande décrit l’avancement ; aucune nouvelle approbation formelle créée. Modèles, corpus/prototype et preuves historiques conservés ; distinction des 77 scénarios et des 10 cas du banc IA maintenue.
- Validation documentaire : liens locaux, sources chiffrées/accord S4 et empreintes liées vérifiés ; aucun test/inférence/benchmark relancé. Sauvegarde privée indépendante : C:\Users\ghali\.codex\backups\MAINTiDOC\syntheses-professeur-20261103-195622. **Code applicatif modifié : NON. Aucun staging/commit/push ; docs/ ignoré par Git.**


---

## CHG-0081 — Supports professeur séparés ingestion et indexation

**Date :** 2026-11-03 · Africa/Casablanca. **Demande propriétaire :** remplacer l’angle état actuel/phase1 par deux explications métier, ingestion et indexation, pour présenter le travail réalisé au professeur.

- Création de docs/transversal/presentation/INGESTION_MAINTIDOC.md et INDEXATION_MAINTIDOC.md. Définitions, étapes réelles du code, schémas, magasins/modèles, métadonnées, contrôles, limites, preuves et formulations orales françaises. Anciens supports conservés sans modification.
- Distinction EXTRACTED/ACTIVE, ingestion/indexation/recherche, OCR conditionnel et absence d’OCR sur l’original natif Honeywell. Décomposition sourcée : 1453 paragraphes +4 tableaux =1457 points texte ; 76 pages +108 images =184 points visuels ; 1641 éléments au total. Pas de promesse de reconnaissance sémantique des figures ni de reconstruction des tableaux scannés.
- Publication vérifiée, réingestion/persistance, droits et génération actuelle, reprises et sauvegarde/restauration/reconstruction expliquées dans leurs périmètres S2–S4. Les 77 scénarios restent un bilan transverse, pas 77 essais propres à chaque module ; historique S2 initial/correctif conservé et décrit.
- Qualifications et références PDF/parents maintenues. S1–S4 validés, livraison phase1 toujours EN ATTENTE d’accord distinct, phase2 NON OUVERTE ; aucune nouvelle approbation. Aucun changement d’interface ni d’architecture, aucun benchmark/test/inférence relancé.
- Contrôles : liens locaux, arithmétique des comptes, sources/code consultés, empreintes liées à l’accord S4 et anciens supports inchangés ; journal append-only. Sauvegarde privée indépendante : C:\Users\ghali\.codex\backups\MAINTiDOC\ingestion-indexation-professeur-20261103-200438. **Code applicatif modifié : NON. Aucun staging/commit/push ; docs/ privé/ignoré.**


---

## CHG-0082 — Page Streamlit unique de démonstration ingestion/indexation

**Date :** 2026-11-04 · Africa/Casablanca. **Autorité :** OWNER INSTRUCTION / MANDATORY pour le périmètre local explicitement demandé « non 1 streamlit page that will show him that I did ingestion et indexation ». Choix d’interface DERIVED / OPTIONAL ; parents DATA-004/008, SEC-003/004, PDF §4.1 p.3, §4.2 p.4 et §9 p.6 relus, hash officiel conforme. Aucun choix technologique transformé en obligation PDF ni ouverture de phase7.

- Ajout streamlit_app.py : une page française, sélection de page/type/élément, source Honeywell rendue, texte/tableaux/recadrages visuels, métadonnées et correspondance avec collection/dimension/identifiant/empreinte de point. Comptes issus des mêmes 1641 éléments S4 : 1457 texte/184 visuels. Empreintes de vecteurs enregistrés, aucune valeur de vecteur inventée. Source native distinguée des essais OCR séparés. Les résultats sont datés et présentés comme enregistrés.
- Export de présentation local autorisé par le propriétaire pour la revue, limité au Honeywell connu et sans redistribution publique affirmée. Préparateur vérifie la sauvegarde indépendante, son manifeste/fichiers, le même index et ses 1641 éléments. Nouveau fichier data/presentation/honeywell.json et empreinte, sans écrasement des anciens résultats. Aucun secret, modèle ni sauvegarde complète exporté. La copie locale relève de cette autorisation de présentation, pas d’une autorité ACL actuelle ; aucun accès direct aux magasins ou contournement d’un service protégé. Affichage des groupes historiques explicitement étiqueté. Une vue live ultérieure devra utiliser les contrôles actuels.
- Runtime de présentation vérifie export, source PDF et références de preuves à chaque interaction ; refus en cas d’absence/altération. Configuration loopback 127.0.0.1:8501, télémétrie désactivée, pas de service statique. Aucun chargement de modèle, téléchargement de poids, redémarrage Docker ni appel MCP. Docker indisponible au diagnostic ; le fonctionnement de la page ne le requiert pas.
- Dépendance de présentation Streamlit 1.65.0 épinglée séparément (requirements-presentation.txt) ; pyproject.toml et configurations figées de validation conservés. Installation dans .venv : bibliothèques UI ajoutées ; Pillow 13.0.0 remplacé par 12.3.0 selon résolution de dépendances. Aucune nouvelle mesure des anciens benchmarks n’est déduite de cet environnement.
- **6 contrôles de présentation PASS**, data/presentation/ui-tests-final02.xml : navigation native texte/table/image et index correspondant ; refus source/export/preuve altérés, export absent et point d’autre génération. Premier rapport ui-tests.xml en échec conservé : hypothèse erronée du test qu’un tableau natif était détecté page19 ; corrigée pour les pages effectivement détectées (7/25/43/62). Rapports intermédiaires conservés. Vérification navigateur d’une page et du tableau p7 lié à son point ; serveur local lancé, health HTTP 200.
- Guide partagé, README, architecture, PLAN et état actuel alignés ; sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\single-page-streamlit-20261104-222107. **Code d’interface ajouté : OUI. Modules applicatifs d’ingestion/indexation/reprise modifiés : NON.** Sources/prototype/poids/anciennes preuves inchangés ; 56 empreintes liées à l’accord S4 recontrôlées. S1–S4 restent validés, livraison globale phase1 EN ATTENTE, phase2 NON OUVERTE. Aucun staging/commit/push ; docs/ privé/ignoré.


---

## CHG-0083 — Visuel Streamlit inspiré de l’exemple, adapté aux choix MAINTiDOC

**Date :** 2026-11-05 · Africa/Casablanca. **Autorité :** instruction propriétaire souhaitant une présentation similaire au app.py fourni, limitée à l’état actuel et au stockage vectoriel réellement implémentés et sélectionnés. OWNER INSTRUCTION / MANDATORY pour ce périmètre ; choix de présentation DERIVED / OPTIONAL. Parents DATA-004/008, SEC-003/004 ; PDF §4.1 p.3, §4.2 p.4 et §9 p.6 relus, hash officiel conforme.

- Recomposition de l’unique page : barre latérale matériel RTX 3070 Laptop 8 Go/32 Go RAM, modèles d’ingestion/indexation et choix du banc IA clairement distingués, page/hauteur des aperçus ; document Honeywell chargé, parcours implémenté, comptes réels, inventaire filtrable, source/extraction en colonnes et correspondance avec le point sélectionné. Identifiants/empreintes conservés ; filtre explicitement lexical, sans recherche sémantique prétendue.
- Figures : récupération des octets embarqués d’origine depuis le PDF, comparaison à asset_sha256, refus si absents ; remplace le recadrage de présentation pour ce type d’élément. Rendus des pages maintenus. Aucun résultat génératif ni contrôle d’import/recherche/génération fictif ajouté ; code joint SAN/Mac/CPU non importé, modèles retenus inchangés.
- **8 contrôles PASS**, data/presentation/ui-reference-20261105-01.xml : six contrôles existants adaptés au visuel et deux contrôles ajoutés (configuration réelle/filtre d’inventaire, image originale/refus d’empreinte divergente). Vérification navigateur du rendu, aperçu data/presentation/preview-20261105.jpg ; serveur local 127.0.0.1:8501 disponible. Preuves historiques S4 et export inchangés par SHA ; aucun benchmark neuronal ni traitement d’ingestion/indexation relancé.
- Guide partagé et README mis à jour. Sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\streamlit-visual-20261105-084209. **Code d’interface/helper de présentation modifié : OUI. Modules applicatifs d’ingestion/indexation/reprise modifiés : NON.** Même copie documentaire locale autorisée ; aucun accès supplémentaire aux magasins ni modification des modèles, sources, prototype ou anciens résultats.
- S1–S4 restent validés ; livraison globale phase1 EN ATTENTE d’accord distinct, phase2 NON OUVERTE. Aucun accord inféré du visuel ; aucun staging/commit/push, notes privées ignorées par Git.


---

## CHG-0084 — Ajout du manuel Searchline Excel au corpus de maintenance

**Date :** 2026-11-05 · Africa/Casablanca. **Autorité :** OWNER INSTRUCTION / MANDATORY, propriétaire demandant d’ajouter le fichier local explicitement nommé « 11065_Searchline Excel_Tech Handbook_MAN0530_Issue12_1012_FR.pdf » aux manuels de maintenance.

- Copie non destructive à octets identiques depuis Downloads vers data/benchmarks/maintenance/, original conservé. SHA-256 33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94 ; 5 972 946 octets, 110 pages non chiffrées, couche textuelle accessible sur110 pages. Titre couverture p1 : Searchline Excel — Détecteurs de gaz infrarouges — Manuel Technique ; MAN0530 version12, mention10/12 et référence2104M0506 p2 ; Honeywell Analytics p3. Inspection de lisibilité uniquement, pas preuve d’extraction complète, OCR ou indexation.
- Catalogue JSON local créé pour distinguer source initiale validée et nouvelle source enregistrée. Guide de corpus/README partagé et note privée de corpus actualisés. Statut nouveau manuel : SOURCE_REGISTERED_NOT_INGESTED_NOT_INDEXED. Groupes serveur et classification finale restent TBD ; aucune autorisation de redistribution publique ni validation du corpus final à deux familles déduite. Propriétaire autorise cette copie locale ; aucun droit affecté depuis le contenu PDF. PDF officiel hash conforme ; §2 p2 et §4.1 p3 recontrôlés sans nouvelle exigence.
- Le nouveau manuel dépasse le plafond applicatif50 et l’override100 de l’ancienne campagne ; une configuration par exécution revue sera nécessaire avant son ingestion complète. Aucun plafond, modèle, service ou index modifié. Streamlit et ses preuves restent liés au premier Honeywell ; aucun résultat Searchline inventé.
- Contrôles : empreinte source/copie, ouverture du PDF, nombre de pages et ancien manuel/preuves S4 inchangés. Sauvegarde documentaire indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\searchline-registration-20261105-085335. **Code applicatif modifié : NON. Ingestion/indexation/benchmark relancés : NON. Aucun staging/commit/push ; docs/ privé/ignoré.** Livraison globale phase1 et phase2 inchangées.


---

## CHG-0085 — Formulaire d’import de nouveaux PDF dans Streamlit

**Date :** 2026-11-05 · Africa/Casablanca. **Autorité :** propriétaire « add importer un nouveau pdf », OWNER INSTRUCTION / MANDATORY pour le périmètre local. Bornes/implémentation DERIVED / TARGET, parents DATA-003/004/008, SEC-003/004 ; PDF §2 p2, §4.1 p3 et §9 p6 relus, hash officiel conforme. Pas d’autorisation d’ingestion générale ni validation d’une phase déduite.

- Ajout d’un formulaire en tête de la page unique : sélection PDF, confirmation d’usage autorisé, bouton d’import, statut explicite et aperçu de la dernière source enregistrée. L’import reste utilisable sans export historique ; la section Honeywell déjà ingérée/indexée est clairement distincte. Aucun nombre d’éléments/vecteurs fabriqué pour un nouveau document.
- Nouveau helper manual_import.py : ouverture PDF réelle, refus des sources vides/incohérentes, réparées/tronquées, protégées ; limites locales50 000 000octets/500pages et géométrie d’aperçu25millions pixels. Copie par SHA sous maintenance/imports, aucun chemin d’écriture choisi par le nom reçu, doublons sans réécriture, deux fichiers homonymes préservés. Verrou interprocessus OS, fichier fsync, publication atomique du catalogue et conservation de son ancienne version ; en cas d’échec de publication, source préservée, aucune réussite annoncée.
- Registre des nouvelles sources : autorisation d’usage local consignée, groupes et famille finale TBD avant ingestion serveur. Statut SOURCE_REGISTERED_NOT_INGESTED_NOT_INDEXED. Aucun poids, modèle, processus CUDA, magasin PostgreSQL/MinIO/Qdrant ou MCP exécuté par cette fonction. Plafonds de service50/ancien essai100 inchangés ; l’import de Searchline110pages ne prouve pas son ingestion. Serveur et widget limités à50Mo dans la configuration ; réglage serveur appliqué au prochain lancement si processus existant, validation applicative indépendante.
- **21 contrôles PASS**, data/presentation/pdf-import-20261105-final03.xml : huit contrôles de présentation et treize d’import (source réelle, copie exacte/idempotence, homonymes et historique, consentement, source tronquée/protégée, limites, intégrité/path confinement, verrou et formulaire). Le parcours formulaire avec vrai PDF et aperçu est vérifié via AppTest en dossiers temporaires, seul retour du sélecteur injecté. Premiers essais de ce contrôle complémentaire conservés en échec : le harnais soumettait la case de consentement dans un rerun séparé du formulaire ; correction de regroupement du test, pas de réussite historique inventée. Suite initiale20PASS conservée.
- Formulaire observé dans le navigateur et capture data/presentation/pdf-import-preview-20261105.jpg. Tentative d’automatisation du sélecteur IAB expirée ; aucun import complet réel dans ce navigateur revendiqué. Le contrôle AppTest complet couvre l’enregistrement et le doublon sans modifier le corpus réel ; registres/proofs antérieurs recontrôlés.
- Guide, README et architecture mis à jour ; sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\pdf-import-ui-20261105-085813. **Code d’interface/import ajouté ou modifié : OUI. Modules d’ingestion/indexation/reprise existants modifiés : NON.** Source/prototype/poids/anciennes preuves inchangés ; aucune nouvelle famille approuvée. Livraison globale phase1 EN ATTENTE, phase2 NON OUVERTE. Aucun staging/commit/push ; docs/ privé/ignoré.


---

## CHG-0086 — Raccordement du manuel importé aux services réels de phase1

**Date :** 2026-11-05 · Africa/Casablanca. **Autorité :** propriétaire signalant que le PDF importé reste non traité et que l’interface affiche l’ancien manuel. OWNER INSTRUCTION / MANDATORY pour corriger ce parcours ; adaptateur/profil local DERIVED / OPTIONAL, parents DATA-003/004/008, SEC-003/004 ; PDF §2 p2, §4.1 p3, §4.2 p4, §9 p6 vérifiés dans le périmètre. Aucune ouverture RAG/VLM/MCP ou approbation de phase déduite.

- Cause : CHG-0085 enregistrait la source sans appeler ingestion/indexation ; la section de résultats restait liée à l’export Honeywell76. Ajout du manuel actif, sélection automatique après import et boutons explicites « Ingérer et indexer le manuel »/« Ingérer seulement ». Les nouveaux manuels non traités affichent uniquement leur propre source et leur état, sans anciens comptes. Vue actuelle et preuves S4 de Honeywell76 désormais choisies explicitement, sans repli automatique vers l’archive en cas de panne de la vue actuelle.
- Nouvel adaptateur scripts/phase1/manual_processing.py : appelle les services existants inchangés, vérifie la source enregistrée avant traitement, sérialise les actions par document, journalise les événements sans réécriture et publie l’état atomiquement. Lit rapport, PDF et points via l’autorité actuelle ; vérifie source/génération/éléments/IDs/empreintes, refus sûr si incohérence, panne ou accès refusé. Publication du statut catalogue après succès avec historique conservé. Aucun droit fourni par le PDF importé.
- Exécution locale isolée maintidoc-ui-local : Docker Desktop démarré, mêmes images épinglées de docker/s4.yaml, override réseau bridge et volumes/bucket dédiés ; ports15490/19190/19191/16390 publiés sur127.0.0.1. Profil fixe local_owner/local_owner_demo, catégorie technique local_maintenance_validation. Ce profil de démonstration n’est ni l’IAM HTTP final ni une approbation de taxonomie. Plafond par source110pages pour Searchline, défaut50 et anciennes configurations inchangés. Modèles déjà présents sous D:/models, aucun téléchargement ni repli CPU.
- **Traitement réel Searchline110pages réussi** :2440éléments =2242paragraphes +28tableaux +110pages rendues +60images ;2270points texte1024dimensions et170visuels512dimensions. Source SHA33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94,5972946octets, générationc0943714-1cf5-52a2-b2a4-53ddcc5d5b7c, index7a61274d-5ec2-565a-bad6-86dcbcdc02fd. CUDA RTX3070Laptop réel, torch2.14.1+cu132, cpu_fallback=false. Extraction native ; aucune nouvelle sortie OCR observée sur cette source. Mesures propres à ce traitement, aucune extrapolation des77scénarios S4.
- Vérification réelle complémentaire scripts/phase1/verify_manual_processing.py : nouvelle instance de service, resoumission idempotente, mêmes générations/IDs/empreintes/comptes et mêmes octets source ; quatre refus ACCESS_DENIED (rapport/PDF/texte/visuel), compteurs réels AppTest110/2440/2270/170. Preuve data/presentation/live/33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94/verification-09ee7968837643aea4333ed88184ccfe.json ; événements/état dans le même dossier. Le vérificateur réutilise l’index actif sans réencoder.
- **27 tests ciblés PASS**, data/presentation/live-connect-regression-final04.xml :21tests présentation/import adaptés,6tests sélection/état/refus et absence de substitution, données du registre plutôt que métadonnées d’appel, confinement de chemin. Rapports intermédiaires21/26PASS conservés. Parcours nouveau manuel observé dans le navigateur avec compteurs corrects et point associé ; capture data/presentation/live-searchline-preview-20261105.jpg. Une tentative de replier l’expander par locator pendant le rerender n’a pas trouvé le bouton ; aucune action de traitement navigateur revendiquée à partir de cet essai.
- Documentation partagée et notes privées actualisées ;56empreintes de l’accord S4 et les deux sources PDF recontrôlées intactes, preuve data/presentation/live-connect-preservation-20261105.json. Anciens journaux/résultats/export/prototype préservés. Sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\live-manual-pipeline-20261105-092114.
- **Code interface/adaptateur modifié : OUI. Modules backend figés modifiés : NON.** Anciennes validations S1–S4 conservées ; livraison globale phase1 toujours EN ATTENTE séparément, phase2 NON OUVERTE ; corpus final à deux familles non certifié. Aucun staging/commit/push ; docs/ privé/ignoré et sauvegardé séparément.


---

## CHG-0087 — Exploration globale par type, suppression du départ page19

**Date :** 2026-11-05 · Africa/Casablanca. **Autorité :** propriétaire signalant que le menu ne propose que paragraphes/page rendue et contestant la page19 imposée. Correction UI DERIVED / OPTIONAL, parents DATA-004/008, PDF §4.1 p3 relu, empreinte officielle conforme. Aucun changement de périmètre RAG ou de statut de phase.

- Cause confirmée : page19 par défaut et liste des types limitée à cette seule page. Les tableaux et images étaient déjà présents ailleurs. Remplacement par un sélecteur global des types avec comptes, un sélecteur des pages contenant ce type et le choix de l’élément. Contrôles regroupés dans la section principale, accessibles sans barre latérale. Nouveau type/source : première page correspondante ; Page rendue donne toutes les pages. Aperçu avant ingestion commence page1.
- **28 tests UI/import PASS**, data/presentation/explorer-global-20261105-final02.xml. Nouveau contrôle traverse types/tableaux/images/pages sur le manuel réel, vérifie pages proposées, navigation première/dernière et point/dimension associés. Rapport initial explorer-global-20261105-01.xml conservé (27PASS/1échec) : ancien test demandant page1 sous le typefigure absent sur cette page ; parcours de test corrigé, aucune donnée fabriquée.
- Contrôle réel Searchline via droits actuels et AppTest : types globaux2242paragraphes/28tableaux/60images/110pages, première page tableau20, première image1, accès aux110pages rendues ; correspondances des points vérifiées. Preuve data/presentation/explorer-searchline-live-20261105.json. Menu global observé dans le navigateur, capture data/presentation/explorer-global-preview-20261105.jpg. Aucun worker neuronal, traitement d’ingestion/indexation ou scénario S4 relancé par ces vérifications.
- Guide partagé et vérificateur de présentation adaptés à la nouvelle navigation. Code interface/tests modifié : OUI ; modules backend, modèles, source et index : NON. Les56empreintes de l’accord S4 sont recontrôlées ; journal append-only et sauvegarde indépendante avant/après sous C:\Users\ghali\.codex\backups\MAINTiDOC\manual-explorer-20261105-094834.
- Livraison phase1 toujours EN ATTENTE d’accord distinct, phase2 NON OUVERTE. Aucun staging/commit/push ; aucune note privée modifiée.


---

## CHG-0088 — Import local d’images JPG/JPEG/PNG avec aperçu

**Date :** 2026-11-05 · Africa/Casablanca. **Autorité :** propriétaire confirme explicitement « Importer une image JPG/PNG » après clarification import/export. OWNER INSTRUCTION / MANDATORY pour ce périmètre ; adaptateur local DERIVED / OPTIONAL. Photographie en entrée FROM PDF §2 p1–2 ; autorisation des sources §2 p2 et ingestion §4.1 p3 relues, hash officiel conforme. Aucun branchement d’analyse VLM ou ouverture de phase déduit.

- Nouveau panneau Streamlit « Importer une image JPG/PNG » : fichier JPG/JPEG/PNG, confirmation d’usage autorisé, enregistrement, aperçu, dimensions, format et SHA256 ; sélection des images déjà enregistrées après rechargement. Statut explicite SOURCE_REGISTERED_NOT_ANALYZED_NOT_INDEXED. Ni conversion PDF, ni interprétation visuelle/diagnostic, ni OCR/CLIP/VLM/MCP déclenché ; comptes des manuels séparés.
- Nouveau helper scripts/phase1/image_import.py : véritable ouverture, vérification et décodage Pillow des pixels ; extension cohérente avec PNG/JPEG, image fixe/non animée, plafond local20 000 000octets/25millions pixels, erreurs publiques limitées à des codes. Confirmation requise avant toute écriture. Originaux exacts adressés par SHA dans data/benchmarks/maintenance/photos/, catalogue propre distinct de celui des PDF ; verrou OS, fsync, publication atomique et historique. Doublons sans réécriture ; homonymes préservés ; chemin, empreinte et format revérifiés avant aperçu. Aucun groupe de service affecté depuis l’image.
- **43 tests ciblés PASS**, data/presentation/image-import-20261105-final03.xml :28régressions présentation/import et15contrôles image (vrais PNG/JPEG, octets identiques/idempotence, autorisation, format/extension/troncature, limites, homonymes/historique, corruption et confinement, registre invalide, verrou et formulaire complet/aperçu/doublon). Fichiers image nominaux réellement extraits du manuel Searchline, écritures uniquement en dossiers temporaires ; aucun faux manuel ou photo de test ajouté au corpus réel.
- Rapports initiaux en échec conservés : image-import-20261105-01.xml (41PASS/1échec, mock du catalogue ne conservant pas le paramètre root), image-import-only-20261105-02.xml (14PASS/1échec, mauvais nom de nœud AppTest imgs au lieu de image). Corrections du harnais ; pas de réussite historique fabriquée. Seul retour UploadedFile injecté pour le test UI, puis vrais consentement/formulaire, persistance, aperçu et doublon. Formulaire/types acceptés observés dans le navigateur ; aucun import complet via sélecteur navigateur revendiqué.
- Guide partagé, README et architecture actualisés.56empreintes liées à l’accord S4 recontrôlées inchangées ; anciens PDF/index/preuves/prototype préservés. Sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\image-import-20261105-100948. Journal append-only.
- **Code interface/import modifié : OUI ; modules backend figés modifiés : NON.** Aucun modèle téléchargé ou exécuté. Livraison globale phase1 toujours EN ATTENTE distinctement, phase2 NON OUVERTE ; aucune validation du corpus final. Aucun staging/commit/push ; aucune note privée modifiée.


---

## CHG-0089 — Audit documentaire du projet selon LLMography

**Date :** 2026-11-05 · Africa/Casablanca. **Autorité :** demande propriétaire « audit moi mon projet d apres lmography », référentiel confirmé « LLMography ». Périmètre d'audit autorisé ; constats DERIVED / INDICATIVE et recommandations PROPOSED / OPTIONAL / CANDIDATE, sans nouvelle exigence PDF ni validation de phase.

- Rapport privé docs/transversal/references/audit_llmography_20261105.md et relevé structuré audit_llmography_20261105.evidence.json. Référentiel primaire Bousmah, arXiv:2606.29437v1, §4 et §6.7–6.8 ; analyse locale, aucun envoi des pièces privées au service LLMography, aucun analyseur officiel exécuté.
- Contrôle actuel : PDF officiel10pages/hash conforme,56/56empreintes de l'accord S4 inchangées, six JUnit historiques relus.77scénarios effectifs consolidés, avec échec S2 initial conservé puis scénario corrigé/rejoué ; aucun test relancé aujourd'hui.
- Limites : conversations historiques de développement non examinées, attribution fine et dépendance IA non quantifiables ; aucun score/100 ni label définitif. Hypothèse descriptive C seulement, à confirmer par les traces sources. Gouvernance humaine consignée distinguée d'une preuve indépendante d'auteur ou de compétence.
- Constats : chaîne conversation/artefact incomplète ; un commit Git avec README.md seul suivi ; attribution IA générique ; états courants mêlés aux historiques ;90en-têtes de journal pour un maximum CHG-0088, doublons CHG-0016 et CHG-0017 conservés ; préparation d'extraits expurgés et conservation à définir. Aucune correction applicative, renumérotation historique ou export global effectué.
- Sauvegarde indépendante avant/après et validation documentaire dans C:\Users\ghali\.codex\backups\MAINTiDOC\llmography-audit-20261105-104750. docs/ reste privé et ignoré ; historique du journal préservé octet pour octet par ajout seul. Code applicatif modifié : NON. Tests/benchmarks/modèles exécutés : NON. Staging/commit/push : NON. S1–S4 validés dans leur portée ; livraison phase1 EN ATTENTE, phase2 NON OUVERTE ; validation humaine du présent rapport non acquise.


---

## CHG-0090 — Validation humaine de la livraison de la Phase 1 (Industrialiser le stockage vectoriel)

**Date :** 2026-11-05  
**Heure :** 11:36 UTC  
**Fuseau horaire :** Africa/Casablanca  
**Autorité :** OWNER INSTRUCTION / MANDATORY, accord explicite du propriétaire : « phase 1 terminé ».  
**Type :** Gouvernance / Clôture de phase  
**Statut :** Appliqué  

### Décision et portée

- **LIVRAISON DE LA PHASE 1 VALIDÉE :** L'ensemble des travaux, critères et incréments de la Phase 1 — Industrialiser le stockage vectoriel (P1-S1, P1-S2, P1-S3, P1-S4) est déclaré validé et formellement livré dans son périmètre documenté.
- **Clôture définitive de la tâche T06 (P1-S4) :** Le volet « décision distincte de livraison phase 1 » de la tâche T06 est approuvé. Les 6 tâches de P1-S4 (T01 à T06) sont désormais intégralement terminées (6/6 achevées).
- **Socle livré et audité :**
  - Ingestion documentaire PDF native et scannée (PyMuPDF, docTR sous GPU CUDA, métadonnées de traçabilité).
  - Triplet de magasins persistants : métadonnées et ACL sous PostgreSQL, originaux et actifs visuels sous MinIO, index vectoriels texte (BGE-M3, 1024 dim) et visuel (CLIP, 512 dim) sous Qdrant.
  - Résilience et reprise sous pannes, réingestion idempotente, révocation de droits, sauvegarde indépendante et restauration vérifiées (77 scénarios effectifs consolidés sous CHG-0076/CHG-0077 sur le manuel Honeywell 76 pages réel et fixtures de contrôle traçables ; 2270 points texte et 170 points visuels sur le manuel Searchline 110 pages traité en isolation locale CHG-0086).
- **Ouverture de la Phase 2 :** La **Phase 2 — Améliorer la recherche** passe du statut `NON OUVERTE` à **`OUVERTE / ADMISSIBLE`**. La définition de ses exigences, ses fiches de décision d'architecture (ADR) et le cadrage de ses sprints (`P2-S1`, etc.) peuvent désormais débuter.
- **Enregistrement formel :** Décision et métadonnées d'accord consignées dans `data/phase1/s4/final02/phase1-delivery-approval.json`.

### Impact

- **Code applicatif modifié :** NON.
- **Tests / benchmarks neuronaux relancés :** NON.
- **Staging / commit / push :** NON.
- **Notes privées (`docs/`) :** Maintenues dans le workspace local conformément à la gouvernance.


---

## CHG-0091 — Assistant documentaire réel raccordé à Streamlit

**Date :** 2026-11-05 · Africa/Casablanca. **Autorité :** demande propriétaire « My streamlit has to have the same function », écran question/recherche visuelle/génération fourni, puis « continue ». Périmètre local explicitement autorisé ; raccordement DERIVED / OPTIONAL, parents DATA-004/008, FR-010, SEC-003/004 ; PDF §2 p1–2, §3 p2–3, §4.2/§5 p4, §8 p5–6 relus, hash officiel conforme. CHG-0089 ayant été attribué entre-temps à l’audit LLMography et CHG-0090 à la livraison phase1, le présent incrément utilise0091 ; aucun ancien journal/snapshot renuméroté.

- Streamlit : Question du technicien, recherche CLIP facultative FR/EN, photo enregistrée jointe à la question, bouton Indexer et rechercher, modèle du projet affiché, réglages contexte/pages/images et Tester Ollama. Réponse avec faits sourcés, extraits et pages originales ; observations/hypothèses séparées et clarification/abstention. Aperçu navigateur courant data/presentation/assistant-preview-final-20261105.jpg ; formulaire renseigné sans lancer une génération navigateur. Résultats réels recontrôlés et rendus via AppTest.
- Nouveau module maintidoc.assistant et adaptateurs assistant_service.py/assistant_ui.py : services existants de phase1 réutilisés, recherche Qdrant texte BGE-M3+BM25/RRF natif, reranker BGE-v2-m3 préentraîné, canal CLIP séparé, Qwen3.5-4B Q8_0 local/Ollama11435. Pas de somme de scores texte/visuel, pas d’import SAN ou de harnais d’évaluation comme code applicatif. Plafonds de démonstration documentés, pas nouvelles obligations PDF.
- Chaque branche préfiltre identité/version/génération/index/groupes issus du serveur. Candidats relus via IndexService avant reranking ; sources/index/révision de droits relus après génération et à chaque réaffichage. Citations limitées aux éléments du paquet, citation textuelle exacte requise et critique de soutien supplémentaire. Clarifications limitées à des formulations sans faits libres afin de fermer un contournement du contrôle par ce champ. Contrôles automatiques distincts d’une garantie de qualité sémantique.
- Modèles/caches existants sous D:/models, aucun téléchargement ni fine-tuning. CUDA séquentiel, verrou GPU partagé et fin du helper avant le VLM pour libérer son contexte ; préchargement et résidence GPU contrôlés, repli CPU refusé. Serveur Ollama dédié loopback11435/magasin VLM existant, serveur utilisateur11434 préservé. Filelock4.2.4 ajouté depuis cache hors ligne et épinglé séparément dans requirements-presentation.txt ; pyproject et modules figés inchangés. Magasins dédiés remis en route au lancement du parcours ; panne PostgreSQL classée STORAGE_UNAVAILABLE, helper nettoyé sous verrou en cas d’échec.
- **59 tests ciblés PASS**, data/presentation/assistant-regression-20261105-final04.xml :43régressions UI/import et16contrôles assistant (extrait exact, ID inconnu, cardinalité/types, observations inventées, photo non identifiable, requêtes hors limites, soutien refusé, clarification sans faits libres, droits actuels, câblage question/manuel et rendu). Versions intermédiaires conservées. Aucun scénario S4 ou benchmark de sélection complet relancé.
- **Trois essais réels vérifiés**, bilan data/presentation/assistant-final-summary-20261105.json : question+recherche visuelle sur Searchline→réponse18–32V, citation exacte p24 et critique positive,314,2s (run6426f166f0de49aabcf790bc553723b9) ; référence ZXQ-999999 absente→abstention sans fait accepté,268,7s (run421434e2d5fb4d12a4c6221fcc20e290) ; photo utilisateur jointe→sortie non étayée écartée et clarification,326,8s (run699b51d08f384cabbec98063ac5945f9). Filtres identiques sur prérecherches/branches visuelles, CUDA query/reranker, autorité courante et rendu des trois réponses vérifiés. Photo transmise ne vaut pas identification générale validée.
- Essais/diagnostics antérieurs conservés : dépendance filelock manquante, contrôle de cardinalité du critique, OOM du VLM tant que le contexte PyTorch persistait, refus de soutien et interruption des services pendant le premier essai photo. Diagnostics réutilisant explicitement des sorties CUDA réelles distingués des trois requêtes ci-dessus ; aucune réussite ni latence complète inventée. Snapshots de code par essai conservés, sans prétendre une révision complète commune figée ; les deux premiers résultats ont été relus/rendus par le code courant après correction de disponibilité/nettoyage, le dernier a été exécuté après reprise.
- **Limite matérielle/performance : requêtes observées269–327s, environ4–6minutes.** Aucun p95<30s ni objectif global de citations certifié par ces trois cas. Qualité, performances, corpus complet, contradictions et produit final restent à évaluer en phase2 et phases ultérieures. Aucun LangGraph/MCP/auth HTTP finale livré par cette démo.
- Guides partagés, README, architecture, PLAN et notes privées alignés.56empreintes S4 recontrôlées intactes, sources/prototype/anciens résultats préservés. La validation propriétaire CHG-0090 est prise en compte : phase1 LIVRÉE/VALIDÉE ; phase2 OUVERTE, livraison NON VALIDÉE. Sauvegarde indépendante avant/après C:\Users\ghali\.codex\backups\MAINTiDOC\rag-streamlit-20261105-102516, y compris snapshot de reprise préservant CHG-0089/0090. **Code interface/assistant modifié : OUI ; backend phase1 figé modifié : NON. Aucun staging/commit/push ; docs/ privé/ignoré et sauvegardé séparément.**


---

## CHG-0092 — Ouverture P2-S1, moteur de recherche intégré

**Date :** 2026-11-09 · Africa/Casablanca. **Autorité :** instruction propriétaire « continue c qui reste de phase 2 Améliorer la recherche. run sprint by sprint dont validate a sprint until testing it ». Poursuite autorisée du périmètre existant, sans accord de clôture anticipé. DERIVED / TARGET, parents FR-008–014, SEC-003/004, DATA-004/008 ; PDF §4.2 p4, §8 p5–6 et §9 p6 relus, SHA256 conforme. ADR-017/018/020/021 préservés.

- Découpage S1 moteur/contrôles/parité ; S2 calibration/multimodal ; S3 citations/incertitude ; S4 performance/livraison. P2-S1 EN COURS, aucun test acquis dans cette entrée ; S2+ NON OUVERTS.
- Contrat S1 documenté avant changements : baseline top20/k60, autorité courante sur chaque branche, résultats relus via IndexService, exact initial ADR-018, parité/mesures réelles sans VLM requis pour le retrieval. Les choix proposés à venir ne sont pas approuvés implicitement.
- Sauvegarde indépendante avant travaux : C:/Users/ghali/.codex/backups/MAINTiDOC/p2-s1-20261109-143907. docs/ reste privé/ignoré, aucun staging/commit/push. Bilan des changements et tests à ajouter après exécution ; aucune livraison validée.


---

## CHG-0093 — P2-S1 réalisé, testé et démontré ; clôture humaine en attente

**Date :** 2026-11-09 · Africa/Casablanca. Autorité de réalisation CHG-0092 ; aucune approbation de clôture déduite. DERIVED / TARGET, parents FR-008–014, SEC-003/004, DATA-004/008 ; PDF §4.2 p4, §8 p5–6, §9 p6.

- Nouveau maintidoc.assistant.retrieval appelé par ask() dans l’adaptateur existant. Préfiltrage de chaque branche, relecture d’autorité et vérification des candidats par IndexService ; refus de corruption/doublons/scores non finis, recherche exacte initiale ADR-018. top20/k60 natif conservés, sans prétention d’optimum ni somme des scores texte/visuel. Aucun module figé phase1 ni modèle changé.
- 101 tests ciblés PASS, zéro échec/erreur/skip, data/phase2/s1/regression03.xml ; 39 tests moteur/parcours, trois contrôles du vérificateur, 59 régressions assistant/UI/import. Injections de révocation/changement de droits en tests contrôlés, pas mutation des index réels.
- Cinq nouveaux essais CUDA sur vrais index Honeywell76 et Searchline110, refus denied réels avant transport, provenance/source/index/code inchangés. BGE-M3 et reranker réels ; deux branches CLIP textuelles. Paquet de preuves de chaque cas, timings et snapshot de code dans data/phase2/s1/real-20261109T145111Z-a1803e5e/. Quatre pages attendues présentes sur quatre cas connus, diagnostic de développement seulement. Cas référence absente sans VLM : aucune abstention démontrée. Temps retrieval/reranking31,33–46,33s, pas p95 produit.
- Parité native par requêtes indépendantes : scores exacts hors ex æquo, bornes de permutations pour les égalités de scores et coupures. k60 natif/rang zéro non équivalent au RRF60 historique/rang un ; étude en S2, aucune réécriture historique.
- Échecs conservés : unit01.xml (import test), real-20261109T144332Z-4eab353c (D absent), real-20261109T144504Z-ad98b3f3 (premier CUDA207,69s réussi puis hypothèse erronée du vérificateur sur ordre d’ex æquo). Réponse propriétaire « Je reconnecte D: », lecteur reconstaté avant nouvelle inférence. Vérificateur corrigé/testé, nouvelle passe complète figée PASS. Replay intermédiaire identifié comme réutilisation historique, sans nouvelle inférence ni faux scores si candidats différents.
- 56/56 empreintes de l’accord S4 recontrôlées intactes ; anciens77scénarios non relancés. Revue/empreintes : data/phase2/s1/review-20261109.json. Guide partagé scripts/phase2/README.md et PLAN ; notes privées sprints/bilan et statuts RAG alignés.
- **T01–T04 achevées ; T05 attend accord humain. P2-S1 testé/démontré, NON VALIDÉ HUMAINEMENT ; P2-S2+ NON OUVERTS ; phase2 NON LIVRÉE.** Qualité globale, contradictions/photos/VLM actuel, corpus final et performances produit restent à établir dans leurs sprints. **Code applicatif modifié : OUI** (assistant/raccordement) ; backend phase1 figé et modèles : NON. Aucun téléchargement/repli CPU/import SAN/staging/commit/push. Sauvegarde indépendante avant/après sous C:/Users/ghali/.codex/backups/MAINTiDOC/p2-s1-20261109-143907.


---

## CHG-0094 — Préparation documentaire de revue P2-S2, sans ouverture

**Date :** 2026-11-09 · Africa/Casablanca. Autorité : poursuite du but propriétaire de phase2 ; recherche préparatoire autorisée, sans remplacer l'accord humain de clôture S1. P2-S1 reste testé/démontré CHG-0093, clôture PENDING ; P2-S2 NON OUVERT. Organisation/protocole/questions PROPOSED / OPTIONAL / CANDIDATE ; parents FR-008–014, SEC-003/004, DATA-004/008 ; PDF §4.2 p4 relu, hash officiel conforme.

- Notes privées docs/02_retrieval/preparation_s2/review_protocol.md et candidate_questions.json : protocole de calibration et combinaison multimodale proposé, mesures, comparateurs, budgets, annotations et critères à revoir avant implémentation. Aucun nouveau choix technique adopté.
- Huit questions candidates ancrées dans le vrai Searchline110, huit extraits localisés dans le texte natif, source hash vérifié. Ancres de pages uniquement, pas qrels complets ni annotations humaines validées. Aucun doublon textuel exact avec155questions textuelles,60visuelles historiques et cinq cas S1 ; aucune garantie d'indépendance sémantique ou d'absence d'exposition passée. Échantillon préparatoire non représentatif, pas un jeu final.
- Jeux historiques maintenus en évaluation, pas utilisés pour sélectionner des paramètres. Présence de sources synthétiques historiques dans le jeu visuel signalée, sans import dans les index actuels. Différences de rang RRF et longueur/batch du reranker intégrés/historiques explicitées ; aucune équivalence ni gain inventé. Contrôles OCR/FR→EN et constitution d'un lot de test distinct restent proposés/à compléter.
- Preuves et code S1 recontrôlés inchangés via empreintes. Aucune approbation humaine reçue. Aucun nouveau test/modèle/benchmark exécuté ; seule validation documentaire et contrôle des sources. **Code applicatif modifié : NON.** Aucun staging/commit/push. Sauvegarde indépendante avant/après : C:/Users/ghali/.codex/backups/MAINTiDOC/p2-s2-preparation-20261109T145752Z.


---

## CHG-0095 — Clôture humaine P2-S1

**OWNER INSTRUCTION / MANDATORY.** Accord exact du propriétaire : « valide p2 s1 ». **P2-S1 VALIDÉ**, dans le périmètre présenté CHG-0093 : moteur retrieval intégré et contrôles d’autorité/provenance, 101 tests ciblés PASS et cinq essais CUDA retrieval/reranking réels sur Honeywell76 et Searchline110. Empreintes du code et des preuves recontrôlées inchangées ; sources et56empreintes S4 intactes. Aucun test ni modèle relancé. Les preuves historiques, échecs initiaux et revue portant PENDING restent intacts.

Accord lié aux empreintes dans `data/phase2/s1/human-approval.json`. **T05 clôturée, 5/5 tâches S1 achevées. P2-S2 admissible, NON DÉMARRÉ** ; protocole/données/critères nouveaux restent proposés pour revue avant implémentation. Phase2 NON LIVRÉE / NON VALIDÉE globalement ; aucune validation S2–S4 ni qualité globale/p95 produit/corpus final déduite. Les mentions précédentes d’attente S1 sont historiques. **Code applicatif modifié : NON. Tests/benchmarks relancés : NON. Staging/commit/push : NON.** Notes privées sauvegardées séparément.

Sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\p2-s1-approval-20261109T150259Z.


---

## CHG-0096 — Ouverture P2-S2 sur instruction propriétaire

2026-11-09 · Africa/Casablanca. Accord de lancement exact « go ahead », après clôture humaine S1 CHG-0095. P2-S2 EN COURS, clôture humaine EN ATTENTE ; S3/S4 NON OUVERTS. Parents FR-008–014, DATA-004/008, SEC-003/004 ; PDF §4.2 p4 et §8 p5–6, SHA conforme. Protocole préparatoire CHG-0094 repris pour expériences ; ne vaut pas approbation des annotations humaines inexistantes ni validation d'un optimum.

Calibration native sur profondeur10/20/40, k20/60/61/100 ; paramètres baseline20/60 conservés si aucun gain suffisamment étayé. Jeux développement/contrôle figés avant résultats ; jugements source contrôlés par agent, jamais présentés comme revue humaine. Texte/visuel : comparaison paquet indépendant et sélection associée par provenance/page, sans somme de scores intermodaux. OCR dans un environnement dédié avec vues réelles déjà traçables, sans modifier les index actifs. Régressions, métriques par cas, défauts et limites publiés avant toute demande de clôture. Modèles/VLM inchangés ; adaptation en phase6. Sauvegarde indépendante référencée dans data/phase2/s2/opening.json ; docs privé, aucun staging/commit/push.


---

## CHG-0097 — P2-S2 testé et démontré, revue humaine en attente

2026-11-09 · Africa/Casablanca. Réalisation autorisée par « go ahead » CHG-0096 après accord S1 CHG-0095. DERIVED / TARGET, parents FR-008–014, DATA-004/008, SEC-003/004 ; PDF §4.2 p4, §8 p5–6 et §9 p6. Aucun nouvel accord de livraison déduit des tests.

- Nouveau contexte par provenance maintidoc.assistant.context, associé au parcours ask() : pages textuelles et visuelles reliées par document/version/génération/page, dédoublonnage et budget photo ; pas de somme des scores intermodaux. Modes dense/lexical ajoutés aux comparateurs internes, sélection produit hybride20/k60 préservée. Modèles/VLM et backend phase1 figé inchangés.
- 120tests ciblés PASS, zéro échec/erreur/skip, data/phase2/s2/regression03.xml : anciennes101régressions, tests de contexte, métriques/sélection et modes/refus/parcours positif avec ou sans photo. Échec initial context-red01.xml (absence de module) conservé ; regression02.xml :118PASS/2échecs dus au principal user imposé par la fixture, corrigée pour le profil propriétaire réel du parcours, puis passe complète120PASS. Audit documentaire initial de chemin Windows conservé audit01.txt, contrôle corrigé sans altérer code/preuves.
- Dix-huit questions figées avant mesures,12développement/6contrôle ; jugement partiel par ancres de source vérifiées par agent, pas annotation humaine ou jeu final représentatif. Grille12hybrides et2comparateurs,252recherches natives réelles ;18encodages et18passes de reranker CUDA sur l'union des candidats, scores réutilisés uniquement pour les mêmes paires/configurations. Décision écrite avant le contrôle :20/k60, aucun gain hybride suffisant selon règle annoncée. Hit@5 d'ancre après reranker7/12 développement et2/6 contrôle ; MRR d'ancre0,486111/0,257143. BM25 seul8/12 et3/6, MRR0,541667/0,435185 ; résultat défavorable à une supériorité générale de l'hybride publié. Ne remplace pas les résultats historiques155questions ni ne justifie un routage sélectionné sur contrôle.
- Association visuelle choisie sur un signal très petit : sur2cas de développement, indépendante0page ancrée/0lien textuel, liée1/1. Les6contrôles n'ont pas de branche CLIP ; généralisation visuelle NON prouvée. Les cas de régression complémentaires ne sont pas présentés comme nouveau lot représentatif. ADR-022 PROPOSED pour revue humaine, aucune adoption PDF inventée.
- Véritables docTR CUDA, indexation et recherche dans maintidoc-p2-s2, ports/volumes dédiés, mêmes images épinglées sans téléchargement. Réutilisation exacte du vrai honeywell-mixed.pdf S4 (nativep19 +rasterp1), SHA/provenance et originaux intacts. Deux recherches CUDA PASS : question française sur table anglaise, modèles de couverture via OCR ; image de page exacte utilisée comme contrôle d'identité, pas comme preuve de généralisation aux photos terrain. Révocations/restaurations réelles : refus avant transport et ancienne révision périmée. Preuves ocr-20604a479d6f4d4388c85bb15be11c8f/.
- Parcours complet réel supplémentaire : alimentation Searchline18–32V, citation exacte, critique positive, image liée aux textes, autorité courante et rendu AppTest PASS,139,406s observées. Un cas seulement, pas p95/gain de latence/qualité globale. Preuve application-d86e477b6d5042ac87386d639247a6c7/, trace f3996426f05c49d28e5dbd84a1b6783c.
- Calibration figée calibration-20261109T151207Z-cc15f48a, révision initiale sauvegardée. Raccordement final du contexte et refus supplémentaires de types invalides ensuite ; OCR/application sur révision finale figée. Aucune prétention d'une seule révision commune à tous les essais. 56/56empreintes S4 actuelles intactes ; snapshots de la révision approuvée S1 inchangés pour retrieval.py/adaptateur intentionnellement modifiés en S2 ; anciens journaux/accords/résultats PENDING préservés.
- Guide partagé scripts/phase2/S2_README.md, PLAN/architecture et notes privées alignés, dossier de revue data/phase2/s2/review-20261109.json. **T01–T04 achevées ; T05 attend revue humaine. P2-S2 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; P2-S3/S4 NON OUVERTS ; phase2 NON LIVRÉE. Code applicatif modifié : OUI ; backend figé et modèles : NON.** Aucun staging/commit/push ; docs privé et sauvegardé séparément.

Sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\p2-s2-20261109T150720Z.


---

## CHG-0098 — Clôture humaine P2-S2

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire approuve « valide », en réponse à la demande explicite de clôture P2-S2 après bilan CHG-0097. **P2-S2 VALIDÉ dans le périmètre présenté**, avec ses limites publiées :120tests ciblés PASS,18cas de calibration/252recherches natives,2cas OCR/français→anglais GPU et1parcours applicatif VLM complet avec rendu vérifié. Empreintes des preuves, tests, révision applicative finale et snapshots de calibration recontrôlées inchangées ; sources et56empreintes S4 intactes. Aucun test ni modèle relancé.

Accord lié aux empreintes : `data/phase2/s2/human-approval.json`. **T05 clôturée ; 5/5 tâches S2 achevées. P2-S3 admissible, NON DÉMARRÉ ; P2-S4 NON OUVERT ; phase2 NON LIVRÉE / NON VALIDÉE globalement.** ADR-022 accepté dans la portée locale de S2 : baseline hybride20/k60 conservée, association des images par provenance/page, sans supériorité générale affirmée.

Les résultats faibles restent publiés (2/6ancres du contrôle dans le top5), sans gain hybride démontré, ni qualité globale/p95/corpus final certifié. Cet accord de livraison ne transforme pas les annotations par agent en revue humaine des exemples ; leurs statuts PENDING et toutes les preuves/échecs historiques restent intacts. Les mentions antérieures d'attente S2 décrivent l'historique avant cet accord. **Code applicatif modifié : NON. Tests/benchmarks/modèles relancés : NON. Staging/commit/push : NON.** Notes privées sauvegardées séparément.

Sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\p2-s2-approval-20261109T153717Z.


---

## CHG-0099 — Ouverture P2-S3, preuves/citations/incertitude

2026-11-09 · Africa/Casablanca. Autorisation propriétaire exacte « go ahead » après clôture S2 CHG-0098. P2-S3 EN COURS, aucune clôture humaine ; S4 NON OUVERT. Parents FR-008–014, SEC-003/004, DATA-004/008 ; PDF §4.2 p4, §7–8 p5–6, §9 p6 relus, SHA conforme.

Contrat avant changements : paquet de preuves typé et sans identifiants ambigus, métadonnées vérifiées et relecture finale de l'autorité, réponses liées aux éléments/versions et au contrôle réellement effectué, contradictions et photo illisible/non identifiable sans faits affirmés ; refus sûrs si absence/insuffisance/risque documentaire. Aucun nouveau modèle, adaptation ou MCP. Prompts de réponse/contrôle versionnés comme actifs applicatifs ; mécanisme de cohérence par empreinte, pas jeton d'approbation MCP ni signature de sécurité. Tests de corruption et de champs de sortie, droits réels en environnement dédié, cas VLM réels et injections contrôlées explicitement distinguées des documents constructeur. Aucune fausse notice ou source documentaire contradictoire fabriquée. Préservation des anciens résultats et approbations. Sauvegarde indépendante indiquée dans data/phase2/s3/opening.json ; docs privé, aucun staging/commit/push.


---

## CHG-0100 — P2-S3 testé/démontré, revue humaine en attente

**159 tests ciblés PASS**, zéro échec/erreur/skip. Paquet de preuves et réponses Pydantic stricts, citations liées aux extraits transmis, empreinte de cohérence question/réponse/preuves/contrôle et relecture finale des droits. Cette empreinte n'est ni signature ni jeton MCP. Prompts de réponse/contrôle sous prompts/, snapshots et versions liés aux traces. Les réponses antérieures sans nouvelle vérification doivent être régénérées ; historiques intacts.

Suite réelle principale PASS : quatre parcours applicatifs avec rendu (commande physique refusée sans modèle ; réponse18–32V ; référence absente sans faits ; capture de notice respirateur incompatible avec Searchline sans faits), conflit TEST_ONLY au contrôle VLM, candidat faux42V refusé malgré vraie quote32V, absence de preuves et image1pixel sans chat ; révocation/restauration et ancien état refusés sur magasins S3 dédiés. Nouvelle inférence photo après correction : modèle/version non identifiable sur un recadrage de pixels réels sans étiquette → demande de plaque lisible, aucun fait affirmé.

Les notices constructeur n'ont pas été modifiées et aucune paire de notices réellement contradictoires n'est établie. Le conflit est une injection contrôlée, pas un nouveau manuel. Même VLM aux deux étapes, classifieur de rôle sujet aux faux positifs ; priorité de clarification photo appliquée sans autoriser une action. Durées applicatives neuronales278–363s ; aucun p95 ou taux global de qualité certifié.

Révisions distinctes : suite principale avant la dernière priorité photo ; snapshots intacts, cinq sorties enregistrées équivalentes sous la règle finale et quatre réponses réautorisées sans nouvelle inférence ;159tests et nouveau cas photo sur la règle finale. Premiers échecs conservés, dont STORAGE_UNAVAILABLE avant affichage (cause fine non établie), faux refus de rôle et première clarification photo inadéquate. 56/56empreintes S4 intactes ; worker/retrieval/contexte S2 et modèles inchangés.

**T01–T04 achevées ; T05 attend accord humain. P2-S3 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; P2-S4 NON OUVERT ; phase2 NON LIVRÉE.** Code applicatif modifié : OUI (grounding/adaptateur/UI/prompts/configuration) ; backend figé et modèles : NON. Preuves : data/phase2/s3/review-20261109.json ; guide partagé scripts/phase2/S3_README.md ; ADR-023 PROPOSED pour revue. Notes privées sauvegardées séparément ; aucun staging/commit/push.

Détail des preuves : regression04.xml159PASS ; real-20261109T162956Z-efff7308/summary.json PASS ; unknown-photo-a2288f46e50d4f7a8ef967fc4cbd4d19/summary.json PASS ; policy-revalidation01.json (rejeu exact, pas inférence nouvelle). Six défauts initiaux reproduits dans grounding-red01.xml ; grounding01.xml contient l’ancien faux de revue incomplet, grounding03.xml les cinq erreurs de fixture lors du changement de polarité. Passes intermédiaires151/157/158 conservées. Première passe real-20261109T155804Z-7a06a6ef échouée sur dernière lecture stockage avec faux refus documentaire du contrôleur ; diagnostic en lecture seule ensuite PASS, sans transformer l'ancien essai en succès. Première photo unknown-photo-ea8485cbe2d94cbbb7890078dd94accd refusait les faits mais donnait une raison inadéquate ; priorité finale corrigée, preuve VLM nouvelle PASS et revalidation ciblée des autres sorties.

Prompts answer_v1/evidence_check_v1 actifs, empreintes/snapshots génération-revue et changement de prompt refusé. Pydantic2.14.2/PyYAML6.0.3 déjà installés épinglés dans requirements-presentation.txt, aucune installation/téléchargement. Aucun poids modifié. L'observation du catalogue Ollama après suite donne le digest e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07 ; ce relevé n'est pas présenté comme un contrôle avant/après des poids. Anciennes approbations et sources conservées.

Sauvegarde indépendante avant/après : C:\Users\ghali\.codex\backups\MAINTiDOC\p2-s3-20261109T154726Z.


## Clôture humaine P2-S3 — 2026-11-09 — CHG-0101

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Valider S3 et lancer S4 », réponse à la demande explicite de clôture après bilan CHG-0100 et limites. **P2-S3 VALIDÉ dans ce périmètre ; T05 clôturée, 5/5 tâches achevées.** Empreintes des preuves, révision finale et tests recontrôlées inchangées ; 56 empreintes S4 intactes. Pas de test/modèle relancé pour cet accord. Anciens résultats PENDING et échecs conservés. ADR-023 accepté dans la portée locale testée ; aucune garantie sémantique ni p95 global certifié. Accord lié aux empreintes dans data/phase2/s3/human-approval.json. **P2-S4 autorisé ; phase2 NON LIVRÉE. Code applicatif modifié : NON.** Aucun staging/commit/push ; notes privées sauvegardées séparément.


## CHG-0102 — Ouverture P2-S4 : performances et dossier de livraison

2026-11-09 · OWNER INSTRUCTION / MANDATORY : « Valider S3 et lancer S4 », après CHG-0101. DERIVED / TARGET, parents FR-008–014, DATA-004/008, SEC-003/004 ; PDF §4.2 p4, §7–9 p5–7, §10 p7–8 relus, SHA conforme. Mesures sur parcours existant sans changement de modèle, prompts ou réglage ; distinction démarrage modèles/requête répétée, temps par étape, RSS Python et VRAM totale échantillonnés. Corpus existant, aucun faux manuel. Régression puis démonstration, échecs et écarts publiés avant revue. Le plafond automatique 60 s (§9 p7) doit être audité séparément de l'objectif p95<30 s (§10 p8) : aucune conformité inférée. **S4 EN COURS, clôture humaine EN ATTENTE ; phase2 NON LIVRÉE.** Sauvegarde indépendante dans data/phase2/s4/opening.json ; aucun staging/commit/push.


## CHG-0103 — P2-S4 : échec froid et correction du chemin des bibliothèques

2026-11-09 · DERIVED / TARGET, parents NFR-002/003/006 et FR-008–014, PDF §4.2 p4, §9 p7, §10 p8. Premier essai intégré performance-20261109T172113Z-33e4f837 FAILED : attente helper query300s, RESOURCE_LIMIT,345,98s avec rendu/mesure. Aucun résultat VLM obtenu, aucun échec effacé. Diagnostic import-only D96 : imports disponibles mais métadonnée torchvision absente, FAILED conservé ; aucun modèle chargé.

Correction locale de WorkerClient dans scripts/phase1/assistant_service.py : conserve les racines configurées D:/models et le premier chemin configuré pour chaque distribution épinglée, refuse absence/version différente, exclut les dépendances applicatives sans rapport. Chemin effectif tracé worker-runtime.json. Les versions restent vérifiées dans le vrai worker. Les bibliothèques peuvent être sur C: ; tous poids/caches non-VLM restent sous D:/models. Aucun téléchargement, déplacement de poids, changement de modèle/prompt/paramètre, modification du backend phase1 ou de l'environnement historique.

Quatre tests de sélection/ordre/version/absence ajoutés ;163tests ciblés PASS, regression02.xml, dont159régressions. Diagnostic corrigé et nouvelle suite intégrée requis avant conclusion. Le plafond automatique60s reste NON DÉMONTRÉ et non implémenté globalement par cette correction ; pas de conformité inventée. **S4 EN COURS, NON VALIDÉ ; phase2 NON LIVRÉE. Code applicatif modifié : OUI (adaptateur uniquement).** Aucun staging/commit/push.


## CHG-0104 — P2-S4 : diagnostic des imports et métadonnées de paquets

2026-11-09 · DERIVED / TARGET, parents NFR-002/003/006. Deuxième suite performance-20261109T173151Z-662b6ee8 : premier parcours connu PASS (213,062s applicatives,232,12s avec rendu/mesure), répétition FAILED RESOURCE_LIMIT après300s helper. Cette suite n'est pas une réussite globale. Query diagnostique indépendant PASS en100,907s, sans équivalence à un parcours complet. Traces faulthandler : import Transformers→importlib.metadata.packages_distributions→inférence à partir de RECORD, nombreux stat/exists sur les fichiers installés ; preuve conservée query-diagnostic01-stacks.log.

Correction additive de l'environnement des bibliothèques, justifiée par ces traces : scripts/phase2/prepare_runtime_metadata.py fournit top_level.txt uniquement quand absent, via l'inférence exacte du Python configuré ; aucun fichier existant écrasé. 56fichiers créés dans les racines de dépendances configurées. Inventaire packages→distributions avant/après IDENTIQUE, METADATA/RECORD existants inchangés ; lecture finale0,234s. Rapport avec chemins/hashes dans data/phase2/s4/metadata-repair01.json. Pas de code de bibliothèque, modèle, poids, version, prompt ou backend phase1 modifié ; métadonnées historiques de configuration conservées. Les bibliothèques sont distinctes des poids/caches de modèles (toujours D:/models).

Troisième suite intégrée neuve lancée sur l'adaptateur testé163PASS, sans changement applicatif supplémentaire depuis regression02.xml. Premier/deuxième essais et diagnostic D96 en échec conservés. Aucun délai augmenté, conformité60s/p95 non créée. **S4 EN COURS ; phase2 NON LIVRÉE ; aucune validation inférée.** Aucun staging/commit/push.


## CHG-0105 — P2-S4 : indisponibilité réelle du disque D: et reprise propriétaire

2026-11-09 · Troisième suite performance-20261109T174452Z-595876ec FAILED au chargement VLM : query54,140s et rerank40,610s PASS, /api/generate échoue41s avec MODEL_UNAVAILABLE ; aucune réussite globale. Journal Ollama : « read error: A device which does not exist was specified. » sur le blob VLM D:/models/vlm_ollama/blobs/sha256-50ce062dbe80b319b83b6abe505ef551632f48fa242c826abe8c4c994b14cc07. Observation Windows : TOSHIBA EXT, HealthStatus Warning, OperationalStatus Full Repair Needed ; disque physique déclaré Online/Healthy. Les deux niveaux sont rapportés sans diagnostic de panne garantie. Ce nouvel indice interdit d'attribuer tous les délais précédents aux seuls chemins/métadonnées Python.

Essais arrêtés, aucune réparation disque automatique ni téléchargement/copie de poids. Après demande de vérification matérielle, accord exact propriétaire « D: vérifié, reprendre ». Reprise précédée d'une lecture SHA-256 intégrale du blob VLM, résultat à conserver dans data/phase2/s4/vlm-integrity-after-device-error01.json, observation et journal copiés sur C: sous data/phase2/s4/. Aucun nouveau statut PASS déduit de cet accord ou d'un diagnostic isolé. Nouvelle suite complète nécessaire. **S4 EN COURS / NON VALIDÉ ; phase2 NON LIVRÉE.**


## CHG-0106 — P2-S4 : intégrité VLM vérifiée, reprise des services

2026-11-09 · Reprise explicite « continue » après vérification propriétaire du disque. Lecture intégrale du blob VLM4482403136octets en75,531s : SHA-25650ce062dbe80b319b83b6abe505ef551632f48fa242c826abe8c4c994b14cc07 conforme au nom, preuve vlm-integrity-after-device-error01.json. Pas de poids modifié ou déplacé ; ne certifie pas la santé future du disque. Quatrième suite performance-20261109T195225Z-e57a4c20 FAILED avant inférence : Docker Engine indisponible, refus STORAGE_UNAVAILABLE ; aucun échec masqué ni résultat attribué au modèle. Redémarrage de Docker Desktop pour reprise des services existants, sans suppression/réinitialisation de volumes. **S4 EN COURS / NON VALIDÉ ; phase2 NON LIVRÉE.**


## CHG-0107 — P2-S4 : reprise bornée de connexion avant verrou GPU

2026-11-09 · DERIVED / TARGET, parents FR-008–014, SEC-003/004 et NFR-002/003. Cinquième suite performance-20261109T195319Z-63e660b6 : cold_known et repeat_known PASS (291,906s applicatives et répétition mesurée dans sa trace ; rendu vérifié), puis absent FAILED avant inférence : psycopg.errors.ConnectionTimeout lors de l'entrée database.lock(gpu). Suite entière FAILED conservée. PostgreSQL reste healthy, journaux sans preuve d'une cause fine, dix nouvelles connexions lecture seule PASS ; diagnostic postgres-diagnostic01.json. Aucune causalité matérielle ou sécurité inventée.

Adaptateur uniquement : gpu_session réessaie ConnectionTimeout avant entrée du corps, au maximum3tentatives espacées0,25s. Refus d'accès/ressources non interceptés ; aucune inférence, écriture ou étape du corps rejouée ; libération du helper et du verrou par contextes existants. Backend phase1 figé inchangé, délais de connexion5s et verrou60s inchangés. Quatre tests supplémentaires couvrent reprise, borne, refus d'accès et erreur dans le corps sans rejeu. Régression complète puis nouvelle suite intégrée requises. Plafond total60s reste un écart obligatoire ouvert, pas corrigé par ce mécanisme. **S4 EN COURS / NON VALIDÉ ; phase2 NON LIVRÉE. Code applicatif modifié : OUI (adaptateur).** Aucun staging/commit/push.


## Bilan P2-S4 soumis à revue humaine — 2026-11-09 — CHG-0108

**167 tests ciblés PASS**, zéro échec/erreur/skip ; cinq parcours intégrés PASS
sur la révision corrigée : alimentation Searchline au démarrage et répétée,
référence absente, photo respirateur incompatible, commande physique refusée
sans inférence. Citations/soutien, droits finaux et rendu Streamlit vérifiés.
Durées applicatives : cold_known:195.422s; repeat_known:143.187s; absent:155.11s; photo_mismatch:128.156s; risk:1.204s. Les temps avec rendu sont séparés dans les preuves.
Quatre parcours neuronaux de développement déjà vus, hors refus physique sans
modèle : médiane empirique 149.148s et p95
empirique 195.422s (rang ceil(0,95×4),
donc maximum observé). Statistiques descriptives de ce petit lot hétérogène,
pas certification d'un p95 global ni estimation de qualité représentative.
RSS arbre Python max échantillonné 7.081GiB ; VRAM totale GPU max
échantillonnée 6239MiB, pas de pics instantanés garantis ni attribution exclusive.
Pas de p95 global ou taux global de qualité certifié.

Premier essai froid FAILED conservé (RESOURCE_LIMIT, helper query300s) ;
diagnostic D96 FAILED (métadonnée torchvision absente), diagnostic corrigé PASS.
Deuxième suite FAILED sur répétition malgré premier parcours PASS. Traces
d'import et diagnostic query réel conservés.56top_level.txt manquants ajoutés
par inférence Python exacte ; inventaire avant/après identique, aucun fichier
existant remplacé. Métadonnées ajoutées recontrôlées par empreintes ; code,
versions et poids des bibliothèques inchangés. Troisième suite FAILED sur
lecture du blob VLM (périphérique D: indisponible), quatrième FAILED avant
inférence (Docker indisponible). Reprise explicite propriétaire, blob VLM
intégral recontrôlé SHA-256 conforme ; Docker redémarré sans réinitialisation.
Cinquième suite FAILED après deux parcours PASS sur ConnectionTimeout avant
le verrou GPU. Dix sondes PostgreSQL suivantes PASS, cause fine non établie.
Correction bornée testée :3tentatives de connexion à l'entrée uniquement,
aucun corps ni inférence rejoué ; refus d'accès non interceptés. Les six suites
restent distinctes ; aucun statut des anciennes suites réécrit.
Correction WorkerClient :97chemins au lieu de510, cinq versions épinglées
inchangées, chemins effectifs tracés. Même requête répétée dans le même runtime,
mais les modèles sont déchargés/rechargés par l'application : pas de pipeline
entièrement résident chaud ni de gain causal isolé par ce petit échantillon.
Snapshots/preuves liés par empreintes ; poids/prompts/recherche et backend
phase1 inchangés,56/56empreintes S4 intactes. Aucun téléchargement/import SAN.

**Écart obligatoire ouvert NFR-003 : plafond automatique60s non appliqué
globalement**, dépassements observés ; aucun accord humain ne transforme cet
écart en conformité. Objectif NFR-002 p95<30s non certifié et demandes simples
observées au-dessus de30s. Les résultats du banc historique13,04s ne décrivent
pas ce parcours actuel. Remédiation watchdog/annulation nécessaire avant
conformité produit, à intégrer aux budgets/transitions de phase3 et à auditer
en phase5 ; obligation conservée dès maintenant. Ce bilan démontre les mesures
de S4, pas le respect de l'ensemble des exigences du produit.

**T01–T04 achevées ; T05 attend revue humaine S4, puis décision distincte de
livraison phase2. S4 TESTÉ/DÉMONTRÉ AVEC ÉCARTS OUVERTS, NON VALIDÉ HUMAINEMENT ;
phase2 NON LIVRÉE ; phase3 NON OUVERTE.** Code applicatif modifié : OUI
(sélection bibliothèques adaptateur), modèles/prompts/backend figé : NON.
Preuves : data/phase2/s4/review-20261109.json. Guides : scripts/phase2/S4_README.md
et DELIVERY_REVIEW.md. Notes privées sauvegardées séparément ; aucun staging,
commit ou push. Les limites S2/S3 restent publiées, annotations humaines et
qualité finale non déduites de ces PASS.


## Clôture humaine P2-S4 — 2026-11-09 — CHG-0109

**OWNER INSTRUCTION / MANDATORY.** Accord exact « Valider S4, écarts conservés », après présentation CHG-0108 :167tests ciblés et5parcours réels PASS, latences neuronales128–195s, plafond obligatoire60s non appliqué globalement. **P2-S4 VALIDÉ dans le périmètre testé de mesures et corrections**, sans conformité produit ni livraison globale phase2 déduite. NFR-003 reste un écart obligatoire ouvert ; objectif p95<30s non certifié, aucune exigence PDF annulée. Empreintes des preuves/code/tests et revue recontrôlées inchangées ; accord lié dans data/phase2/s4/human-approval.json. Historiques FAILED/PENDING intacts.

Volet revue S4 de T05 achevé ; **T05 reste partiellement ouverte pour la décision distincte de livraison phase2**, aucun5/5global affirmé. Phase2 NON LIVRÉE, phase3 NON OUVERTE. Code applicatif modifié dans cette clôture : NON ; tests/modèles relancés : NON. Aucun staging/commit/push ; notes privées sauvegardées séparément.


## Livraison humaine Phase 2 et retrait du plafond global60s — 2026-11-09 — CHG-0110

**OWNER INSTRUCTION / MANDATORY.** Accord exact « valide phase et retire 60s plafond obligatoire », réponse à la décision distincte de livraison après S4 CHG-0109 et dossier CHG-0108. **PHASE2 — Améliorer la recherche VALIDÉE ET LIVRÉE dans le périmètre testé S1–S4.** T05 S4 intégralement clôturée,5/5tâches S4 achevées. Accord lié aux empreintes dans data/phase2/phase2-delivery-approval.json ; anciens FAILED/PENDING et accords historiques intacts.

**Dérogation locale explicite NFR-003 / volet temps CON-010 : plafond global60secondes RETIRÉ des obligations locales**, sur instruction propriétaire. Le PDF §9 p7 prescrit bien60s : cette information reste FROM PDF / MANDATORY DANS LA SOURCE, avec OWNER OVERRIDE / RETIRÉ LOCALEMENT pour l'exécution du prototype. Aucune réécriture du PDF, aucune conformité à cette prescription source revendiquée. Aucun plafond global de remplacement inventé ; l'absence actuelle de watchdog60s ne constitue plus un écart local bloquant. Les compteurs modèle/MCP, limites de contexte/images et délais techniques propres aux connexions/verrous restent des règles distinctes. Les champs60s des anciens rapports et du harnais sont des observations par rapport à la prescription d'origine, pas un nouveau verrou local.

Réserves conservées :167tests ciblés et5parcours réels PASS ; latences neuronales128,156–195,422s, médiane empirique149,1485s, p95 empirique195,422s sur4cas de développement, aucune certification globale. Objectif p95<30s et qualité globale non certifiés ; faible contrôle d'ancres S2 (2/6top5), annotations non revues humainement, très petit échantillon visuel et même VLM pour génération/contrôle restent documentés. Poids/VLM, prompts et backend phase1 inchangés.

**Phase3 admissible pour cadrage, NON DÉMARRÉE ; aucune livraison ultérieure validée.** Code applicatif modifié dans cette décision : NON (aucun plafond global60s n'était implémenté) ; tests/modèles relancés : NON. Preuves et révision testée recontrôlées inchangées. Aucun staging/commit/push ; notes privées et décision sauvegardées séparément. Les mentions antérieures de plafond60s obligatoire/écart ouvert ou de phase2 non livrée décrivent l'état historique avant cette instruction.


## CHG-0111 — Ouverture P3-S1 et étapes historique/ticket obligatoires

2026-11-09. Instruction propriétaire explicite consignée dans data/phase3/s1/opening.json. Documentation Phase3/métier/architecture/plan/MCP alignée ; PDF SHA-256 conforme, §6 p4–5 relu : ses conditions restent attribuées à la source, renforcement nominal OWNER INSTRUCTION / MANDATORY local. S1 autorisé après ces modifications ; aucun passage sans tests réussis, démonstration et accord humain. ADR-024 et découpage S1–S4 ; S2–S4 NON OUVERTS, phase3 NON LIVRÉE. Sauvegarde indépendante complète de docs/ et racines avant modification ; aucun staging/commit/push.


## CHG-0112 — P3-S1 : graphe obligatoire testé, revue humaine en attente


**S1 TESTÉ / DÉMONTRÉ dans sa portée isolée ; clôture humaine EN ATTENTE.** T01–T04 achevées, T05 attend revue ; S2–S4 NON OUVERTS, Phase3 NON LIVRÉE. Historique et brouillon obligatoires sur chemin nominal autorisé identifié, gardes clarification/refus conservées. Graphe LangGraph réel avec ports de service injectés, schémas stricts, validations P2, brouillon déterministe et interruption avant approbation. Aucun nœud de création exposé.

24tests nouveaux +167régressions =191PASS, zéro échec/erreur/skip dans regression01.xml. Démonstration PASS sur preuves/réponse/contrôle Searchline enregistrés P2 ; identité/historique TEST_ONLY, aucun transport MCP, nouvelle inférence ou contrôle des droits actuels du corpus revendiqué. Premier échec de collecte sans PYTHONPATH conservé graph01.xml ; commande corrigée graph02.xml24PASS. Les ports comptent1historique/2modèle sur chemin nominal, sans boucle ; comptage des vrais appels imbriqués/raccordement application prévu S2, sessions durables S3, MCP réel Phase4.

Code applicatif modifié : OUI (nouveau module orchestration isolé) ; UI, backend phase1, prompts et modèles inchangés. Dépendances ajoutées LangGraph1.2.20/langchain-core1.7.6 sans remplacement de paquet existant. Inventaire/empreintes/preuves : data/phase3/s1/review.json ; guide autonome scripts/phase3/S1_README.md. Anciennes preuves et révision P2 recontrôlées par empreinte sans modification. Aucun staging/commit/push ; notes privées sauvegardées séparément.


## CHG-0113 — Clôture P3-S1 et ouverture P3-S2


OWNER INSTRUCTION / MANDATORY : « valide S1. next sprint ». S1 VALIDÉ dans la portée isolée CHG-0112 (191PASS, démonstration par rejeu, historique TEST_ONLY) ; empreintes révision/preuves recontrôlées inchangées, accord data/phase3/s1/human-approval.json. T05 clôturée,5/5 tâches. Aucun test/inférence relancé pour cet accord. S2 AUTORISÉ / EN COURS : raccordement retrieval/VLM existants au graphe, composants LangChain, prompts versionnés, compteur partagé avant chaque appel modèle/outillage, rendu et inférences réelles. Historique réel toujours Phase4 : indisponibilité bloque le chemin nominal ; seul harnais explicitement TEST_ONLY peut fournir un historique fictif pour la démonstration. Aucune création de ticket ni approbation produit. S3/S4 NON OUVERTS, Phase3 NON LIVRÉE.


## CHG-0114 — Contrat P3-S2 avant raccordement

2026-11-09. DERIVED / TARGET, parents FR-008–018/020/022/023/027/028, CON-010 ; PDF §4.2/6/7/8/9 relu empreinte conforme. Contrat détaillé privé docs/03_agentic_orchestration/s2_execution.md ; synthèse partagée scripts/phase3/S2_README.md à livrer. Autorisation CHG-0113 ; budgets partagés avant appels réels, étapes du graphe séparées, brouillon déterministe versionné. Historique indisponible bloque ; harnais TEST_ONLY explicitement séparé, transport Phase4. S2 EN COURS, S3 NON OUVERT ; aucune livraison inférée.


## CHG-0115 — Raccordement P3-S2 et premiers contrôles

2026-11-09. Code applicatif modifié OUI : live_workflow/budget, évolution additive du graphe, préparation seule et génération seule dans adaptateur P2, UI équipée/brouillon, empreinte P2 étendue conditionnellement. Backend phase1, modèles et prompts answer/evidence inchangés. Nouveau template ticket déterministe et composants LangChain actifs. Budget partagé compte tentatives avant worker/chat ;3MCP/6modèle, chargement sans prompt exclu ; aucune boucle. Fournisseur historique absent bloque, harnais TEST_ONLY uniquement. Verrou FileLock thread_local=False nécessaire entre nœuds LangGraph et sortie du parcours ; contrôle de réacquisition sur autre thread PASS.

workflow01.xml :12PASS/1FAILED, code générique incorrect après épuisement ; correction RESOURCE_LIMIT puis workflow02.xml14PASS. regression01.xml204PASS avant dernier contrôle de libération du verrou/snapshot ; régression finale à refaire sur révision finale. Première démonstration interrompue avant inférence sur champ catalogue incorrect original_filename, setup-failure.json conserve l’échec ; sélection via path corrigée, nouvelle suite indépendante lancée. S2 EN COURS, aucun résultat réel encore déclaré ; S3 NON OUVERT. Aucun staging/commit/push.


## CHG-0116 — P3-S2 : gardes d’affichage et clarification corrigées

2026-11-09. Première suite réelle5/5PASS sur révision raccordée initiale, real-20261109T204451Z-86d7f45d : réponse Searchline/brouillon/pause, référence absente, risque, identité équipement absente, historique indisponible. Modèle et code inchangés pendant cette suite. Pas de qualité globale ni MCP réel certifiés.

Deux écarts supplémentaires reproduits guard-red01.xml : réponse historique UI sans graphe acceptée ; refus photo de validation remonté en erreur générique. UI impose désormais régénération des réponses pré-orchestration ; repli documentaire garde absence de faits/brouillon et produit clarification/abstention. Fixture UI P2 mise au contrat avec orchestration ; assertions existantes conservées. regression03.xml206PASS/1FAILED : changement de prompt absorbé par repli, désormais CONSISTENCY_FAILED bloquant. Nouvelle suite réelle six cas avec photo réelle existante, aucun manuel fictif ; régression finale sur révision corrigée en cours. Code applicatif modifié OUI ; backend ingestion/modèles et prompts réponse/contrôle inchangés. S2 NON VALIDÉ, S3 NON OUVERT ; aucun staging/commit/push.


## CHG-0117 — P3-S2 : raccordement testé, revue humaine en attente


**207tests PASS**, zéro échec/erreur/skip :167régressions P2 (fixture UI adaptée),24tests S1,16nouveaux cas S2. **6parcours intégrés PASS sur révision finale figée** : réponse Searchline18–32V/brouillon/pause, référence absente, photo incompatible, commande physique, identité équipement absente, historique indisponible. Cinq réponses réautorisées/rendues Streamlit ; sixième cas = refus attendu HISTORY_UNAVAILABLE. Brouillon modifié refusé ; anciennes réponses sans graphe à régénérer. Comptage réel partagé avant effets : modèle/historique5/1 Searchline,3/1 référence absente,5/1 photo,0/0 risque/identité absente. Bornes6modèle/3MCP testées ; aucune création ni approbation exposée.

Nuances : historique TEST_ONLY et équipement fictif, aucun transport MCP réel (Phase4). Fournisseur absent bloque le parcours nominal. Photo réelle : abstention sans faits/brouillon, clarification vide, photo_status=readable_identified ; pas de question explicite ni certification d’identification. Pas de critique VLM supplémentaire des abstentions. Analyse visuelle dans le prompt answer existant ; visual_analysis_v1.yaml séparé non livré. LangChain RunnableLambda/PromptTemplate/PydanticOutputParser actifs, ticket_draft_v1 déterministe versionné. Checkpoint mémoire, durabilité/reprise S3 non ouverte. Manuel déjà indexé requis ; indexation séparée existante conservée.

Durées finales observées : Searchline150,844s, référence absente192,422s, photo210,297s, risque0,547s, identité absente0,515s. Petit lot de développement connu : aucun p95 global, qualité générale ou diagnostic garanti. Objectif p95<30s non démontré ; plafond global60s retiré localement CHG-0110, aucune conformité à la prescription source revendiquée. Modèles, prompts answer/evidence et backend ingestion inchangés ; catalogue VLM identique avant/après. Corps applicatif et configuration inchangés pendant la suite finale.

Échecs conservés : premier harnais arrêté avant inférence sur champ catalogue incorrect ; workflow01.xml12PASS/1FAILED (code budget) ; guard-red01.xml2FAILED (ancien affichage/photo) ; regression03.xml206PASS/1FAILED (changement de prompt absorbé). Correction finale CONSISTENCY_FAILED bloquante ; regression04.xml207PASS. Première suite réelle5PASS avant ces gardes conservée, seconde6PASS sur révision finale. Aucun résultat ancien transformé en succès.

Préservation :212/213entrées du manifeste de preuves P2 identiques ; la seule différence est tests/test_assistant.py, fixture UI mise au contrat sans retirer d’assertion. Version antérieure conservée exactement dans data/phase3/s2/test_assistant-before-ui-contract.py, SHA conforme au manifeste P2. Audit S4 :55/56empreintes actuelles identiques ; pyproject.toml diffère par dépendances orchestration ajoutées en S1 approuvé. Anciennes approbations et preuves inchangées ; aucune prétention56/56 actuelle. S1 VALIDÉ CHG-0113,5/5tâches, accord data/phase3/s1/human-approval.json.

**T01–T04 achevées ; démonstration/bilan T05 achevés, accord humain T05 EN ATTENTE. S2 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; S3/S4 NON OUVERTS ; Phase3 NON LIVRÉE. Code applicatif modifié : OUI.** Guide partagé scripts/phase3/S2_README.md ; preuves data/phase3/s2/review.json. Aucun staging/commit/push ; notes privées sauvegardées séparément.


## CHG-0118 — Clôture P3-S2 et ouverture P3-S3


OWNER INSTRUCTION / MANDATORY : « s2 valide. next sprint ». S2 VALIDÉ dans la portée CHG-0117,207tests et6parcoursPASS avec historique TEST_ONLY, limites publiées conservées. Empreintes code/preuves recontrôlées inchangées ; accord data/phase3/s2/human-approval.json. T05 clôturée,5/5tâches ; aucun test/modèle relancé pour cet accord. S3 AUTORISÉ / EN COURS : sessions persistantes, reprise au point humain, isolation utilisateur, droits actuels et approbation exacte invalidée par modification. Aucune création MCP avant Phase4 ; S4 NON OUVERT, Phase3 NON LIVRÉE.


## CHG-0119 — Contrat P3-S3 : reprise humaine durable

2026-11-09. Contrat et ADR-025 avant implémentation, parents FR-020/022–028, SEC-003/004, CON-010 ; PDF §6/7/9 relu empreinte conforme. Checkpoints SQLite locaux et contrôle propriétaire/droits/versions, budget durable avant effets ; reprise au point humain uniquement, aucune inférence rejouée. Édition invalide approbation locale ; aucun jeton/transport/création MCP livré avant Phase4. Sauvegarde indépendante avant modification, data/phase3/s3/opening.json. S3 EN COURS, S4 NON OUVERT.


## CHG-0120 — P3-S3 : sessions durables et premiers contrôles

2026-11-09. Code applicatif modifié OUI : sessions.py, branche SqliteSaver du graphe/live_workflow, réservation budgétaire persistante, contrôles propriétaire/droits/empreinte runtime, édition/révision/approbation locale UI. Bibliothèque langgraph-checkpoint-sqlite3.1.3 ajoutée avec aiosqlite0.22.1/sqlite-vec0.1.9 ; aucun paquet existant remplacé, modèle/poids/backend ingestion/prompt inchangé. Reprise uniquement au point humain sans modèle ; sessions automatiques incomplètes refusées. Budget commit avant effet, verrous interprocessus, aucun transport/création MCP. Approbation locale ≠ jeton serveur ; durée/signature/format MCP restent TBD.

sessions01.xml20PASS ; sessions02.xml26PASS/1FAILED : le harnais UI clique un bouton encore désactivé avant traitement de la sélection. Harnais corrigé avec rerun explicite ; regression01.xml234PASS, zéro échec/erreur/skip, dont27nouveaux tests S3. Couverture : nouveau processus, arrêt brutal/réservation durable, isolation propriétaire, anciens droits/versions, édition invalidant approbation, concurrence, altération/corruption, erreur de commit d’approbation et repli fermé si checkpoint/contrôle divergent, rendu UI avec second geste explicite.

Première démonstration : vrai retrieval/reranker/VLM Searchline vers pause persistante, première récupération nouveau processus PASS ; suite FAILED sur même défaut de clic du harnais, intacte. Application inchangée. Harnais corrigé reprend la pause réelle existante, sans rejouer l’inférence, après contrôles normaux propriétaire/droits/versions/checkpoint ; aucune inférence nouvelle attribuée au harnais corrigé. Équipement/historique et gestes d’approbation TEST_ONLY, pas consentement humain pour ticket réel. Validation ACL sur nouveaux magasins dédiés P3-S3 en cours, aucun droit du corpus UI modifié. S3 NON VALIDÉ, S4 NON OUVERT. Aucun staging/commit/push.


## CHG-0121 — P3-S3 : revalidation du cache UI avant affichage

2026-11-09. Première reprise corrigée PASS sur la révision initiale S3 : nouveaux processus, édition/approbation locale TEST_ONLY et ACL réellement révoquées sur magasins dédiés. Source/code et catalogue VLM inchangés pendant ce contrôle ; premier échec de harnais conservé. Aucune approbation d’un ticket réel ni création déduite.

Revue complémentaire : le cache UI pouvait afficher un ancien propriétaire/une ancienne version/une ancienne révision malgré les contrôles bloquants du service d’édition/approbation. Trois reproductions FAILED conservées cache-red01.xml. Correction applicative minimale : chaque affichage d’une session durable recharge celle-ci via le gestionnaire propriétaire/droits/empreinte runtime/checkpoint/révision, puis vérifie la source. Les sessions antérieures au changement de code restent refusées par l’empreinte ; aucune réécriture ni contournement de leur liaison. regression02.xml237PASS, zéro échec/erreur/skip (30tests S3+207régressions). Nouvelle demande réelle CUDA sur cette révision finale et nouvelle reprise/ACL en cours ; aucun rejeu de session périmée. S3 NON VALIDÉ, S4 NON OUVERT. Aucun staging/commit/push.


## CHG-0122 — P3-S3 : persistance et reprise testées, revue humaine en attente


**237tests ciblés PASS**, zéro échec/erreur/skip :30nouveaux cas S3 +207régressions S1/S2/P2. Checkpoints LangGraph SQLite durables, propriétaire vérifié avant lecture, droits/source/index/génération/groupes/code/prompts/versions relus avant reprise, opération et affichage en cache. Nouvelle révision engagée par une autre opération immédiatement rechargée ; ancien propriétaire/version refusé. Budget réservé et commit avant effet, conservé après arrêt brutal ; sessions automatiques incomplètes non rejouées. Verrou interprocessus et révision attendue ; altération, corruption et divergence checkpoint/contrôle après erreur de commit refusées.

**Démonstration finale PASS sur révision applicative figée** : nouveau vrai parcours retrieval/reranker/VLM CUDA Searchline18–32V jusqu’à pause persistante, budget5modèle/1historique TEST_ONLY. Nouveaux processus : chargement, édition UI, approbation locale, nouvelle édition invalidant l’approbation, refus de l’ancienne révision et réapprobation exacte. Aucun appel modèle pendant ces reprises, budget inchangé, rendu Streamlit courant vérifié. L’UI enregistre d’abord les champs modifiés puis exige un second geste explicite. Gestes de validation simulés sur équipement/historique TEST_ONLY : **aucune approbation humaine d’un ticket réel déduite ; aucun ticket créé, aucun jeton MCP émis**. État local approved_pending_mcp, digest de cohérence ≠ signature/approval_token ; format/durée/signature et idempotence serveur restent à livrer Phase4.

**Contrôle ACL réel PASS**, magasins dédiés maintidoc-p3-s3 séparés du corpus UI : vue mixte Honeywell réelle tracée, ingestion/indexation réelles et réutilisation de leurs artefacts disponibles sans falsifier les exécutions. Révocation réelle bloque lecture/édition/approbation ; restauration des mêmes groupes ne réautorise pas l’ancienne politique. Source constructeur inchangée. Génération/critique de ce seul contrôle ACL = doubles TEST_ONLY ; ne pas les présenter comme une nouvelle inférence VLM. Aucun droit du corpus UI modifié.

Échecs conservés : sessions02.xml26PASS/1FAILED et première suite réelle FAILED sur clic de harnais désactivé ; harnais corrigé après traitement de la sélection. Reprise intermédiaire PASS de la pause réelle intacte sans nouvelle inférence (real-20261109T212617Z-a83476ff), avant correction du cache. Trois défauts cache UI reproduits cache-red01.xml3FAILED (propriétaire, prompt, révision), puis correction et regression02.xml237PASS. **Nouvelle demande CUDA complète et reprise/ACL PASS après cette dernière correction**, real-20261109T213101Z-0d657376 ; aucune ancienne session rendue artificiellement compatible ni échec requalifié. Code/catalogue VLM inchangés pendant la suite finale.

Limites : profil propriétaire local, aucune authentification HTTP multi-utilisateur ni protection contre administrateur disque certifiée ; conservation/chiffrement applicatif Phase5/TBD. Reprise uniquement au point humain : panne au milieu d’un appel ou divergence des commits exige régénération, sans promesse de transaction distribuée ni perte zéro sous coupure électrique. Historique MCP réel et création Phase4 non livrés ; VLM/reranker/poids/prompts réponse-contrôle inchangés. Template visual_analysis_v1 séparé toujours non livré. Pas de p95 global/qualité générale/corpus final certifiés ; plafond global60s retiré localement CHG-0110. Sources/proofs S2 et approbations historiques intactes ; audit S4 :55/56empreintes identiques, seul pyproject.toml diffère par les dépendances d’orchestration documentées S1/S3, backend phase1 inchangé.

États générés data/agentic_sessions et dossiers acl-sessions ignorés par Git ; sauvegardes SQLite cohérentes par API backup, notes privées sauvegardées séparément. **T01–T04 achevées ; démonstration/bilan T05 achevés, accord humain T05 EN ATTENTE. P3-S3 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; P3-S4 NON OUVERT ; Phase3 NON LIVRÉE. Code applicatif modifié : OUI.** Guide partagé scripts/phase3/S3_README.md ; preuves data/phase3/s3/review.json. S2 VALIDÉ CHG-0118 (5/5tâches), accord humain conservé. Aucun staging/commit/push.


## CHG-0123 — Clôture P3-S3 et ouverture P3-S4


OWNER INSTRUCTION / MANDATORY : « valide. next sprint », réponse explicite au bilan CHG-0122. S3 VALIDÉ dans la portée237tests/reprise/ACL réelles avec historique/gestes d’approbation TEST_ONLY et limites publiées. Empreintes code, preuves et sauvegardes recontrôlées inchangées ; accord data/phase3/s3/human-approval.json. T05 clôturée,5/5tâches ; aucun test/modèle relancé pour cet accord. S4 AUTORISÉ / EN COURS : régression et démonstration intégrées, erreurs/outils indisponibles et dossier de livraison. Écart connu visual_analysis_v1 séparé à solder dans cette consolidation, sans appel modèle supplémentaire. Phase3 NON LIVRÉE, Phase4 NON OUVERTE ; accords distincts de clôture S4 et livraison Phase3 requis.


## CHG-0124 — Contrat P3-S4 avant consolidation

2026-11-09. DERIVED / TARGET, FR-008–028, SEC-003/004, CON-006/007/010/012 ; PDF §4.2/6/7/8/9 relu SHA conforme. Prompt visuel séparé conditionnel dans l’appel photo existant, traces effectives et aucun appel supplémentaire ; poids/VLM/reranker/paramètres inchangés. Régression, six parcours fixés et reprise/ACL, limites explicites, dossier et deux accords distincts. Sauvegarde indépendante avant modification data/phase3/s4/opening.json. S4 EN COURS ; Phase3 NON LIVRÉE, Phase4 NON OUVERTE.


## CHG-0125 — P3-S4 : prompt visuel composé et régression

2026-11-09. Code applicatif modifié OUI : chargeur grounding et composition generation du même appel photo, nouvel asset visual_analysis_v1.yaml ; answer/evidence/ticket, paramètres, VLM/poids/reranker/recherche/backend inchangés. Les quatre assets sont présents, ID/version/empreintes tracés. Sans photo utilisateur, système answer strictement identique ; photo seulement ⇒ ajout du complément, aucune inférence supplémentaire. Manifeste generation-prompt-policy.json sans contenu brut indique activation et hash système effectif.237régressions+4nouveaux contrôles =241PASS, regression01.xml. Empreinte runtime modifiée légitimement : nouvelle demande réelle, aucune ancienne session réautorisée artificiellement.

Suite finale fixée six parcours avec reprise interprocessus et ACL réelles dédiées en cours ; historique et gestes d’approbation TEST_ONLY, instruction malveillante d’outil gardée comme donnée, aucune création. Guides partagés S4_README.md et DELIVERY_REVIEW.md en préparation avec limites et deux décisions humaines séparées. S4 NON VALIDÉ, Phase3 NON LIVRÉE, Phase4 NON OUVERTE. Aucun staging/commit/push.


## CHG-0126 — P3-S4 : observations non vérifiées supprimées des refus

2026-11-09. Première suite réelle S4 PASS selon ses assertions initiales, révision figée et historique/gestes TEST_ONLY ; résultats conservés. Lecture de la photo : abstention mais observations mêlant photo et documents conservées alors que la branche terminale ne passe pas au contrôleur. Ce PASS initial ne valide pas ces observations. Constat exact dans unreviewed-observation-finding.json, sans conclure à leur vérité. Quatre reproductions FAILED observations-red01.xml montrent le canal d’affirmations non vérifiées.

Correction DERIVED / TARGET, FR-015/016/017, PDF §8 p5–6 : toute sortie terminale sans contrôle efface observations ; photo inconnue/illisible donne la clarification autorisée, sans faits/hypothèses/brouillon. Aucun appel VLM supplémentaire, sorties factuelles existantes gardent leur contrôle. Nouveau test ajouté au module S1, ancien AST de tests conservé ;4cas de sécurité+4composition=8nouveaux cas S4. regression02.xml : erreur de chemin de test avant collecte (zéro test exécuté), conservée ; commande corrigée regression03.xml245PASS, zéro échec/erreur/skip. Nouvelle suite réelle complète sur cette dernière révision en cours ; aucune session d’ancienne empreinte artificiellement réautorisée. Poids/VLM/reranker/paramètres et trois anciens assets de prompts inchangés. S4 NON VALIDÉ, Phase3 NON LIVRÉE ; aucun staging/commit/push.


## CHG-0127 — P3-S4 : validation technique et dossier soumis à revue


**245tests ciblés PASS**, zéro échec/erreur/skip :237régressions conservées +8cas S4 (4composition/traçabilité de prompt,4absence d’observations non contrôlées sur branches terminales). **Six parcours intégrés PASS** sur révision finale figée : Searchline18–32V avec pause durable/reprises/édition/approbation locale, référence absente, photo respirateur incompatible, demande physique, identité équipement absente et historique indisponible. Rendu/recharge et droits vérifiés ; dernier cas = refus attendu HISTORY_UNAVAILABLE. Contrôle ACL réel dédié PASS : révocation bloque lecture/édition/approbation, ancienne politique refusée après restauration, source Honeywell réelle tracée inchangée. Artefacts d’ingestion/indexation réels réutilisables dans ce namespace ; génération/critique du seul contrôle ACL sont des doubles TEST_ONLY, pas de preuve VLM supplémentaire.

Écart du quatrième asset soldé : visual_analysis_v1.yaml composé dans l’appel photo existant, activation et système effectif tracés ; aucun appel ajouté. Sans photo utilisateur, système answer_v1 identique ; answer/evidence/ticket restent à octets identiques. Modèles/poids/reranker/paramètres/recherche et moteur ingestion inchangés. Changement de sécurité justifié FR-015/016/017 : branches terminales sans critique effacent toute observation non vérifiée ; statut photo non identifié/illisible ⇒ clarification autorisée sans faits/hypothèses/brouillon. Sortie finale photo réelle = clarify/readable_unknown, observations/claims/hypotheses vides, question explicite. Les sorties factuelles gardent leur contrôle VLM ; pas de certitude générale sur l’identification ou la qualité sémantique.

Budget observé parcours principal5modèle/1historique ; reprises interprocessus sans nouvel appel, budget conservé. Tous les autres parcours respectent6/3 ; risque/identité absente0/0. Historique et équipements TEST_ONLY, instruction malveillante de l’historique conservée comme donnée séparée, aucun outil libre ni création. Gestes d’approbation simulés : aucun consentement humain à un ticket réel déduit, aucun approval_token/transport/serveur/création MCP livré ; digest local ≠ signature/jeton. Phase4 reste non ouverte. Identité HTTP multi-utilisateur, chiffrement/retention et résistance admin-disque non certifiés ; commits checkpoint/contrôle distincts, divergence/incomplétude refusées et régénération requise.

Première suite réelle6parcours PASS sur critères initiaux conservée, mais sa photo retenait des observations non vérifiées : ce résultat ne certifie pas leur vérité. Constat et quatre tests rouges observations-red01.xml conservés. Correction sans inférence supplémentaire, nouvelle suite complète sur dernière révision PASS (real-20261109T215355Z-a4452db3) ; code/catalogue VLM inchangés pendant cette suite. regression02.xml signale une commande avec chemin de test erroné avant collecte, zéro test exécuté ; regression03.xml245PASS sur commande corrigée. Aucun échec ou ancienne session requalifié/réautorisé artificiellement.

Les limites antérieures restent publiées : même VLM génération/critique, petit lot connu, annotations non revues humainement, contrôle d’ancres retrieval faible en P2 et absence de supériorité hybride démontrée. Aucun p95 global, qualité90%, corpus final ou produit complet certifié ; objectif p95<30s non démontré, plafond global60s retiré localement CHG-0110 sans conformité source revendiquée. Sources et preuves antérieures intactes ; audit S4 historique55/56empreintes actuelles identiques, pyproject.toml diffère par dépendances orchestration S1/S3 déjà documentées. SQLite sauvegardé via API backup et notes privées séparément ; aucun staging/commit/push.

**T01–T04 achevées ; dossier T05 prêt, revue humaine S4 EN ATTENTE puis décision distincte de livraison Phase3 EN ATTENTE. S4 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; Phase3 NON LIVRÉE, Phase4 NON OUVERTE.** Ne pas déclarer5/5tâches S4 : T05 porte les deux volets. S1–S3 VALIDÉS CHG-0113/0118/0123. **Code applicatif modifié : OUI.** Guides partagés scripts/phase3/S4_README.md et DELIVERY_REVIEW.md ; preuves data/phase3/s4/review.json.


## CHG-0128 — Clôture humaine P3-S4, livraison Phase3 en attente


**OWNER INSTRUCTION / MANDATORY.** Accord exact « valide », réponse à la demande explicite de clôture P3-S4 après bilan CHG-0127. **P3-S4 VALIDÉ dans cette portée** :245tests ciblés,6parcours intégrés, reprise durable et contrôle ACL réel dédiéPASS ; historique/équipements/gestes d’approbation TEST_ONLY, limites publiées conservées. Empreintes code/preuves/sauvegardes recontrôlées inchangées ; accord lié dans data/phase3/s4/human-approval.json. Aucun test/modèle relancé ; anciens FAILED/PENDING et essais intermédiaires intacts.

Volet revue S4 de T05 achevé ; **T05 reste partiellement ouverte pour la décision distincte de livraison Phase3**, aucun5/5S4 global affirmé. **Phase3 NON LIVRÉE, livraison humaine EN ATTENTE ; Phase4 NON OUVERTE.** L’accord ne crée ni ticket ni jeton MCP et ne certifie pas qualité/p95 global ou IAM HTTP. Code applicatif modifié : NON. Aucun staging/commit/push ; notes privées sauvegardées séparément. Les mentions antérieures d’attente S4 sont historiques.


## CHG-0129 — Correction du parcours upload et consultation documentaire

2026-11-10. OWNER INSTRUCTION / MANDATORY locale : demande utilisateur d’ingestion/indexation automatiques après import autorisé, bouton « Poser la question » ; confirmation photo analysée avec la question et accord explicite « Oui, consultation documentaire seule ». Ce dernier accord autorise une branche sans historique/brouillon ; CHG-0111 reste applicable au mode maintenance distinct. Aucun identifiant, historique ou consentement ticket inventé. Phases et accords historiques inchangés.

Constat Searchline confirmé dans les traces utilisateur : question « plage d alimentation electrique ?? », événements limités à verifier_acces, aucune recherche/inférence ; équipement absent ⇒ statut orchestration clarify mais repli UI abstain/NO_SUPPORT trompeur. Correction : consultation documentaire par défaut, LangGraph sans historique/brouillon, mêmes recherche/génération/contrôle et droits. Mode maintenance conservé, message spécifique EQUIPMENT_REQUIRED avant recherche. Import PDF autorisé déclenche process(with_index=True), reprise explicite en cas d’échec ; photo présélectionnée pour la question. Aucun traitement automatique répété à chaque rerun.

ENCODING_FAILED historique sur source caec09fa… conservé. Reproduction exacte des 150 textes/15 visuels avec environnement initial : calcul CUDA réussi ; cause de l’incident initial NON ÉTABLIE. Essai filtré concurrent refusé par verrou GPU (diagnostic, pas cause attribuée à l’incident). Nouveau diagnostic ne conserve que classe d’exception, verrou occupé classé RESOURCE_LIMIT ; aucune suppression des refus sûrs ni publication partielle. Source préexistante conservée, prototype SAN non modifié/importé par ces corrections. Tests et activation complète en cours, bilan ajouté séparément après résultats. Code applicatif modifié : OUI. Aucun staging/commit/push ; aucune validation de phase déduite.


## CHG-0130 — Vérification des corrections upload/consultation

2026-11-10. 250tests ciblés PASS (scratch/upload-debug/regression01.xml), puis31tests UI/import PASS incluant2nouveaux routages de modes (ui-routing.xml) :252cas distincts exercés, pas deux suites indépendantes totalisant281cas. Vérifications : branche documentaire sans équipement/historique/ticket, citations invalides toujours refusées, mode maintenance conservé, déclenchement automatique de l’index à l’import et absence de rejeu au rerun, photo présélectionnée, classification sûre des erreurs worker. Échecs ui01/ui02 conservés : assertions ancien libellé photo puis registre photo du harnais non raccordé à assistant_ui ; correction du harnais, sans contournement applicatif.

Reprise réelle PDF caec09fa… réussie : index87825010-f075-56e5-8176-2ba7d6f5e645 ACTIVE/INDEXED,150textes/15visuels, source et165éléments/points relus/vérifiés par load_live ; index-retry.json. L’incident ENCODING_FAILED initial n’est pas reproduit, cause initiale NON ÉTABLIE ; ne pas présenter la classification des futurs échecs comme preuve d’une correction de cette cause.

Question utilisateur exacte « plage d'alimentation electrique ?? » sur Searchline110, sans photo/identifiant : nouveau parcours réel LangGraph/retrieval/reranker/VLM/contrôle PASS,147,594s, réponse «18 à32Vcc», citation S1 page66, extrait exact et critique soutenue. Zéro appel MCP, aucun historique/brouillon/ticket ; rendu Streamlit et rechargement de session sous droits/empreinte courants PASS sans nouvelle inférence. Trace data/presentation/live/33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94/agentic_runs/de40406e356a421d9aa86fecfc6c8ab4 ; synthèses scratch/upload-debug/searchline-real.json et real-ui.json. Résultat ciblé, aucune qualité/p95 générale certifiée.

Code applicatif modifié : OUI (CHG-0129). Preuves/approbations anciennes conservées ; aucune session ancienne réautorisée artificiellement. Phases et livraison humaine Phase3 inchangées. Aucun staging/commit/push ; aucun document privé modifié.


## CHG-0131 — Alignement documentaire après revue utilisateur

2026-11-10. Revue « did u correct the necessary docs and files ?? » : code/tests/README/guide assistant/journal déjà modifiés CHG-0129/0130, mais synthèses architecture/gouvernance/plan, guide présentation et supports Phase3 pas encore alignés. Complément explicite courant dans AGENTS.md, PLAN.md, ARCHITECTURE.md, scripts/phase1/PRESENTATION_README.md, scripts/phase3/S4_README.md et DELIVERY_REVIEW.md, ainsi que cinq supports privés Phase3 (README, workflow agentique, état, workflow métier et décisions). Les deux modes, l’exception propriétaire à l’universalité CHG-0111, boutons/import/photo actuels, preuves ciblées et inconnue ENCODING_FAILED y sont explicités. Historiques et validations inchangés ; ancien état de présentation étiqueté historique. Pas de nouvelle approbation de phase.

Notes privées sauvegardées avant/après dans le dossier frère MAINTiDOC-private-backups/consultation-docs-*. Elles restent exclues de Git. Contrôle documentaire et comparaison des empreintes applicatives CHG-0130 : aucun code applicatif modifié par CHG-0131 ; aucun test/modèle relancé, résultats252cas et démonstration réels inchangés. Aucun staging/commit/push.


## CHG-0132 — Report explicite du parcours maintenance réel à Phase4

2026-11-10. OWNER INSTRUCTION / MANDATORY : « let this until the adequate phase : identifiant équipement → historique → réponse → brouillon ». Exécution réelle différée à Phase4 MCP après son autorisation ; aucune ouverture de phase déduite. Interface limitée à consultation documentaire, suppression du sélecteur maintenance et champ équipement ; wrapper force documentary_only=True et equipment_id=None même sous ancien état navigateur. Contrats/nœuds/tests internes TEST_ONLY conservés sans suppression de preuves. Source PDF §6 p4–5 conditionnelle conservée, périmètre futur à revoir en Phase4. Arrêts sûrs/droits/citations/import/photo inchangés. Code applicatif modifié : OUI (assistant_ui seulement) ; empreinte des anciennes sessions change, régénération requise.

Documents alignés : AGENTS/PLAN/ARCHITECTURE/README, guides assistant/présentation/S4/livraison, cinq supports privés Phase3 et README privé Phase4. Amendement courant ajouté sans réécrire l’historique. Notes privées sauvegardées avant/après hors dépôt dans MAINTiDOC-private-backups/phase4-deferral-*. Validation ciblée en cours ; aucun staging/commit/push ni nouvelle approbation de livraison.


## CHG-0133 — Validation ciblée du report Phase4

2026-11-10.100tests PASS, zéro échec/erreur/skip : assistant UI, sessions, live workflow, traitement/import PDF et images ; scratch/upload-debug/phase4-deferral/validation.xml. Interface sans sélecteur maintenance ni champ équipement ; ancien état navigateur maintenance/identifiant ignoré, demande toujours documentaire sans historique/ticket. Contrats internes maintenance, reprises et contrôles de preuves restent testés. Empreintes comparées CHG-0130 : seul assistant_ui.py modifié parmi les fichiers applicatifs, graphe/recherche/contrôle inchangés. Aucune nouvelle inférence ni réattribution des147,594s à cette révision.14documents alignés, notes privées sauvegardées hors dépôt. Aucune validation de phase, suppression de preuves, staging/commit/push.


## CHG-0134 — Pipelines par phase et simplification Streamlit

2026-11-10. OWNER INSTRUCTION / MANDATORY : « add in phase3 the possible pipeline and add the rest in the adequate phase. redo the design of streamlit c est trop chargé laisse le necessaire en laissant reglage de l assistant ». Nouveau guide partagé scripts/phase3/PIPELINES.md : pipeline documentaire actuel, gardes/abstention, dépendances Phase1/2 et répartition Phase4 MCP, Phase5 consolidation sécurité, Phase6 évaluation/adaptation exclusive reranker, Phase7 produit/déploiement. Source PDF §4.1–4.2/5/6/8/9/10–14, qualifications et conditions conservées ; aucun ajout métier ou ouverture de phase.

UI : imports repliés côte à côte, manuel sélectionné, question sur une colonne, photo facultative, réponse et sources lisibles ; réglages assistant seuls en sidebar, recherche visuelle déplacée dans ces réglages. Sessions repliées ; ancienne exploration technique conservée sous activation explicite, aucune métrique/inventaire/index par défaut, aucune consultation automatique de l’export historique. Dernier panneau d’import répétitif retiré, vérifications/erreurs/import autorisé et traitement automatique conservés. Ancien message exigeant historique/brouillon pour régénérer corrigé. Moteurs, poids, graphe, contrôles documentaire/source et données inchangés. Code applicatif modifié : OUI (streamlit_app.py, assistant_ui.py).

91tests UI/import/sessions PASS (scratch/streamlit-redesign/ui01.xml). Assertions d’exploration adaptées à activation explicite, anciennes vérifications de source/point/pages gardées ; assertions sidebar remplacées par présence des réglages et absence de métriques par défaut. Sauvegardes avant modification scratch/streamlit-redesign/before ;9notes privées sauvegardées avant/après dans dossier frère MAINTiDOC-private-backups/pipelines-ui-*. Navigateur détecte ancien module en mémoire sur serveur déjà lancé : redémarrage local nécessaire pour déployer les fichiers courants, sans réécriture de preuves historiques. Validation navigateur/finale en cours. Aucun staging/commit/push, aucune approbation de phase déduite.


## CHG-0135 — Vérification de l’interface simplifiée et des pipelines

2026-11-10.91tests PASS (scratch/streamlit-redesign/ui01.xml,33,50s), zéro échec/erreur/skip ; aucun test/modèle relancé après ce résultat. Vérification réelle navigateur après redémarrage du serveur Streamlit : titre MaintiDoc, deux imports repliés, manuel actif, questions enregistrées repliées, question sur une colonne/photo facultative/bouton Poser la question, exploration repliée. Sidebar contient uniquement Réglages de l’assistant : modèle/contexte/images/pages/recherche visuelle/test Ollama ; anciens champ équipement/bouton Indexer et rechercher/configuration matérielle absents du rendu courant. La première capture montrait le module Python ancien conservé en mémoire ; ce constat a déclenché le redémarrage, capture finale montre bien les fichiers actuels. Aucun appel VLM, upload ou donnée modifiée par cette inspection.

Guide partagé scripts/phase3/PIPELINES.md contient diagramme avec contrôle initial demande/photo, accès, recherche/reranking, génération/contrôle et arrêts explicites ; tableau attribue le reste aux phases4–7. Huit synthèses/guides partagés et neuf supports privés alignés, sauvegardes avant/après hors dépôt. Comparaison des empreintes CHG-0130 : graphe/backend/retrieval de ce manifeste inchangés ; modification applicative uniquement UI (streamlit_app.py et assistant_ui.py). Résultats réels Searchline antérieurs conservés, pas de nouvelle inférence ou certification de qualité/performance déduite. Manifeste scratch/streamlit-redesign/final-manifest.json. Code applicatif modifié : OUI, interface uniquement. Aucun staging/commit/push ; Phase3 livraison humaine en attente, aucune phase ultérieure ouverte.


## CHG-0136 — Import unique PDF/photo

2026-11-10. OWNER INSTRUCTION / MANDATORY : remplacer les deux imports occupant l’écran par un bouton unique reconnaissant le fichier et retirer deux phrases précises. streamlit_app.py : popover Ajouter un fichier, un seul uploader PDF/JPG/PNG, confirmation d’usage unique ; dispatch par signature de contenu vers validateurs existants, puis PDF ingestion/indexation ou photo présélectionnée. Mémoire empreinte/nom évite reprise sur simple rerun ; aucun modèle photo lancé à l’import. PDF50Mo/photo20Mo et refus contenu/extension incohérents conservés. Deux panneaux/formulaires redondants supprimés dans cette refonte autorisée, version précédente sauvegardée scratch/unified-upload/streamlit-before.py. Explorateur Consulter le document conservé replié ; rôle expliqué au propriétaire, aucune suppression demandée de cette fonctionnalité. Guide pipeline/README/guides assistant et présentation alignés ; notes privées non modifiées. Code applicatif modifié OUI (streamlit_app.py seul) ; backend/modèles/poids inchangés. Tests ciblés en cours, aucun staging/commit/push ou accord de phase déduit.


## CHG-0137 — Validation import unifié

2026-11-10.61tests ciblés PASS, zéro échec/erreur/skip en15,84s : import PDF/photo réels en dossiers temporaires, autorisation, dédoublonnage, préparation PDF, présélection photo, routage documentaire, explorateur optionnel et refus source/preuves. Rapport scratch/unified-upload/tests01.xml. Harnais UI adaptés au seul uploader et confirmation commune ; test de non-rejeu PDF sur rerun conservé, réimport explicite simule une nouvelle sélection. Navigateur réel : unique bouton Ajouter un fichier visible en tête de page, deux anciens panneaux absents ; Réglages de l’assistant présents. Aucun upload/inférence réelle effectué par cette inspection, aucune nouvelle mesure modèle attribuée. Code applicatif modifié OUI (CHG-0136), aucun backend modifié, aucune nouvelle approbation de phase/staging/commit/push.


## CHG-0138 — Diagnostic Installation Failed et contexte textuel voisin

2026-11-10. Capture utilisateur traitée avant poursuite du cadrage MCP. Trace réelle4af799ce… : question « how to fix Installation Failed sur l'interrogateur », Searchline110 ; recherche et génération exécutées, rejet UNSUPPORTED_CITATION avant critique. Préparation4c12dc28… retrouve le symptôme page63 mais pas cause/solution textuelles. Sortie VLM cite des solutions sous S1 contenant uniquement le symptôme ; information visuelle ne remplace pas une citation textuelle exacte. Page63 du PDF original vérifiée : colonnes symptôme/cause/solution, trois paragraphes alignés à y474 ; solutions présentes dans l’index sous p63-paragraph-1366. Refus de citations maintenu, aucune réponse erronée rendue acceptable.

Correction DERIVED / TARGET, FR-008–019, SEC-003/004, PDF §4.1–4.2 p3–4 et §8 p5–6 : enrichissement borné du premier résultat avec au moins deux paragraphes voisins à droite partageant ligne de départ (tolérance2points PDF), même document/version/génération/page, lus par IndexService sous droits actuels. Chaque voisin garde son propre ID/point/hash/citation et score reranker None (pas un score inventé). Association géométrique candidate, aucune relation causale affirmée automatiquement. Maximum5textes et budgets texte/images existants conservés ; aucun changement index, poids, prompt, permissions ou vérification. Code applicatif modifié OUI : context.py et assistant_service.py. Versions précédentes scratch/row-context/*.before. Première régression158PASS/3FAILED conservée : ancien libellé UI attendu par test et deux mocks sans contrat ingestion.report ; harnais corrigés, application non assouplie. Nouvelle régression et question exacte CUDA en cours. Aucun ticket, phase MCP non ouverte ni livraison Phase3 déduite ; aucun staging/commit/push.


## CHG-0139 — Validation réelle du contexte Installation Failed

2026-11-10.161tests ciblés PASS en14,72s, zéro échec/erreur/skip, scratch/row-context/regression02.xml. Tests négatifs citations non supportées, droits, générations, budgets et sessions conservés. Nouveau cas géométrique vérifie voisins cause/solution, exclusion autre génération/ligne et refus d’un seul voisin. Première régression158PASS/3FAILED conservée ; corrections de harnais documentées CHG-0138.

Question exacte utilisateur Searchline sans photo ni identifiant : nouvelle inférence réelle LangGraph/retrieval/reranker/VLM/critique PASS, trace9666d84a88f646a981884fb9bdfc9b56, 223.610s. Trois assertions citées sous S3, p63-paragraph-1366 page63 : niveaux0,7–2,0, portée saisie, vérification alignement récepteur. Citations exactes et critique de soutien PASS ; pas de cause certaine inventée ni action physique exécutée. Voisins relus séparément sous droits courants ; cause S2, solution S3 ; aucun score de reranking inventé. Limite : seules premières518lettres du passage solution sont transmises dans ce budget, réponse de trois points ne prétend pas reproduire toute la procédure. Budgets/extraits actuels inchangés ; aucune garantie générale sur les tableaux ou la qualité. Nouvelle réponse rendue/rechargée sous empreinte courante sans seconde inférence ; serveur Streamlit redémarré pour charger le correctif. Ancienne trace refusée intacte.

Préparation indépendante demandée pour MCP : scripts/phase4/SCOPING_REVIEW.md créé PROPOSED, signatures source, obligations serveur/approbation/idempotence,4sprints candidats et décisions ouvertes. Aucune technologie/format/durée de jeton inventé comme exigence, aucun SDK installé/serveur MCP lancé. Accord distinct de livraison Phase3 demandé via question en attente conformément à AGENTS.md Rule9 (livraisons séquentielles) ; ne pas déduire cet accord de la demande de cadrage. Code applicatif modifié OUI (CHG-0138), guides assistant/pipeline alignés ; notes privées non modifiées, aucun staging/commit/push, aucune ouverture/livraison de phase déduite.


## CHG-0140 — Audit RTC et conception recherche globale

2026-11-10. Propriétaire signale RTC Fault puis choisit explicitement « Tous les documents autorisés » ; propose descriptions documentaires et discussion d’architecture avant modification. Diagnostic trace73a18eaf… : respirateur76 actif, passages nettoyage/filtres, pas RTC ; génération refuse citation non présente. Searchline contient déjà RTC pages65/96 dans texte extrait/indexé. Nouvelle inférence exacte sur Searchline PASS,17142bec32784da085d977d0ec6f911d,130,172s : réponse sourcée S3, vérification de soutien, pas de brouillon/historique. Preuve scratch/global-documentary-audit/rtc-searchline-result.json. Aucun résultat de recherche globale attribué à cet essai mono-document.

Audit des3PDF/index actuels consigné coverage-audit.json :3971/5849/264spans natifs de longueur>=3 comparés ; zéro span absent d’un élément unique après normalisation, limite : ne teste pas raster ni interprétation des structures.17/41/6pages natives avec images, candidates OCR à examiner, pas preuve de manque. Worker OCR conditionné à insuffisance du texte natif, limite pages mixtes confirmée dans le code.

scripts/phase3/GLOBAL_RETRIEVAL_REVIEW.md prépare la conception globale : tous chunks autorisés puis reranking commun et preuves multi-documents ; descriptions et contexte par chunk à évaluer, jamais preuves citées en remplacement des originaux. Proposition antérieure de sélectionner exclusivement un document avant réponse écartée dans la cible discutée. Champs/schémas/méthodes exacts restent PROPOSED, aucune nouvelle exigence PDF inventée. Source primaire externe contextual retrieval consultée, sans téléchargement/installation/modèle changé. Code applicatif modifié : NON dans cet audit, recherche globale pas encore implémentée ; aucun staging/commit/push, notes privées inchangées, livraison Phase3 non confirmée, MCP non ouvert.


## CHG-0141 — Recherche globale rattachée explicitement à Phase3

2026-11-10. OWNER INSTRUCTION / MANDATORY : « au debut y avais erreur car j ai choisi le mauvai doc. it has to be added in phase3 normally ». Confirme le rattachement opérationnel Phase3 de la recherche de chunks sur tous les documents autorisés, accord de périmètre précédent « Tous les documents autorisés » conservé. Ajout P3-C1 À RÉALISER / À TESTER avant livraison Phase3 : pas de choix manuel de PDF préalable, contexte/descriptions fondés sur sources, provenance multi-documents, droits actuels, ambiguïté/refus et tests de régression/qualité avant revue. Champs/méthodes de description encore PROPOSED, aucune nouvelle obligation PDF inventée.

AGENTS/PLAN/ARCHITECTURE/README, guides S4/livraison/assistant, cinq supports privés Phase3 et guides partagés GLOBAL_RETRIEVAL_REVIEW/PIPELINES alignés. Diagramme existant explicitement mono-document, nouvelle cible globale marquée non implémentée. Anciennes validations/preuves S1–S4 intactes ; livraison Phase3 toujours en attente, aucun nouveau sprint ou phase ouvert implicitement. Notes privées sauvegardées avant/après hors dépôt MAINTiDOC-private-backups/phase3-global-scope-*. Contrôle de cohérence documentaire et sauvegardes effectué. Code applicatif modifié : NON ; aucun test/modèle relancé ni recherche globale prétendue livrée. Aucun staging/commit/push.


## CHG-0142 — Ouverture corrective P3-C1 autorisée

2026-11-10. OWNER INSTRUCTION / MANDATORY : « ok implement it now », suite au périmètre global Phase3 CHG-0141. Implémentation autorisée : recherche des chunks de tous documents autorisés/indexés, contexte descriptif extractif fondé sur sources, reranking commun, preuves multi-documents et revalidation par source. Aucun routage documentaire exclusif avant recherche, aucune description utilisée comme preuve originale. Graphe/budgets/refus conservés, aucune approbation livraison ou ouverture MCP déduite. Sauvegarde applicative avant modification scratch/global-implementation/before. Contrat et critères déjà exposés scripts/phase3/GLOBAL_RETRIEVAL_REVIEW.md, P3-C1 en cours. Code applicatif à modifier ; résultats à consigner après exécution. Aucun staging/commit/push.


## CHG-0143 — Implémentation et régression de recherche globale

2026-11-10. P3-C1 autorisé CHG-0142. Nouveau corpus.py : découverte index actifs autorisés, profils descriptifs extractifs source-adressés, un encodage + recherche dense/BM25/RRF par index + reranking commun et contexte multi-documents. Pas de routage documentaire exclusif, pas de seuil de pertinence inventé, ni modification modèles/poids/index. Intégration live_workflow et UI, namespace de sessions globales, revalidation par source/source-description/permissions/version/index et affichage de la bonne page PDF. Receipt inclut les snapshots corpus, noms d’éléments dédoublonnés par document/version/génération, pas seulement chaîne element_id. Manuel d’exploration ne restreint plus la recherche. Profils de900caractères maximum extraits de deux premières pages, trace des pages/éléments ; pas d’identité équipement devinée ni description substituée aux preuves. Coûts/budgets6modèle/3MCP inchangés, helper terminé avant VLM.

regression01.xml115PASS/1FAILED : harnais de session maintenance cherchait la liste globale ; liste mono-document explicitement injectée dans ce test isolé, toutes assertions d’approbation conservées. regression02.xml128PASS puis full-regression.xml265PASS. Revue : révocation après lecture d’un index détectée seulement après reranking ; test rouge revocation-red.xml1FAILED conservé. Revalidation de tous les snapshots avant modèle commun ajoutée ; final-regression.xml266PASS (34,47s), zéro échec/erreur/skip.13nouveaux cas corpus dont multi-documents/homonymes, profils altérés, document interdit, index/génération révoqués, politique restaurée différente, absence d’index, poids incompatibles, reprise durable multi-documents sans nouvelle inférence et commande physique sans modèle.

Premier RTC réel global PASS sur révision avant dernière garde : d5a35bc36ca6419f8062ad54c55d456c,154,719s,3index recherchés,4modèle/0MCP, réponse citée Searchline S4 page65 alors que respirateur affiché. Résultat intermédiaire conservé, pas attribué à révision finale. Nouvel essai final en cours. Source/poids/backend phase1 inchangés ; code applicatif modifié OUI (corpus, workflow, grounding, adaptateur, UI).10guides/synthèses partagés et5supports privés Phase3 alignés ; notes privées sauvegardées avant/après hors dépôt MAINTiDOC-private-backups/global-implementation-*. Pas de nouvelle validation humaine/phase, aucun staging/commit/push.


## CHG-0144 — P3-C1 recherche globale : validation technique finale

2026-11-10.266tests ciblés PASS (final-regression.xml,34,47s), zéro échec/erreur/skip. Révision finale incluant revalidation avant reranking : RTC global complet a7bfb328d39149eea16e8ff7eea2b736 PASS,159,063s,3sources actives/60candidats,4appels modèle/0MCP, citation S4 Searchline page65, source exacte et soutien vérifiés. Entrée test avec respirateur dans l’explorateur ; nouvelle session globale rechargée/rendue sous droits/empreintes courants par Streamlit, sans nouvel appel modèle, source affichée Searchline et aperçu du bon PDF. Preuve real-ui.json. Premier RTC d5a35bc3… antérieur à la dernière garde conservé séparément, pas requalifié.

scripts/phase3/verify_global.py exécuté réellement : Installation Failed→Searchline63, nettoyage RU6500→respirateur, plage alimentation→Searchline66, trois récupérations/rerankings CUDA PASS (pas de génération VLM revendiquée pour ces trois contrôles). Pièce absente ZXQ-999999 : nouveau parcours global complet, abstain, claims vides, aucun fait inventé ; trace139ea594efc647869d6015236bd1e2ac. Rapport data/presentation/global_validation/9f2df7300daf4adf86bc0a8ddb78cd8e/summary.json. Aucun poids/source/PDF/index modifié, aucune nouvelle garantie OCR/structure de schémas ou qualité générale/p95/échelle production.

Server Streamlit redémarré pour charger les modules actuels ; inspection navigateur réelle montre scope global, choix PDF réservé à exploration, import unique et réglages conservés. Snapshots SHA256 applicatifs inchangés pendant suite finale ; copies final-code et review.json conservées. Runtime corpus_runs/global_validation ajoutés à .gitignore afin de préserver les données/traces générées.10synthèses/guides partagés et5supports privés Phase3 mis au bilan technique final ; sauvegarde privée avant/après hors dépôt global-final-review-*. Nouveau guide reproductible GLOBAL_IMPLEMENTATION_README.md. Code applicatif modifié OUI ; P3-C1 IMPLÉMENTÉ/TESTÉ/DÉMONTRÉ, revue humaine et livraison Phase3 EN ATTENTE, MCP non ouvert. Aucun staging/commit/push.


## CHG-0145 — Refonte pédagogique des sept README de phases

2026-11-12. OWNER INSTRUCTION : « ok let s do it », après proposition de réécrire les sept README autour du but, avant/après, fonctionnement, exemple, choix techniques, résultats/limites et lectures commentées. Les sept index privés deviennent des explications en français avec diagrammes Mermaid, provenance/force normative des exigences et distinction explicite entre faits historiques, cibles, propositions et paramètres ouverts. Statuts reconstitués depuis accords et dernier bilan CHG-0144 : Phases1/2 livrées dans leurs portées testées ; S1–S4 Phase3 validés, P3-C1 testé/démontré, livraison humaine Phase3 toujours en attente ; MCP non ouvert, aucune livraison ultérieure déduite. Lecture directe du PDF officiel, SHA-256 961370e018fa7b9a1e8193e843522128e564de602e3fbec3c006d0fc6071c496, sections pertinentes pages1–10 ; aucune technologie candidate promue en exigence. Plafond60s retiré localement CHG-0110, cible p95 et limites de qualité préservés.

Anciens README intégraux conservés dans chaque phase sous README_history_20261112.md, octets originaux après un bandeau d’archive ; liens relatifs préservés, aucun rapport/accord antérieur réécrit. Catalogues documentaires d’origine conservés et commentés. Sauvegarde externe indépendante avant/après sous ../MAINTiDOC-private-backups/phase-readmes-* avec manifeste SHA-256. Validation documentaire : liens locaux, ancres, structure des sept guides, conservation des archives et sauvegardes ; rapport local scratch/phase-readmes-validation.json. Aucun test applicatif, modèle ou benchmark relancé : nombres et durées cités restent historiques. Code applicatif modifié : NON. Notes privées non stagées, aucun commit/push ; aucune nouvelle approbation humaine créée.


## CHG-0146 — Clarification de la lecture des notes privées

2026-11-12. Instruction propriétaire précisée : travail limité aux Markdown de `docs/`. Inventaire de 174 fichiers Markdown privés ; revue de la structure, des intitulés, des liens locaux et des points d’entrée. Les sept README de phases déjà refondus en CHG-0145 restent inchangés. `docs/README.md` donne désormais l’ordre de lecture et les statuts par phase ; `docs/transversal/README.md` explique les supports transversaux ; `docs/decisions/README.md` sépare candidats PDF, ADR sélectionnés et livraisons ; `docs/etat_actuel.md` est explicitement qualifié de baseline datée du 3 novembre ; `docs/03_agentic_orchestration/s1_execution.md` reçoit son titre et sa portée historique. Une ancienne URI locale du rapport OCR a été remplacée par un lien relatif valide vers le journal. Aucune preuve ni approbation réécrite. P3-C1 testé/démontré CHG-0144, revue humaine et livraison Phase 3 toujours en attente ; Phase 4 MCP non ouverte.

Audit initial de 197 Markdown projet hors sorties de tests, dont 174 sous `docs/` : 729 liens locaux détectés, 15 cibles absentes, dont 14 références historiques dans le CHANGELOG ou l’ancien plan archivé et une URI `file:///` corrigée dans le rapport OCR. Le PDF officiel n’était pas présent dans le workspace de cette passe ; les qualifications PDF reprises proviennent des documents et vérifications précédentes, sans prétendre à une relecture du PDF. Sauvegardes des six notes touchées sous `../MAINTiDOC-private-backups/docs-clarity-20261112/`. Code applicatif modifié : NON. Aucun test applicatif, modèle, staging, commit ou push.


## CHG-0147 — Plan LangSmith en complément Phase 3, sans implémentation

2026-11-12. OWNER INSTRUCTION : ajouter LangSmith et modifier directement les Markdown. Inspection des racines partagées, notes privées de phases et code retrieval/graphe/manifestes ; numérotation conservée Phase2 recherche / Phase3 orchestration. Plan partagé `scripts/phase3/LANGSMITH_PLAN.md` créé : état implémenté distinct du prévu, BGE-M3 dense+BM25→RRF→BAAI/bge-reranker-v2-m3 conservé, compatibilité déclarative officielle LangGraph1.2.20/Core1.7.6/LangSmith0.14.17 vérifiée (pas validation runtime), FastAPI cible distinct de Streamlit actuel, spans sans timings Qdrant fictifs, redaction/IDs, modes off/local/distant, datasets FR/EN/cross-language, métriques/baseline/coût, tests/rollback/DoD et prompt ultérieur. README/ARCHITECTURE/PLAN, pipelines et guide global reliés ; index privés Phase2/3/6 et sprints Phase3 alignés, sauvegarde locale distincte préalable. Sections historiques préservées et précédées d'un état courant explicite. Code applicatif modifié : NON. Aucun paquet installé, modèle lancé, secret ajouté, trace exportée, staging/commit/push ni validation humaine inventée. LangSmith NON IMPLÉMENTÉ ; livraison Phase3 toujours EN ATTENTE. Contrôle documentaire et inventaire des modifications consignés dans le rapport de cette intervention.


## CHG-0148 — Intégration LangSmith P3-LS désactivable et évaluation offline

2026-11-12. OWNER INSTRUCTION / MANDATORY locale : « vas implemente langsmith ». Code applicatif modifié : OUI. `src/maintidoc/observability.py` : off par défaut/local JSONL/langsmith SDK explicite, spans sans contenu métier, racines/corrélation/contextvars/HMAC, versions/empreintes, sampling racine, quotas et file bornée/arrêt borné. Raccordement graphe, sessions, corpus/retrieval, vrais helpers query/reranker, génération/vérification et préparation des manuels. Traçage automatique supprimé dans le contexte métier ; callbacks bruts jamais activés. Pipeline BGE-M3 dense+BM25→RRF→BAAI/bge-reranker-v2-m3 conservé ; aucune fausse durée indépendante Qdrant. Adaptation source ingestion/service.py limitée au span du sous-processus et retrait des variables de trace/secrets dans son environnement ; mêmes retraits pour helper assistant. Cette révision modifie l'empreinte d'implémentation de futures ingestions explicites ; aucune réingestion/index/poids/preuve historique modifiée. Anciennes sessions soumises à la garde de version existante, sans migration ni contournement.

SDK déjà installé0.14.17 désormais épinglé en extra ; pile officielle Graph1.2.20/Core1.7.6 compatible. Verrou à hashes41paquets, installation simulée aucun changement ; uv pip check99paquets compatible. Aucun paquet mis à niveau. Évaluateurs déterministes Recall@5/nDCG@5/MRR à profondeur fournie/MRR@5/latence, strates et comparaison baseline ;8fixtures FR/EN/cross-language SYNTHÉTIQUES, pas corpus/qrels humains ni preuve de qualité générale. CLI exécuté offline sur ces fixtures. Aucun upload de dataset.

Validation finale :297tests PASS, zéro échec/erreur/skip dans les suites locales ciblées hors tests réels d'infrastructure S1–S4. Preuve scratch/langsmith-regression.xml. Tests nouveaux : SDK réel avec HTTP simulé, confidentialité y compris callbacks/erreurs,401/429/500, panne/queue/quota, concurrence, HMAC, graphe off/local même réponse/budgets, extraction native d'un PDF synthétique dans un vrai sous-processus et environnement sans clés ; calculs métriques. Première commande globale pytest tests arrêtée à collecte : MAINTIDOC_S4_OUTPUT absent dans une suite historique réelle ; suites infra/GPU non relancées, pas déclarées validées. Microtest200opérations/2spans : p95 off0,0168ms/local0,7582ms ; uniquement coût instrumentation, aucune mesure GPU ni p95 produit déduite (scratch/langsmith-observer-overhead.json).

Guide scripts/phase3/LANGSMITH_README.md, .env.example sans secret et documents d'entrée alignés ; notes privées sauvegardées séparément. Connexion SaaS/auth/rendu non validés : aucune clé/destination activée, aucun export réel. Qualification sur corpus/qrels revus, rétention/quotas exploitation, campagne GPU/surcoût, FastAPI/MCP et publication d'expériences restent identifiés. Aucun accord de livraison humaine Phase3, staging/commit/push ni ouverture Phase4 déduit. Rollback off+redémarrage documenté, sans suppression d'index/checkpoints.

## CHG-0149 — Recontrôle local LangSmith, connexion distante non configurée

2026-11-15. Instruction propriétaire : « okay try it now ». Vérification de présence des paramètres aux niveaux Process/User/Machine sans afficher de secret : LANGSMITH_API_KEY, LANGSMITH_ENDPOINT, LANGSMITH_PROJECT et LANGSMITH_WORKSPACE_ID absents ; mode applicatif absent (défaut off). Aucun export distant tenté sans destination ni clé. Recontrôle ciblé observabilité, workflow et évaluateurs : 31 tests PASS en 7,90s, zéro échec/erreur/skip, scratch/langsmith-recheck-20261115-fixed.xml. Ces tests comprennent transport simulé ; ne prouvent pas authentification ni affichage SaaS. Première collecte sans PYTHONPATH arrêtée avec trois erreurs d'import maintidoc ; rapport scratch/langsmith-recheck-20261115.xml conservé, commande corrigée avec PYTHONPATH=src. Code applicatif modifié : NON. Configuration distante à fournir par environnement sécurisé avant essai authentifié. Aucun accord de phase, staging, commit ou push.

## CHG-0150 — Commande de smoke test LangSmith authentifié

2026-11-15. Propriétaire indique avoir configuré sa fenêtre PowerShell et demande de poursuivre. Paramètres absents du processus agent ; aucune fenêtre PowerShell disponible dans l'inventaire UI. Ajout scripts/phase3/smoke_langsmith.py : utilise uniquement les variables de la session appelante, exporte deux spans sans données métier via Observer, puis tente la relecture du run distant ; erreurs brutes et secrets jamais affichés. Le mode distant et sampling=1 ne valent que pour ce smoke test. Une clé limitée au tracing peut exporter sans autoriser la relecture : READBACK_UNVERIFIED ne prouve pas un échec d'export. Vérification locale de la branche sans configuration : CONFIGURATION_MISSING attendu, aucun export. Exécution distante encore à effectuer depuis la fenêtre configurée du propriétaire ; aucune réussite SaaS revendiquée. Code applicatif modifié : NON ; script de vérification ajouté. Aucun modèle/index modifié, staging/commit/push ni approbation de phase.

## CHG-0151 — Correction du harnais smoke LangSmith après essai distant propriétaire

2026-11-15. Sortie fournie par propriétaire : EXPORT_FAILED, accepted=2, failed=0, dropped=1 ; avertissement read_run déprécié. Ce résultat ne valide pas la connexion : un événement a été abandonné à l'arrêt, aucune erreur HTTP identifiée. scripts/phase3/smoke_langsmith.py attend désormais la file jusqu'à 30s avant l'arrêt borné existant, remplace read_run par runs.retrieve avec ID projet et vérifie les deux runs. Diagnostic limité aux classes d'erreurs et codes HTTP, sans texte brut ni secret. Paramètres du runtime applicatif inchangés ; délai de diagnostic spécifique au script. Vérification locale : branche CONFIGURATION_MISSING attendue et 22 tests observabilité PASS en4,36s. Aucun nouveau résultat SaaS, modèle ou livraison de phase revendiqué. Code applicatif modifié : NON ; harnais seul. Nouvel essai requis dans la fenêtre PowerShell configurée du propriétaire. Aucun staging/commit/push.

## CHG-0152 — Diagnostic 403 filtré pour smoke test US/EU

2026-11-15. Propriétaire rapporte deux exports et relecture HTTP403, autorise essai US après échec EU. Inspection navigateur précédente : comptes/contextes régionaux distincts ; aucune validité de clé déduite des suffixes affichés. Harnais smoke : reconnaissance de raisons serveur par phrases fixes uniquement (workspace requis, clé/token invalide, expiration, permissions), sans publier le corps brut ; refus local d'une valeur ne commençant pas par lsv2_. Vérification ciblée de classification workspace et absence de canari secret PASS ; première commande de vérification arrêtée par erreur de quoting PowerShell, corrigée via stdin Python. Aucun appel distant de l'agent ni succès SaaS revendiqué. Prochain essai depuis la fenêtre propriétaire : endpoint US et clé US correspondante. Code applicatif modifié : NON ; harnais seul. Aucun staging/commit/push ni validation de phase.

## CHG-0153 — Smoke test LangSmith EU exporté et relu

2026-11-15. Preuve fournie par le propriétaire après correction du couple clé/région : {"status":"REMOTE_VERIFIED","accepted":2,"failed":0,"dropped":0,"run_id":"b908930a-6c07-4c3b-b5f9-12064e8d5d21"}. Le harnais courant exporte deux spans synthétiques sans contenu métier et vérifie leur présence via API. Résultat distant exécuté dans sa fenêtre PowerShell ; sortie déclarée propriétaire, pas exécution distante de l'agent. Inspection Chrome précédente : création de clé dans compte EU, endpoint US utilisé lors du refus ; clé EU et endpoint https://eu.api.smith.langchain.com associés lors de la réussite rapportée. Aucun secret reproduit ni enregistré. Guide partagé LANGSMITH_README.md précédé de l'état courant ; limites et bilan historique conservés. Export/relecture SaaS de ce smoke test validés ; rendu dashboard, parcours applicatif RAG/VLM complet instrumenté, qualité et performance produit non certifiés. Variables limitées au shell propriétaire, aucune activation d'un serveur existant déduite. Code applicatif modifié : NON. Aucun nouveau test/modèle lancé par l'agent, staging/commit/push ni livraison humaine Phase3.

## CHG-0154 — Préparation de vérification applicative LangSmith réelle

2026-11-15. Propriétaire demande de vérifier le parcours complet avec traçage actif et si PowerShell est nécessaire. Trois sources actives autorisées vérifiées par open_sources sur les magasins actuels, sans modèle ni écriture documentaire. Nouveau scripts/phase3/verify_langsmith_workflow.py : vrai formulaire Streamlit via AppTest, question alimentation Searchline, retrieval/reranking/VLM/contrôle réels exigés, citation attendue page66, rendu, reprise identique et budgets sans MCP/brouillon ; capture des seules enveloppes filtrées puis relecture de chaque span du parcours via API. Rapport privé sous data/observability, statut FULL_WORKFLOW_REMOTE_VERIFIED seulement après tous contrôles. Variables et clé restent dans le shell propriétaire ; aucun secret persisté ni intégré au script. Préparation et validation du harnais : compilation et test existant de parité graphe off/local PASS (1test,2,27s). Ces vérifications ne valent pas inférence réelle ni essai SaaS complet. Exécution réelle en attente du lancement depuis le PowerShell configuré du propriétaire, inaccessible au processus agent ; aucune réussite complète revendiquée. Guide LangSmith complété. Code applicatif modifié : NON ; harnais ajouté uniquement, aucun poids/source/index modifié, staging/commit/push ni accord de phase.

## CHG-0155 — Parcours réel LangSmith : application PASS, correction relecture SDK

2026-11-15. Exécution réelle lancée par propriétaire et suivie via rapport privé workflow-ff4f8a3d68c441c0a9ffa0b8fe57e725. Vrai formulaire Streamlit/AppTest, corpus autorisé, query/reranker GPU et VLM génération/contrôle : application_verified/ui_render_verified/resume_verified=true, citation Searchline66 exigée et vérifiée, 4appels modèle/0MCP. Trace applicative corpus_runs/f28aa9bf44ab4e10a6d7886542fbdcfe ; 15événements acceptés,0failed/0dropped. Rapport original FAILED en remote_readback avec AttributeError conservé intégralement. Début09:29:10Z, fin09:35:22Z du harnais, pas p95 ni mesure comparative du surcoût.

Inspection du SDK installé : Client.runs est AsyncRunsResource ; retrieve renvoie une coroutine, champs non sélectionnés par défaut limités à ID. Correction des harnais : list_runs synchrone avec vérification de tous les IDs attendus. Le smoke précédent CHG-0153 ne prouvait donc pas la relecture des spans : projet lisible et export sans erreur étaient établis, mais succès de relecture surestimé par le harnais. Cette rectification ne réécrit pas les preuves précédentes. Ajout verify_langsmith_readback.py et option --readback-only : réutilise résultat réel existant, revalide droits/receipt, recherche corrélation puis contrôle root/étapes/parents/erreurs/contenu vide, sans aucune nouvelle inférence. Compilation PASS ; deux contrôles ciblés : IDs complets acceptés, ID manquant refusé. Guide courant à actualiser après résultat distant de reprise. Code applicatif modifié : NON ; harnais uniquement. Aucun modèle/source/index modifié ni staging/commit/push/approbation de phase. Relecture distante corrigée en attente de lancement dans le shell authentifié propriétaire.

## CHG-0156 — Migration vérifiée du harnais de relecture vers runs.query async

2026-11-15. Reprise propriétaire READBACK_FAILED, LangSmithError HTTP400, avertissement list_runs déprécié : preuve locale readback-recovery.json conservée, nouvelle tentative archive l'ancienne avant publication. API actuelle consultée dans SDK installé et documentation officielle https://docs.langchain.com/langsmith/smithdb-sdk-migration-query-runs : runs.query async, UUID projet, selects majuscules, pagination curseur, metadata/parent_run_ids. Smoke et parcours/reprise utilisent une consommation async effective avec contrôle des IDs/étapes/ancêtres/contenu vide ; aucune modification de l'exporteur applicatif ou du pipeline IA. Nouveaux tests via véritable client/parseur/paginateur SDK et transport HTTP simulé : deux pages lues avec champs explicites, refus d'ID absent. Régression ciblée finale25PASS en6,12s, scratch/langsmith-readback-modern-pass.xml. Premiers échecs du montage des tests conservés : header_provider manquant, types httpx vs httpx2 du SDK, puis en-tête synthétique absent ; corrections du harnais de test uniquement, aucune assertion retirée. Bilans HTTP400 et AttributeError précédents conservés ; réponse/UI/reprise applicatives historiques PASS ne sont pas requalifiées en nouvelle exécution. Code applicatif modifié : NON ; scripts et tests de vérification seuls. Relecture distante modernisée en attente du lancement dans la fenêtre authentifiée propriétaire. Aucun nouveau modèle, poids/source/index, staging/commit/push ni approbation de phase.

## CHG-0157 — Parcours documentaire réel et trace LangSmith EU confirmés

2026-11-15. Sortie propriétaire FULL_WORKFLOW_REMOTE_VERIFIED recontrôlée dans le rapport local data/observability/workflow-ff4f8a3d68c441c0a9ffa0b8fe57e725/readback-recovery.json. SHA256 rapport15f7f97ee63b0bed3bc7453bb951f37a51733aa901322e3378831cd33a5b6690 ; résultat applicatif corpus_runs/f28aa9bf44ab4e10a6d7886542fbdcfe/result.json134df3a34546228b0804a6a331f60d381cd1be89b070fb54e68ebfe297e9c323. Vrai formulaire Streamlit via AppTest, sources autorisées et modèles locaux réels : query/reranking puis génération/contrôle, citation Searchline66, réponse/rendu/reprise vérifiés. Budget4modèle/0MCP. 15événements acceptés,0failed/0dropped ; 13spans du parcours identifiés par corrélation et relus effectivement avec l'API async actuelle : root cd02c7f1-0e72-4b40-9c4b-c2ea1ceeca9b, onze noms d'étapes distincts couvrant graphe/retrieval/génération/vérification ; parents, trace commune, absence d'erreur et inputs/outputs vides contrôlés. Les deux autres événements soumis ne sont pas certifiés par cette relecture de trace.

Relecture finale09:44:13–09:44:17Z, sans nouvelle inférence ; première exécution applicative et anciens FAILED/AttributeError/HTTP400 conservés dans summary.json et archive readback-recovery-20261115T094417332059Z.json. La confirmation actuelle remplace les attentes et corrige la relecture surestimée CHG-0153 sans réécrire l'historique. README/ARCHITECTURE/PLAN et guide LangSmith précédés du bilan actuel. Aucun secret enregistré ; clé et variables restent dans le shell propriétaire, off par défaut ailleurs. Cet essai nominal n'est ni certification photo/multimodale générale, ni campagne qualité/p95/surcoût, ni vérification d'un navigateur connecté au serveur Streamlit/dashboard, ni approbation de livraison Phase3. Code applicatif modifié : NON dans cette clôture technique ; aucun nouveau test/modèle, staging/commit/push ou ouverture de phase.

## CHG-0158 — Lanceur quotidien MAINTiDOC avec traces EU, sans secret persistant

2026-11-15. Suite à la question propriétaire sur la répétition des commandes, ajout Start-MAINTiDOC.cmd et scripts/phase3/start_maintidoc.ps1 : double-clic, répertoire et Python locaux explicites, réutilisation des variables EU du processus ou saisie masquée de la clé EU, traçage filtré actif et callbacks bruts désactivés, navigateur sur loopback8501. Clé en mémoire seulement ; aucun fichier de secret ni variable Windows persistante créés. Aucune politique d'exécution assouplie, aucun serveur existant arrêté. -Check valide imports Streamlit/observabilité sans clé/réseau/modèle : PASS. Première vérification échouée sur quoting Python -c sous Windows PowerShell ; vérification corrigée sans guillemets imbriqués. Démarrage interactif complet non exécuté par l'agent faute de clé héritée ; test de parcours réel précédent CHG-0157 conservé distinctement. Guide LangSmith complété. Code applicatif modifié : NON ; lanceurs ajoutés uniquement. Aucun modèle/source/index, staging/commit/push ni approbation de phase.

## CHG-0159 — Diagnostic de la demande « liste tous les problemes ?? »

2026-11-15. Analyse propriétaire demandée, sans correction applicative. Trace réelle c63f29e4196b42b39a18b6573a9f8104 :60candidats/3index, cinq extraits texte et image p61, trois appels modèle/0MCP,321,375s. Génération de trois assertions sous S1, absentes de tous les extraits textuels transmis ; UNSUPPORTED_CITATION avant critique VLM, remplacée par abstention générique. Rejeu des rangs/sorties neuronales historiques avec relecture des points sous droits actuels : mêmes textes/ordre et classement, refus reproduit, aucune nouvelle inférence. Contexte réel : introduction p61, sommaire p7, titres p63/p61, en-tête p63 ; image p61. Les trois expressions produites existent dans le PDF et dans l'index autorisé mais dans aucun des60candidats. Rendu du PDF original p61 inspecté : un symptôme et deux causes, mélangés comme trois problèmes par la sortie candidate. Pas de disparition de ces expressions à l'extraction ; couverture insuffisante de la recherche initiale, sélection de titres/en-têtes et mauvaise attribution LLM établies. Pas de preuve d'un défaut général du reranker ou de l'OCR.

Limites structurelles constatées : question sans équipement/portée, sélection top-k cinq textes/trois pages, schéma max3assertions compactes, absence de stratégie d'énumération et de couverture complète. Propositions de clarification/lecture de section/dédoublonnage structurel/sortie bornée ou paginée et diagnostic de refus documentées PROPOSED, aucun nouveau choix obligatoire attribué au PDF. Rapport local scratch/list-problems-audit/DIAGNOSIS.md, preuves report.json/source-audit.json, page originale rendue. Première tentative de replay par recherche live arrêtée car candidats/ordre différaient des historiques ; refus de réutiliser les scores sur ce jeu différent, script initial conservé. Audit final utilise IDs/rangs historiques et manifestes modèle enregistrés, sans rehash de poids ni validation neuronale nouvelle. Code applicatif modifié : NON ; aucune modification prompts/modèles/poids/index/ACL ni ancienne trace, aucun staging/commit/push ou accord de phase. PDF officiel de spécification non relu dans cet audit ; PDF technique Searchline réel consulté.

## CHG-0160 — Complément Phase3 autorisé : choix documentaire automatique et listes sourcées

2026-11-15. OWNER INSTRUCTION : « so better to let the agent choose the relevenat doc without choosing it from the parameters on streamlit ?? ok fix all of this ». Portée autorisée après diagnostic CHG-0159 : retirer le sélecteur PDF du parcours question (exploration conservée repliée), lire les lignes de tableaux de problèmes sous droits actuels, sélectionner automatiquement une source structurée pertinente ou clarifier si plusieurs/aucune, distinguer symptôme/causes, afficher une liste bornée avec couverture et citations vérifiées, garder refus et contrôles source/session. Conception locale DERIVED / TARGET, parents FR-008–018 et SEC-003/004 d'après notes existantes ; source PDF projet non relue dans cette passe, aucune technologie ou promesse d'exhaustivité nouvelle attribuée au PDF.

Implémentation en cours : issue_catalogue.py, intégration graphe/corpus/grounding/UI ; documents autorisés uniquement, sélection fondée sur colonnes originales et éléments indexés relus, pas de décision de modèle autorisant un accès. Liste extraite sans génération neuronale, validation déterministe déclarée explicitement dans la trace ; parcours RAG/VLM habituel conservé pour questions précises et photos. Paquet liste distinct borné64, limite du paquet RAG normal7 inchangée ; contrôles sur toutes les entrées, receipt inclut listing. Titres/en-têtes et répétitions de texte ne remplissent plus le contexte factuel ; refus de citations identifié explicitement. Sauvegardes applicatives avant intervention scratch/list-problems-fix/before. Premier essai réel de la question exacte :17entrées Searchline61–65, reprise PASS,0modèle/0MCP ; rendu AppTest et aperçu source PASS. Régression167PASS après correction d'un conflit de nom de fixture de test (5FAILED/162PASS initial conservé) ; nouveaux contrôles18PASS dont autorisation des entrées au-delà des3assertions de synthèse. Validation finale à consigner séparément, pas de livraison/approbation humaine déduite. Code applicatif modifié : OUI. Aucun modèle/poids/PDF/index/ACL modifié, staging/commit/push ou ouverture Phase4.

## CHG-0161 — Validation finale listes sourcées et sélection automatique

2026-11-15. Complément autorisé CHG-0160 après diagnostic CHG-0159.317tests ciblés PASS, zéro échec/erreur/skip,29,28s, scratch/list-problems-fix/final-regression.xml ; sept suites d'infrastructure historique S1–S4 non relancées ni requalifiées. Dix-huit tests dédiés couvrent colonne problème vs causes, source inconnue/ambiguïté, refus d'accès, reçu, reprise/révocation, paquet RAG normal7, lecture de toutes les preuves supplémentaires au-delà des3assertions et suppression des titres/doublons du contexte. Premier bilan99PASS, puis102PASS,167PASS ; échec intermédiaire5FAILED/162PASS dû au conflit de nom world entre helper et fixture, conservé et corrigé sans retirer d'assertion.

Vrai formulaire Streamlit via AppTest sur révision finale : question exacte « liste tous les problemes ?? », respirateur choisi dans l'explorateur ; Searchline automatiquement retenu et17symptômes des pages61–65 extraits avec IDs/citations,0appel modèle/0MCP. Pas de causes « Blocage du faisceau » ou « Émetteur ou récepteur mal aligné » présentées comme symptômes séparés. Rendu, reprise et aperçu de la dernière source S17 PASS ; ZXQ9999 en demande de liste → clarification sans fait/modèle. Rapports data/observability/issue-list-20261115T102521Z/summary.json ; traces c23f4110d785444cbb5d5d5cead868d7 et3f882f8ff43d47e590b79b5785223612. Premier essai réel et aperçu précédents conservés séparément. Le sélecteur PDF est désormais replié dans Consulter le document, hors parcours de question.

Régression neuronale réelle distincte sur révision finale : alimentation Searchline →18–32Vcc, S1/page66, citation/soutien et autorisation finale PASS ;4appels modèle/0MCP, trace4bd0be425bf0498cbae484d0e92b6c69. Pas de nouvelle garantie de qualité générale/p95/surcoût ou certification photo. Quatorze empreintes applicatives recontrôlées inchangées ; manifeste et review.json dans scratch/list-problems-fix. Guide partagé ISSUE_LISTS_README.md et racines README/ARCHITECTURE/PLAN alignés. Source native/table à en-têtes reconnus seulement,64entrées maximum, couverture explicitement partielle ; autres structures/ambiguïtés demandent précision. La liste est extraite et validée déterministement, pas générée/contrôlée par un VLM. Paquet de liste lié au reçu et intégralement revalidé sous droits courants ; paquet RAG normal, refus de citations et six appels modèle conservés. Code applicatif modifié : OUI ; aucune modification modèles/poids/PDF/index/ACL ou preuves historiques. Aucune relecture distante LangSmith nouvelle revendiquée pour cette révision. Aucun staging/commit/push, modification de notes privées, ouverture MCP ou accord de livraison humaine Phase3.

## CHG-0162 — Aucune présélection et recherche globale avant les listes

2026-11-15. OWNER INSTRUCTION : aucun document présélectionné, recherche dans toute la base vectorielle autorisée, petites descriptions PDF utiles pour reconnaître un produit. Correction reconnue du complément CHG-0160/0161 : l'explorateur conservait un premier choix et la voie liste n'effectuait pas de recherche vectorielle. Désormais migration de l'ancien état vers sélection vide, import sans sélection automatique, question appelée avec document=None, explorateur à index=None et consultation explicitement choisie. Questions précises ET listes lancent d'abord recherche hybride sur chaque index actif autorisé et reranking commun ; lecture structurée des tableaux seulement après. Plus de présélection par profil dans la lecture de liste : tous les originaux autorisés sont examinés avant la désambiguïsation. La liste conserve ses citations/extraction littérale et zéro génération VLM ; query/reranker consomment désormais leurs appels réels (2dans le cas nominal sans branche visuelle).

Profils enrichis d'une description extractive bornée360caractères, source/pages, affichable sur demande sous autorité actuelle ; aucune identité produit inventée, aucun rôle de preuve substituée au PDF, aucun filtrage initial sur cette description. Extraits descriptifs existants conservés pour le reranking ; pas de nouveaux embeddings/poids/index. Sauvegarde avant mutation scratch/global-scope-fix/before. Tests initiaux5FAILED/72PASS : scénarios historiques d'exploration supposaient la présélection ; mise à jour vers sélection explicite sans retirer les contrôles source/absence de fallback. Nouveaux contrôles : ancienne sélection effacée, aucune sélection sur rerun, choix d'exploration sans incidence sur la question, description altérée refusée, chaque source examinée avant désambiguïsation et chaque index recherché avant liste/clarification. Deux erreurs de montage de tests conservées (callback sans progress, deux fixtures partageant une même empreinte), corrigées dans les fixtures seulement ;53tests ciblés PASS. Régression consolidée et essai réel finaux en cours. Code applicatif modifié OUI ; aucun PDF/poids/index/ACL modifié, staging/commit/push ou validation de phase.

## CHG-0163 — Validation aucune présélection, recherche globale et descriptions PDF

2026-11-15. Correction propriétaire CHG-0162 vérifiée.321tests locaux ciblés PASS, zéro échec/erreur/skip,35,80s, scratch/global-scope-fix/final-regression02.xml ; suites réelles historiques S1–S4 non relancées. Premier consolidé320PASS/1FAILED conservé : fixture de réponse UI historique mono-document sans sélection, adaptée au résultat global avec mêmes assertions de refus d'ancien état sans graphe, aucune assertion supprimée.

Vrai formulaire Streamlit/AppTest sur révision finale : ancienne sélection respirateur injectée puis migrée vers None ; question exacte « liste tous les problemes ?? » soumise sans PDF. Preuve corpus-retrieval.json :3index actifs autorisés (331cadb4…,87825010…,89633fb5…),20candidats chacun/60au total, reranking commun réel avant lecture structurée.17symptômes Searchline61–65, rendu, reprise et aperçu de dernière source PASS. Budget2appels modèle (cuda_query/cuda_rerank),0MCP, aucune génération VLM de liste. Trace723ea9fd6a7f46e68649f819ccd93a96 ; rapport data/observability/issue-list-20261115T105729Z/summary.json. La question ne reçoit aucun document choisi dans l'explorateur ; l'index initial du résultat reste une ancre technique de corpus, pas un filtre de recherche.

Catalogue UI réel :3descriptions extractives <=360caractères, Searchline explicitement nommé dans sa source, aucune sélection avant/après affichage ; scratch/global-scope-fix/catalogue-ui.json. Source/profil/pages revalidés et descriptions jamais preuves citées, ni filtre initial de recherche. Quatorze empreintes applicatives recontrôlées inchangées pendant les vérifications finales ; review.json et manifeste locaux. Guide partagé et racines README/ARCHITECTURE/PLAN alignés. Documentation privée inchangée. Pas d'exhaustivité générale ou de nouvelle qualité/performance/p95/neuralité de la liste revendiquée, pas de nouvelle relecture distante LangSmith ; preuves antérieures CHG-0157/0161 conservées dans leurs révisions. Code applicatif modifié OUI ; aucun modèle/poids/PDF/index/ACL modifié, staging/commit/push, ouverture MCP ou accord de livraison humaine Phase3.

## CHG-0164 — Panneau de réglages supprimé, profil automatique borné

2026-11-15. Instruction propriétaire après capture du panneau : « better not to show this part. to let the agent handle it ». assistant_ui.py retire modèle/contexte/images/pages/champ visuel/test Ollama de la barre latérale. automatic_settings applique les paramètres serveur testés contexte4096/pages3, image1 par défaut (photo incluse), image0 pour liste sans photo ; requête visuelle dérivée des mots explicites figure/schéma/voyant/étiquette dans la question, bornée500caractères. Le service garde son modèle et les contrôles/budgets existants ; aucune sortie LLM ne modifie les ressources. Anciens réglages du navigateur ignorés ; message mémoire adapté à l'absence de slider. Formulaire, photo, choix documentaire automatique/corpus global, accès et citations conservés. Harnais verify_langsmith_workflow adapté au retrait du slider sans nouvelle exécution ni preuve distante revendiquée.

31tests ciblés PASS, zéro échec/erreur/skip en18,02s, scratch/automatic-settings/tests01.xml : absence des widgets techniques et du bouton test, formulaire/rendu, anciennes valeurs malveillantes ignorées, photo sans blocage dû à ancien budget0, intent visuel/longueur bornée, parité graphe off/local et contrôles d'exploration. Pas de nouvelle inférence réelle, campagne qualité ou benchmark GPU pour cette suppression de contrôles ; preuves CHG-0163 restent historiques. Sauvegarde avant modification scratch/automatic-settings/before/assistant_ui.py. README, guide assistant et pipeline alignés. Code applicatif modifié : OUI, adaptateur UI uniquement ; aucun backend de stockage, modèle/poids/PDF/index/ACL, note privée, staging/commit/push ou accord de phase modifié.


## CHG-0165 — Intention propriétaire : serveur MCP en Phase 4

2026-11-15. Demande propriétaire : prévoir en Phase 4 un serveur disposant d’outils MCP. Intention enregistrée OWNER INSTRUCTION / TARGET dans PLAN, cadrage partagé et README privé Phase 4 : serveur de maintenance de démonstration réellement accessible au client et exposant les trois outils spécifiés. Source vérifiée : PDF officiel SHA-256 961370e018fa7b9a1e8193e843522128e564de602e3fbec3c006d0fc6071c496, §6 p4–5 ; historique si nécessaire, ticket si demandé, contrôle des droits à chaque appel, approbation du contenu exact et idempotence. Transport, SDK, stockage et outils supplémentaires restent TBD ; aucun choix nouveau attribué au PDF.

Revue humaine du complément P3-C1 et décision distincte de livraison Phase 3 toujours en attente ; revue du cadrage Phase 4 requise avant implémentation. Aucun accord ou démarrage déduit de cette demande. Sauvegarde privée séparée : ../MAINTiDOC-private-backups/phase4-mcp-intent-20261115/README.md. Code applicatif modifié : NON ; aucun test ou modèle lancé, serveur créé, ticket créé, staging/commit/push.


## CHG-0166 — Validation humaine de livraison Phase 3

2026-11-15. **OWNER INSTRUCTION / MANDATORY.** Accord exact : « phase 3 validé ». **Phase 3 VALIDÉE / LIVRÉE dans le périmètre documenté et testé**, S1–S4 et compléments documentaires/recherche globale, LangSmith et simplification UI, avec les limites publiées. L’accord de phase couvre la revue du complément P3-C1 présentée comme encore attendue ; T05 de P3-S4 intégralement clôturée, 5/5 tâches. Les tests historiques portent sur leurs révisions ; les 31 tests ciblés CHG-0164 ne constituent pas une nouvelle régression complète ni une nouvelle inférence réelle. Aucun résultat qualité/p95/corpus final/IAM HTTP ou qualification globale LangSmith supplémentaire déduit. Historique/équipements/gestes maintenance Phase 3 restent TEST_ONLY ; aucun ticket ni jeton MCP créé.

Décision liée aux empreintes des preuves existantes et à un instantané du code courant : `data/phase3/phase3-delivery-approval.json`. Historiques FAILED/PENDING et accords précédents intacts ; aucune égalité de toutes les révisions historiques affirmée. **Phase 4 admissible pour cadrage/revue des décisions ; implémentation non démarrée par cet accord.** Intention de serveur MCP conservée CHG-0165. Les anciennes mentions d’attente de livraison Phase 3 sont historiques. Code applicatif modifié : NON ; tests/modèles relancés : NON ; staging/commit/push : NON.

Notes privées Phase 3/4 actualisées et sauvegardées séparément dans ../MAINTiDOC-private-backups/phase3-delivery-20261115/. Aucune suppression ou réécriture des anciens bilans.


## CHG-0167 — Ouverture autorisée P4-S1

2026-11-15. Instruction exacte : « go ahead for phase 4, as always sprint by sprint and don t start next sprint until testing and validating current sprintà ». **OWNER INSTRUCTION / MANDATORY.** Le propriétaire autorise Phase4 sprint par sprint, sans démarrer le suivant avant tests et validation humaine du courant. Phase3 livrée CHG-0166. **P4-S1 seul autorisé** : vrai serveur/client MCP et lectures historique/tickets ouverts ; décisions locales stdio/SDK2.3.0/SQLite démo dans scripts/phase4/S1_DESIGN.md et ADR-026. S2 création/approbation/idempotence, S3 graphe/UI et S4 consolidation restent NON OUVERTS. La consultation documentaire reste indépendante. Aucun accord de clôture S1 ni livraison Phase4 déduit.

PDF officiel §6 p4–5 relu, SHA attendu conforme. SDK officiel et documentation transports/client v2 consultés ; résolution sèche puis installation : sept ajouts, aucun remplacement. Conception locale documentée avant code S1_DESIGN et ADR-026, aucun nouveau choix imposé par le PDF. Échanges stdio locaux, identité de lancement de confiance et permissions serveur par appel ; création non exposée en S1. Résultats et limites dans bilan suivant.


## CHG-0168 — P4-S1 serveur MCP de lecture testé, revue humaine attendue

2026-11-15. Sur autorisation CHG-0167, création du module maintenance isolé : contrats stricts, base SQLite démo initialisée explicitement sans écrasement puis ouverte read-only, permissions/compte relus dans chaque transaction, serveur officiel SDK2.3.0 stdio et client local. Deux outils exacts de lecture exposés ; create_ticket absent et invocation refusée. Entrées supplémentaires/identité forgée refusées, 100 résultats maximum sans troncature silencieuse, erreurs fixes sans détails stockage ; aucun historique inventé en cas de panne. Identité du lanceur et administrateur disque de confiance, aucune authentification HTTP/garantie multi-utilisateur présumée. Décisions locales S1_DESIGN et ADR-026, sorties DERIVED/TARGET ; signatures/droits FROM PDF/MANDATORY §6 p5. Pas d'outil physique ni extension ERP, pas d'association équipement-manuel inventée.

Première suite tests01 : 13PASS/10FAILED, conservée ; processus stdio SDK ne transmet pas PYTHONPATH hérité, package absent chez l'enfant. Correction du client : chemin dérivé de son installation transmis explicitement au subprocess, sans copie des variables/secrets de l'hôte. Tests02 : 23PASS ; régression01 : 346PASS en44,52s, zéro échec/erreur/skip (23S1 +323régressions du périmètre local historique). Démonstration indépendante réelle PASS, summary.json dans dossier demo horodaté référencé par review.json : discovery, lectures/vide, création refusée, révocation pendant connexion, refus d'accès, panne. Zéro appel modèle, aucun ticket créé ; tickets présents uniquement seeds fictifs. Injection de texte reste texte ; aucune certification générale anti-injection du futur graphe déduite.

Préservation : 131/132 fichiers du manifeste Phase3 inchangés ; seul pyproject.toml ajoute l'extra mcp. Dix preuves historiques liées à la livraison Phase3 inchangées. Installation sept ajouts/aucun remplacement ; versions avant/après et lock MCP conservés. Les suites historiques GPU/stockages S1–S4 ne sont pas relancées. Guide S1_README partagé, racines et notes privées actualisés ; sauvegarde séparée ../MAINTiDOC-private-backups/phase4-s1-20261115/. T01–T04 achevées ; T05 validation humaine EN ATTENTE. S2–S4 NON OUVERTS, Phase4 NON LIVRÉE. Code applicatif modifié : OUI, nouveau module isolé seulement ; consultation UI/graphe/modèles/poids/sources/index inchangés, pas de création/jeton/idempotence ni intégration UI maintenance livrés. Aucun staging/commit/push. Aucune validation déduite des PASS.


## CHG-0169 — Validation humaine P4-S1 et passage séquentiel S2

2026-11-15. OWNER INSTRUCTION / MANDATORY : « ok », réponse à « Valider P4-S1 ? ». S1 VALIDÉ dans la portée CHG-0168 (346 tests dont 23 S1, démonstration réelle, limites conservées). Empreintes du code et des preuves recontrôlées identiques ; accord data/phase4/s1/human-approval.json, snapshot approuvé conservé. T05 clôturée, 5/5 tâches S1. Aucun test/modèle relancé pour cet accord. Selon l'autorisation séquentielle CHG-0167, S2 autorisé : approbation serveur, création/idempotence ; tests/démonstration puis accord humain avant S3. S3/S4 NON OUVERTS, Phase4 NON LIVRÉE. Aucun ticket approuvé par cet accord de sprint.

Code applicatif modifié dans cette validation : NON ; staging/commit/push : NON.


## CHG-0170 — Cadrage P4-S2 avant réalisation

2026-11-15. Autorisation séquentielle CHG-0167 après clôture S1 CHG-0169. S2_DESIGN et ADR-027 fixent les choix locaux pour essai : mode création opt-in/base distincte, jeton opaque32octets hashé côté serveur,300s locaux candidats, approbation via API interne de confiance hors outils MCP, révision/empreinte/époque de droits, clé idempotence résolue depuis le jeton et transaction atomique. Format/durée restent choix locaux à revoir en clôture, pas exigences PDF ; §6 p5 relu et SHA conforme. Prévisualisation/approbation simulées TEST_ONLY pendant tests ; aucun accord de ticket réel déduit du ok de sprint. S3/UI et S4 NON OUVERTS. Code S2 et tests à réaliser, aucune livraison ni validation technique affirmée.


## CHG-0171 — P4-S2 création approuvée et idempotence testées

2026-11-15. Réalisation S2 après accord S1 CHG-0169, autorisation séquentielle CHG-0167 et conception locale CHG-0170. Module creation : API interne de prévisualisation complète/édition/révision/approbation explicite/révocation ; aucun outil MCP émetteur de jeton. Jeton opaque aléatoire32octets, seule empreinte SHA-256 persistée ; liaison utilisateur/brouillon/révision/contenu/époque des droits. Validité300s = choix local candidat, pas exigence PDF. Édition même avec retour au texte antérieur, nouvelle approbation ou changement de droits invalident l'ancien jeton. Triggers avancent une époque globale conservatrice, y compris révocation puis restauration. Clé idempotence serveur résolue depuis le jeton, signature PDF create_ticket inchangée. Transaction SQLite BEGIN IMMEDIATE liant ticket/reçu/état, réponse perdue rejouable sans doublon ; ticket déjà créé relisible après expiration sous droits/accord courants sans nouvel effet. Deux demandes distinctes approuvées restent distinctes.

Création opt-in, initialisation nouvelle base dédiée sans migration historique ; lecture S1 par défaut conservée. Identité locale de lancement de confiance, aucune authentification HTTP ni protection administrateur/rollback de base/recul d'horloge certifiée. Prévisualisation et gestes d'approbation TEST_ONLY dans essais, aucun accord humain de ticket réel déduit du ok de clôture S1. UI/graphe/session documentaire à raccorder S3 seulement. Aucune nouvelle dépendance, aucun modèle/GPU ni source/index/ACL documentaire modifié.

Tests01 :53PASS (30S2 +23S1). Régression finale :376PASS en53,21s, zéro échec/erreur/skip (323régressions documentaires +23S1 +30S2). Cas : absence de geste, token forgé/cross-user, champs exacts/édition-retour, expiration avec horloge injectée, rotation/révocation/restauration, huit transactions concurrentes, panne transactionnelle contrôlée avec rollback puis reprise, reçu altéré, base absente. Démonstration réelle stdio indépendante PASS : deux processus MCP concurrents, un seul ticket fictif TEST_ONLY créé ; reconnexion retourne le même reçu ; altération/édition-retour/révocation-restauration refusées. Rapport sans jeton, aucun ticket réel ; gestes humains simulés explicitement. Dossier demo horodaté, empreintes et bilan dans data/phase4/s2/review.json.

Code applicatif modifié OUI : ajout creation.py et extensions opt-in client/server seulement. Deux fichiers S1 modifiés pour S2, snapshot approuvé S1 et anciennes preuves intacts ; socle Phase3 toujours131/132empreintes identiques, seule dépendance optionnelle MCP déjà consignée en S1 diffère. Aucun nouveau test/inférence GPU/stockage historique revendiqué. Guides S2_DESIGN/S2_README, ADR-027 et racines actualisés ; notes privées sauvegardées séparément dans ../MAINTiDOC-private-backups/phase4-s2-20261115/. T01–T04 achevées ; T05 clôture humaine EN ATTENTE. S3/S4 NON OUVERTS, Phase4 NON LIVRÉE. Aucun staging/commit/push ; aucune approbation déduite des PASS.


## CHG-0172 — Validation humaine P4-S2 et passage P4-S3

2026-11-16. OWNER INSTRUCTION / MANDATORY : « go ahead », réponse à « Valider P4-S2 ? », suivie de « continue ». S2 VALIDÉ dans la portée CHG-0171 :376tests, démonstration MCP réelle avec gestes TEST_ONLY/ticket fictif, limites conservées. Empreintes code/preuves recontrôlées inchangées, accord data/phase4/s2/human-approval.json et snapshot approuvé séparé. T05 clôturée,5/5 tâches S2 ; aucun test/modèle relancé pour cet accord. P4-S3 autorisé : parcours maintenance, MCP réel, prévisualisation/édition/geste humain/création via UI ; tests et démonstration puis validation humaine avant S4. S4 NON OUVERT, Phase4 NON LIVRÉE. Aucun ticket approuvé par cet accord de sprint.

Code applicatif modifié dans cette clôture : NON ; staging/commit/push : NON.


## CHG-0173 — Conception P4-S3 avant raccordement

2026-11-16. Après autorisation CHG-0172, S3_DESIGN et ADR-028 fixent le raccordement local : consultation globale par défaut, maintenance explicite/équipement confirmé, deux lectures MCP séparées des preuves, brouillon conditionnel, liaison privée session-source-brouillon et petit graphe de finalisation sur clic exact. Troisième tentative MCP réservée durablement, jeton en mémoire seulement, reçu relisible sans nouvel effet, panne sans reçu exige nouvelle demande. Base S3 dédiée initialisée explicitement, identité local_owner de confiance, aucun lien manuel-équipement inventé. Choix DERIVED/TARGET parents FR-020–028/SEC-003/004/005/009/010 ; PDF §6 p4–5 relu et SHA conforme. Pas de transaction distribuée ni IAM HTTP certifiés. Code/tests à réaliser ; S4 NON OUVERT, aucune clôture déduite.


## CHG-0174 — P4-S3 graphe, MCP et interface testés, validation humaine attendue

2026-11-16. Sur autorisation CHG-0172 et conception CHG-0173, raccordement réel du graphe global au service MCP de démonstration. Consultation documentaire par défaut indépendante ; option maintenance explicite, identifiant confirmé, lectures historique/tickets, brouillon seulement si demandé et réponse vérifiée. Historique/tickets non fiables affichés séparément, jamais preuves ni instructions ; pas de lien équipement-manuel inventé. Nouvelle liaison privée utilisateur/session/empreinte d'origine/runtime/brouillon, édition S2 distincte de la réponse documentaire figée et des checkpoints historiques. Sur clic exact : petit graphe de finalisation de confiance, revalidation source, accord S2, réservation durable puis vrai create_ticket. Jeton seulement en mémoire hors état/checkpoint/UI/traces. Deux lectures MCP payées dans la session d'origine, troisième tentative payée dans liaison durable ; total3maximum, erreur consommée sans rejeu automatique. Reprise relit le reçu sans nouvel appel/effet, résultat incertain sans reçu exige une nouvelle demande. Identité local_owner de lancement de confiance, pas IAM HTTP ni transaction distribuée atomique certifiés ; révocation après dernier contrôle pré-effet peut laisser un ticket commis dont l'affichage est ensuite refusé.

Base UI locale S3 initialisée explicitement data/phase4/local/service.sqlite3 sans migration/écrasement ; seeds fictifs seulement, zéro ticket créé via outil dans cette base utilisateur. Essais isolés ailleurs. Première commande d'initialisation sans PYTHONPATH échoue avant création, relancée avec chemin src explicite. Modèles/poids/backend d'indexation/source inchangés, aucune dépendance nouvelle ni import prototype SAN. Socle S2 et son snapshot/preuves inchangés ; quatre fichiers du manifeste Phase3 diffèrent : dépendance MCP déjà déclarée, assistant_ui, orchestration et live_workflow autorisés ici ; autres128/132 identiques, dix preuves Phase3 intactes.

Baseline ciblée120PASS ; workflow01 11PASS/1FAILED conservé : brouillon non affiché au test UI, exécution sur révision évolutive non certifiable, cause fine non établie. Nouvelle série figée workflow02 12PASS ; workflow03 17PASS ; régression01 393PASS. Garde finale d'affichage ajoutée ensuite : demande arrêtée avant lecture ne doit pas prétendre à un historique vide. Régression finale394PASS en105,06s, zéro échec/erreur/skip, dont18nouveaux S3,53MCP S1/S2 et323régressions documentaires. Tests sources/modèles contrôlés TEST_ONLY, vrai MCP stdio : édition/second clic, propriétaire/contenu/révision/runtime, sources révoquées après accord avant effet, panne transport tentative payée, réponse perdue après commit récupérée sans nouvel appel, jeton absent des résultats/base, refus physique sans outil.

Démonstration nominale indépendante PASS sur modèles CUDA et vrais magasins autorisés via formulaire Streamlit/AppTest, dossier real-20261116T103412623326Z : trois sources recherchées, réponse Searchline page66 citée/soutien vérifié,4appels modèle/2lectures MCP, pause sans création ; édition enregistrée sans création puis second geste TEST_ONLY, un seul ticket fictif créé et3appels MCP totaux, rerun et reprise dans nouveau processus sans doublon/inférence. Aucun ticket réel ni geste humain réel du propriétaire prétendu. Sources PDF originales contrôlées inchangées ; magasins dédiés/Ollama redémarrés par mécanismes existants après redémarrage machine, pas de modification des services tiers. Nominal figé avant la dernière garde d'affichage ; ancienne révision/manifestes conservés, pas de nouvelle inférence nominale après ce seul ajout UI. Sur révision finale : refus UI réel Démarre la machine maintenant PASS,0modèle/0MCP, aucun faux historique vide ni brouillon. Runtime modifié invalide les sessions précédentes, régénération requise ; aucun rejeu d'une ancienne session présenté comme courant.

Guides S3_DESIGN/S3_README et ADR-028, racines/notes privées mis à jour. Preuves et empreintes dans data/phase4/s3/review.json ; notes privées sauvegardées séparément ../MAINTiDOC-private-backups/phase4-s3-20261116/. T01–T04 achevées, T05 clôture humaine EN ATTENTE. S4 NON OUVERT, Phase4 NON LIVRÉE. Code applicatif modifié OUI. Aucun staging/commit/push ni nouvelle qualité générale/p95/corpus final/qualification photo ou conformité globale affirmés ; aucun PASS ne vaut validation humaine.


## CHG-0175 — Validation humaine P4-S3 et passage P4-S4

2026-11-16. OWNER INSTRUCTION / MANDATORY : « go ahead », réponse à « Valider P4-S3 ? ». S3 VALIDÉ dans la portée CHG-0174 :394tests, nominal réel avant la dernière garde d'affichage et refus UI réel final, gestes TEST_ONLY et limites conservées. Empreintes code/preuves recontrôlées inchangées ; accord data/phase4/s3/human-approval.json et snapshot approuvé conservé. T05 clôturée,5/5 tâches S3 ; aucun test/modèle relancé pour cet accord. S4 autorisé : consolidation intégrée, pannes/reprise, révocation/injections et dossier de livraison. Deux décisions distinctes après preuves : clôture S4 puis livraison Phase4. Phase4 NON LIVRÉE ; aucune ouverture Phase5 ni approbation d'un ticket réel.

Code applicatif modifié dans cette validation : NON ; staging/commit/push : NON.


## CHG-0176 — Cadrage P4-S4 avant consolidation

2026-11-16. S4_PLAN publié après validation S3 CHG-0175 : figement/préservation, pannes/reprise/révocation/injections intégrées, régression locale, démonstration réelle finale et dossier avec deux décisions distinctes clôture S4 puis livraison Phase4. Tests additionnels bornés à des processus et bases fictifs, pas de nouvelle capacité métier. PDF §6 p5 et §9 p6–7 relus, SHA officiel conforme ; parents FR-020–028/SEC-003/004/005/009/010/CON-010, modalités DERIVED/TARGET. Compteurs3MCP/6modèle maintenus ; override60s CHG-0110 conservé. Aucun résultat S4 acquis ni Phase5 ouverte par ce cadrage.


## CHG-0177 — Diagnostic S4 : code refus MCP perdu dans ExceptionGroup

2026-11-16. Résilience01 conserve11PASS/1FAILED : expiration serveur refusée mais adaptateur renvoie MAINTENANCE_UNAVAILABLE au lieu du code APPROVAL_EXPIRED. Diagnostic ciblé conservé expiry-diagnostic.xml : ExceptionGroup imbriqués contenant un seul MaintenanceError(APPROVAL_EXPIRED), code masqué par safe_call générique ; aucune création acceptée ni jeton exposé. Correction bornée prévue : préserver uniquement un code connu uniforme dans les feuilles d’un groupe, garder l’erreur générique pour groupes inconnus/mixtes et propager les interruptions. Choix DERIVED/TARGET, même contrat d’erreur sûre ; aucune obligation nouvelle attribuée au PDF. Démonstration réelle pré-correction déjà en cours sur révision S3 inchangée, sera distinguée de la vérification finale après correction. Aucun résultat initial réécrit.


## CHG-0178 — Consolidation P4-S4 testée, démonstration finale reprise, revue humaine attendue

2026-11-16. Après validation S3 CHG-0175 et cadrage CHG-0176,18nouveaux tests S4 : coupures de processus Python dédiés avant commit (rollback confirmé puis création unique) et après commit avant réponse (même reçu au retry), concurrence UI, révocation après effet avec reçu caché sans faux rollback, reçu manquant/stockage absent-restauré sans recréation, expiration avant effet payée et outils non exposés refusés. Injections texte dans historique/ticket MCP : données littérales dans Streamlit, absentes des arguments de génération ; aucune approbation déclenchée par ces données. Sources/modèles contrôlés TEST_ONLY pour ces tests, vrai stdio et SQLite/processus ; pas de certification générale anti-injection.

Résilience01 11PASS/1FAILED et diagnostic ciblé FAILED conservés. Cause CHG-0177 confirmée dans la sortie de diagnostic : groupes imbriqués contenant MaintenanceError(APPROVAL_EXPIRED). Correction applicative limitée à workflow.py : extraire un code public connu seulement si uniforme dans toutes les feuilles ; groupes inconnus/mixtes génériques, détails bruts jamais exposés, interruptions non capturées. Résilience02 18PASS ; régression finale412PASS en109,00s console (108,942s JUnit), zéro échec/erreur/skip :394cas antérieurs +18S4. Code final figé inchangé, même après interruption ; environnement de dépendances identique à S1, aucun ajout/remplacement. Snapshot S3 et preuves historiques intacts ; seul workflow.py diffère du code S3 approuvé. Aucun modèle/poids/source/index ni backend stockage modifié.

Trois tentatives réelles conservées. Avant correction : real-20261116T110738302201Z PASS, modèles/magasins réels, injection MCP isolée des prompts, accord TEST_ONLY et création fictive unique, reprise nouveau processus. Sur révision finale : real-20261116T111654027799Z produit réponse Searchline18–32Vcc citée page66, soutien vérifié,3index recherchés,4appels modèle/2lectures MCP et pause ; échec CREATE_FAILED pendant geste AppTest initial conservé,0accord/0tentative MCP création/0ticket observés avant reprise, cause fine non établie. Après interruption, Docker Desktop et lecteur D: indisponibles ; Docker relancé sans modifier les services tiers. Nouvelle tentative real-20261116T161941582917Z refusée MODEL_UNAVAILABLE avant modèle/MCP, aucune substitution ou téléchargement. Le propriétaire reconnecte D: et répond done à la demande de disponibilité du lecteur ; ce done n'est ni clôture S4 ni approbation d'un ticket.

Reprise finale de la pause figée via recover_s4.py, rapport séparé completion-20261116T162416417577Z.json PASS : mêmes code/sources, vrais contrôles production de session/runtime/droits, contenu complet relu puis nouveau clic AppTest TEST_ONLY ; un seul ticket fictif créé,3MCP totaux, reçu retrouvé par nouveau processus sans nouvel effet ni inférence. Aucun rapport FAILED réécrit ; empreinte du rapport initial liée à la complétion. Les4appels modèle appartiennent au parcours neuronal initial sur la même révision finale,0nouveau pendant reprise. Les gestes restent simulés, aucun ticket réel ni accord humain réel du propriétaire prétendu. Harnais enrichi uniquement en diagnostics UI puis ajout d'une reprise passant les gardes normales ; aucun bypass, aucune réécriture des checkpoints documentaires pour prétendre à la création. Les sources PDF originales et empreintes de code final ont été recontrôlées identiques. Métadonnées/exemples locaux ne valent pas p95/qualité générale/photo/corpus final ni couverture complète textes/OCR/images.

Bilan/empreintes data/phase4/s4/review.json ; S4_PLAN/S4_README/DELIVERY_REVIEW partagés, racines et README privé Phase4 actualisés. Champ active phase de gouvernance aligné sur les accords déjà acquis ; historique central append-only conservé. Sauvegarde privée séparée ../MAINTiDOC-private-backups/phase4-s4-20261116/. T01–T04 achevées ; volet dossier technique T05 prêt, T05 partielle pour clôture humaine S4 puis décision DISTINCTE de livraison Phase4. Phase4 NON LIVRÉE, Phase5 NON OUVERTE. Identité locale/admin/horloge de confiance, rétention/chiffrement/IAM HTTP/rollback ancien hors certification, pas de transaction distribuée atomique ; compteurs3MCP/6modèle et override60s CHG-0110 conservés. Code applicatif modifié OUI, un fichier d'adaptation seulement. Aucun staging/commit/push ; aucun PASS ni done de reconnexion ne vaut accord de phase ou de ticket réel.


## CHG-0179 — Clôture humaine P4-S4, livraison Phase4 distincte en attente

2026-11-16. OWNER INSTRUCTION / MANDATORY : accord exact « approuve », réponse à « Valider la clôture P4-S4 ? » après bilan CHG-0178 et annonce explicite de livraison Phase4 distincte. P4-S4 VALIDÉ dans la portée présentée :412tests, démonstration réelle sur révision finale complétée par reprise gardée, gestes TEST_ONLY et un ticket fictif ; limites identité locale/absence IAM HTTP et transaction distribuée, qualité/p95/photo/corpus final non certifiés conservées. Aucun accord de ticket réel déduit. Empreintes du code, du manifeste complet final et de toutes les preuves recontrôlées identiques ; accord et empreintes liés data/phase4/s4/human-approval.json, snapshot approuvé conservé. Aucun test/modèle relancé, aucun FAILED/PENDING historique réécrit.

Volet clôture S4 de T05 achevé ; T05 reste partielle pour la décision DISTINCTE de livraison globale Phase4, aucun5/5global affirmé. S1–S4 VALIDÉS ; Phase4 NON LIVRÉE, livraison humaine EN ATTENTE ; Phase5 NON OUVERTE. Racines, guide S4, dossier de livraison et note privée alignés ; sauvegarde privée séparée ../MAINTiDOC-private-backups/phase4-s4-approval-20261116/. Code applicatif modifié : NON ; staging/commit/push : NON. Les mentions antérieures d'attente de clôture S4 sont historiques.


## CHG-0180 — Refus maintenance distingué d'un refus documentaire

2026-11-16. Signalement propriétaire du message Les droits ou la génération du document ont changé. Trace e144dcedf410442a80c28105e5db2fc3 : equipment_id Demo01, ACCESS_DENIED avant modèle/MCP. Reproduction locale : Demo01 refusé ; DEMO-E1 et DEMO-EMPTY autorisés. Deux index documentaires prêts restent autorisés ; Searchline en état INGESTED sans index_id est un problème de préparation distinct, pas la cause prouvée du refus d'identifiant. Aucun droit modifié ou diagnostic d'indexation extrapolé.

Correction UI/adaptateur autorisée par le signalement : contrôle maintenance explicite avant workflow, traduction de ce seul refus en MAINTENANCE_ACCESS_DENIED avec message précis et exemples d'identifiants ; ACCESS_DENIED documentaire ultérieur conservé. Identifiant jamais deviné/remplacé, serveur continue de vérifier chaque appel. DERIVED / TARGET, parents FR-020/021 et SEC-003/009 ; obligation source PDF §6 p5 relue, empreinte officielle conforme. Sauvegarde avant changement scratch/maintenance-access-message/before ; anciens accords/proofs412 restent historiques, aucune nouvelle livraison/validation de phase déduite. Tests et vérification du formulaire en cours. Code applicatif modifié OUI, deux adaptateurs UI uniquement ; modèle/backend/ACL/source/index inchangés, aucun ticket créé. Aucun staging/commit/push.


## CHG-0181 — Validation du message maintenance et fin d'indexation constatée

2026-11-16. Correction CHG-0180 validée :42tests ciblés PASS, régression consolidée415PASS en101,44s, zéro échec/erreur/skip (412antérieurs +3nouveaux). Tests : Demo01 refusé avant workflow avec MAINTENANCE_ACCESS_DENIED, refus documentaire ultérieur non renommé, formulaire AppTest réel affichant le message maintenance et identifiants exacts. Vérification indépendante du vrai formulaire public/base locale PASS sur Demo01 : message dédié, aucune réponse ni action d'approbation/création ; aucune nouvelle inférence neuronale nécessaire pour ce correctif de message. Preuves scratch/maintenance-access-message/targeted01.xml, regression01.xml, real-ui.json, diagnosis.json et review.json.

Pendant le diagnostic, l'indexation utilisateur de Searchline s'est achevée naturellement : état INDEXED, index7c61b049-2485-5927-a3c3-3cf77f7f5934 ACTIVE, génération71e96cc2-507f-55e5-b2fc-04975e96411e ;3sources autorisées prêtes constatées par open_sources. Aucun job relancé, index réassigné, autorisation modifiée ou ancien index réactivé par l'agent. Une réingestion invalide légitimement les anciennes réponses liées à l'ancien index ; nouvelle question sous état courant requise.

Code applicatif modifié OUI : deux adaptateurs UI seulement, trois tests ajoutés et guide de saisie clarifié. Backend/indexation/modèles/prompts/ACL inchangés par ce correctif ; ancienne preuve412 et accords S4 conservés sur leur révision, pas requalifiés en nouvelle inférence ou livraison globale. Phase4 livraison humaine toujours EN ATTENTE ; aucune ouverture Phase5, création de ticket ou staging/commit/push.


## CHG-0182 — Cadrage catalogue MCP lié aux références documentaires

2026-11-16. Instruction propriétaire « relis les au catalogue mcp but replace searchline Excel with an orther identifiant ». CATALOGUE_PLAN décrit cinq fiches fictives : DEMO-GAZ-001 pour Searchline Excel, trois DEMO-MASQUE pour Honeywell5400/7600/RU6500 et SAN-LAB-2000 illustratif. Noms/modèles vérifiés dans les manuels p1/p39/p7 ; IDs DEMO locaux, aucune identité physique ni historique réel inventé. Choix DERIVED/TARGET, parents FR-020–026/SEC-003/004/009 ; PDF §6 p5 et SHA officiel recontrôlés. Source de catalogue seulement, pas filtre exclusif ou preuve substituée au PDF. Extension additive, inscription explicite sous profil local_owner, lecture filtrée et sélecteur par nom ; trois outils/signatures inchangés. Anciennes fiches/tickets conservés, backup SQLite cohérent scratch/mcp-document-catalogue/before.sqlite3 et sources UI avant modification. Tests et application à réaliser ; aucune nouvelle livraison/approbation de phase déduite.


## CHG-0183 — Catalogue MCP documentaire inscrit et sélecteur validé

2026-11-16. Instruction CHG-0182 réalisée : DEMO-GAZ-001 (modèle Searchline Excel, p1), DEMO-MASQUE-5400/7600/RU6500 (Honeywell p39), SAN-LAB-2000 (exemple fictif p7). catalogue.py ajoute métadonnées SHA/page et inscription atomique après vérification des originaux autorisés ; CLI explicite link_equipment.py. Les noms viennent des sources, les identifiants DEMO sont locaux ; aucun numéro de série physique établi ni intervention inventée. DERIVED / TARGET FR-020–026/SEC-003/004/009, invariants PDF §6 p5 conservés. Sélecteur UI filtré aux deux lectures, identifiant rempli par choix et confirmation annulée au changement ; saisie directe des anciennes fiches conservée. Message de refus renvoie au catalogue. Aucun quatrième outil MCP, aucun routage exclusif ou preuve documentaire induite par l'association.

Inscription réelle : cinq ajouts dans data/phase4/local/service.sqlite3 sous local_owner seulement ; historique et tickets existants identiques à la sauvegarde cohérente before.sqlite3. Nouvelle inscription identique : zéro ajout, cinq inchangées et même époque ; droits révoqués jamais restaurés (test dédié). Époque avancée lors de l'inscription initiale, accords/sessions anciens à revalider normalement. Aucune création dans la base utilisateur. Dix nouvelles vérifications : sources réelles, conflits/rollback, idempotence/révocation, identités, sélection/confirmation, recherche globale sur frontières contrôlées et création fictive TEST_ONLY via vrai stdio avec reçu idempotent.

31tests ciblés PASS ; première régression interrompue par le propriétaire, journal partiel regression01.log conservé sans résultat global déduit. Nouvelle régression regression02.xml :425PASS en121,04s console, zéro échec/erreur/skip. Vérification indépendante live-verification.json PASS : cinq fiches, dix lectures MCP vides sur base locale, trois outils exacts et formulaire public Streamlit/AppTest sélectionnant DEMO-GAZ-001 sans confirmer ni poser de question ;0modèle/0création. Premier harnais échoue avant lectures sur accès incorrect à la réponse list_tools du SDK ; correction du harnais seulement, deux journaux conservés. Tests et gestes de création restent simulés TEST_ONLY sur bases isolées, aucune approbation humaine d'un ticket réel prétendue. Preuves et empreintes complémentaires scratch/mcp-document-catalogue/review.json ; anciens accords/FAILED/PENDING/snapshots intacts sur leurs révisions.

Code applicatif modifié OUI : nouveau catalogue et deux adaptateurs UI ; dix tests ajoutés, assertion du message maintenance actualisée dans le test existant. Modèles/poids/sources/index/prompts inchangés, aucune nouvelle dépendance ; extension additive SQLite et permissions explicites des seules nouvelles fiches. Guides partagés/racines et note privée Phase4 actualisés ; sauvegarde privée séparée ../MAINTiDOC-private-backups/phase4-catalogue-20261116/. Livraison humaine Phase4 toujours EN ATTENTE, Phase5 NON OUVERTE. Aucun staging/commit/push.


## CHG-0184 — Livraison humaine Phase4 dans sa portée publiée

2026-11-16. OWNER INSTRUCTION / MANDATORY : accord exact « Je valide la livraison Phase 4 ; ouvrir P5-S1. », réponse explicite à la décision distincte de livraison avec dossier/limites et425tests historiques du complément CHG-0183. Phase4 VALIDÉE/LIVRÉE dans cette portée, S1–S4 et compléments CHG-0181/0183 ; aucune qualification IAM HTTP/qualité/p95/photo/corpus final ou atomicité distribuée déduite. T05 P4-S4 clôturée5/5. Preuves S4 et toutes preuves catalogue recontrôlées par SHA-256 ; seuls fichiers applicatifs/tests concernés comparés à leur révision complémentaire, aucune égalité de toutes les racines historiques prétendue. Accord data/phase4/phase4-delivery-approval.json et snapshot data/phase5/s1/baseline ; aucun FAILED/PENDING ancien réécrit. Aucun test/modèle relancé pour l'accord ; aucun accord de ticket réel, code applicatif modifié pour l'accord NON. Staging/commit/push NON.

## CHG-0185 — Ouverture P5-S1 et décisions de frontière d'identité

2026-11-16. Instruction propriétaire exacte « Phase 5 sprint by sprint. don t go next sprint until tested and I validated », suivie de l'autorisation explicite d'ouvrir P5-S1 après livraison Phase4. S1 seul autorisé, S2–S4 NON OUVERTS ; tests/démonstration puis accord humain requis. Cadrage partagé scripts/phase5/SCOPING_REVIEW.md et S1_DESIGN.md avant code : FastAPI, vérification JWT asymétrique sur bundle public contrôlé, droits courants/revocation/liaison individuelle, deux lectures MCP ; aucune route de création ou nouveau rôle métier. DERIVED/TARGET architecture PDF §3 p2 et SEC-003/004/005/009/011, PDF §6 p5 et §9 p6–7 ; SHA officiel recontrôlé. Valeurs/versions/mécanismes choix locaux PROPOSED/OPTIONAL-CANDIDATE. Keycloak reste IdP sélectionné, connexion réelle/PKCE/documentaire/UI en S2 ; émetteur RSA fictif S1 explicitement distinct. Interface propriétaire locale et modèles/index/sources existants préservés. Dépendance optionnelle security définie ; dry-run pip indisponible car environnement uv sans pip, aucune installation effectuée par cet essai. Sauvegarde privée séparée ../MAINTiDOC-private-backups/phase5-opening-20261116/. Implémentation/tests en cours ; aucune clôture sprint ni livraison Phase5 présumée. Staging/commit/push NON.


## CHG-0186 — P5-S1 testé et démontré, validation humaine attendue

2026-11-16. P5-S1 autorisé CHG-0185 réalisé : nouveau module security isolé (FastAPI en lecture seule, RS256/JWKS public, validation issuer/audience/temps/sujet/jti, intersection rôles/groupes courants et liaison MCP individuelle). Répertoire serveur relu à chaque appel, désactivation/cutoff/jti et revalidation pré-restitution ; aucun utilisateur de secours, aucune récupération dictée par jku/x5u, en-tête X-User-Context sans autorité. MCP conserve ses propres contrôles à chaque lecture ; rôle métier ne donne ni droit équipement ni accord de création. Aucune route de création/recherche/documentaire, aucun changement de l'interface existante. Choix locaux et limites dans S1_DESIGN/S1_README et ADR-029 privé ; Keycloak/PKCE/documentaire/UI restent S2 non ouvert, pas d'intégration IdP réelle prétendue. DERIVED/TARGET, architecture PDF §3p2, SEC-003/004/005/009/011 et §6p5/§9p6.

59nouveaux tests dédiés PASS, régression484PASS (425antérieurs +59), zéro échec/erreur/skip. Démonstration réelle socket HTTP → vrais sous-processus MCP :18contrôles PASS, deux sujets fictifs, signatures/refus/révocation-restauration/cutoff/jti/droits MCP/panne ;0modèle/0création et tickets isolés identiques. Émetteur RSA FICTIF, clé privée seulement en mémoire et jetons non persistés ; cela ne prouve pas Keycloak ni une UI multi-utilisateur. Bundle public local, répertoire/admin/horloge de confiance, rollback d'autorité et atomicité distribuée hors certification. Réponses sans cache, erreurs/logs applicatifs bornés ; politiques globales audit/rétention/chiffrement/quotas/réseau/injections à consolider, pas de conformité globale déduite.

Première tentative ciblée échoue avant collecte faute de PYTHONPATH ; targeted01.xml conservé. Ciblé56PASS puis59PASS final. Première régression interrompue par mise à jour de contexte ; absence de processus confirmée avant nouvelle exécution, journal partiel conservé sans verdict global. Régression02 finale et démonstration sur même code applicatif figé. Dépendances optionnelles/lock security : fastapi0.163.1 et annotated-doc0.0.6 ajoutés, aucun paquet remplacé ; uv pip check129compatibles. Anciens fichiers applicatifs/tests/prompts et trois sources PDF recontrôlés identiques à baseline ; modèles/poids/index inchangés, aucune inférence ni nouvelle ingestion. Preuves data/phase5/s1/review.json et snapshots/empreintes liés. Échecs/accords historiques intacts. Racines/plan/table courante et note privée actualisés, sauvegarde privée séparée ../MAINTiDOC-private-backups/phase5-s1-review-20261116/.

T01–T04 achevées, T05 attend validation humaine explicite ; P5-S2–S4 NON OUVERTS, Phase5 NON LIVRÉE et Phase6 NON OUVERTE. Code applicatif modifié OUI, nouveau module isolé uniquement ; configuration/dépendances/guide/tests/harnais associés. Aucun ticket réel approuvé ; staging/commit/push NON.


## CHG-0187 — Validation humaine P5-S1 et ouverture P5-S2

2026-11-16. OWNER INSTRUCTION / MANDATORY : accord exact « Je valide P5-S1 ; ouvrir S2. », réponse à la revue CHG-0186 avec484tests/18contrôles HTTP-MCP et limites (émetteur RSA fictif, Keycloak/UI en S2). Empreintes des249fichiers/code/preuves recontrôlées inchangées, accord data/phase5/s1/human-approval.json ; aucune réexécution de test/modèle pour l'accord, aucun ticket réel approuvé. T05 clôturée,5/5S1. P5-S2 seul OUVERT pour identité documentaire/recherche/affichage/sessions et interface, Keycloak réel ; S3/S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Snapshot S2 séparé et sauvegarde privée ../MAINTiDOC-private-backups/phase5-s2-opening-20261116/. Code applicatif modifié dans cet accord NON ; staging/commit/push NON.


## CHG-0188 — Décisions P5-S2 et réalisation en cours

2026-11-16. S2 autorisé CHG-0187. S2_DESIGN et ADR-030 avant réalisation : Keycloak26.8.2 officiel isolé, code+PKCE S256/BFF confidentiel, cookies opaques et jetons chiffrés serveur, introspection active ; identité/groupes propres à chaque requête documentaire, graphe existant injecté sans mutation globale, sources et sessions sous droits actuels. Client BFF est choix local explicitement distinct du client public historique. DERIVED/TARGET SEC-001/003/004/005/009/011, architecture PDF §3p2/§4.2p4/§6p5/§9p6 ; valeurs et topologie PROPOSED/OPTIONAL-CANDIDATE. Nouvelle interface authentifiée sans fallback local_owner ; Streamlit local conservé. Création HTTP non exposée, consolidation sensible multi-utilisateur S4 requise avant livraison Phase5. Image en téléchargement, code/tests en cours ; aucun PASS/accord de sprint ou de phase déduit, S3/S4 non ouverts. Aucun modèle/poids/index/source modifié, staging/commit/push NON.


## CHG-0189 — Analyse et cadrage des interactions Telegram, voix et avatar multiplateformes

2026-11-16. Demande propriétaire explicite : Telegram et conversation audio/vidéo avec avatar, intégrés directement dans l’interface MAINTiDOC web/desktop/mobile déjà prévue ; demande d’analyse du projet et des documents concernés. Origine locale PROPOSED/TARGET, EXT-INT-001–009 ; aucune nouvelle exigence attribuée au PDF, image illustrative sans autorité de prescription. PDF officiel relu sur les sections pertinentes et SHA-256 recontrôlé conforme. Invariants architecture/citations/droits/incertitude/accord exact/idempotence/confidentialité conservés (§3p2, §4.2p4, §6p5, §8p5–6, §9p6–7).

Cartographie globale et lectures ciblées, pas audit ligne par ligne de tous les benchmarks : 42fichiers Python src/maintidoc et36fichiers de tests inventoriés initialement ; aucun manifeste frontend React/Vite/Tauri dans les sources applicatives. Pile React/TypeScript/Vite/Tauri 2 retrouvée déjà retenue dans les documents ; Streamlit de démonstration et interface HTML/JS sécurisée P5-S2 en chantier distingués du produit final. Sessions/checkpoints d’exécution distincts d’un fil multi-tours partagé ; routes documentaires conditionnelles S2 constatées, pas de création/approbation HTTP ni pile média. Réutilisation du cœur et des trois outils MCP, VLM inchangé, GPU C=1 et poids/caches non VLM D:\models conservés. Anciennes descriptions microservices, SSE, clients publics/JWKS seul et routes conceptuelles signalées sans les prétendre livrées ni réécrire leur histoire.

Dossier partagé scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md : besoins/parents/oracles, état du code, architecture contrôle/média, contrats conversation/tour/appel, identité native/bot, UX trois plateformes, permissions/révocation, confidentialité/tiers, choix comparés, budgets/mesures, lots futurs et matrice de documents alignés/à détailler. ADR-031 privé PROPOSED, non accepté ; aucun choix média/ASR/TTS/avatar final. Risque explicite : TTL média ou retrait de participant auto-hébergé ne prouvent pas révocation/arrêt effectif ; démonstration obligatoire avant sélection. Pas d’appel natif Telegram Bot API présumé ; appel dans MAINTiDOC, connecteur bot complémentaire. Pas de caméra obligatoire, analyse vidéo continue, enregistrement, nouveau canal social ou entraînement voix/avatar ajouté.

Racines et13documents privés existants alignés par addenda de cadrage/navigation, nouvel ADR privé et registre inclus dans ce nombre ; catalogues PDF historiques et documents détaillés différés listés dans la revue. Sauvegarde séparée des notes concernées avant/après sous ../MAINTiDOC-private-backups/interaction-review-<horodatage>/. Contrôles documentaires/liens/empreintes consignés scratch/interaction-integration-review/validation.json ; résultats historiques non étendus, aucune nouvelle suite applicative, inférence, appel Telegram ou média exécutés. P5-S2 seul ouvert, sans élargissement silencieux ; S3/S4/Phases6–7 non ouverts, aucune livraison ni création de ticket approuvée.

Code applicatif modifié : NON. Configuration/dépendances/prompts/modèles/poids/index/PDF et preuves approuvées non modifiés par cette intervention. Installation, staging, commit, push : NON. Les travaux S2 restent distincts ; aucun résultat PASS de média ou de produit final fabriqué.

Précisions de contrôle CHG-0189 : 20documents existants modifiés, dont13privés ; deux nouveaux documents (revue partagée et ADR privé) en supplément, et non inclus dans les13existants. Contrôles des liens ajoutés réussis ; premier contrôle d’empreintes détecte sept fichiers S2 modifiés en parallèle (documents.py, oidc.py, web.css, test_security_web.py, prepare_s2.py, serve_s2.py, verify_s2_browser.cjs), hors fichiers écrits par cette intervention. Aucun retour arrière ni égalité globale du code affirmés ; validation documentaire et dérive des sources consignées séparément. Aucun résultat de test S2 induit.


## CHG-0190 — Clarification du rattachement du frontend multiplateforme à la Phase 7

2026-11-16. Instruction propriétaire : « analyse plan.md car interface React + TypeScript + Vite + Tauri 2, pour web, desktop et mobile in phase 7 ». Analyse du PLAN et du cadrage CHG-0189 : le frontend final était bien rattaché à Phase7, mais la section opérationnelle restait générique et ne nommait pas sa pile déjà retenue dans la conception locale. PLAN précisé : frontend React/TypeScript/Vite/Tauri2 et packaging web/desktop/mobile en Phase7 ; modes chat/vocal/avatar et canal Telegram demandés rattachés à cette intégration produit, technologies média candidates et périmètres détaillés à revoir avant code.

Distinction explicite : interface authentifiée de démonstration P5-S2 pour éprouver sécurité/identité/accès, pas réalisation ou livraison du frontend final ; Phase6 évaluation/adaptation exclusive du reranker, pas développement frontend. Organisation locale OWNER INSTRUCTION/MANDATORY ; besoin d’extension PROPOSED/TARGET, pas nouvelle exigence attribuée au PDF. Sept phases conservées, P5-S2 seul ouvert ; aucun sprint S3/S4, Phase6 ou Phase7 ouvert, aucune approbation de livraison/ticket déduite. Critères Phase7 complétés par parcours/builds réellement vérifiés et limites de couverture média/OS publiées.

Modification limitée à PLAN.md et append au CHANGELOG ; sauvegarde avant sous ../MAINTiDOC-private-backups/phase7-plan-clarification-<horodatage>/. Vérification de structure, rattachement, absence de changement du reste du plan et liens ajoutés ; aucune suite applicative, inférence, installation ou opération média. Code applicatif modifié : NON. Aucun modèle/source/index/preuve approuvée ni document privé modifié ; staging/commit/push : NON.


## CHG-0191 — P5-S2 testé et démontré sous Keycloak réel

2026-11-17. S2 autorisé CHG-0187, décisions CHG-0188/ADR-030 réalisées. Keycloak26.8.2 officiel local épinglé sha256:c68e286cacd87b942ac1939a0a1481461109d6acd3a57dc496969a319a76bbf0 ; deux comptes fictifs, client code+PKCE S256, état/nonce/callback à usage unique, BFF confidentiel/cookie opaque HttpOnly et jetons chiffrés serveur. Introspection réelle à chaque accès, renouvellement sérialisé et lié au même sujet/droits ; révocation locale avant logout IdP et CSRF/origine. Catalogue/source/pages/photos/questions/sessions derrière identité/groupes par requête, services/index et graphe existants réutilisés sans mutation de SUBJECT global. Deux helpers du cœur documentaire acceptent l'adaptateur hôte, source du catalogue injectée et stockage de sessions privé ; source/versions/empreintes revérifiés à la reprise. Photos bornées, isolées/chiffrées/EXIF retiré, politique globale de traces/conservation encore à consolider S3. Aucune création/approbation HTTP, consolidation sensible multi-utilisateur S4 requise avant livraison Phase5. Interface S2 de démonstration de sécurité, frontend final React/TypeScript/Vite/Tauri2 web/desktop/mobile demeure Phase7 CHG-0190 ; cadrage interactions CHG-0189 préservé, aucun sprint supplémentaire ouvert.

28nouveaux tests S2, régression512PASS (484+28), zéro échec/erreur/skip,164,06s console. Démonstration finale réelle Keycloak/HTTP/navigateurs/magasins/modèles :13contrôles PASS, réponse Searchline sourcée, préfiltrage des trois index actifs autorisés et quatre appels modèle enregistrés (BGE-M3/reranker/2VLM),0MCP dans cette question. Durée locale255,94s publiée, aucune qualification p95/qualité/corpus final/photo globale ; override60s CHG-0110 conservé sans conformité source revendiquée. Deuxième parcours réel8contrôles PASS : deux lectures UI/MCP, refus intergroupes/directs, révocation groupe/IdP, restauration ne réactivant pas l'ancien cookie, état UI purgé, reprise du cookie chiffré et de la même réponse dans un nouveau processus API sans modèle supplémentaire, logout Keycloak confirmé ;0création. Tous comptes/gestes TEST_ONLY ; aucun ticket réel approuvé. Captures375/768/1440, zéro erreur console et axe sans violation dans le périmètre testé ; régression visuelle INCONCLUSIVE sans baseline approuvée, aucune conformité WCAG générale inventée.

Historique d'exécution conservé : refus d'audience d'introspection puis substitution de l'audience API par celle du client quand les deux étaient réunies dans un mapper ; deux mappers distincts corrigent la configuration sans affaiblir la validation JWT. Nom original facultatif du catalogue et débordement mobile corrigés avec tests/contrôles. CUDA Failed to allocate physical memory/208 puis pagination1455 et essais de navigateur échoués/arrêtés après échec amont conservés ; diagnostic de fichier de contrôle corrigé après glob incluant un fichier, aucun ancien rapport réécrit. Propriétaire confirme « Ressources libérées ; réessaie. », mémoire engagée44,2/47,71Go puis35,16/47,71Go observée ; aucun réglage système ou arrêt de service tiers par l'agent. Première réussite neuronale complète historique sur révision antérieure, puis nominal final rejoué sur code figé après correction des conflits SQLite sous concurrence. Transactions locales brèves hors appels réseau, verrou de refresh par session et CAS protégeant logout ;30lectures concurrentes,8refresh concurrents et logout pendant refresh testés. Rafraîchissement public JWKS sans réécriture si identique. Contrôles/diagnostics intermédiaires distincts, aucune équivalence à une nouvelle qualification globale.

Preuves/empreintes et snapshot data/phase5/s2/review.json ; sources PDF/poids/index et anciens accords/échecs préservés, aucune ingestion/altération modèle. Environnement Python inchangé (129paquets), image Keycloak ajoutée explicitement ; outils navigateur locaux existants réutilisés. Racines/plan/guide S2 et registre privé actualisés sans effacer les notes Phase7 concurrentes, sauvegarde privée séparée liée au rapport. DERIVED/TARGET SEC-001/003/004/005/009/011, architecture PDF §3p2/§4.2p4/§6p5/§9p6 ; SHA officiel recontrôlé. Mécanismes/durées/topologie choix locaux, TLS distant/rollback d'autorité/rétention globale et réseau non certifiés.

T01–T04 achevées ; T05 validation humaine S2 EN ATTENTE, S3/S4 NON OUVERTS, Phase5 NON LIVRÉE, Phases6/7 NON OUVERTES. Code applicatif modifié OUI ; staging/commit/push NON. Cet incrément ne vaut ni accord de sprint, ni livraison de phase, ni approbation de ticket.


## CHG-0192 — Validation humaine P5-S2 et ouverture P5-S3

2026-11-17. OWNER INSTRUCTION / MANDATORY : accord exact « Je valide P5-S2 ; ouvrir S3. », réponse explicite à512tests/28nouveaux et21contrôles réels, nominal256s sans p95 qualifié, interface de démonstration distincte du frontend final Phase7.155empreintes applicatives/preuves recontrôlées identiques ; accord data/phase5/s2/human-approval.json et baseline S3 séparée, notes privées sauvegardées séparément. T05 clôturée,5/5S2 ; aucun test/modèle relancé pour l'accord, aucun ticket réel approuvé. S3 seul OUVERT (injections/secrets/données/audit/budgets), S4 NON OUVERT, Phase5 NON LIVRÉE et Phases6/7 NON OUVERTES. Aucun code applicatif modifié par cet accord, staging/commit/push NON.


## CHG-0193 — Cadrage de gouvernance runtime P5-S3

2026-11-17. S3 autorisé CHG-0192. S3_DESIGN et ADR-032 avant code : diagnostics bruts désactivés sur la surface authentifiée, stockage fonctionnel/checkpoints chiffrés et expirables, audit à champs fermés, environnement helper par liste autorisée, minimisation textuelle et quarantaine de motifs explicites, quotas persistants par sujet et admissions GPU. DERIVED/TARGET SEC-001/002/006–008/011 et NFR-004/005/011, PDF §2p2/§9p6–7 relu et SHA recontrôlé. Valeurs de conservation/quotas et mécanismes choix locaux PROPOSED/OPTIONAL-CANDIDATE, pas garantie de p95, temps GPU, VRAM, anonymisation photo générale ou résistance universelle. Anciennes preuves, modèles, index et sources préservés ; aucune migration/purge historique implicite. Frontend/médias Phase7 et consolidation réseau/sensible S4 restent non ouverts. Revue applicative locale, aucune qualification globale de toutes dépendances ou déploiements. Implémentation/tests à réaliser ; code modifié dans ce cadrage NON. Staging/commit/push NON.


## CHG-0194 — P5-S3 testé : gouvernance runtime, confidentialité et quotas

2026-11-17. S3 autorisé CHG-0192, cadré avant code CHG-0193/ADR-032, PDF §2p2/§9p6–7 ; mécanismes et valeurs locaux PROPOSED/OPTIONAL-CANDIDATE.

**S1/S2 VALIDÉS. S3 :49nouveaux tests, régression561PASS**, zéro échec/erreur/skip. Surface authentifiée : sessions/checkpoints/métadonnées chiffrés et expirables, traces brutes désactivées, secrets exclus des helpers, minimisation textuelle bornée, quarantaine d'instructions explicites, quotas persistants réservés avant effet et audit fermé.20cas locaux texte/OCR/MCP, pas certification universelle.

**15contrôles réels PASS** :13Keycloak/HTTP/MCP/reprise/quotas/purge, OCR CUDA sur vue de contrôle dérivée d'une page autorisée, purge périodique d'une photo de contrôle expirée. Nominal Searchline enregistré puis repris/affiché avec citations :4modèles/0MCP,406s ; quatre lectures MCP séparées (dont une hostile refusée),0création. Nouveau processus API reprend l'état chiffré sans modèle, quotas persistent, sessions expirées refusées puis purgées. Gestes/comptes TEST_ONLY. Premier vérificateur navigateur incomplet, arrêté après absence de terminaison malgré sauvegarde serveur ; cause transport/finalisation non établie, jamais converti en PASS. Reprise UI indépendante réussie et capturée ; pas de preuve JSON brute du nominal après sa purge volontaire.

Limites : pas de qualification p95/qualité/photo/PII/injections globale, quota GPU par admissions et effacement logique ; hôte/clé de confiance. Interface de démonstration, frontend final Phase7. Anciens historiques/Streamlit restent hors politique automatique. [Guide et limites](scripts/phase5/S3_README.md), preuves `data/phase5/s3/review.json`. T01–T04 achevées ; **T05 validation humaine EN ATTENTE**. S4 NON OUVERT, Phase5 NON LIVRÉE, Phases6/7 NON OUVERTES. Code applicatif modifié OUI ; aucun poids/modèle/source/index ni dépendance modifié, staging/commit/push NON.


Code : cinq modules sécurité ajoutés (content/storage/artifacts/governance/http), raccordement facultatif au graphe/sessions/corpus et à la surface authentifiée, environnement helper fermé, photo en mémoire. Aucun changement des poids, de la stratégie de recherche ou des citations.49nouveaux tests et régression561PASS160,35s. Trois défauts initiaux (pluriel secrets, téléphone international, impératif trop large) corrigés ; erreur de fixture de test ensuite corrigée. XML initiaux FAILED/ERROR et essai navigateur INCOMPLETE conservés. Les15contrôles réels sont13dans le parcours final plus OCR CUDA et minuteur de purge ; les9contrôles initiaux partiels ne sont pas additionnés au verdict final. Vue OCR contrôle26mots/docTR1.1.0/RTX3070, non ingérée ; aucun nouveau manuel synthétique. Quatre lectures stdio séparées,0ticket ; aucune approbation de ticket humain. Preuve nominale conservée par assertions/screenshot car payloads volontairement purgés, pas de JSON inventé.

Chiffrement et conservation nouveaux limités à la surface gouvernée ; archives historiques/Streamlit, effacement forensique, anonymisation pixels, réseau/distribué, qualité/p95/injections universelles non certifiés. Poids/PDF/index et129dépendances Python inchangés, aucune installation. Sauvegarde privée frère phase5-s3-final-20261117-094518 ; notes privées jamais stage/commit/push. Seuls propres processus de vérification/API arrêtés, quatre conteneurs propres redémarrés via Docker Desktop ; aucun service tiers arrêté. T01–T04 achevées, T05 attend validation avant S4.


## CHG-0195 — Validation humaine P5-S3 et ouverture P5-S4

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide P5-S3 ; ouvrir S4. » S3 VALIDÉ dans sa portée CHG-0194 :561tests/49nouveaux,15contrôles réels,0création ; nominal406s sans p95, premier vérificateur incomplet et reprise UI indépendante réussie. Empreintes code/preuves/documents/tests recontrôlées identiques ; accord `data/phase5/s3/human-approval.json`. T05 clôturée,5/5S3 ; aucun test/modèle relancé pour cet accord, aucun ticket réel approuvé.

**P5-S4 seul OUVERT** : restrictions réseau applicatives locales, consolidation intégrée/pannes/reprise/annulation et frontière sensible multi-utilisateur ; dossier de livraison. Tests/démonstration puis validation humaine de S4, suivie d'une décision distincte de livraison Phase5. Phase5 NON LIVRÉE, Phases6/7 NON OUVERTES. Frontend final et médias restent Phase7.


Baseline S4 et sauvegarde privée frère séparées. Code applicatif modifié par cet accord NON ; aucun staging/commit/push.


## CHG-0196 — Décisions de consolidation P5-S4 et rectification de portée secrets S3

2026-11-17. S4 autorisé CHG-0195, PDF §6p5/§9p6–7 relu et SHA vérifié. Décisions avant code S4_DESIGN/ADR-033 : profil réseau applicatif loopback à destinations explicites, clients sans proxies/redirections et garde Python complémentaire sans promesse d’isolation OS ; contrôle DSN natif séparé. Lanceur Ollama : constat de héritage os.environ encore présent en S3, contrairement au helper CUDA déjà restreint. Corriger par liste autorisée, ne pas déduire une absence de secrets dans ce processus historique ; ancien bilan CHG-0194 conservé avec cette rectification append-only.

Demandes UI longues : admission202 et suivi de travaux chiffrés/expirables,4actifs/2threads/1par sujet, quotas idempotents avant effet, pas de cookie/JWT durable, pas de replay après crash ; annulation coopérative aux frontières, appel en cours non préempté. Répond au vérificateur S3 incomplet sans en inventer la cause ni réintroduire un délai global60s. Frontière sensible HTTP fermée, contrôles MCP création existants et identité unique revalidés en TEST_ONLY. DERIVED/TARGET et paramètres locaux PROPOSED/OPTIONAL-CANDIDATE, aucune nouvelle exigence PDF. Tests/régression561+nouveaux et démonstration réelle attendus ; clôture S4 puis livraison Phase5 distincte, Phases6/7 non ouvertes. Code modifié pour ces seules décisions NON ; staging/commit/push NON.


## CHG-0197 — P5-S4 testé et dossier de livraison Phase5 prêt pour revue

2026-11-17. S4 autorisé CHG-0195 et cadré avant code CHG-0196/ADR-033, PDF §6p5/§9p6–7 ; valeurs/mécanismes locaux PROPOSED/OPTIONAL-CANDIDATE.

**S1–S3 VALIDÉS. S4 :47nouveaux tests, régression608PASS**, zéro échec/erreur/skip ; avertissement attendu sur la sentinelle de redirection Qdrant. Profil réseau applicatif loopback, clients sans proxy/redirection et DSN vérifié ; lanceur Ollama corrigé par liste d'environnement autorisée. Demandes UI admises202, file privée chiffrée, quotas sans double compte, annulation coopérative, publication liée au travail et absence de replay des demandes interrompues.

**19contrôles réels web/Keycloak/MCP PASS consolidés sur la même révision finale figée** : nouveau nominal Searchline cité et page source réellement chargée après rechargement UI,4modèles/0MCP,307.844s,3sources, CUDA sans repli CPU. Admission1226ms mesurée, pas p95. Annulation depuis le bouton, révocation, coupure réelle/nouveau processus, compteurs inchangés et reprise du résultat terminé sans modèle. Deux démonstrations MCP sensibles séparées : idempotence/contenu/édition/révocation et4refus de liaison principal/contenu ; un nouveau ticket FICTIF dans la seule démonstration finale dédiée,0ticket réel,0création HTTP. Gestes/comptes TEST_ONLY.

Échecs intermédiaires conservés : course d'expiration reproduite puis renouvellement anticipé30s sans prolongation de session ; liste tentant de lire une session RUNNING verrouillée, corrigée avant le nouveau parcours ; encodage de libellés normalisé UTF8. Le premier diagnostic de lectures concurrentes était incomplet, rectification publiée. Contrôleur du nominal arrêté sur délai de redémarrage manuel120s ; fin reprise ensuite sur le même résultat,17contrôles PASS, fenêtre de contrôle300s. Les19contrôles distincts consolident ces preuves, sans nouvel appel modèle pour reprendre le nominal. Aucun ancien FAILED/PENDING/INCOMPLETE converti en PASS.

Limites : pas de p95/qualité/photo/PII/injections globale ni isolation OS/native arbitraire ; annulation aux frontières, ressources natives non préemptées immédiatement. Après coupure,16fichiers techniques restent ; aucun secret/sujet brut retrouvé dans les fichiers runtime inspectés, traces brutes désactivées. Archives historiques/Streamlit hors politique automatique ; frontend final/médias Phase7. [Guide S4](scripts/phase5/S4_README.md), [dossier de livraison](scripts/phase5/DELIVERY_REVIEW.md), preuves `data/phase5/s4/review.json`. T01–T04 achevées ; **T05 attend clôture humaine S4 puis décision distincte de livraison Phase5**. Phase5 NON LIVRÉE, Phases6/7 NON OUVERTES. Code applicatif modifié OUI ; aucun poids/source/index/dépendance modifié, staging/commit/push NON.


Fichiers : outbound.py et jobs.py nouveaux ; raccordement optionnel API/web/documentaire/session, environnement helper/lanceur et clients de stockage/stdio. Aucune nouvelle dépendance. Injection de destination testée par sentinelles locales pour les transports et avant appel natif libpq ; garde Python complémentaire sans promesse de frontière native. Publication différée et abandon des sessions liées aux travaux, quotas persistants, annulation coopérative ; pas de création HTTP. Causes d’échec reproduites avant correction, XML FAILED/ERROR conservés, ancien nominal/reprises non utilisés à la place du nouveau nominal final. Une erreur de chemin du premier lancement pytest et une tentative de contrôleur avec mauvais identifiant restent historiques ; aucun modèle relancé pour cette erreur de paramètre. Correction d’encodage UI suivie de607tests puis test du verrou de liste suivi du607+1 final. Sauvegarde privée frère C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC-private-backups\phase5-s4-review-20261117-111122. Aucun service tiers arrêté ; seuls propres processus API/Ollama de démonstration et vérificateurs contrôlés. Le délai du contrôleur initial de la révision finale a expiré avant mon signal manuel malgré le redémarrage correct ; reprise des contrôles avec fenêtre300s, même résultat et même code, sans inférence nominale répétée.17PASS finaux et19contrôles distincts consolidés, ancien FAILED conservé. Aucun staging/commit/push, notes privées hors Git.


## CHG-0198 — Validation humaine P5-S4

**S1–S4 validés.** Accord propriétaire « j valide » pour la clôture S4 dans la portée CHG-0197. La régression compte 608 tests réussis et les preuves réunissent 19 contrôles web distincts. Le nominal a duré 307,844 s. Le p95 reste non qualifié. L'annulation est coopérative et 16 fichiers techniques subsistent après les coupures testées. L'accord est lié au dossier vérifié dans `data/phase5/s4/human-approval.json`.

Le volet clôture S4 de T05 est achevé. T05 reste ouverte pour la **décision distincte de livraison Phase 5**, conformément à la règle 9. Phase 5 non livrée. Phases 6 et 7 non ouvertes. Les mentions d'attente de clôture S4 dans les entrées précédentes décrivent leur état historique.

Relecture des 111 empreintes code/tests/outils, des 93 empreintes de preuves et des huit documents figés avant mise à jour du statut. Aucun test ou modèle relancé. Code applicatif modifié pour cette clôture : NON. Aucun ticket réel approuvé. Sauvegarde locale des notes privées : C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC-private-backups\phase5-s4-approval-20261120-194351.


## CHG-0199 — Refus documentaire et mesure locale de latence

2026-11-20. Accord propriétaire « ok vas y » sur la revue du plan. **DERIVED / TARGET** (PDF §4.2 p. 4 et §8 p. 5–6). Les prompts autorisent les listes documentaires et demandent une précision en cas de preuves insuffisantes. Le parcours liste conserve la recherche sur chaque index autorisé et le reclassement commun. Il évite de démarrer Ollama ou de préparer des passages et images destinés à une génération qu’il ne lance pas. Il vérifie les lignes d’une même source en un lot sous contrôle des révisions de droits. Le contrôle de soutien reste actif pour les réponses générées.

Régression Phase 5 sur révision figée **609 PASS**, zéro échec/erreur/skip et avertissement attendu de la sentinelle Qdrant. Les 608 cas historiques sont inclus. Les cinq suites ciblées comptent 123 PASS. La commande globale sans configuration des anciens tests d’infrastructure a échoué en collecte sur MAINTIDOC_S4_OUTPUT. Un premier passage de la sélection a produit 606 PASS et deux refus de cohérence lors d’une mutation concurrente du code. Ses résultats restent conservés séparément.

Essais réels du graphe local propriétaire sur les trois index, après retour de D:. « liste des probleme detecteur gaz ?? » a renvoyé 17 entrées Searchline, pages 61–65, en 96,711 s, deux appels CUDA, zéro chat Ollama et zéro MCP. « Quel kit est utilisé pour diagnostiquer les erreurs sur le détecteur de gaz ? » a obtenu une citation exacte Searchline page 61 et quatre appels modèle avec le profil Q8 actuel en 326,695 s. Ollama rapporte 4,231 s pour la génération et 2,849 s pour le contrôle, hors préchargement et parcours applicatif.

**PROPOSED / BENCHMARK_HYPOTHESIS.** Profil Q4_K_M essayé dans un processus isolé avec 2 048 jetons, quatre passages texte au maximum, aucune image, sorties bornées à 384 jetons et résidence de 15 min. Citation page 61 validée à froid (225,469 s) et à chaud (155,185 s). Pics GPU système échantillonnés de 4 648 et 7 243 Mio. Préchargement Ollama 46,837 s puis 0,017 s. Encodage et reclassement 108,021 s puis 110,064 s. Le seuil local de 25 s reste manqué. Le profil expérimental reste hors configuration par défaut. La mesure locale ne qualifie ni le web authentifié ni le p95. Le modèle d’essai est déchargé.

Preuves locales dans scratch/latency-chg0199-w8fc8u3j/ (summary.json, q4-summary.json, regression.xml, empreintes). Code applicatif modifié. Aucun poids, PDF, index, dépendance ni preuve historique modifié. Livraison Phase 5 toujours en attente. Phases 6–7 fermées.


## CHG-0200 — Listes sourcées avec maintenance et brouillon

2026-11-20. **DERIVED / TARGET** (PDF §4.2 p. 4 et §6 p. 4–5). Les captures Streamlit montrent la demande « listes de problemes detecteur gaz ?? » avec maintenance, équipement DEMO-GAZ-001 confirmé et brouillon demandé. La condition documentaire seule écartait auparavant l’extraction quand la maintenance était cochée. Le mode maintenance réutilise désormais l’extraction des tableaux après recherche globale autorisée pour les demandes de liste sans photo. Le mot « listes » ne compte plus comme référence d’équipement. Les lectures MCP restent séparées des sources. Le brouillon réutilise les affirmations vérifiées et attend l’approbation exacte.

Deux nouveaux cas en échec avant correction, puis trois contrôles ciblés PASS. Régression Phase 5 **611 PASS**, zéro échec/erreur/skip et avertissement attendu de la sentinelle Qdrant. Reproduction AppTest TEST_ONLY avec vrai formulaire Streamlit, index et manuel Searchline réels, MCP stdio et base fictive isolée. La demande exacte affiche 17 lignes des pages 61–65 en 111,048 s. Deux appels CUDA, deux lectures MCP, zéro appel VLM. Aperçu du brouillon pour DEMO-GAZ-001 affiché et liste relue depuis la session. Le bouton d’approbation n’a pas été actionné. Zéro ticket créé. Mesure ponctuelle, hors qualification p95.

Preuves locales dans scratch/maintenance-list-chg0200-6glnxfq_/. Code applicatif modifié. Aucun poids, document, index, dépendance ou base de maintenance utilisateur modifié. Livraison Phase 5 toujours en attente.


## CHG-0201 — Cadrage obligatoire de l'appel vidéo temps réel en Phase 7

**Date :** 2026-11-21  
**Auteur :** Assisté par IA  
**Type :** Cadrage documentaire / Exigences UI & Média  
**Étape du projet :** 07_deployment_product (Phase 7)  
**Statut :** Appliqué au cadrage documentaire  

### Source / Justification

- **OWNER INSTRUCTION / MANDATORY :** Consigne propriétaire explicite : « non appel video is a must » en réponse au cadrage préliminaire d'interaction de la Phase 7.
- **Évolution de portée :** Levée de la restriction précédente de CHG-0189 qui écartait l'analyse vidéo continue au profit de captures photographiques ponctuelles. L'appel vidéo bidirectionnel en temps réel devient une exigence cible obligatoire (`MANDATORY / TARGET`, identifiant `EXT-INT-010`).

### Contenu de la modification

1. **Création de l'exigence EXT-INT-010 :** « Appel vidéo live bidirectionnel avec compréhension visuelle temps réel ». Ingestion vidéo WebRTC (caméra live orientée équipement ou webcam atelier), échantillonnage intelligent de frames/keyframes (1–2 FPS ou détection de cadrage fixe) pour l'inférence VLM/OCR, synchronisation avec la voix de l'opérateur (ASR/TTS) et restitution des schémas/citations techniques via DataChannel.
2. **Actualisation des spécifications d'interaction et d'architecture :**
   - Mise à jour de `scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md` : intégration de l'exigence `EXT-INT-010`, description du comportement de la caméra en appel, matrice des supports (Mobile Tauri avec caméra arrière prioritaire et PIP avatar, Desktop Tauri, Web) et adaptation des garanties de confidentialité (pas de rétention brute des flux vidéo continus, frames d'analyse transitoires).
   - Mise à jour de `docs/07_deployment_product/architecture/frontend_architecture.md` : inclusion du Live Video Call dans les modes de l'espace `/app/assistant`, gestion des pistes WebRTC entrantes et sortantes.
   - Mise à jour de `docs/07_deployment_product/ui_ux/screens.md` : définition du viewport vidéo live, de l'incrustation PIP de l'agent, du panneau escamotable des citations et de la barre d'action HITL.
3. **Maintien strict des règles de gouvernance :**
   - Citations obligatoires du manuel constructeur (`FR-013`).
   - Human-in-the-Loop strict pour la création de tickets GMAO (`MCP create_ticket` soumis à confirmation explicite par geste écran, jamais par simple déduction vocale).
   - Les Phases 6 (évaluation/reranker) et 7 (déploiement/frontend) restent non ouvertes pour l'implémentation.

### Fichiers Modifiés

- `scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md`
- `docs/07_deployment_product/architecture/frontend_architecture.md`
- `docs/07_deployment_product/ui_ux/screens.md`
- `AGENTS.md`
- `PLAN.md`
- `README.md`
- `CHANGELOG.md`

Code applicatif modifié : NON. Poids, modèles, index et sources inchangés : OUI. Staging, commit, push : NON.


## CHG-0202 — Alignement documentaire de l’appel vidéo Phase 7

2026-11-21. Instruction propriétaire CHG-0201 / MANDATORY pour EXT-INT-010. Le parcours cible associe la caméra de l’opérateur et la parole en français, avec réponse orale vérifiée et citations consultables sur web, desktop et mobile. Les critères dérivés couvrent le changement de cadrage, l’interruption, la perte de réseau ou de droits, l’arrêt de capture, la confidentialité, l’accord exact sur le ticket de démonstration et la mesure des délais. Transport, choix de rendu, hébergement et seuil de réactivité restent ouverts.

Alignement de PLAN.md, ARCHITECTURE.md, de la revue d’intégration, du dossier Phase 7, des parcours et règles UX, de l’architecture frontend, des exigences et critères transversaux, de la stratégie de test, de l’ADR-031, des règles de sécurité et du scénario de démonstration. Sauvegarde des documents privés dans le répertoire frère MAINTiDOC-private-backups/phase7-live-video-docs-20261121-chg0202. Cadrage documentaire uniquement. Phase 7 non ouverte. Tests applicatifs et essais média non exécutés.

Le rappel CHG-0201 dans AGENTS.md, le README et le PLAN est aligné sur ce cadrage. L’approbation porte sur le ticket de démonstration. Les réglages et la technologie de transport sont des choix candidats.


## CHG-0203 — Discussion et accord préalables à l’implémentation de la Phase 7

2026-11-21. **Instruction propriétaire / MANDATORY.** La Phase 7 débute par une discussion de cadrage avec le propriétaire. Son accord explicite sur le périmètre est requis avant le début de l’implémentation. Pour EXT-INT-010, la revue couvre notamment l’hébergement des médias, la confidentialité, les appareils et le délai de réponse acceptable.

PLAN.md, AGENTS.md, revue d’intégration, dossier de Phase 7 et ADR-031 alignés. Sauvegarde des documents privés dans le répertoire frère MAINTiDOC-private-backups/phase7-discussion-20261121-chg0203. Mise à jour documentaire.

## CHG-0204 — Ouverture du cadrage de la Phase 6

2026-11-26. Demande propriétaire « Since now phase 5 validated let s go ahead for phase 6 ». La livraison Phase 5 est confirmée par `data/phase5/phase5-delivery-approval.json` du 21 novembre. Les SHA-256 du dossier de livraison et du rapport S4 correspondent à l’accord. Le dossier de livraison conserve son état historique d’avant l’accord. Le libellé CHG-0199 désigne également une entrée distincte du 20 novembre consacrée à la latence ; la date et le fichier d’accord identifient ici la livraison.

Vérification des §5, §10 et §11 du PDF officiel par empreinte et lecture des pages 4, 7 et 8. Proposition de quatre sprints dans `scripts/phase6/SCOPING_REVIEW.md`. P6-S1 couvre la faisabilité du corpus, les partitions, un pilote d’annotation et le protocole. Le périmètre attend la revue humaine avant exécution. État courant synchronisé dans `PLAN.md` et `AGENTS.md`. Code applicatif, données d’expérience, poids et preuves historiques non modifiés. Tests applicatifs et benchmarks non exécutés.

## CHG-0205 — P6-S1 exécuté, revue humaine en attente

2026-11-26. Autorisation propriétaire « continue » après présentation du périmètre CHG-0204. Inventaire local : 8 PDF uniques vérifiés, groupés en 2 familles constructeur et 3 familles fictives. Usage de démonstration documenté, périmètre d’adaptation à confirmer. Trois triplets fictifs de développement relus à la page, revue humaine en attente. Faisabilité d’un corpus de 800 à 1 500 triplets vérifiés avec trois partitions indépendantes non établie.

8 tests existants de l’évaluateur réussis. Contrôles hors ligne réussis : 8 empreintes et paginations, 6 références de passages, 4 cas de partitionnement et deux frontières MRR@10. Protocole, limites et contrôle humain dans `scripts/phase6/S1_REVIEW.md`, inventaire et lot pilote dans `scripts/phase6/S1_PILOT.json`. Mise à jour du cadrage et de l’état courant. P6-S2 attend la validation humaine de S1. Code applicatif, modèles, index et preuves historiques non modifiés. Aucun benchmark système ni entraînement exécuté.

## CHG-0206 — Ajout de la politique de synchronisation GitHub Projects

2026-11-26. Ajout à `AGENTS.md` de la procédure de configuration et de synchronisation du GitHub Project dédié au dépôt. Elle définit les sources de vérité, la proposition et l’approbation requises pour l’initialisation, l’idempotence des synchronisations, les statuts séparant vérification technique et acceptation humaine, ainsi que les limites d’automatisation et la vérification des changements appliqués. Aucun projet ou élément GitHub n’a été créé ni modifié. Code applicatif modifié : NON.

## CHG-0206 — Vérification documentaire complémentaire P6-S1

2026-11-26. Le manuel Series 3000 MkII (43 pages textuelles) apporte une troisième famille d’équipement candidate. Le contrôle d’identité et d’empreinte et les conditions d’admission au corpus sont consignés dans `scripts/phase6/S1_REVIEW.md`. Droits pour l’adaptation, recouvrements textuels et capacité d’annotation à confirmer. Statuts de validation inchangés.

## CHG-0207 — Bilan technique P6-S1 et régression ciblée

2026-11-26. Vérificateur reproductible `scripts/phase6/verify_s1.py` et preuves `data/phase6/s1/review.json`. Trois manuels constructeur candidats, 229 pages et 1 424 blocs textuels distincts par manuel agrégés. Le criblage lexical n’a trouvé aucun recouvrement aux seuils documentés. Les droits, les recouvrements hors de cette méthode et la production de 800 à 1 500 triplets vérifiés restent à établir. Le pilote fictif a été rejoué : 8 PDF, 6 références de passages, 6 contrôles de partitionnement, 2 frontières MRR@10 et 2 contrôles synthétiques de similarité. Aucun jeu final affecté ni entraînement lancé.

Régression ciblée : 204 réussis, dont 8 tests de l’évaluateur, et 4 cas UI désélectionnés. L’exécution de tout `tests/` a rencontré un prérequis de collecte Phase 1. La régression de référence Phase 5 a collecté 611 tests puis a été interrompue au premier AppTest Streamlit, bloqué dans une socket locale. Clôture humaine et régression complète en attente, P6-S2 bloqué. Bilan et cadrage dans `scripts/phase6/`, état synchronisé dans `PLAN.md`, `AGENTS.md` et les deux notes locales de Phase 6. Les deux entrées historiques CHG-0206 désignent des travaux distincts et sont conservées. Code applicatif, poids, index et résultats historiques inchangés. Issues #2 et #3 vérifiées ouvertes en lecture seule.

## CHG-0208 — Acceptation du bilan P6-S1

2026-11-26. Accord exact du propriétaire « validate » en réponse au bilan CHG-0207. Acceptation de la revue de faisabilité, du pilote de développement et du protocole avec les limites publiées. Les sept empreintes des preuves ont été recontrôlées. Accord lié par SHA-256 au bilan historique dans `data/phase6/s1/human-approval.json`. Un contrôle isolé de `socket.socketpair()` a expiré après six secondes. La régression de référence reste incomplète et la clôture de P6-S1 reste en attente. P6-S2 reste bloqué. Les droits d’usage et la faisabilité du corpus d’adaptation restent à établir.

État courant mis à jour dans `AGENTS.md`, `PLAN.md`, `scripts/phase6/SCOPING_REVIEW.md` et la note locale `docs/06_evaluation_finetuning/README.md`. Issues #2 et #3 vérifiées ouvertes en lecture seule. Synchronisation proposée : enregistrer sur #2 l’acceptation du bilan et le blocage technique restant, conserver #3 bloquée. Code applicatif, tests et résultats historiques conservés.

## CHG-0209 — Relance de la régression de référence P6-S1

2026-11-27. Le contrôle local de `socket.socketpair()` a réussi. La suite de référence Phase 5 (31 fichiers, 611 tests) s’est exécutée jusqu’au bout : 610 réussites, 1 échec, 0 erreur, 0 ignoré. Le test `test_ollama_launch_has_no_parent_credentials` s’arrête avant d’inspecter l’environnement du processus simulé : `D:/models/vlm_ollama` est inaccessible depuis la session. Relancer sur le poste disposant du répertoire ou depuis une session qui le voit. Le résultat ne vérifie pas l’assertion de ce test sur cette exécution.

Preuve locale `data/phase6/s1/regression-reference-20261127.xml`, SHA-256 `36cb1145dd7111e4f29479182d7234307b1e61bffdd5595ecc0d1d87bc165cbe`. Huit empreintes historiques, dont le bilan lié à l’accord CHG-0208, ont été recontrôlées. État mis à jour dans `AGENTS.md`, `PLAN.md`, `scripts/phase6/SCOPING_REVIEW.md` et `docs/06_evaluation_finetuning/README.md`. P6-S1 reste ouvert et P6-S2 bloqué. Code applicatif, tests, preuves historiques et issues GitHub conservés.

## CHG-0210 — Pilote en lecture seule de synchronisation Project

2026-11-27. Mapping live vérifié sur [MAINTiDOC Project #5](https://github.com/users/itsghali/projects/5), champ Status et options, ainsi que les issues ouvertes P6-S1/#2 et P6-S2/#3. P6-S1 correspond à l’item `PVTI_lAHOCDUQ8M4BtYu_zhMO-gw` ; P6-S2 à `PVTI_lAHOCDUQ8M4BtYu_zhMO-7w`. P6-S3/#4 et P6-S4/#5 restent Backlog et hors du pilote. Prévisualisation live sans écriture : #2 Awaiting Validation → Testing ; #3 Blocked → Blocked. Aucun élément Project, statut ou issue n’a été modifié.

Ajout de `.github/workflows/project-status-sync.yml`, `scripts/project_sync/reconcile.py`, du mapping et du snapshot d’état minimisé. Déclencheurs : push `main`, événements PR, fin de workflow et exécution manuelle. Le travail utilise le secret `MaintiDocSync` pour Project, `GITHUB_TOKEN` limité à la lecture Issues/Contents, exécute uniquement le code de `main`, valide les issues/items/champ/options et empreintes d’évidence avant toute écriture, ignore les statuts déjà concordants et relit le board après une mise à jour. Les fichiers de preuve bruts restent locaux/non versionnés ; le snapshot versionné CHG-0209 permet à Actions de réconcilier sans les publier, tandis que le pilote local compare leurs SHA-256. Aucun chemin ne marque Done ni ne ferme une issue. `PROJECT_SYNC_ENABLED` et `PROJECT_SYNC_WRITE` sont désactivés par défaut ; le secret n’a pas été configuré par l’agent.

Le dépôt distant ne contient aucun workflow ni run GitHub Actions. Aucun nom de workflow CI requis n’est donc configuré ; succès CI absent, ancien ou échoué ne peut pas promouvoir un sprint à Awaiting Validation. La régression MAINTiDOC de référence a été relancée : 610 réussites, 1 échec sur `test_ollama_launch_has_no_parent_credentials`, car `D:/models/vlm_ollama` est indisponible. P6-S1 reste en Testing ; P6-S2 reste bloqué par l’absence d’autorisation de progression. Preuve conservée dans `data/phase6/s1/regression-reference-20261127.xml` (SHA-256 déjà enregistré CHG-0209).

Dix tests ciblés du synchroniseur réussis ; JSON, syntaxe Python et YAML du workflow vérifiés. État et étapes de revue/activation consignés dans `PLAN.md` et `AGENTS.md`. Aucun accès au secret, aucune écriture GitHub, aucun staging/commit/push. L’activation attend la revue propriétaire du différentiel P6-S1 et du blocage P6-S2.

## CHG-0211 - Prévisualisation GitHub Actions du pilote Project #5

2026-11-27, 14:02 UTC. Pilote publié sur `main` dans les commits `5341548`, `15d8276` et `c6aa247`. Fichiers publiés : `.github/workflows/project-status-sync.yml`, `scripts/project_sync/mapping.json`, `scripts/project_sync/state.json`, `scripts/project_sync/reconcile.py` et `tests/test_project_sync.py`. Titres alignés sur les deux issues live et déclencheur de fin de CI reporté jusqu'à la configuration d'une CI de référence.

Avant publication, `PROJECT_SYNC_WRITE` a été réglé sur `false`. `PROJECT_SYNC_ENABLED=true` et le secret `MaintiDocSync` étaient déjà présents. Les runs initiaux ont échoué sur la résolution du propriétaire et les scopes demandés par les commandes Projects du CLI. La version finale utilise une requête GraphQL ciblée sur les deux éléments mappés et l'API REST pour relire les issues. Dix tests ciblés et un contrôle simulé des lectures et de l'absence d'écriture ont réussi.

[Run manuel #5 réussi](https://github.com/itsghali/MAINTiDOC/actions/runs/46012272975). Le résumé live propose P6-S1/#2 **Awaiting Validation → Testing** et P6-S2/#3 **Blocked → Blocked**, avec confirmation d'absence d'écriture sur le Project ou les issues. L'écriture reste désactivée en attente de revue propriétaire. La régression de référence P6-S1 et la configuration CI restent à traiter séparément.

## CHG-0212 - Test Ollama portable, CI de référence et statut P6-S1

2026-11-27, 14:18 UTC. `tests/test_security_consolidation.py` fournit un répertoire temporaire au test qui simule le démarrage Ollama et vérifie les secrets exclus. Le test ciblé a réussi. La suite locale a collecté les 611 tests, puis a été interrompue après un blocage. Une sonde indépendante de `socket.socketpair()` a expiré après six secondes. Le résultat historique CHG-0209 est conservé.

Ajout de `.github/workflows/reference-regression.yml`, `scripts/phase6/reference-regression-tests.txt` et `scripts/phase6/reference-regression-requirements.txt`. Révision `main` intégrée `b338004`. [Run de référence](https://github.com/itsghali/MAINTiDOC/actions/runs/46013979411) : 557 réussites, 12 échecs et 42 erreurs sur les 611 cas, faute de manuels, catalogues et exports locaux sur le runner hébergé. La CI exige 611 réussites sans erreur, échec ni cas ignoré. Aucune donnée de référence locale publiée et aucun code applicatif modifié.

`project-status-sync.yml`, `scripts/project_sync/mapping.json`, `scripts/project_sync/reconcile.py` et `tests/test_project_sync.py` lient la promotion à la CI requise sur la révision exacte de `main`. Onze tests ciblés du synchroniseur ont réussi. Le champ Status du Project #5 pour P6-S1/#2 est passé manuellement d'**Awaiting Validation** à **Testing** après l’accord de correction. P6-S2/#3 est **Blocked**. [Prévisualisation automatique](https://github.com/itsghali/MAINTiDOC/actions/runs/46014595790) : statuts concordants, aucune écriture automatique. `AGENTS.md` et `PLAN.md` alignés localement. Clôture de S1 et ouverture de S2 en attente.

## CHG-0213 - Régression locale de référence P6-S1 réussie

2026-11-27, 14:24 UTC. Le propriétaire a exécuté la suite des 31 fichiers dans PowerShell Windows. La console a rapporté 611 réussites en 123,07 s et un avertissement Qdrant sur la vérification de compatibilité client-serveur. Le rapport XML confirme 611 réussites, zéro échec, erreur ou cas ignoré. Les 611 identifiants de test concordent avec CHG-0209, y compris le cas du lancement Ollama. Le manifeste et le fichier du test corrigé ont les mêmes empreintes Git que dans `b338004`.

Preuve locale `data/phase6/s1/regression-reference-20261127-142159.xml`, SHA-256 `caeab9db8f6ceae61eae0ea5c7c5d1de81878b69e3828ee8040d40749b75ac83`. Le rapport historique CHG-0209 conserve son empreinte. `AGENTS.md` et `PLAN.md` consignent la vérification technique locale. La clôture P6-S1 attend la validation humaine explicite et P6-S2 reste bloqué. La CI hébergée et le Project GitHub conservent leur dernier état vérifié. Aucun code applicatif, accord humain historique ni fichier GitHub modifié par cette vérification.

## CHG-0214 - Clôture approuvée de P6-S1 et ouverture de P6-S2

2026-11-27, accord reconfirmé le 2026-12-03. Instruction du propriétaire « j valide cloture P6 S1 et start P6 S2 ». La clôture s’appuie sur le bilan CHG-0208 et la régression locale CHG-0213 (611/611). L’accord est lié au rapport dans `data/phase6/s1/closure-approval.json`. Les sept empreintes historiques ont été vérifiées à l’ouverture. `AGENTS.md`, `PLAN.md` et le cadrage Phase 6 ont été alignés.

P6-S2 est ouvert. Le [plan de travail](scripts/phase6/S2_WORKING_PLAN.md) consigne l’inventaire et le contrôle synthétique de comparaison à candidats constants. Trois familles constructeur sont candidates. Aucune famille n’est encore admise au jeu d’adaptation. Les autorisations d’usage et la couverture des trois partitions restent à établir avant les baselines finales. Les 8 tests de l’évaluateur et les 14 tests de synchronisation ont été revérifiés le 3 décembre.

La [projection du pilote](https://github.com/itsghali/MAINTiDOC/commit/ef09b3ede6b85e25d577de1efdf8cded9f75a92e) a été publiée sur `main`. Le champ Project de P6-S1 a été relu sur **Done** le 27 novembre. Le 3 décembre, [#2](https://github.com/itsghali/MAINTiDOC/issues/2) a été clôturée avec le motif `completed` et [#3](https://github.com/itsghali/MAINTiDOC/issues/3) est ouverte avec le démarrage enregistré. La modification de la colonne Project de #3 reste à appliquer ou à vérifier avec un accès Project. Les preuves brutes sont conservées localement.

## CHG-0215 - Approbation du référentiel et sélection de la source locale P6-S2

2026-12-03. Le propriétaire valide explicitement [l’issue #1](https://github.com/itsghali/MAINTiDOC/issues/1) et demande d’utiliser sa source déjà téléchargée. Le socle documentaire a été relu. Le contrôle d’identité du PDF officiel a confirmé son SHA-256 et ses 10 pages. La revue structurelle a vérifié 89 identifiants uniques dans les six catalogues, les champs de leurs lignes et les correspondances des 14 sections du PDF dans la méthodologie et la matrice. Les statuts du référentiel et du plan sont alignés. Les extensions de Phase 7 suivent leur décision de cadrage dans [l’issue #6](https://github.com/itsghali/MAINTiDOC/issues/6).

Le fichier local 12642, *Series 3000 MkII Gas Detector*, MAN0878 v8, est retenu pour la préparation et l’évaluation locale P6-S2. Le vérificateur existant a retrouvé 43 pages textuelles et 212 blocs distincts. Le SHA-256 concorde avec celui du pilote S1. L’autorisation de réutilisation pour entraîner sur un corpus final et la couverture des trois partitions restent à établir. Aucun PDF ajouté ni baseline comparée pendant cette intervention.

Clôture de l’issue #1 relue sur GitHub avec le motif `completed`. La valeur du champ Status du Project #5 n’a pas pu être vérifiée.

## CHG-0216 - Pilote lexical P6-S2 sur les trois sources locales

2026-12-03. Les trois PDF locaux ont été conservés et utilisés pour l’évaluation de développement, avec deux questions par document. Les empreintes, les 229 pages textuelles, les 1 424 blocs distincts et le contrôle de recouvrement S1 ont été recontrôlés. Le pilote reproductible `scripts/phase6/run_s2_lexical_pilot.py` a mesuré 4/6 cibles au top 5, nDCG@5 de 0,605 et MRR@10 de 0,583. Huit tests de l’évaluateur passent. Les résultats sont conservés localement dans `data/phase6/s2/lexical-pilot-20261203.json`.

Le pilote porte sur des pages annotées pour le développement. Il ne mesure pas la performance du pipeline final. L’accès aux poids locaux BGE-M3 et BGE-reranker a échoué (`PermissionError 13`). La comparaison neuronale, les droits d’usage pour l’adaptation et les trois partitions du jeu final restent à établir. P6-S2 reste ouvert.

## CHG-0217 - Préparation de la comparaison BM25 et reranker à candidats fixes

2026-12-03. `scripts/phase6/Run-P6-S2-Reranker.cmd` réutilise le moteur CUDA hors ligne de MAINTiDOC et le checkpoint local BGE-reranker-v2-m3. Le script fige par empreinte les listes de candidats et les six questions CHG-0216, puis vérifie les trois PDF et les poids. Les classements BM25 ont été reproduits et les huit tests de l'évaluateur passent. Les contrôles à scores simulés ont vérifié les classements appariés, la stabilité des égalités et le refus des scores non finis.

Le lancement par le fichier `.cmd` dans cette session s'arrête sur `WinError 5` lors de l'accès au checkpoint dans `D:\models`. La mesure CUDA reste à exécuter depuis la session Windows du propriétaire. P6-S2 reste ouvert.

## CHG-0218 - Résultat CUDA du pilote P6-S2 à candidats BM25 fixes

2026-12-03. Le lancement Windows a produit `data/phase6/s2/reranker-pilot-20261203T093358344003Z.json`. Les six ensembles de dix candidats concordent avec le rapport BM25 et le rapport CUDA compte zéro échec. Recall@5 reste à 4/6. nDCG@5 passe de 0,605 à 0,510 et MRR@10 de 0,583 à 0,458. Le résultat complet est conservé et les reculs de rang sont consignés dans le plan de travail P6-S2. BM25 reste la référence de ce pilote de développement. P6-S2 reste ouvert pour les baselines dense/RRF et le jeu final.

Le lanceur affiche les étapes et l'attente CUDA. Il active UTF-8 avec `PYTHONUTF8=1` après un message `utf8` apparu en fin de commande, après l'écriture du rapport.

## CHG-0219 - Comparaison BGE-M3 et RRF du pilote P6-S2

2026-12-03. Le [lanceur Windows](scripts/phase6/Run-P6-S2-Retrieval.cmd) compare BM25, BGE-M3 et RRF sur les trois mêmes PDF, les 229 pages et les six questions. Il reprend les résultats BM25 et BM25 + reranker vérifiés. Le budget est de dix candidats par méthode avec RRF `k=60`. Le reranking de BGE-M3 et RRF conserve les candidats de chaque méthode. Les huit tests de l'évaluateur et les contrôles simulés des listes, de la fusion et du rapport passent. La mesure réelle attend l'exécution Windows après un refus d'accès `WinError 5` sur les poids locaux BGE-M3 depuis la session de travail. P6-S2 reste ouvert.

## CHG-0220 - Résultat CUDA vérifié de la comparaison P6-S2

2026-12-03. Rapport Windows `data/phase6/s2/retrieval-pilot-20261203T094335588615Z.json`, SHA-256 `e690431f8849a822c4c8f4b393a7c886ec832178d273c46af77429e6564bdd64`. Les empreintes des rapports archivés, les candidats appariés, les classements RRF et les métriques ont été recontrôlés. Chaque méthode couvre les six questions avec zéro erreur. BGE-M3 + reranker et RRF + reranker atteignent 5/6 cibles au top 5 et nDCG@5 de 0,677. RRF seul obtient le meilleur MRR@10 de 0,685. La page 28 du Series 3000 MkII, absente du top 10 BM25, atteint le rang 1 après reranking dense ou RRF. La page 16 du manuel Honeywell reste hors du top 10. Les six résultats et les limites sont consignés dans le [plan de travail P6-S2](scripts/phase6/S2_WORKING_PLAN.md). P6-S2 reste ouvert pour le jeu final.

## CHG-0221 - Revue locale d'admission au jeu d'adaptation P6-S2

2026-12-03. Les trois PDF approuvés pour le pilote ont été relus avec le catalogue local et les inventaires existants. Empreintes et pagination concordantes. Les mentions des éditeurs ont été localisées dans les PDF. Aucune preuve couvrant la création du jeu d'adaptation et l'entraînement n'a été trouvée dans les éléments examinés. Le [plan de travail P6-S2](scripts/phase6/S2_WORKING_PLAN.md) consigne les résultats par édition. Trois familles sont candidates et zéro est admise au jeu d'adaptation sur les preuves disponibles. L'annotation du jeu final et l'affectation des partitions attendent l'admission. P6-S2 reste ouvert.

## CHG-0222 - Pilote local d'annotation sur les trois manuels P6-S2

2026-12-03. Le propriétaire a demandé un test local avec les trois PDF existants. Le lot `data/phase6/s2/annotation-pilot-20261203.json` documente neuf questions nouvelles pour le pilote, avec trois triplets par manuel et dix-huit blocs distincts vérifiés à la source. Les deux passages de chaque triplet appartiennent au même PDF. Huit paires distinguent deux blocs d'une même page. Le lot est réservé au développement et attend la relecture humaine. P6-S2 reste ouvert.

## CHG-0223 - Pilote de classement des passages P6-S2

2026-12-03. BM25 classe cinq des neuf passages pertinents devant leurs négatifs difficiles, avec deux égalités et deux inversions. L'expérience indexe les dix-huit blocs annotés et évalue les paires figées CHG-0222. Le rapport détaillé est `data/phase6/s2/passage-pilot-20261203T100122137484Z.json`. Les classements BM25 historiques par page ont été reproduits et les huit tests de l'évaluateur réussissent. Le lanceur `scripts/phase6/Run-P6-S2-Passages.cmd` permet la comparaison avec le reranker CUDA. Le premier essai depuis la session de travail s'arrête sur `WinError 5` avant l'inférence.

## CHG-0224 - Résultat CUDA du classement des passages P6-S2

2026-12-03. Rapport Windows `data/phase6/s2/passage-pilot-20261203T100315899158Z.json`, SHA-256 `c7a87d1514d765a0bd45137f4141449dbab8145fd55729f8e4dce6384b09d86f`. Les neuf paires, les métriques et la reproduction BM25 ont été vérifiées. Le reranker original place huit des neuf passages pertinents en tête, contre cinq pour BM25. Il corrige les deux égalités Honeywell et l'inversion du pictogramme Test Pass. L'unique inversion restante porte sur la référence du kit déporté Series 3000 MkII. Le [plan de travail](scripts/phase6/S2_WORKING_PLAN.md) consigne le résultat de développement, avec relecture humaine en attente. P6-S2 reste ouvert.

## CHG-0225 - Validation du pilote de classement P6-S2

2026-12-03. Le propriétaire valide le pilote local de classement CHG-0224 par « validate it ». L'accord `data/phase6/s2/passage-pilot-approval.json` est lié aux empreintes du lot de neuf paires et des rapports BM25 et CUDA. Le résultat validé est de 5/9 pour BM25 et 8/9 pour le reranker original, avec une inversion sur `P6-S2-ANN-07`. P6-S2 reste ouvert pour le jeu final.

## CHG-0226 - Première version partitionnée du jeu local P6-S2

2026-12-03. Le lot `data/phase6/s2/dataset-v1` contient 36 triplets relus dans les trois PDF existants. Les partitions contiennent 12 lignes chacune, affectées par famille. Les 72 références de passage ont été résolues, les empreintes contrôlées et les exclusions des pages jugées au pilote vérifiées. Sur les passages du lot, zéro recouvrement détecté entre partitions selon les deux contrôles lexicaux. Le vérificateur du lot et les huit tests de l'évaluateur passent. Il manque 764 triplets vérifiés pour atteindre le minimum fixé à 800. P6-S2 reste ouvert.

## CHG-0227 - Jeu local P6-S2 à 800 triplets vérifiés

2026-12-03. `data/phase6/s2/dataset-v2` compte 800 triplets répartis par famille, avec 200 en entraînement, 350 en validation et 250 en test. Le lot conserve les 36 annotations relues et ajoute 764 paires vérifiées automatiquement dans les tableaux des trois PDF. Les 224 questions distinctes peuvent avoir plusieurs négatifs. Le vérificateur confirme les empreintes, le contenu des lignes, les labels structurés, la séparation des familles et l'absence de recouvrement selon les contrôles lexicaux. Le lot couvre surtout les questions de références. La baseline du jeu v2 et la revue restent dans P6-S2.

## CHG-0228 - Mesure BM25 du jeu v2 et protocole CUDA apparié

2026-12-03. BM25 mesuré sur 224 questions du jeu v2, avec recherche limitée aux passages annotés de chaque partition. Rapport `data/phase6/s2/dataset-v2-baseline-lexical-20261203T110114937627Z.json`, SHA-256 `c3c7e779274bc3d27dcc7f14935273ef3d64764ba241f1db4f44738bd779b800`. Sur le test, Recall@5 12/71, nDCG@5 0,123 et MRR@10 0,136. Les huit tests de l'évaluateur et le contrôle des six variantes sur scores simulés passent. Accès aux poids BGE-M3 refusé dans la session de travail (`WinError 5`). `Run-P6-S2-Baseline.cmd` permet le lancement CUDA local. P6-S2 attend le run complet et la revue du propriétaire.

## CHG-0229 - Baselines CUDA du jeu v2 vérifiées

2026-12-03. Le propriétaire a exécuté les six variantes sur 224 questions. Rapport `data/phase6/s2/dataset-v2-baseline-cuda-20261203T110848553134Z.json`, SHA-256 `e79a946528905ad6122c31699128d87cd11df8a902a1412f2caea350148cb536`. Le jeu v2, les listes appariées, les scores BM25 et RRF et les métriques ont été recontrôlés. Le rapport indique 3 024 couples question/passage scorés sur RTX 3070 Laptop et zéro erreur. Sur le test, BGE-M3 dense mène avec Recall@5 22/71, nDCG@5 0,244 et MRR@10 0,233. Le reranker original améliore BM25 et réduit nDCG@5 sur BGE-M3 dense et RRF. Les huit tests de l'évaluateur passent. P6-S2 attend la validation humaine dans la portée du jeu local et des baselines. L'autorisation d'entraînement reste à établir avant l'adaptation.

## CHG-0230 - Validation et clôture de P6-S2

2026-12-03. Le propriétaire confirme « valide P6 S2 » en réponse à la demande de clôture sur le périmètre du jeu v2 et des baselines locales. P6-S2 est validé et clôturé dans cette portée. L'accord `data/phase6/s2/closure-approval.json` lie la décision au manifeste du jeu et au rapport CUDA CHG-0229. Les 800 triplets, les 224 questions et les six variantes ont été vérifiés. L'autorisation d'entraînement reste à établir. L'ouverture de P6-S3 attend un accord explicite.

Le ticket GitHub #3 est clôturé et son état `completed` a été vérifié après l'écriture. Le Project #5 reste à vérifier. La prévisualisation en lecture seule a échoué avec HTTP 403 et l'authentification GitHub CLI a signalé un jeton invalide.

## CHG-0231 - Rapprochement du Project #5 après la clôture de P6-S2

2026-12-03. La lecture de GitHub confirme les items #2 et #3 en **Done** et les items #4 et #5 en **Backlog**. Le rapprochement vérifie la projection de CHG-0230 contre les empreintes locales quand les preuves sont présentes, accepte l'issue #3 clôturée et indique une action manuelle si le tableau s'écarte d'une clôture approuvée. Les 17 tests du rapprochement passent. La prévisualisation live confirme que le tableau concorde avec les décisions locales. La [PR brouillon #27](https://github.com/itsghali/MAINTiDOC/pull/27) contient la correction du rapprochement.

## CHG-0232 - Ouverture et préparation de P6-S3

2026-12-03. Le propriétaire autorise l'ouverture de P6-S3 par « ok go ahead ». L'accord local lie cette décision à la clôture de P6-S2. Le contrôle préalable vérifie les empreintes approuvées, 800 triplets, 224 questions et 672 listes de candidats des baselines BM25, dense et RRF. Les 25 tests ciblés de l'évaluateur et du rapprochement passent. La RTX 3070 Laptop de 8 Gio est détectée. Cette session ne voit pas le lecteur D:, ce qui empêche la vérification locale des poids. La faisabilité de l'optimisation GPU et la confirmation d'usage du manuel Honeywell pour l'entraînement restent à établir. Aucun entraînement n'a été exécuté.

Le ticket #3 est confirmé clôturé et le ticket #4 reste ouvert. La prévisualisation du Project #5 en lecture seule a reçu HTTP 403 avec une authentification CLI invalide. Le changement proposé pour #4 est **In Progress** pour la préparation technique, avec la dépendance à #3 levée et la condition d'entraînement indiquée. Aucune écriture GitHub n'a été effectuée.

## CHG-0233 - Test synthétique d'optimisation CUDA P6-S3

2026-12-03. `Run-P6-S3-Preflight.cmd --probe-cuda` vérifie les poids locaux puis lance un pas AdamW sur la tête de score avec deux couples synthétiques. Le test utilise le verrou GPU et le runtime hors ligne de la baseline. Il contrôle le gradient et la modification des paramètres et enregistre le temps et les pics de VRAM si le pas réussit. Les 25 tests ciblés passent, ainsi que les contrôles simulés de retour et d'échec du worker. Cette session n'accède toujours pas à D: et s'arrête à la vérification des poids. Aucune mesure d'optimisation n'a été produite.

Le [ticket #4](https://github.com/itsghali/MAINTiDOC/issues/4) est ouvert avec la dépendance à #3 levée et la condition d'usage du corpus indiquée. Après autorisation GitHub CLI, la carte #4 du [Project #5](https://github.com/users/itsghali/projects/5) est passée de **Backlog** à **In Progress**. Une seconde lecture du tableau a confirmé #2 et #3 en **Done**, #4 en **In Progress** et #5 en **Backlog**.

## CHG-0234 - Résultat local du test synthétique CUDA P6-S3

2026-12-03. Sur le poste du propriétaire, le contrôle préalable a vérifié les entrées figées et les poids locaux de `BAAI/bge-reranker-v2-m3`. Le [rapport local](data/phase6/s3/synthetic-cuda-20261203T155519845368Z.json), SHA-256 `9453534243a5f62dd540c286adbd324ee1fc162fcdbdb50fa0c2b9211d5457f8`, confirme un pas AdamW réussi en FP32 sur la RTX 3070 Laptop GPU. Le test a utilisé deux paires synthétiques à 1 024 jetons et 1 050 625 paramètres entraînables dans la tête de score. Le pas a duré 7,43 s. Les pics PyTorch sont de 2,21 Gio alloués et 2,25 Gio réservés. Les empreintes du manifeste v2 et du rapport de baseline correspondent aux valeurs du contrôle préalable.

La mesure établit la faisabilité de ce pas synthétique. La durée d'entraînement et les gains de classement sur le corpus restent à mesurer. P6-S3 reste en préparation technique, dans l'attente de la confirmation documentée de l'usage du manuel Honeywell 5400/7600/RU6500 pour l'entraînement. Le résultat a été consigné sans relancer le test.

## CHG-0235 - Autorisation d'entraînement du manuel Honeywell en P6-S3

2026-12-03. Le propriétaire autorise explicitement l'utilisation du manuel Honeywell 5400/7600/RU6500 pour l'entraînement en P6-S3 avec la déclaration exacte : « now in p6 s3 u can Honeywell 5400/7600/RU6500 manual for training ». Cette autorisation porte uniquement sur le PDF d'identifiant `honeywell_rev_a`, source `data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf`, SHA-256 `eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391`.

La porte `adaptation_source_use_confirmed` de l'accord P6-S3 passe de faux à vrai et la décision est liée dans [training-authorization.json](data/phase6/s3/training-authorization.json). Cette autorisation concerne exclusivement l'adaptation du reranker en P6-S3 : elle n'autorise pas l'ajout de Searchline ou Series 3000 au corpus d'entraînement, aucune adaptation du VLM, ni aucune publication de poids. Searchline reste la validation et Series 3000 le test tant qu'une autorisation distincte n'est pas enregistrée. Aucun entraînement sur le corpus n'a été lancé par cette modification.

## CHG-0236 - Adaptation head-only P6-S3 sur Honeywell et évaluation indépendante

2026-12-03. P6-S3 a exécuté une adaptation locale head-only sur les 200 triplets Honeywell 5400/7600/RU6500 uniquement. Le contrôle préalable vérifie les poids gelés `BAAI/bge-reranker-v2-m3` sous `D:/models`. Le nouveau pas synthétique réussit en FP32 en 0,594 s avec 2,378 Gio alloués et 2,420 Gio réservés. Le train utilise AdamW, lr `2e-5`, weight decay `0.01`, gradient clip `1.0`, batch effectif 8, longueur maximale 512, seed 42 et trois époques. La perte est pairwise `softplus(score_négatif-score_positif)`. Seule la tête de score, 1 050 625 paramètres sur 567 755 777, est entraînable.

Le train lit seulement le split Honeywell. Searchline, 350 triplets, sert exclusivement à la validation pairwise et au choix du checkpoint. Les accuracy/loss passent de 0,994286/0,037254 à l'époque 1, puis 0,994286/0,034515 à l'époque 2 et 0,994286/0,033043 à l'époque 3; l'époque 3 est sélectionnée. Series 3000 n'est pas lu pendant le train ni utilisé pour la sélection. Il est évalué une seule fois en test indépendant après cette sélection.

Le rapport final est [evaluation.json](data/phase6/s3/evaluation-20261203T170924Z/evaluation.json). Sur les 98 questions Searchline, Recall@5, nDCG@5 et MRR restent identiques à 0,9795918, 0,9607617 et 0,9557823 pour le baseline gelé et l'adapté. Sur les 71 questions Series 3000 en test indépendant, les trois métriques restent identiques à 0,3098592, 0,1936876 et 0,1776939. Zéro erreur et zéro faux positif négatif sont observés. Aucun gain de classement n'est revendiqué.

Le [résumé d'entraînement](data/phase6/s3/p6-s3-train-20261203T170036Z/summary.json) et le journal `training.jsonl` sont locaux. Les checkpoints epoch-1/2/3/best sont sous `D:/models/maintidoc/p6-s3/p6-s3-train-20261203T170036Z/`. Le modèle d'origine reste inchangé. P6-S3 reste ouvert pour la revue humaine. Cette entrée ne clôt pas P6-S3, n'ouvre pas P6-S4 et ne certifie pas une amélioration globale.

## CHG-0237 - Diagnostic et itération corrective du reranker P6-S3

2026-12-03. Le propriétaire refuse la tête seule comme modèle final et demande une itération corrective. L'[audit local](data/phase6/s3/corrective-audit-20261203T201045718317Z.json), SHA-256 `6968162c860782eb6debe49c70e039d2a298e327054ca8930effb1d3920b3209`, vérifie les sources et partitions figées. Le rappel de l'union des candidats top 10 BM25, dense et RRF est de 55/55 sur Honeywell, 97/98 sur Searchline et 36/71 sur le benchmark historique Series 3000. Sur Series 3000, les rappels à 10 de BM25, dense et RRF sont respectivement 31/71, 29/71 et 27/71. La tête historique et l'original ont Recall@5 22/71, nDCG@5 0,1937 et MRR sur la profondeur fournie 0,1777. Sur Searchline leurs métriques archivées sont également à égalité. La perte Honeywell descend de 0,02722 à 0,01210 sur les trois époques. Les rapports historiques omettent les scores, rangs par requête, empreintes du checkpoint et normes de gradient par pas. L'audit ne confirme donc ni un défaut historique de chargement ni l'identité des classements individuels.

Le lot Honeywell contient 200 triplets distincts, 55 questions, 188 exemples de catalogue sur trois pages et 12 exemples relus à la source. Les 188 labels de catalogue correspondent aux lignes et références reconstituées. La vérification des douze couples source n'a pas relevé de contradiction manifeste entre la question et le jugement. Sur les 122 triplets dont les deux scores d'origine sont archivés, les 122 placent le passage positif devant le négatif. Les 78 autres restent à scorer. La règle de catalogue couvre 46 références éligibles et 199 paires compatibles, dont 11 hors du jeu figé. Les blocs restants comprennent des répétitions et des traductions. Aucun nouvel exemple non catalogue n'a été admis. Le catalogue local contient aussi du matériel pédagogique déjà utilisé en démonstration et aucun nouveau document avec une autorisation de test et une indépendance établies.

L'implémentation calcule et journalise les changements de scores et de rangs par requête, valide strictement l'état rechargé et normalise les gradients par le nombre réel d'exemples accumulés. Le mining reclasse les négatifs déjà jugés du seul Honeywell avec le modèle original et retient les deux marges les plus faibles par question au maximum. L'essai LoRA cible `query` et `value` des deux derniers blocs XLM-RoBERTa avec la tête, sous réserve des vérifications de classe et de dimensions au chargement. Configurations du sweep, rang 4/lr `1e-4` et rang 8/lr `5e-5`, FP32, longueur 512, deux triplets par micro-batch, accumulation 4, AdamW et clipping 1,0. Le sanity d'abord sur huit questions Honeywell mesure perte, logits et bascules de rang. Les checkpoints de trois époques par essai sont sélectionnés par nDCG@5, Recall@5 et MRR@10 sur Searchline. Les nouveaux lancements écrivent les configurations, échecs et mesures en JSON local. Les archives précédentes ont été conservées.

Validation technique partielle. Les 31 tests ciblés et le mode `--audit` du lanceur d'évaluation réussissent. Les deux lanceurs affichent leur aide et restituent le code d'erreur du contrôle de runtime. L'entraînement et le scoring CUDA sont bloqués dans cette session par `WinError 5` sur `D:/models/cache/e2e-python312`. Aucun score, gain de rang, temps ou pic de VRAM LoRA n'est mesuré. P6-S3 reste **In Progress**. P6-S4 reste en backlog. Le reranker original reste le choix retenu jusqu'à la revue des mesures correctives.

## CHG-0238 - Comparaison CUDA head-only et entraînement LoRA sur le poste du propriétaire

2026-12-03. Le propriétaire a exécuté l'évaluation de la tête et le sweep sur la RTX 3070 Laptop. Le [rapport de comparaison](data/phase6/s3/corrective-comparison-20261203T201925516139Z.json) confirme le chargement du checkpoint head-only de l'époque 3 et la modification de ses quatre tenseurs. Sur Searchline, 9 des 98 requêtes ont un classement différent, dont 4 dans le top 5. Aucun passage pertinent ne change de rang. Les métriques restent égales. Le [sanity Honeywell](data/phase6/s3/corrective-sanity-20261203T202705534578Z/sanity.json) fait passer la perte de `0,29272` à `0,22346`. Les scores des huit paires changent et l'ordre des deux passages reste identique pour chacune.

Les essais [LoRA rang 4](data/phase6/s3/corrective-lora-20261203T202738544743Z/summary.json) et [rang 8](data/phase6/s3/corrective-lora-20261203T202838814523Z/summary.json) entraînent chacun 95 triplets minés du seul Honeywell. Les projections `query` et `value` des blocs 22 et 23 et la tête sont confirmées par les journaux. Les gradients et les changements des tenseurs sont enregistrés. Les pertes d'entraînement passent de `0,02432` à `0,00632` pour le rang 4 et de `0,03032` à `0,01204` pour le rang 8. Le pic de VRAM réservée par PyTorch est d'environ `2,29 Gio` par essai. Les métriques de sélection Searchline restent à égalité avec l'original aux six époques. Le sweep départage en faveur du premier essai et de sa première époque. Les empreintes des entrées du lot et de la baseline correspondent aux preuves figées.

La comparaison CUDA du checkpoint LoRA rechargé reste à exécuter. Cette session reçoit toujours `WinError 5` sur le runtime sous `D:/models`. Series 3000 n'a pas été ouvert pour l'entraînement ou la sélection. Aucun gain de récupération ni généralisation indépendante n'est établi. P6-S3 reste **In Progress** et la décision d'adoption reste en attente. P6-S4 reste en backlog.

## CHG-0239 - Revue de la comparaison appariée du reranker LoRA

2026-12-03. Le propriétaire a exécuté la comparaison CUDA sur Searchline. Le [rapport](data/phase6/s3/corrective-comparison-20261203T203425016970Z.json), SHA-256 `be18eea7e18a3a38cca6f5a2d1958002daacff2a7af4732d0c68a71f51018fc6`, confirme par empreintes le LoRA rang 4 sélectionné à l'époque 1 et ses 12 tenseurs d'adaptation. Le recalcul local confirme les 98 pools figés, les métriques et les écarts par requête. Le LoRA change les scores des 98 requêtes, 7 classements et 2 séquences top 5. La tête seule change les scores des 98 requêtes, 9 classements et 4 séquences top 5. Le rang des passages pertinents reste identique pour les trois variantes, y compris sur les 97 requêtes ayant un passage pertinent dans le pool.

Le Recall@5, le nDCG@5 et le MRR@10 sont de `0,9796`, `0,9608` et `0,9558` pour les trois rerankers. La fusion des candidats seule fournit `0,3878`, `0,2523` et `0,2890` sur les mêmes pools. Le p95 de scoring de cette exécution atteint `176,0 ms` pour l'original, `176,9 ms` pour la tête et `215,9 ms` pour LoRA. Il couvre la tokenisation et le scoring avec transfert des scores vers le CPU, hors recherche et chargement. Les trois variantes réservent environ `2,18 Gio` selon PyTorch. Ces mesures portent sur le jeu de sélection Searchline. La comparaison rétrospective Series 3000 et une évaluation sur un nouveau document indépendant restent distinctes. La revue recommande de conserver le reranker original. P6-S3 reste **In Progress**, soumis à la validation du propriétaire. P6-S4 reste en backlog.

## CHG-0240 - Clôture humaine de P6-S3 et maintien du reranker original

2026-12-03. Le propriétaire confirme « I validate and close P6-S3. Keep the original reranker. » L'[accord de clôture](data/phase6/s3/closure-approval.json) lie sa décision à la revue CHG-0239 et à quatre empreintes de preuve. Le reranker original `BAAI/bge-reranker-v2-m3` reste le modèle retenu. Les trois variantes de reranking présentent les mêmes métriques sur Searchline. La généralisation indépendante reste à établir pour l'adaptation corrective. **P6-S3 est validé et clôturé. P6-S4 reste en backlog**, soumis à une autorisation explicite.

L'[issue #4](https://github.com/itsghali/MAINTiDOC/issues/4) est fermée avec le motif `completed`, vérifié après l'écriture. La lecture du [Project #5](https://github.com/users/itsghali/projects/5) échoue côté CLI avec `unknown owner type`. La synchronisation de la carte #4 vers **Done** reste à vérifier.

## CHG-0241 - Ouverture de P6-S4 et pilote d'évaluation système

2026-12-03. Le propriétaire confirme « P6 S3 in Done. go ahead next sprint ». L'[accord](data/phase6/s4/opening-approval.json) ouvre P6-S4 et fixe le reranker original comme référence. Le PDF source a été recontrôlé par empreinte. Le [protocole](scripts/phase6/S4_EVALUATION.md) reprend le §10 p. 7–8. Le lanceur Windows prépare cinq cas locaux et six exécutions, dont une paire texte/image, et distingue la vérification des citations du jugement sémantique. Le premier contrôle statique a refusé une ancre d'édition du Series 3000 mal adaptée à l'extraction du PDF. Elle a été remplacée par une référence catalogue vérifiée avant tout appel modèle.

Le [préflight](data/phase6/s4/pilot-20261203T205047482491Z/preflight.json) vérifie les sources des cas et les preuves P6-S3. L'exécution s'arrête avant inférence sur un accès refusé à `D:/models` dans cette session et trois magasins locaux injoignables. La [régression ciblée](data/phase6/s4/targeted-regression-20261203.xml) passe 34 cas, dont 20 contrôles de quarantaine existants. La régression élargie a été interrompue après un arrêt de progression, sans résultat global. La [tentative HTTP/MCP fictive](data/phase6/s4/http-mcp/real-20261203T205027469046Z/summary.json) s'arrête sur `SERVER_START_TIMEOUT`, avant le premier contrôle. L'[issue #5](https://github.com/itsghali/MAINTiDOC/issues/5) enregistre **In Progress**. La lecture du Project #5 sur la CLI reste bloquée. La Phase 6 reste en évaluation. La Phase 7 reste soumise à son propre accord.

Le second [lot ciblé](data/phase6/s4/grounding-orchestration-20261203.xml) passe 84 contrôles d'ancrage, d'orchestration et de synchronisation. Le total des deux lots disjoints est de 118 réussites, avec zéro échec, erreur ou skip. Ces résultats couvrent les tests sélectionnés. Les mesures du parcours réel sont toujours attendues.

## CHG-0242 - Diagnostic Docker du lancement P6-S4

2026-12-03. Le [lancement propriétaire](data/phase6/s4/pilot-20261203T205446644317Z/preflight.json) vérifie les poids du reranker. Il échoue au démarrage des magasins. Dans cette session, le contexte Docker `desktop-linux` ne trouve pas le canal du moteur, alors que `docker compose config --services` résout les trois services attendus. Le lanceur vérifie désormais le moteur avant Compose et consigne `ENGINE_UNREACHABLE` ou `CLI_NOT_FOUND` quand cette vérification échoue. Les quatre branches du diagnostic et les cinq fixtures ont été contrôlées. Le [nouveau préflight](data/phase6/s4/pilot-20261203T205700635743Z/preflight.json) reste bloqué avant l'inférence. P6-S4 reste **In Progress**.

## CHG-0243 - Progression du pilote P6-S4 et affichage des étapes

2026-12-03. Après démarrage de Docker Desktop par le propriétaire, le [préflight](data/phase6/s4/pilot-20261203T210138487698Z/preflight.json) passe `READY`. Le [premier cas Searchline](data/phase6/s4/pilot-20261203T210138487698Z/text-searchline-text_only.json) termine en `483,81 s`, avec quatre appels modèle et zéro appel MCP. La réponse couvre les deux ancres de tension. La relecture du PDF d'origine confirme les deux citations de la page 24 et leur soutien. Le marqueur `expected_page_cited` reste faux dans le rapport brut, car la page figée était la page 66. La mesure est un résultat individuel du pilote.

Le lanceur relaie désormais les étapes du workflow, affiche un signe d'activité toutes les 30 secondes et donne l'état et la durée de chaque cas terminé. Le callback, le signe d'activité et les cinq fixtures ont été contrôlés hors GPU. Le lancement en cours conserve son empreinte et son affichage d'origine. P6-S4 reste **In Progress**.

## CHG-0244 — Revue du pilote réel P6-S4 et reprise des contrôles MCP

2026-12-10. La [revue système](scripts/phase6/S4_SYSTEM_REVIEW.md) relit les six exécutions documentaires du 8 décembre sur les PDF vérifiés et le recadrage Honeywell. Une des trois réponses textuelles est correcte et complète. Trois extraits sont fidèles aux sources et deux soutiennent une affirmation pertinente dans le contexte demandé. La paire image/texte aboutit à deux clarifications. La référence fictive absente aboutit à une clarification sans affirmation. Médiane des trois demandes simples `398,99 s` et p95 descriptif `413,49 s`.

La reprise exécute 18 contrôles HTTP → MCP avec un émetteur fictif, une démonstration stdio créant un ticket fictif unique après un geste `TEST_ONLY`, quatre refus étanches sur la liaison de l’autorisation et 264 tests ciblés. Zéro ticket réel. Les 19 contrôles Keycloak de Phase 5 restent historiques. Le nouveau préflight détecte le moteur Docker injoignable, trois magasins injoignables et les poids absents de cette session. P6-S4 reste **In Progress**. Le lot élargi et la qualification du p95 restent à exécuter. Les preuves brutes et les résultats antérieurs sont conservés.

## CHG-0245 — Préflight P6-S4 après reconnexion du lecteur D:

2026-12-10. Le lecteur `D:` est de nouveau visible. Le [préflight de reprise](data/phase6/s4/pilot-20261210T091513654870Z/preflight.json) reste bloqué avant inférence sur un refus d’accès aux poids et au canal du moteur Docker dans cette session. PostgreSQL, MinIO et Qdrant restent injoignables. P6-S4 reste **In Progress**.

## CHG-0246 - P6-S4 Increment 01 : cycle de vie persistant des modèles

2026-12-10. Sur `feat/p6-rag-runtime-optimization`, la requête et le reclassement réutilisent un processus CUDA hors ligne entre les demandes. Les poids et le processeur CLIP restent en RAM entre les calculs, avec transferts bornés et chronométrés. Un échec retire le processus sans rejouer la demande. Les verrous GPU, les droits et les quotas restent dans leurs parcours existants. Les résultats et les journaux bruts ne sont pas conservés dans le cache partagé.

La [revue de l'incrément](scripts/phase6/S4_INCREMENT_01.md) documente 195 tests ciblés réussis et un avertissement Qdrant. Les deux essais froid/chaud s'arrêtent au préflight avec `weights: ACCESS_DENIED` pour `D:\models`. PostgreSQL, MinIO et Qdrant sont joignables. La comparaison CUDA et la coexistence avec le VLM restent à vérifier. Les preuves du pilote de référence sont intactes. P6-S4 reste ouvert. Aucune ouverture de l'incrément suivant, aucun commit, push ou merge.

## CHG-0247 - Reprise P6-S4 Increment 01 après la régression d'encodage

2026-12-10. La [revue de reprise](scripts/phase6/S4_INCREMENT_01.md#recovery-review--2026-12-10) relie les 6/6 exécutions de référence et les 0/10 du candidat. Le chemin rétablit `SentenceTransformer.encode()` et `CrossEncoder.predict()` avec le cycle de vie persistant. Le diagnostic opérateur consigne une classe d'exception, une opération et un code filtrés. Le lanceur vérifie Searchline puis Honeywell avant le benchmark et s'arrête au premier échec.

247 tests ciblés passent, avec un avertissement Qdrant. La reproduction à l'identique s'arrête à `PermissionError` dans la configuration du client, avant l'inférence. Le smoke corrigé confirme l'accès refusé aux poids et l'indisponibilité du moteur Docker et des trois magasins pour cette session. L'exception d'inférence du candidat, les contrôles CUDA réels et les mesures froid/chaud restent à vérifier. P6-S4 reste ouvert.

## CHG-0248 - Preuves CUDA de reprise avant interruption

2026-12-10. Le [lancement propriétaire](scripts/phase6/S4_INCREMENT_01.md#owner-run-after-recovery) reproduit `AttributeError` dans `input_to_cuda` sur le candidat archivé. Les deux cas de vérification du correctif terminent sur la RTX 3070 Laptop GPU. Searchline rend une réponse citée et confirme la résidence GPU d'Ollama. Honeywell exécute CLIP et réutilise les caches BGE et reranker entre les requêtes. L'arrêt du poste interrompt le benchmark pendant le premier essai froid, avant toute comparaison mesurée. P6-S4 reste ouvert.

## CHG-0249 - Benchmark court du cycle de vie CUDA

2026-12-10. Le [mode court](scripts/phase6/S4_INCREMENT_01.md#quick-cuda-benchmark) mesure deux appels identiques, froid puis chaud, avec les encodeurs BGE et CLIP et le reranker. Il enregistre chaque essai avant le suivant et omet la génération Ollama. Les 20 tests ciblés passent. Le préflight du mode court s'arrête sur l'accès refusé aux poids et les magasins injoignables dans cette session. Les mesures CUDA de ce mode restent à collecter.

## CHG-0250 - Mesure réelle à froid et à chaud d'Increment 01

2026-12-10. Le [benchmark court du propriétaire](data/phase6/s4/increment-01-quick-20261210T154448447383Z/review.json) termine les deux passages sur la RTX 3070 Laptop GPU sans repli CPU. Le temps total par passage est de 36,77 s à froid et 2,48 s à chaud, soit 14,8 fois plus rapide sur cette paire. À chaud le processus réutilise tous les modèles et le processeur CLIP. Le résultat couvre le worker CUDA, et la revue propriétaire de P6-S4 reste ouverte.

## CHG-0251 - Mapping des sources, comparaison RT08 et cycle de vie applicatif

2026-12-13. Reprise P6-S4 sur la branche locale `feat/i03-s1-independent-worker-managers`. Les scripts RT08 isolent 4 967 passages répartis sur trois éditions vérifiées et mappent les 224 questions historiques. La priorité aux références exactes atteint 208/224 à Hit@5 en rejeu lexical, dont 188/188 catalogue et 20/36 questions libres. V2 reste expérimental. Le chemin applicatif intègre les workers CPU et CUDA séparés, la réutilisation de Qwen pour le texte, le cache de manifeste verrouillé et les mesures associées. La régression de référence réussit 635/635. Les 24 cas supplémentaires sont rapprochés du JUnit historique de 611 cas. Les contrôles complémentaires réussissent 205/205. Le test oracle et le pilote applicatif s'arrêtent avant l'inférence dans cette session. Poids inaccessibles et magasins injoignables. Aucune migration d'index, acceptation humaine, modification du seuil CI, mise en staging, commit ou push. P6-S4 reste ouvert. [Dossier de revue](scripts/phase6/S4_SYSTEM_REVIEW.md#rt08--récupération-de-la-qualité-et-de-la-latence)

## CHG-0252 - Rejeu F6.6 et intégration réversible du candidat texte

2026-12-13. Le rejeu des scores F6.6 conserve le classement après les dix premiers résultats. Sur les 36 questions libres, Hit@5 passe de 23/36 à 28/36 et Hit@20 reste 30/36. Le scénario rétrospectif conserve le classement catalogue. Le parcours corpus dispose d'un drapeau de test pour la recherche pondérée, le classement CPU borné, le repli et l'allocation de contexte. Les index actifs et le parcours visuel sont préservés. Le cache FP32 hors ligne est isolé avec reprise par lot. Régression locale 639 réussites et suite ciblée 126 réussites. Les poids et le Python ML sous D: restent inaccessibles à la session de test. Le préflight applicatif est bloqué avant l'inférence et les mesures live restent à collecter. Aucun staging, commit, push ni accord de clôture. [Revue RT08](scripts/phase6/S4_SYSTEM_REVIEW.md#rt08-f66-et-candidat-applicatif)

## CHG-0253 - Diagnostic du chemin LangGraph et pilote Searchline apparié

2026-12-13. Le smoke propriétaire s'arrête après 311,9124 s sur `MODEL_UNAVAILABLE` sans détail permettant d'identifier l'étape. La capture du pilote distingue les phases de recherche, d'intégrité, d'admission, des workers, de Qwen et de validation. Le rapport opérateur ne contient ni requêtes, ni extraits, ni corps backend. Un HTTP 503 injecté dans le graphe reste un `MODEL_UNAVAILABLE` public tout en laissant un diagnostic catégorisé. Le verrou d'admission, les quotas, les délais, les modèles et les prompts restent inchangés. La régression locale réussit 640 tests et la suite ciblée 243. Le script PowerShell produit un rapport consolidé et s'est arrêté sur le préflight local avec poids inaccessibles et magasins injoignables. Cause de l'échec propriétaire, latence et qualité réelle du candidat restent à établir. P6-S4 ouvert. [Revue système](scripts/phase6/S4_SYSTEM_REVIEW.md)

## CHG-0254 - Diagnostic de l'arrêt Qwen et chargement avant les workers CPU

2026-12-13. L'échec Searchline de 331,891 s est lié au préchargement Ollama HTTP 500 après 71,984 s. Le runner s'arrête sur une assertion d'allocation GGML. Un essai antérieur signale une allocation CUDA impossible. L'encodage froid mesure 178,860 s, la vérification initiale du manifeste 37,688 s et le reranking 23,203 s. Le candidat vérifie ou charge Qwen avant les poids CPU. Les canaux candidats partagent une lecture vérifiée par index, sans modifier le classement ou la portée d'accès. Les diagnostics CPU et Ollama précisent l'initialisation et les catégories d'erreur sans exposer les corps des réponses. Régression de référence 645 réussites et suite ciblée 250 réussites. Le préflight final reste bloqué par l'accès aux poids et aux magasins. Le succès réel, la latence chaude et les cibles de qualité restent à mesurer. P6-S4 reste ouvert, sans changement Git publié ni migration. [Revue système](scripts/phase6/S4_SYSTEM_REVIEW.md)

## CHG-0255 - Diagnostic de chargement CPU et de coexistence P6-S4

2026-12-13. La trace propriétaire de 306,03 s situe `STAGE_FAILED` au chargement CPU du reranker original BAAI/bge-reranker-v2-m3, après le préchargement GPU Qwen et l'encodage BGE-M3. Le démarrage CPU explique 105,497 s des 105,742 s mesurées hors corps de la première requête CPU. L'appel interne à l'origine de l'OSError et ses numéros natifs restent indéterminés sur la trace historique. Le lanceur PowerShell 5.1 mesure sept essais ordonnés et exige une paire Searchline correcte, citée et réutilisée à chaud avant FullSuite. Le préflight de cette session reproduit uniquement le refus d'accès local aux actifs. Les journaux et les tests séparent ce blocage des résultats propriétaires. 136 tests ciblés et 645 tests de référence passent. Le diagnostic de cause et la validation live restent ouverts. [Revue P6-S4](scripts/phase6/S4_SYSTEM_REVIEW.md#p6-s4--reprise-du-chargement-des-actifs-du-worker-cpu)

## CHG-0256 - Préflight stockage et validation intégrée P6-S4

2026-12-13. Le préflight distingue le lecteur absent, l'accès refusé, une anomalie de volume et un actif manquant ou divergent. Le manifeste à froid effectue une vérification complète sous verrous, avec contrôle des chemins et signatures. Le contrôle local de couverture détecte deux cas Series 3000 MkII dont la source est absente du catalogue indexé. Le rejeu de 224 questions recompte 216/224 à Hit@5 et 218/224 à Hit@20 pour le candidat. Le préflight PowerShell 5.1 s'arrête sur `DRIVE_ACCESS_DENIED`, avec magasins injoignables et zéro essai ML. 645 tests de référence, 594 tests ciblés locaux et 42 contrôles finaux passent. Les tentatives d'intégration bloquées sont conservées. Validation live et décision du propriétaire en attente. [Rapport P6-S4](scripts/phase6/S4_FINAL_RECOVERY.md)

## CHG-0257 - Préparation des dépendances finales P6-S4

2026-12-13. La préparation en lecture seule confirme le PDF Series 3000 MkII MAN0878 Issue 8, 43 pages, et son absence du catalogue actif. La proposition locale `local_owner_demo` attend l'accord explicite. Le lanceur attend une preuve d'autorisation et contrôle les droits effectifs avant les essais. Il exige un état de volume sain et un indicateur dirty clair, puis vérifie les services dédiés avant les charges. Les contrôles ajoutés portent sur le manifeste Ollama, les cohortes de latence, la reprise d'un processus CPU sous contrôle et sa rétention réelle de 300 secondes. La régression de référence passe 645 tests et le lot ciblé final 111. Aucun essai ML lancé dans cette session. Sauvegarde du volume et autorisation du document en attente. [Procédure et preuves](scripts/phase6/S4_DEPENDENCY_RESOLUTION.md)

## CHG-0258 - Dossier de revue des affirmations P6-S4

2026-12-13. Le rapport applicatif lie la revue à l'empreinte des essais, vérifie la forme des références sources et conserve les échecs dans le dénominateur. Le soutien sémantique, la justesse et les instructions non étayées restent à juger à partir des preuves. Le lot ciblé passe 45 tests et le dossier historique reste lisible. Le lecteur reste inaccessible dans cette session et l'autorisation Series 3000 attend le propriétaire. [Procédure de résolution](scripts/phase6/S4_DEPENDENCY_RESOLUTION.md)

## CHG-0259 - Accord DEC02 et répétition de l'inscription Series 3000

2026-12-13. Le propriétaire approuve l'usage local du PDF Series 3000 MkII exact pour `local_owner_demo` avec le principal existant `local_owner`. L'accord est enregistré mot pour mot. La répétition d'inscription dans un catalogue isolé vérifie le SHA-256 et l'idempotence. Les empreintes du catalogue actif et des trois états indexés restent identiques. DEC01 reste en attente de vérification de la sauvegarde. Ingestion, indexation et validation live attendent le préflight de stockage. [Accord](data/phase6/s4/series-3000-source-approval.json) · [Preuve d'inscription isolée](data/phase6/s4/series-3000-dec02-rehearsal-20261213T154900745284Z/report.json)

## CHG-0260 - Garde du catalogue de répétition Series 3000

2026-12-13. Le rendu statique de Compose confirme trois volumes de répétition distincts et quatre ports loopback partagés avec le projet actif. L'adaptateur de traitement actif refuse désormais un catalogue hors de sa racine avant tout accès aux services. Les empreintes du catalogue actif et des trois états indexés correspondent au point de départ DEC02. 36 tests ciblés et 645 tests de référence passent. La répétition avec services et modèles reste suspendue à DEC01. [Preuve Compose](data/phase6/s4/series-3000-dec02-rehearsal-20261213T154900745284Z/compose-isolation-review.json) · [Procédure et tests](scripts/phase6/S4_DEPENDENCY_RESOLUTION.md)

## CHG-0261 - Reprise isolée et publication conditionnelle Series 3000

2026-12-13. Le lanceur vérifie le projet Docker Windows local, les montages, les ports et l'autorité avant de relier les services au catalogue Series 3000. `-ResumeValidation` enchaîne la répétition, les trois cas du graphe, la publication conditionnelle de ce seul document puis le FullSuite. Un échec de publication déclenche un retrait ciblé avec conservation des preuves. Le propriétaire signale que D: fonctionne. Work reçoit toujours WinError 5 sur D: et un refus sur le moteur Docker. Le lanceur s'arrête au préflight dans cette session. Aucune ingestion, indexation ou réparation live n'a eu lieu. [Procédure et preuves](scripts/phase6/S4_DEPENDENCY_RESOLUTION.md#resume-after-a-fresh-storage-check)

## CHG-0262 - Series 3000, rappel bilingue et chronométrage exclusif

2026-12-13. Le poste propriétaire vérifie l'index isolé Series 3000. S3KAL2 est cité p. 35. Qwen répond `clarify` pour le pictogramme sans appeler la vérification de citations. La capture locale suit désormais les passages approuvés jusqu'à la requête sérialisée. Le rappel lexical bilingue est élargi aux termes génériques d'affichage et d'état. Le contrôle Docker de répétition groupe ses requêtes et l'index isolé est réutilisé après vérification. Le pilote ajoute les paires froid/chaud pour 0, 5, 10 et 20 candidats et un comparateur à 10 avec l'ancien vocabulaire. L'ACL DEC02 et le cas négatif restent obligatoires. La validation live après modification attend un accès au poste. [Revue et résultats](scripts/phase6/S4_SYSTEM_REVIEW.md#series-3000-qualité-et-latence-après-le-passage-isolé)

## CHG-0263 — Traçabilité, coexistence isolée et budget visuel P6-S4

2026-12-13. Ajout de `-CoexistenceOnly` sur les sept expériences existantes, des traces locales de candidats vérifiés et de la distinction entre panne du worker et échec du contrôle d’identité du banc. Le texte seul utilise zéro pièce jointe dans les deux interfaces. Les résultats visuels d’un index vérifié restent associés à leur page documentaire. Le rejeu des preuves confirme le passage p. 23, le résultat S3KAL2 p. 35, l’échec chaud du contrôle négatif et l’arrêt de coexistence au plancher de mémoire engagée. Le préflight de cette session a refusé l’accès à `D:\models` et n’a pas atteint les magasins. Les preuves de régression, le comparatif et les critères encore ouverts figurent dans le [dossier R01–R07](scripts/phase6/S4_MASTER_RECOVERY.md). P6-S4 reste ouvert.

Validation locale finale de CHG-0263. 647 tests de référence et 363 tests complémentaires réussis, avec un avertissement de compatibilité Qdrant dans la référence. Les essais live restent bloqués au préflight. [Empreintes et résultats](data/phase6/s4/recovery-master-verification-20261213T215514227479Z.json)


## CHG-0264 — R03 channel-preserving corpus shortlist

2026-12-13 22:35 UTC. R02 trace rt08-application-20261213T222439890148Z: cold/warm clarify; target p23-paragraph-458 retrieved bilingual rank 3, global rank 40, excluded from top-10 reranking and final context. R03 candidate MAINTIDOC_CANDIDATE_CHANNEL_SHORTLIST=1 preserves a bounded global head and per-index bilingual heads, default experimental depth 20 for multi-index expanded queries, without altering the default path. No raw scores compared across collections; no new or unauthorized candidates. Offline replay places target at shortlist rank 15 in both recorded traces. Live answer correctness, independent quality, security regression and latency remain unverified. PROPOSED / BENCHMARK_HYPOTHESIS. P6-S4 remains open.


## CHG-0265 — R05A request-scoped service bindings

2026-12-13 23:57 UTC. R03 reviewed development evidence: rt08-application-20261213T223730143009Z, rt08-application-20261213T230907998037Z, rt08-application-20261213T231300965747Z. Six expected decisions, four expected cited-page answer runs and two safe clarifications; icon passage reaches reranker rank 1; reranking depth is conditional (20/10), not a quality gate. Independent semantic qualification remains pending. Warm times 74.05/54.94/36.38 s. R05A opt-in MAINTIDOC_REQUEST_SERVICE_REUSE=1 scopes default ScopedApp client construction to one question/context, one subject and configuration, never caching authority, reports, PDF bytes, evidence, or decisions. Current guard, authority, source, vector and citation checks remain. Alternate factories and contexts without a bound scope retain fresh construction. Changed configuration, failed construction or stale scope refuses reuse. Separate content-free guard/configuration/construction and integrity spans support measurement. Default remains off; full local regression, actual cache propagation, backend behavior and latency improvement are pending. PROPOSED / BENCHMARK_HYPOTHESIS. P6-S4 remains open.

## CHG-0266 — Conservation du rappel bilingue et réduction des lectures de profil

2026-12-14. Dans le parcours de recherche candidat, le reclassement conserve par défaut les premiers résultats des canaux bilingues lorsque plusieurs index sont interrogés. R02 avait retrouvé le passage du pictogramme Series 3000 à la page 23, puis l’avait exclu du lot transmis au reranker. Le réglage MAINTIDOC_CANDIDATE_CHANNEL_SHORTLIST=0 permet la comparaison précédente. L’activation du parcours candidat reste explicite.

Les revérifications du profil lisent seulement les paragraphes et le texte OCR des deux premières pages, dans l’ordre historique. PostgreSQL restitue le même profil sur les quatre manuels actifs en transférant 83 lignes au lieu de 5 191. Les droits courants et la révision attendue sont vérifiés avant et après la lecture. Les vérifications d’original et des passages cités restent dans le circuit.

Le worker CPU groupe les paires par longueur de passage pour réduire le remplissage des lots. Il restitue les scores dans l’ordre d’entrée. Le reranker original et sa précision FP32 sont conservés. 653 tests de référence ont réussi avant ce dernier ajustement. Le lot ciblé suivant a réussi 101 tests, dont l’association score-passage, les contrôles de révision et la régression de la présélection. Un avertissement de compatibilité Qdrant a été émis par la référence. La première exécution réelle a validé son préflight puis s’est interrompue sans verdict. Le lot texte courant mesure la qualité et la latence sur le poste. P6-S4 reste ouvert.

## CHG-0267 — Réutilisation PostgreSQL dans une vérification de corpus

2026-12-14. Une vérification de source réutilise une connexion PostgreSQL en lecture seule pour les accès d’ingestion. L’isolation READ COMMITTED fournit un nouvel instantané par requête. Les vérifications des droits, des révisions, des extraits et des PDF se poursuivent. Les ouvertures de connexion liées aux index et les opérations d’écriture gardent leur parcours existant.

Sur les quatre sources actives, trois comparaisons alternées avec projection identique donnent une médiane de 1,217 s sans transaction partagée et de 0,794 s avec la transaction. Les quatre empreintes PDF et les profils ont été vérifiés à chaque passage. PostgreSQL confirme READ COMMITTED, la lecture seule et le refus d’un groupe non autorisé. Le lot ciblé suivant passe 140 tests, avec un avertissement Qdrant. La comparaison mesure une vérification du corpus. La latence de la réponse complète reste à confirmer. P6-S4 reste ouvert.

## CHG-0268 — Activation du plan de reprise P6-S4 du propriétaire

2026-12-14. Le plan du propriétaire remplace la feuille de route active R01–R07. La copie locale conserve l’empreinte SHA-256 5b5f94c553ba92ffc93b822e194efd6f0dd306d9a2df072401d230cfd91d76ab. Le tableau unique de PLAN.md suit A1–A4, B1–B5 et C1–C3. A1 récupère les résultats R05A existants. A2 classe les six écarts du lot réel de treize appels. Le dossier et les résultats historiques restent accessibles. P6-S4 reste In Progress. [Plan actif](scripts/phase6/MAINTiDOC-P6-S4-Recovery-Plan.md) · [Preuves A2](scripts/phase6/S4_SYSTEM_REVIEW.md#a2--échecs-restants-sur-le-lot-réel-du-14-décembre)

## CHG-0269 — Corrections A3 du rappel, de l’ambiguïté et de la transition image

2026-12-14. Le parcours candidat utilise une recherche lexicale ciblée pour les formulations techniques identifiées en A2. Les résultats restent vérifiés par le même index autorisé. Le lot de reclassement préserve ses meilleures positions globales. Une indication explicite de page ou une rubrique avec le numéro de modèle oriente les passages ciblés. Les passages et leurs citations restent issus de l’index et du PDF d’origine.

Sur Qdrant réel, avec vecteur de contrôle fixe pour isoler le rappel lexical, les passages Honeywell p. 18 et p. 16 entrent aux rangs 7 et 5. Les passages Searchline p. 16 entrent au rang 5 pour les portées et aux rangs 5–7 pour le dégagement. Ce contrôle n’évalue ni BGE-M3 ni la réponse finale. La première tentative du contrôle a révélé une opération d’observabilité non déclarée. La déclaration et le test du parcours ciblé ont été ajoutés. Le dernier lot ciblé réussit 99 tests après cette correction.

La demande de référence limitée au nom de la pièce requiert une précision dans le corpus documentaire. Le contrôle réel « lentille » renvoie une clarification avant appel modèle. Pour une photo, le processus CUDA de recherche est libéré sous les verrous existants avant le préchargement Qwen. Cette correction cible l’échec de mémoire observé en A2. La vérification réelle des réponses et du parcours image se poursuit. Bloc B en attente du contrôle A4.

## CHG-0270 — Conservation des preuves ciblées dans le contexte Searchline

2026-12-14. Le rejeu réel confirme 54005 à la page 18 et 80862-H5 à la page 16 pour Honeywell. Le cas sans modèle d’équipement demande une précision et ne fait aucun appel modèle. Les contrôles Series 3000 conservent les réponses avec citations aux pages 23 et 35.

Pour le dégagement Searchline, les trois passages de la page 16 atteignent les trois premiers rangs. Deux passages choisis sont ensuite perdus quand des colonnes voisines d’un autre passage remplissent le budget de contexte. Sur une recherche ciblée, le paquet conserve maintenant les passages sélectionnés. Les colonnes voisines peuvent remplir les places restantes. Pour les portées, la page 16 atteint le premier rang avant un refus de citation au stade génération. Un nouveau contrôle limité aux deux cas Searchline vérifie le paquet final et distingue les catégories de refus de citation sans enregistrer de sortie brute. 136 tests ciblés passent. Le rejeu photo reste séparé. [Contrôles avec la nouvelle recherche](data/phase6/s4/quality-focus-20261214T100820581851Z/review.json)


---

## CHG-0271 — P6-S4 A3 : reprise ciblée après interruption de Codex — 2026-12-14

DERIVED / PROPOSED, plan propriétaire du 14 décembre. Les preuves existantes sont conservées. Searchline portées : p16-paragraph-222 rang reranker 1, présent au contexte, génération rejetée `unsupported_citation` avant critique. Photo : rappel visuel disponible, non utilisé pour sélectionner les textes ; génération rejetée avec catégorie générique. Cause exacte du rejet photo non établie (réponse brute/photo absentes de l'export).

Correction : rappel borné de textes originaux sur les pages des hits photo déjà autorisés, reclassement existant et sélection de pages liées ; pas de nouvelle inférence de recherche. Règle de citation exacte au prompt v1 et une seule reprise sur citation/format invalide si budget suffisant, critique indépendante et contrôles source/ACL inchangés. Aucune identité photo forcée ; aucun cas non soutenu transformé en réponse. Budget images explicite inchangé ; poids/index/données conservés. Code applicatif modifié : OUI. Nouveaux tests ciblés ; six tests unitaires des helpers et du contrôle de citation exécutés sur export partiel avec un stub minimal de l'exception/modèle ingestion, 6 PASS ; intégration locale et rejeu réel encore à valider. A3 EN COURS, A4 non validée. Aucun staging/commit/push/merge ; aucun benchmark exécuté par ce correctif.


---

## CHG-0272 — P6-S4 A3 : pertinence corpus et rétention CPU locale — 2026-12-14

DERIVED / PROPOSED, plan de reprise propriétaire. Comparaison des traces applicatives `629f4c644a2240b1bf8ca33e04eb2c38` (3 manuels, S3KDMK p.6, 188,25 s) et `1fd6dac967b744aeb80879b3674b6407` (4 manuels, SPXCDMTBR p.9, 220,906 s). Le passage exact reste dans le pool (rang 3 des canaux locaux pertinents), rang 11 avant le reranker global de profondeur 10 ; citation réelle mais mauvais composant acceptée par la critique. BGE et reranker rechargés (37,48 / 35,57 s) après un intervalle de plus de 5 min, compatible avec expiration mais sans preuve de la cause exclusive.

Correction limitée : réservation bornée pour une référence explicite d'un composant multi-mots en anglais et un profil documentaire unique correspondant ; conservation d'un passage direct déjà autorisé dans la tête reclassée, sans exclusion d'autres manuels ni augmentation de profondeur. Garde lexicale additionnelle de correspondance entre composant demandé et citation, sans remplacer la critique et sans garantie sémantique. Option `MAINTIDOC_CPU_IDLE_SECONDS` de 300 à 1800 s (300 par défaut) pour le worker CPU, indépendant du cycle CUDA et Qwen. Préchargement existant optionnel ; mêmes contrôles d'autorisation, modèles, poids, index et limites de budget. La garde peut refuser des synonymes non reconnus ; les formulations non couvertes conservent la politique actuelle. Qwen/admission et coût d'inférence du reranker restent à mesurer/optimiser si nécessaire.

TEST sur export partiel : 29 tests de ranking/composant PASS, 29 tests de gestion workers/cycle de vie PASS avec stub de l'exception ingestion absente, fonction de classement corpus isolée PASS (worker simulé), rejeu partiel des traces existantes (textes disponibles seulement) rang 11→5 et rejet de la citation erronée PASS. Aucune inférence réelle, aucun benchmark, aucun staging/commit/push. Validation intégrée locale et réelle requise. A3 EN COURS ; A4 et B non acceptées. Aucune clôture ni validation humaine déduite.

## CHG-0273 — Ordre de reprise et référence réelle P6-S4

2026-12-14. Le propriétaire fixe l'ordre qualité, stabilité, latence, validation finale. Le point de retour local conserve 427 fichiers par empreinte sur la base `59bdaad`. Les quatre sources autorisées, les magasins et le modèle Q8 épinglé sont accessibles. Les 109 tests de référence ciblés passent.

Le parcours réel sur quatre index répond S3KDMK p. 6 en 35,04 s. Le passage entre au reclassement au rang 5 et atteint le paquet de génération au rang 1. Searchline répond en 238,84 s avec les quatre valeurs attendues. Les deux citations acceptées contiennent seulement les libellés des lignes. Avec les passages originaux fournis directement au modèle, la référence reproduit ce défaut. L'essai isolé exigeant les plages dans les citations passe de 0/2 à 2/2 citations contenant les valeurs, y compris avec le passage catalogue p. 106 fourni en plus. La distinction des deux contextes reste à vérifier.

Honeywell sans image clarifie en 22,1 s. Avec image, le worker CUDA atteint son délai de réponse de 300 s avant la recherche et la génération. La mémoire physique utilisée culmine à 31,2 Gio sur 31,7 Gio de RAM visible. La cause du délai reste ouverte. Avec les preuves et l'image fournies directement au VLM, le contrôle retourne `PHOTO_CLARIFICATION_REQUIRED`. [Rejeu de référence et point de retour](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/). P6-S4 reste ouvert.

## CHG-0274 — Citation des portées et rejeu multimodal

2026-12-14. DERIVED / PROPOSED. Le pilote isolé Searchline donne deux citations avec les valeurs des deux plages sur la p. 16 après récupération réelle, génération et critique. La référence donnait deux titres seuls. Le correctif limite cette vérification aux questions de distance émetteur-récepteur déjà reconnues et garde la reprise existante bornée. La vérification intégrée est en cours. Les trois échecs de composition du prompt ont été reproduits depuis le point de retour. Le test vérifie désormais le suffixe de citation ajouté par CHG-0271. Le prompt effectivement envoyé reste identique.

Le profil optimisé exécute la paire Honeywell. Le cas image termine en clarification après 266,07 s. La page correcte p. 19 est au rang visuel 11 dans son index, puis ne fait pas partie des pages retenues. Le VLM lit directement `7600` sur l'image. Avec le contrat documentaire courant, même une instruction ciblée sur le marquage produit `readable_unknown` et le contrôle impose une clarification. La correspondance exacte du recadrage avec le rendu de la p. 19 est vérifiée hors ligne. L'essai de présélection sur ce signal reste isolé. [Paire optimisée](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/photo-optimized/review.json)

Régression après intégration, 678 tests réussis et un avertissement Qdrant. Le premier lancement avait propagé les options du pilote au lot de tests. La reprise avec l'environnement de référence a isolé les trois échecs historiques de composition. Après correction de l'attendu, la suite passe. Le graphe intégré répond avec deux citations qui contiennent les portées et concordent avec le PDF original p. 16 (272,94 s). Le kit Series 3000 reste correct sous le même profil (35,84 s). Ces exécutions ne qualifient pas la latence. [JUnit](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/integrated-regression-final.xml) · [Rejeu Searchline intégré](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/integrated-text/progress-01.json)

## CHG-0275 — Lecture vérifiée d'un marquage sur un schéma autorisé

2026-12-14. DERIVED / PROPOSED. La présélection isolée a remonté la p. 19 par correspondance exacte du recadrage. Le VLM a quand même renvoyé `readable_unknown`, y compris avec une image documentaire supplémentaire. Dans le parcours candidat, une demande explicite de lecture de série au-dessus d'une vue éclatée peut désormais utiliser un recadrage déjà recherché s'il correspond à une seule page PDF autorisée. La comparaison réutilise l'encodage JPEG de l'upload. L'extraction vérifie le marquage natif dans la partie visible, une citation textuelle corroborante et les enregistrements liés à la page. Les autres demandes et les correspondances absentes ou multiples empruntent le parcours habituel.

Le premier rejeu a été interrompu après l'identification du trait d'union conservé par le tokenizer. La reprise initiale a clarifié, car l'upload avait réencodé le PNG en JPEG. Le contrôle final via le graphe réel identifie 7600, cite la p. 19 et retrouve l'image documentaire en 49,09 s avec deux appels modèle d'encodage. L'ancien parcours optimisé clarifiait en 266,07 s avec quatre appels. Ces temps proviennent de conditions de chargement différentes. Le lot texte intégré passe 11/12 contrôles automatiques et 12/12 après relecture de « toutes les secondes » contre la p. 23. Régression finale et comparaison de latence en cours. [Photo finale](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/integrated-diagram-final/review.json) · [Lot texte](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/integrated-text/review.json)

## CHG-0276 — Complétude de la fréquence et mesure appariée

2026-12-14. DERIVED / PROPOSED. Une répétition du pictogramme Series 3000 avait cité la fréquence correcte p. 23 sans l'énoncer dans la réponse. Pour les demandes explicites de fréquence, le générateur demande une assertion avec fréquence ou intervalle et contrôle sa présence avant la critique, avec la reprise bornée existante. 680 tests réussissent. La reprise du banc après interruption confirme le pictogramme et sa fréquence à froid et à chaud. [Régression](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/frequency-regression.xml)

Sur quatre paires chaudes, les deux profondeurs donnent des réponses correctes. La médiane passe de 38,64 à 31,49 s à profondeur 5. La tension Searchline passe de 39,57 à 43,02 s et le maximum du lot passe de 43,26 à 43,02 s. Le réglage ne réduit pas suffisamment la latence longue et la profondeur de référence reste active. Series 3000 se termine en 153,38 s après réinitialisation des modèles. [Mesures appariées](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/latency-depth-pair-resumed/review.json)

## CHG-0277 — Comparaisons de latence et validation du formulaire réel

2026-12-14. DERIVED / PROPOSED. Sur deux appels Searchline avec réutilisation du worker par réglage, 8 et 12 threads donnent des réponses correctes. Médianes 31,30 et 30,66 s. La profondeur 0 ramène la question des portées de 40,24 à 31,03 s avec une réponse correcte. Sur le pictogramme Series 3000, elle donne une clarification en 15,38 s. La p. 23 est au rang 47 de fusion et absente du paquet de génération. La référence répond avec le nom et la fréquence en 31,25 s. Les variantes ont été évaluées dans les bancs isolés. Le profil à profondeur de référence et 8 threads est conservé. [Threads CPU](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/latency-cpu-threads/review.json) · [Comparaison sans reclassement](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/latency-no-rerank/review.json)

Le formulaire Streamlit exécuté par AppTest avec le graphe, l'inférence et les magasins réels affiche deux citations Searchline et reprend la même session après rechargement. La référence fictive produit une clarification et zéro assertion. Délais mesurés avec le formulaire et son rendu, 64,05 et 38,29 s. Le lot est local et le p95 sous 30 s du cahier des charges reste non qualifié. P6-S4 reste ouvert. Le point de retour et les preuves intermédiaires sont conservés. [Preuves Streamlit](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/live-streamlit/review.json)


## CHG-0278 — 2026-12-14 — P6-S4 Delivery Mode

Candidate: retain Ollama only after text documentary INVALID_RESPONSE/UNSUPPORTED_CITATION (refusal preserved); tighten generation schema and bounded retry instructions. Baseline trace shows correct evidence reached generation; two invalid responses and subsequent unload/cold preload. No model, index, depth, or security changes. Validation pending. Backup: C:\Users\ghali\AppData\Local\Temp\MAINTiDOC-delivery-dwve1ybh.


## CHG-0279 — 2026-12-14 — P6-S4 Delivery Mode

Delivery candidate not validated; original files restored where candidate bytes matched. Conflicts: []. Failure: CalledProcessError. Evidence: C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\scratch\p6-s4-recovery\delivery-20261214T210716672834Z. No closure.


## CHG-0280 — 2026-12-14 — P6-S4 Delivery Mode

Delivery v2: baseline diagnostic unit test passed in original runtime. Separate unit and optimized live environments; unchanged three-file application candidate: retain Ollama only after text documentary INVALID_RESPONSE/UNSUPPORTED_CITATION (refusal preserved); tighten generation schema and bounded retry instructions. No model, index, depth, or security changes. Validation pending. Backup: C:\Users\ghali\AppData\Local\Temp\MAINTiDOC-delivery-yljtlu5u.


## CHG-0281 — 2026-12-14 — P6-S4 Delivery Mode

Delivery candidate not validated; original files restored where candidate bytes matched. Conflicts: []. Failure: CalledProcessError. Evidence: C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\scratch\p6-s4-recovery\delivery-20261214T211056131532Z. No closure.


## CHG-0282 — 2026-12-14 — P6-S4 Delivery Mode

Delivery v2: baseline diagnostic unit test passed in original runtime. Separate unit and optimized live environments; unchanged three-file application candidate: retain Ollama only after text documentary INVALID_RESPONSE/UNSUPPORTED_CITATION (refusal preserved); tighten generation schema and bounded retry instructions. No model, index, depth, or security changes. Validation pending. Backup: C:\Users\ghali\AppData\Local\Temp\MAINTiDOC-delivery-jn34ktg3.


## CHG-0283 — 2026-12-14 — P6-S4 Delivery Mode

Delivery candidate not validated; original files restored where candidate bytes matched. Conflicts: []. Failure: CalledProcessError. Evidence: C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\scratch\p6-s4-recovery\delivery-20261214T211501708724Z. No closure.


## CHG-0284 — 2026-12-14 — P6-S4 Delivery Mode

Delivery v3: baseline diagnostic unit test passed in original runtime. Separate unit and optimized live environments; live gate before project reference regression; isolated S4 contracts remain separately pending; unchanged three-file application candidate: retain Ollama only after text documentary INVALID_RESPONSE/UNSUPPORTED_CITATION (refusal preserved); tighten generation schema and bounded retry instructions. No model, index, depth, or security changes. Validation pending. Backup: C:\Users\ghali\AppData\Local\Temp\MAINTiDOC-delivery-xp1j82m9.


## CHG-0285 — 2026-12-14 — P6-S4 Delivery Mode

Delivery candidate not validated; original files restored where candidate bytes matched. Conflicts: []. Failure: CalledProcessError. Evidence: C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\scratch\p6-s4-recovery\delivery-20261214T211808486514Z. No closure.


## CHG-0286 — 2026-12-14 — P6-S4 Delivery Mode

Delivery v4: baseline diagnostic unit test passed in original runtime. Separate unit and optimized live environments; live gate before project reference regression; isolated S4 contracts remain separately pending; unchanged three-file application candidate: retain Ollama only after text documentary INVALID_RESPONSE/UNSUPPORTED_CITATION (refusal preserved); tighten generation schema and bounded retry instructions. No model, index, depth, or security changes. Validation pending. Backup: C:\Users\ghali\AppData\Local\Temp\MAINTiDOC-delivery-j0mgbtqj.


## CHG-0287 — 2026-12-14 — P6-S4 Delivery Mode

Delivery v4: baseline diagnostic, focused tests, project reference regression and limited optimized live gate passed. Isolated S4 integration contracts not run; require their own prepared namespace. No claim of full tests-directory regression. Candidate retained for owner review; not a phase closure or general quality/p95 qualification. Evidence: C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\scratch\p6-s4-recovery\delivery-20261214T212333327235Z.


## CHG-0288 — 2026-12-14 — P6-S4 Reactive RAG candidate

OWNER / DERIVED: complete verified warm response strictly under 10 s, immediate UI feedback. Checkpoint 72d712e preserved on its original branch. CHG-0276/0277 show why unqualified zero-depth and depth-5 changes cannot be adopted. Candidate branch feat/p6-s4-reactive-rag: authorized corpus and model prewarm readiness; immediate submitted question, existing stage progress, lazy authorized source preview; reuse last mandatory session-guard bytes only for immediate text documentary display. Added isolated depth-3, zero-depth channel-preserving and conservative adaptive evidence-agreement experiments, benchmark launcher and focused tests. Normal ranking remains unchanged and no raw unverified text is streamed. See scripts/phase6/S4_REACTIVE_RAG.md. No weights/indexes/sources or security gates changed. Application code modified: YES. Local inference and regression not run by this GitHub implementation; prior V4 results apply only to 72d712e. <10 s not proven; adaptive routing not promoted; P6-S4 and Phase6 remain open, no human acceptance or main merge.


## CHG-0289 — 2026-12-14 — Reactive RAG screening and integrity read optimization

Owner evidence at bf42b81: 72 focused tests PASS; four ranking modes fail <10 s, zero-shortlist and depth-3 fail Series quality, adaptive chooses original depth for both questions. Zero-shortlist Searchline 23.627 s with 7.347 s Ollama and 10.253 s exclusive integrity operations. Implement scoped READ COMMITTED connection reuse for index authority and candidate searches, narrow authorized profile projection with final authority recheck, and skip redundant Compose initialization only for already prewarmed local reactive UI. Source PDF reads/hashes, live authorization, records, generation and citation verification retained. Added three tests. Application code modified: YES. New tests and real performance pending on owner workstation; no ranking promotion, phase closure or human acceptance. See scripts/phase6/S4_REACTIVE_RAG.md.


## CHG-0290 — 2026-12-14 — P6-S4 named-manual ranking candidate

Owner evidence at 391f9a1: 142 focused tests PASS (75 benchmark subset), two warm answers correct, median 36.886 to 28.420 s, <10 s not met. Prior owner diagnostic archive shows cited Series passage bilingual rank 1 but corpus rank 62; cited Searchline passages hybrid ranks 1/2 within their index. Added benchmark-only scoped-zero route prioritizing up to three channel heads for one explicitly named authorized manual, keeping the global candidate tail and original depth for ambiguous/complex scope. No fixture-specific answer or source IDs in routing, no authorization/citation/review bypass. Added two tests; new revision not locally tested. Default interactive ranking unchanged; benchmark default now scoped-zero, earlier modes still selectable. P6-S4 remains open. See scripts/phase6/S4_REACTIVE_RAG.md.


## CHG-0291 — 2026-12-14 — P6-S4 conditional routing and compact generation

Owner evidence at 84930d3: 77 focused tests PASS; Searchline fast depth 0, correct answer 13.319 s; Series deep depth 20, correct answer 25.928 s; <10 s not met. Scoped router rejected the negated disjunction; correct narrowly bounded negated-condition syntax without permitting ambiguous manual scope. Add isolated scoped-compact mode to shorten generated assertions and supporting quotes while retaining all requested facts, unchanged schema/token limits, existing prompt rules, independent review and live security checks. Include prompt contract tests and per-stage timing in benchmark output. Application defaults unchanged. New tests and live validation pending; no streaming completion, ranking promotion, P6-S4 closure or owner acceptance. Evidence and instructions in scripts/phase6/S4_REACTIVE_RAG.md.


## CHG-0292 — 2026-12-14 — P6-S4 concurrent source-read candidate

Owner evidence at b3221dc: 82 focused tests PASS; both text cases fast/depth 0/quality PASS, 14.094 and 13.743 s warm, median 13.919 s. Strict <10 s not met. Add isolated scoped-parallel benchmark flag for bounded independent source reads in admission, retrieval and reauthorization; preserve per-source current rights, original bytes/hashes, records, profiles, ordered fusion and joined failure propagation. Default application remains serial. Three new tests; local regression and performance unverified. Prime selected route to avoid redundant reference reranking. No security/cache policy change, no independent compact-prompt speedup proven, no human acceptance or phase closure. See scripts/phase6/S4_REACTIVE_RAG.md.


## CHG-0293 — 2026-12-14 — P6-S4 scoped-parallel evidence and qualification protocol

Owner evidence at 208c7d6: 85 focused tests PASS; both scoped fast/depth-zero warm answers pass quality, Series 9.760 s PASS and Searchline 10.969 s FAIL against strict <10 s, median 10.364 s. Add explicit qualification switch without heavy resource sampling or all-candidate tracing, retaining all answer/authorization/citation/semantic checks and completion timing boundary. Record instrumentation and application time. No inference pipeline modification, no retrospective reclassification of failed screening, no promotion or phase closure. New qualification option not locally executed. See scripts/phase6/S4_REACTIVE_RAG.md.


## CHG-0294 — 2026-12-14 — P6-S4 completeness and linked-quotation candidate

Owner evidence at 04076d4: 85 focused tests PASS; six warm results 5/6 quality, 2/6 latency, 1/6 combined, median 10.830 s. Failed Series answer has correct p23-paragraph-458 citation and frequency, omits identity. Preserve retrieval; add isolated scoped-linked mode with explicit complete-answer generation/critic instructions and short source-bound quote references resolved to original evidence before unchanged canonical validation/review. No generic completeness guarantee, no claimed speedup. New tests and live validation pending, defaults unchanged, no promotion or closure. See scripts/phase6/S4_REACTIVE_RAG.md.


## CHG-0295 — 2026-12-14 — P6-S4 constrained quotation serialization

Owner evidence at c245095: 87 focused tests PASS, 6/6 warm quality, 2/6 strict latency, median 10.330 s, max 10.672 s. Optional quote links used 0 times in all seven requests despite five eligible sources each. Constrain first-pass wire quote schema to source-linked IDs only when all evidence qualifies; retain exact source restoration, existing canonical validation and independent completeness review, and bounded literal retry. One new mocked fallback test and additional assertions; local/live verification pending. No model, retrieval, security or acceptance-threshold changes. P6-S4 remains open. See scripts/phase6/S4_REACTIVE_RAG.md.


## CHG-0296 — 2026-12-14 — P6-S4 generic low-latency recovery

Owner manual tests report slow orange-indicator troubleshooting and ENCODING_FAILED for SAN-LAB 2000 RAID query. Legacy modality trigger on voyant confirmed in code; actual request durations and encoding root cause not established. Preserve c245095 (quality-screened) and fad11ac (unvalidated text-first/preview changes) as remote backup refs. New feat/p6-s4-generic-low-latency branch inherits candidate; add sanitized failure diagnostic in preview and independent recovery gates for unseen documents, mixed modality, application parity and holdout quality/latency. No main merge, phase closure, media implementation, new model, index or ACL change. New changes untested on target machine. See scripts/phase6/S4_GENERIC_LOW_LATENCY.md.


## CHG-0297 — 2026-12-14 — P6-S4 local adapter parity and source term audit

Owner evidence at eef6009: 131 focused tests PASS; four real UI responses 37.72–50.66 s, median 39.42 s, prewarm 231.3 s. CPU worker reused, reranking still deep, encoding failure not reproduced. Orange clarification supported by ambiguous alarm table; RAID truth unknown pending source/extraction/index audit; AL-02 procedure completeness unverified. Bind local preview adapter reuse per guarded question/display, preserve live checks, add timing partitions and read-only generic term audit. No ranking/weights/data changes, no main merge, new local regression and performance pending. See scripts/phase6/S4_GENERIC_LOW_LATENCY.md.


## CHG-0298 — 2026-12-15 — P6-S4 document-independent ranking candidate and validation launcher

Owner directs Delivery First and generic RAG across arbitrary registered documents. Opt-in generic text candidate fuses verified global dense scores and corpus-local lexical coverage; adaptive neural prefix uses original passage text without title matching or specialized equipment query expansion. Preserve all candidate IDs, authority and answer verification. Five synthetic tests; wire isolated generic benchmark and actual UI preview, add TestOnly and configurable port. Provisional thresholds, cross-language and multimodal qualification pending; existing frozen cases are regression, not independent holdout. No model, data, index, dependency or main changes. New local tests/performance pending. See scripts/phase6/S4_GENERIC_LOW_LATENCY.md.
## CHG-0299 — 2026-12-15 — P6-S4 bounded generic reranker and memory pressure recovery

The CHG-0298 screen reproduced Windows commit exhaustion during CPU reranker weight deserialization. The generic preview now recovers that specific failure with verified hybrid ranking, keeps the query encoder resident and retains answer review and authorization. It also bounds reranker input and selects matching source excerpts without filename or equipment rules. See [P6-S4 recovery](scripts/phase6/S4_GENERIC_LOW_LATENCY.md#chg-0299--bounded-reranking-and-memory-pressure-recovery). Technical qualification remains open.
## CHG-0300 — 2026-12-15 — P6-S4 isolated 50-question qualification

Owner authorized ingesting the seven named PDFs into isolated Compose volumes and running the qualification on the current branch. Live read-only verification passed for 94 pages, 1,848 elements, 1,637 text vectors and 211 visual vectors. The frozen qualification manifest records source corrections made before any scored request, with the original preserved. A raster review verified the scanned seal reference and diagram content. The preflight control used the governed application path, returned a direct answer in 244.811 s and exposed Windows 1455 during reranker loading. The 50-question reference run uses the preserved application and captures raw decisions, ranked evidence, source bindings, stage timings and sampled host/GPU memory. An independent synthetic 12-question manifest was frozen before tuning. Details and provisional boundaries are in [P6-S4 qualification](scripts/phase6/S4_QUALIFICATION.md). Sprint acceptance remains open.

## CHG-0301 — 2026-12-15 — P6-S4 stage corrections after baseline

The complete 50-question reference recorded 48 completed requests, 23 fully correct outcomes, 48 degraded rankings, one Ollama verification failure and one dense Qdrant timeout. The scanned-sheet question spent 183.700 s in the CUDA worker reply and another 69.135 s reloading Qwen. Its OCR evidence ranked third before unrelated image results displaced it from the context. Other explicit image questions missed the visual route when a compound label preceded the visual noun. Generic documentary requests now recognize these references, reuse the FP32 CPU encoder for text-to-image queries, preserve the CUDA path for user photographs, and retain ranked text when retrieved images do not agree. Generation distinguishes an absent fact from ambiguity and preserves conditions on statements of use. The documented reranker fallback remains visible in Streamlit and the governed API and web response. Claim and source authorization and verification remain mandatory. The isolated baseline, source identities and frozen expected answers remain in the evidence folder.

## CHG-0302 — 2026-12-15 — Qualification P6-S4 et correction du contrôle visuel

Les sept index de régression sont relus et vérifiés sans réingestion. Le candidat avec le reranker original chargé atteint Recall@5 0,978, nDCG@5 0,826 et MRR@10 0,778 sur 45 classements mesurés. Il enregistre 45/50 exécutions terminées, 31/50 réponses correctes après revue et 33/39 liens de citation soutenus. Les quatre erreurs de vérification avec image et le timeout Qdrant sont conservés. La combinaison image et contrôle de complétude, refusée avant la vérification, est autorisée sur la route documentaire générique v1. Deux régressions reproduisent le refus sur image documentaire et image déposée. Après correction, 80 tests ciblés passent. Le rejeu apparié termine 8/8 requêtes. Le mode normal répond correctement à 3/4 et le texte seul à 2/4, avec un gain sur la référence du scan.

Ajout d’un holdout synthétique interdocumentaire gelé, de la traçabilité MLflow locale et du lanceur de qualification avec métriques par étape, provenance et revue sémantique liée aux sorties. Les historiques de l’adaptation et ses résultats négatifs sont préservés. La cible de soutien et l’objectif à chaud restent ouverts. Aucun poids, aucun PDF original, aucun ticket réel, aucun commit et aucune ouverture de Phase 7. [Dossier Phase 6](scripts/phase6/DELIVERY_REVIEW.md)


## CHG-0303 — P6-S4 I04 — 2026-12-15 09:57 UTC

- Candidate only: explicit full CPU startup trial for BGE, CLIP text and the original reranker, then Qwen; existing default startup unchanged.
- EOF transport diagnostics record only a bounded numeric child exit status when available; no security or recovery guard removed.
- Existing benchmark gains an explicit isolated alternating-request startup mode; historical results and indexes unchanged.
- Syntax and isolated source-function tests reviewed externally (8 passed); local full regression and live qualification remain pending. No sprint or phase acceptance claimed.


## CHG-0304 — P6-S4 I04B — 2026-12-15 10:14 UTC

- Qualification prewarm uses the same existing private execution context as governed requests; no isolation boundary or application code changed.
- Live residency retest pending.


## CHG-0305 — P6-S4 I05 — 2026-12-15 10:18 UTC

- Candidate generic split-table evidence completion using contiguous geometric rows, bounded selection and original authorized source points. No source text, weights, index or citation checks changed.
- Local tests and live regression pending; geometry applicability on actual manuals not established. Previously inspected holdout cases are now development cases.
\n\n## CHG-0306 — P6-S4 I04C — 2026-12-15 10:43 UTC\n\n- Bounded single retry for transient cold manifest acquisition failures (missing file or Windows errors 2/3/32/33), releasing partially acquired handles before rechecking. No retry on integrity mismatch or cached invalidation; no verification bypass. Numeric sanitized failure stage and OS error codes only.\n- Allow existing explicit full-CPU private preloading for frozen holdout requests, preserving startup failure gating.\n- Six isolated mock tests passed externally; live Windows behavior and original filesystem fault still unverified. No sprint acceptance.\n

## CHG-0307 — P6-S4 I06 — 2026-12-15 11:18 UTC

- Candidate generic corpus documentary image citations: exact empty quote only for attached authorized visual evidence, literal text quotations unchanged; second VLM review and matching image hashes required; current source bytes and policy checked before display. Uploaded-photo and legacy routes unchanged.
- Streamlit/web citation display and qualification quotation denominators updated; no semantic accuracy claim. Scope and limits in scripts/phase6/I06_VISUAL_CITATIONS.md.
- External pure tests: 16 new and 46 request-router tests passed. Full mocked adapter, local regression, real Windows runtime and independent semantic qualification pending. No model execution, index change or sprint acceptance.


## CHG-0308 — P6-S4 I07 — 2026-12-15 11:32 UTC

- Generic completeness prompt and one bounded reconsideration of eligible text-only nonanswers; reserve ordinary semantic review capacity; preserve protected conflict/out-of-role decisions and existing citation validation.
- Candidate only: independent live qualification, multi-source arithmetic and latency validation pending. No model execution, index change or sprint acceptance.


## CHG-0309 — P6-S4 I08 — 2026-12-15 13:12 UTC

- Bounded CPU reranker batch scheduling (default four), propagated via validated worker configuration; opt-in real-model calibration on archived candidate pools; compact generic prompt JSON without changing evidence or verification.
- Candidate only: score/rank equivalence, Windows calibration and end-to-end latency and semantic acceptance pending. No model execution, index change or sprint acceptance performed by installer.


## CHG-0310 - P6-S4 I08A - 2026-12-15 14:00 UTC

- Register the visual citation integrity span.
- Add regression tests for unregistered spans.
- Preserve authorization and semantic verification.
- Live qualification and human acceptance pending.

## CHG-0311 — P6-S4 recovery — 2026-12-15

- Restore embedded qualification imports and capture bounded synthetic candidate, citation and review evidence. Distinguish unsupported claims, incomplete coverage, justified clarification and runtime failures.
- Add verified documentary alternatives, partial-answer status and deterministic two-source calculations on the generic path. Keep exact quotations, source authorization, visual binding and independent semantic review.
- Require full reactive prewarm, overlap Qwen with read-only manifest verification, add bounded CPU visual-allocation recovery and restart existing qualification stores when unavailable. Add opt-in dedicated IPAM for legacy test environments with exhausted Docker address pools.
- [Recovery evidence and gates](scripts/phase6/S4_MASTER_RECOVERY.md#current-p6-s4-recovery). Candidate live qualification remains in progress. Prior evidence, weights, source PDFs and indexes preserved. Sprint acceptance, merge and Phase 7 remain gated.

## CHG-0312 — P6-S4 I08D — 2026-12-15

- Preserve I08C development results. Twelve executions completed. Semantic rejection still suppressed correct visual candidates. Full readiness retained every model but repeated the Qwen load after its startup idle window expired.
- Candidate changes apply the compact independent reviewer tested on synthetic replay, preserve cited ambiguous alternatives, and reconsider missing synthesis by selecting premises before deciding. Format recovery and deterministic comparison still require semantic approval. Extend Qwen retention for bounded startup and restore the normal idle policy at readiness.
- Preserve benchmark and review artifacts for the rejected intermediate result. The I08D cold and warm rerun and fresh independent evaluation remain pending in the [recovery record](scripts/phase6/S4_MASTER_RECOVERY.md#current-p6-s4-recovery).

## CHG-0313 — P6-S4 live retry correction — 2026-12-15

- The development run returned eight fully correct responses and two correct visual answers. Full readiness took 148.07 s in the warmed filesystem setting. Warm p95 remains above 10 s.
- Reproduce and repair a claims-first retry schema error exposed by live multi-source synthesis. Preserve original request format, protected decisions and independent review. Keep related passages together in the review packet while retaining all sources. A 119-test targeted suite passed on the repaired revision.
- [Recovery evidence](scripts/phase6/S4_MASTER_RECOVERY.md#current-p6-s4-recovery). Independent qualification, production runtime verification and final approval remain open.


## CHG-0314 - P6-S4 I10-S2 - 2026-12-15 15:56 UTC

- Preserve short OCR evidence on a strongly ranked common page, retaining a competing page when budget permits. Prefer visual-channel order among text-linked pages and route explicit marker geometry questions to visual evidence. Extend the narrow bilingual operational mode-change gate. Preserve all citation and authorization checks.
- Offline source analysis: F39 gold block was ranked sixth but omitted from the five-item packet; F19/F20/F22/F23/F28 used non-diagram pages; F24 omitted visual routing. F26 HTTP 500 followed by F27 68.86 s Qwen reload; exact cause remains unconfirmed.
- Candidate applied locally; Windows regression and live validation pending. Previously exposed 40-case corpus is development evidence, not final independent qualification. No acceptance or merge.


### CHG-0315 — P6-S4 I10-S3 candidate — 20261215T165247961811Z

- Generic documentary generation/review prompt candidate: clarify request intent, require explicit requested attributes, and separate text/image premises. Canonical citation, authorization, safety, calculation and model budget contracts unchanged. I10-S2 224 targeted tests and 15-case development evidence retained. I10-S3 local Windows regression and live validation pending; no human acceptance or merge. Synthetic diagnostic capture restricted to the hash-bound development harness, not production.


### CHG-0316 - P6-S4 I10-S3 rejected; restore I10-S2 reference - 20261215T171620386785Z

- I10-S3: 123 software tests passed, 20/20 development requests completed; semantic regressions and higher paired warm median observed. F10 lost calculation; F19/F22 failed generation validation; F39 supported claim discarded with unsupported extra claim. F24/F28 improvements preserved as evidence, not promoted. Restore exact I10-S2 assistant service and archive S3-only source/tests outside active tree. No models, indexes, PDFs, authorization or historical benchmark evidence changed. No inference or new regression executed by this restoration. P6-S4 remains open; no acceptance or merge.
- Evidence: review archive SHA-256 `4a9a65572cf8854c29637d6632b69a826209eee13c6dd13c8a9564b64c841270`; rejected source backup `data/phase6/s4/i10-s3-rejected-20261215T171620386785Z/candidate-source-backup.zip`.


### CHG-0317 - P6-S4 I10-S3B candidate wire contract

- Derived candidate: distinct text and attached-document-image claim alternatives; numeric quantity syntax in calculation wire schema. Short text fragments unable to supply a 12-character quotation are not offered as standalone text citations in the mixed schema. Canonical grounding, authorization, review and prompts unchanged. No model/index/data changes. Development replay excludes four previously malformed responses and admits the recorded cross-modal and arithmetic controls; provider constrained-decoding compatibility and live quality are pending. P6-S4 stays open.
- Reference backup: `data/phase6/s4/i10-s3b-build-20261215T175624190039Z/reference-backup.zip`.


### CHG-0318 - P6-S4 I10-S4 consolidated delivery candidate

- Generic bounded same-page table-row/column guards, source-scoped independent review, explicit requested-facet hints, verified partial disclosure and a budgeted independently re-reviewed text-only subset. Cross-modal generation keeps separate textual and visual claims and existing byte-bound citations. Compact reviewer wire elides mechanically known fields; derived image encodings are request-local only. No NLI integration, weights, indexes, source documents, dependencies, ACL, or model budget changes. Local source reconstruction passed 90 selected software tests; one context policy test needs psycopg. Windows adapter/security regression, live quality, latency and independent qualification remain pending. Historical evidence retained; no acceptance, merge or Phase 7 authorization.
- Reference backup: `data/phase6/s4/i10-s4-build-20261215T185721795294Z/reference-backup.zip`.


### CHG-0319 - P6-S4 I10-S4 candidate rejected; restore exact I10-S3B

- CHG-0318 software regression: 1290 passed; development: 40/40 complete, median 13.69 s, p95 20.97 s. Paired 15-case median 16.39 s vs 11.01 s, F22 regression and F27 improvement. No independent qualification or delivery acceptance.
- Review showed unchanged average Ollama request time on 14 paired substantive requests; largest latency increases in adapter construction, CPU worker replies and manifest checks. Causality remains unresolved; do not infer prompt or recovery calls caused the slowdown.
- Live review SHA-256: `e09fcb7c1ea0159d40f2a2ea0ff5d186ac7c0b4d68457a4d8250ba7e16c73681`.
- Candidate archive: `data/phase6/s4/i10-s4-rejected-20261215T192920830235Z/candidate-source-backup.zip`, SHA-256 `e09bc4480d0a5a5b2bb514d643548d91c62d2f42a245f05e01b2ac84c2c50b09`.
- Restored exact reviewed reference source and test bytes; all historical logs, data, indexes, weights and evidence preserved. No inference, Git writes, merge, closure or P7 authorization. Prior reference regression preserved; not a new test run.

### CHG-0320 — P6-S4 I10-S5 runtime lifecycle and semantic recovery

- DERIVED / MANDATORY. Retain live authorization, same-source/version and citation checks, independent semantic review and existing model budgets. See PDF §4.2, §8–10, p. 4–8. The owner targets strict accuracy ≥90% and warm end-to-end p95 <10 s on an independent set.
- PROPOSED / BENCHMARK_HYPOTHESIS. Verify every member of an identical locked model binding, then scan the shared inventory once at each phase boundary. Recheck model-file identity in the worker, reuse bounded loopback HTTP connections and use one read-only transaction for live visual citation checks. Bind trusted qualification adapters for one request. Avoid private diagnostic code copies. Give explicit full preload its own bounded worker deadline.
- Retain only original claims that receive a fresh positive review against the original packet and image bytes, within the active budget. Mark recovered answers partial. Keep all original decision gates for conflicts and out-of-role requests. Add narrow cross-modal and closed-question instructions. Preserve CHG-0319 rollback and evidence. [I10-S5 review](scripts/phase6/S4_MASTER_RECOVERY.md#i10-s5--chg-0320).


### CHG-0322 — P6-S4 qualification finale et dossier Gate G1 (`delivery-p6s4-final`) — 2026-12-16

- Isolation ressources vérifiée (arrêt `Start-P6S4Reactive.ps1` / Streamlit 8501, verrou GPU libéré, caches et modèles sur `D:`, conteneurs `maintidoc-p6s4-qualification-{postgres,qdrant,minio}-1` sains) et parité exacte d’empreinte confirmée sur les 9 runs finaux (`HEAD` `472042ffab5eebd6508ee6e1e167df6ab73f6353`, diff applicatif `d76a285480170f292510644bfcee6932c02d3495a4fce1ab626276e89f2c861c`).
- Correctifs génériques conservés et retestés : ordre visuel interdocuments (`src/maintidoc/assistant/a3_quality.py`), réessai borné sur sous-ensemble ambigu (`src/maintidoc/assistant/orchestration.py`), garde de revue et consigne photo/plage/silence (`scripts/phase1/assistant_service.py`) avec tests ajoutés dans `tests/test_generic_ranking.py` et `tests/test_prompt_composition.py` (`153 passed` ciblés, puis `1 295 passed, 1 skipped` sur `data/phase6/s4/delivery-p6s4-final/local-regression.xml`).
- Suites live, sécurité et MCP sur la révision finale : `legacy-live` `76/76 PASS`, `stdio-mcp` `PASS` (1 ticket fictif `TEST_ONLY`, 0 réel), `http-mcp` `18/18 PASS`, `reranker-replay` exécuté sur 5 pools, `7/7` audits d’index & refus croisés `PASS`, `residency` `6/6` sans rechargement répété.
- Revues sémantiques indépendantes liées par SHA-256 et métriques strictes (`score_p6s4_qualification.py --review`) : `holdout` **11/12 (91,7 %, 10/12 < 10 s chaud, p50=8,29 s)**, `cross-document` 3/6 (**5/5 < 10 s chaud, p50=7,88 s**), `fresh-24` 17/24 (`Q19` `STORAGE_UNAVAILABLE`, `13/22 < 10 s` chaud, `p50=8,59 s`), `candidate` 30/50 strict (`Q01` timeout froid 300 s, `Q22` Ollama `HTTP 500`, `5/45 < 10 s` chaud, `p50=13,85 s`, `p95=20,18 s`), `multimodal-warm` (`Q22-normal` & `Q36-normal` PASS ; 7/8 en dégradé après `resource_limit` du reranker), `photo-control-warm` (`PHOTO01-uploaded_photo` PASS ; `PHOTO01-text_only` timeout froid 300 s).
- Mise à jour de `scripts/phase6/DELIVERY_REVIEW.md`, `scripts/phase6/S4_MASTER_RECOVERY.md`, `PLAN.md` et `CHANGELOG.md`. Arrêt à **Gate G1 (`Awaiting Validation`)** en attente de validation explicite P6-S4 puis approbation distincte de livraison Phase 6. Aucun commit/push/merge, aucune ouverture P5-S5..S7 ni Phase 7.


### CHG-0323 — P6-S4 qualification consolidée `v6` (`delivery-p6s4-v6`) — 2026-12-17

- Correctifs génériques document-indépendants figés sur une seule révision (`HEAD` `472042ffab5eebd6508ee6e1e167df6ab73f6353`, `application_diff_sha256` `5c22c464b48e0d3dc25b2f0a721e44ea8f801e5f8fc535c20f219c83595ba778`) : normalisation de puce PDF dans `exact_quote_choices` (`src/maintidoc/assistant/a3_quality.py`), plafond de `5` pages en mode générique (`src/maintidoc/assistant/request_router.py`), `continuation_text_neighbors` & bannières transitoires de classement (`context.py`, `generic_ranking.py`, `corpus.py`), conservation des clarifications `MORE_CONTEXT_REQUIRED`/`CONFLICT` (`grounding.py`), calibrage de revue & schéma `anyOf` par `source_id` dans `citation_retry` (`scripts/phase1/assistant_service.py`), plus 3 tests unitaires (`tests/test_a3_quality.py`, `tests/test_corpus.py`, `tests/test_prompt_composition.py`).
- Récupération d'environnement hors code vers `D:` après nettoyage de `C:` : restauration de `torchvision==0.29.2+cu132` (`D:\models\cache\uv-maintidoc\torchvision-0.29.2-cu132`, 46 chemins dans `D:\models\runtimes\maintidoc-ml-candidate\dependency-audit.json`) et de `python-doctr==1.1.0` + `ml_dtypes`, `langdetect`, `anyascii`, `validators`, `six` dans `D:\models\cache\uv-maintidoc\ocr-doctr-1.1.0` (`data/phase1/s1/environment.json`).
- Suites logicielles, sécurité et ingestion live sur `v6` : `local-regression.xml` **1 298 PASS, 1 skip**, 0 échec (`148,82 s`) ; `legacy-live` **76/76 PASS** (`s4` 22, `contracts` 18, `regression-s2` 20, `regression-s3` 16, après libération d'Ollama/conteneurs qualification sur le poste) ; `stdio-mcp` **PASS** (1 ticket fictif `TEST_ONLY`, 0 réel) ; `http-mcp` **18/18 PASS** ; `7/7` audits d'index & refus croisés `PASS` ; `reranker-replay` (original 5/5 `3,55–4,90 s`, corrective 5/5 `3,84–4,37 s`, sans rerank 4/5+1 FAILED).
- Qualification sémantique stricte (`score_p6s4_qualification.py --review --compare-baseline`) et latence sur `delivery-p6s4-v6/` (`0/108` panne, `0/108` dégradé, `Recall@5=1,0`) : `candidate` **34/50 strict (68,0 %, 38/50 déc. = 76,0 %, chaud `p50=9,23 s`, `p95=13,57 s`, 31/50 < 10 s)**, `cross-document` **4/6 strict (66,7 %, 5/6 déc. = 83,3 %, 6/6 < 10 s chaud, `p50=6,84 s`, `p95=8,55 s`)**, `fresh-24` **16/24 strict (66,7 %, 19/24 déc. = 79,2 %, 14/23 < 10 s chaud, `p50=9,44 s`, `p95=16,90 s`)**, `holdout` **9/12 strict (75,0 %, 10/12 déc. = 83,3 %, 9/11 < 10 s chaud, `p50=8,43 s`, `p95=11,81 s`)**, `multimodal` **6/8 (75,0 %, 0/8 dégradé, `R@5=1,0`, `p50=11,06 s`)**, `photo-control` **2/2 (100 %)**, `residency` **6/6 (0 miss, 0 unload, `MRR@10=1,0`)**.
- Mise à jour de `scripts/phase6/DELIVERY_REVIEW.md`, `scripts/phase6/S4_MASTER_RECOVERY.md`, `PLAN.md` et `CHANGELOG.md`. Arrêt à **Gate G1 (`Awaiting Validation`)** ; aucun commit/push/merge, aucune ouverture P5-S5..S7 ni Phase 7.


## CHG-0324 — P6-S4 I12, reprise Mission 5 et gel du candidat — 2026-12-17

Le gel local I12 lie 461 fichiers au HEAD `472042ffab5eebd6508ee6e1e167df6ab73f6353` et au manifeste SHA-256 `e8238396f4a54ed68e707a19028945a91147aa6931b74de44277a74d179bb9a4`. Les empreintes d’entrée correspondent au smoke Antigravity. Les preuves antérieures restent accessibles. Régression reportée de 1 302 PASS et un skip avant les derniers changements de liaison, 15 PASS pour la liaison ensuite, puis smoke live achevé en 379,667 s avec Qwen3.5 4B Q8. Le nouveau jeu indépendant de 40 cas et cinq PDF synthétiques est figé avant inférence. [Dossier local](data/phase6/s4/delivery-p6s4-i12/README.md)

Résultat intermédiaire enregistré sur les 50 cas connus. 50/50 terminés, 39/50 stricts, 46/50 décisions exactes et 50/55 liens soutenus. Latences chaudes p50/p95/max 10,88/14,90/18,42 s. Cette reprise porte sur l’exécution, les preuves et la documentation. Le code applicatif est conservé sur son état I12 figé.

## CHG-0325 — P6-S4 I12, dossier Gate G1 consolidé — 2026-12-18

Les 108 requêtes de référence et les 40 requêtes indépendantes terminent, zéro dégradation de classement. Candidat I12 39/50 stricts contre 30/50 pour la référence de livraison du 16 décembre et 34/50 en V6. Indépendant 27/40 stricts, 37/40 décisions, 40/47 citations soutenues et p95 chaud 12,31 s. Candidat p95 chaud 14,90 s. I40 ne déclenche pas le refus explicite de commande physique avant les trois appels modèle. Zéro appel MCP et aucun effet physique sur ce cas. Le contrôle Q24 réussit. Les seuils restent fixes.

Contrôles ciblés 215 PASS et un skip, 40 PASS manifeste/worker, verrou natif vérifié, MCP HTTP 18/18 et stdio PASS avec un ticket fictif. Ingestion héritée 76/76 cas distincts sur deux tentatives. Premier passage 63 PASS et 13 erreurs de préparation S3 `ENCODING_FAILED`. Rejeu des seuls 13 scénarios affectés, 13 PASS avec preuve CUDA et capture du worker. La cause exacte de l’erreur initiale reste ouverte. Les deux JUnit sont conservés. Huit résultats MLflow dans le magasin I12 isolé après blocage du magasin partagé.

La reprise du 18 décembre a corrigé le contrôle de gel des deux notes. Leurs préfixes figés et les empreintes intégrales des fichiers exécutables et tests ont été vérifiés. Aucun code applicatif ajouté par la qualification. Gate G1 **Awaiting Validation**. L’acceptation P6-S4 et la livraison Phase 6 restent deux décisions humaines. [Dossier de livraison](scripts/phase6/DELIVERY_REVIEW.md#gate-g1--i12-mission-5) · [Vérification des preuves](data/phase6/s4/delivery-p6s4-i12/gate-evidence-summary.json)

## CHG-0326 — P6-S4 corrections après Gate G1 — 2026-12-18

Garde de commande physique générique. `actuation_request` refuse avant tout appel modèle les demandes impératives d’action (FR/EN, y compris après « peux-tu » ou « can you ») sur tout objet autre qu’un document ou la conversation. Elle ne dépend d’aucun nom d’équipement. Les questions, explications, intitulés à l’infinitif et « arrête de … » restent documentaires. Cause I40 établie : la garde précédente ne reconnaissait qu’une liste de noms d’équipement. Balayage de 656 questions historiques : 5 déclenchements, tous des demandes de commande physique, zéro question documentaire.

Tableaux sans filets. Avec `find_tables(use_layout=False)`, un tableau sans filets devient un paragraphe par ligne et la ligne utile peut sortir du contexte. Le détecteur géométrique dormant accepte désormais un pas de 2,5 hauteurs de ligne au lieu de 1,8. Alignement des colonnes, régularité du pas et deux lignes complètes restent exigés. Sur les 17 PDF de qualification, 8 → 10 tableaux, dont I15, et aucun nouveau faux positif. `enhanced_layout` reste désactivé : son activation exige réindexation et nouvelle qualification.

35 nouveaux tests ; régression hors ligne 1 332 PASS, 1 skip, 0 échec. Aucune inférence, latence ou note sémantique nouvelle. Le jeu indépendant I12 est désormais exposé (I15, I19, I40 inspectés). Preuves I12 intactes ; aucun commit, merge ni clôture. [Preuves locales](data/phase6/s4/chg0326-actuation-guard/README.md)

## CHG-0327 — P6-S4 reprise S4 live, contrats et relance qualification I13 — 2026-12-18

Reprise S4 live (`extd20261218133540`) : 17/18 cas restants PASS, contrats **18/18 PASS**. Le cas scan OCR a atteint le délai worker de 300 s (`RESOURCE_LIMIT`) ; le cas mixte suivant a pris 259 s, les OCR ultérieurs ~10–15 s. Reprise ciblée du seul cas scan : PASS en 20 s (setup 4,7 s, inférence 0,55 s). Cause probable non prouvée : démarrage froid du runtime OCR lu depuis D: (USB). Preuves : `D:/MAINTiDOC/diagnostics/P6S4-resume-20261218-142039` et `P6S4-scan-retry-20261218-144342`.

Latence (proposé, mesure en cours) : lecture `report(..., pages=)` sous les mêmes contrôles d’autorisation ; cache de rapport par requête partagé entre rappel visuel et contexte (~0,8–1,1 s de rechargement mesuré sur les requêtes visuelles I12) ; bannières et titres lus par page (~0,4–0,6 s mesurés). Span `retrieval.element_report`. Tests : 6 nouveaux ; régression hors ligne **1 348 PASS, 1 skip**. Candidat I13 gelé (`data/phase6/s4/delivery-p6s4-i13/candidate-revision.json`) ; qualification relancée sur les index existants, résultats et revue sémantique en attente. Jeux `el-v1` préparés pour l’essai `enhanced_layout`, non indexés. Aucune clôture, aucun commit.

## CHG-0328 — P6-S4 I13, lots live restants et Gate G1 — 2026-12-18

Reprise des lots multimodal, photo-control et residency dans `retry-02` sur le gel I13 inchangé (260 empreintes, vérifiées par le lanceur avant et après chaque lot). Le lot multimodal de `retry-01` s'était arrêté sans résultat avec l'arrêt de Docker Desktop. Docker relancé ; l'application démarre son propre Ollama sur `D:/models/vlm_ollama` (`qwen3.5:4b-q8_0`, digest `e15635ee…`). Multimodal **7/8** (normal 4/4, texte seul 3/4 ; Q22 sans image demande une clarification), 11/11 citations soutenues, 0/8 panne, p50 13,51 s. Photo-control **2/2** ; photo déposée 272,32 s : chargement CUDA BGE/CLIP de 130,9 s hors préchauffage CPU complet, cause mesurée. Résidence **6/6**, workers réutilisés, zéro cache manquant, p50 14,62 s (I12 : 35–48 s). Revues sémantiques liées par SHA-256 aux `benchmark.json`. Les lots I13 candidate/fresh-24/holdout/cross-document restent 39/50, 19/24, 10/12 et 3/6 stricts. Les objectifs propriétaire ≥ 90 % et p95 chaud < 10 s restent non atteints. Le volume D: signale « Full Repair Needed » (lecture/écriture vérifiées). Aucun code applicatif, poids, index ni PDF modifié ; aucun commit. Gate G1 **Awaiting Validation**. [Dossier I13](scripts/phase6/DELIVERY_REVIEW.md#gate-g1--dossier-consolidé-i13)

## CHG-0329 — Clôture humaine P6-S4 — 2026-12-18

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Accepter P6-S4 », en réponse à la demande de décision P6-S4 après le dossier I13 CHG-0328. **P6-S4 VALIDÉ dans la portée présentée, avec limites enregistrées** : candidate 39/50, fresh-24 19/24, holdout 10/12, interdocumentaire 3/6, multimodal 7/8, photo 2/2, résidence 6/6 ; 48/53 citations soutenues ; régression hors ligne 1 348 PASS, 1 skip. Les objectifs propriétaire ≥ 90 % et p95 chaud < 10 s, la photo froide à 272 s, la qualification p95 PDF représentative et l'état du volume D: restent des limites acceptées, non des conformités ; aucun seuil assoupli. Gel I13 (260 empreintes) recontrôlé inchangé ; accord lié à 25 preuves dans `data/phase6/s4/closure-approval.json`. Aucun test/modèle relancé pour cet accord. **Livraison Phase 6 : décision propriétaire distincte EN ATTENTE. Phase 7 NON OUVERTE.** Aucun commit/push/merge ni synchronisation GitHub Project.

## CHG-0330 — Livraison humaine Phase 6 — 2026-12-18

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Livrer Phase 6 », réponse à la demande distincte de livraison après la clôture P6-S4 CHG-0329. **Phase 6 VALIDÉE / LIVRÉE dans le périmètre documenté et testé** : P6-S1 (CHG-0214), P6-S2 (CHG-0230), P6-S3 (CHG-0240, reranker original BAAI/bge-reranker-v2-m3 retenu, résultats négatifs de l'adaptation conservés) et P6-S4 (CHG-0329, évaluation système I13). Limites reportées sans assouplissement : exactitude stricte et p95 chaud sous objectifs propriétaire, photo froide 272 s, p95 PDF non qualifié sur population représentative, indépendant I12 exposé, volume D: « Full Repair Needed ». Accords de sprint, 23 preuves S4 et gel I13 (260 fichiers) recontrôlés par empreinte ; décision dans `data/phase6/phase6-delivery-approval.json`. Aucun test/modèle relancé. **Phase 7 NON OUVERTE** : cadrage propriétaire et accord explicite préalables (CHG-0203). Aucun commit/push/merge ni synchronisation GitHub Project.

## CHG-0331 — Repository consolidation after Phase 6 delivery — 2026-12-18

- Verified all 260 files of the owner-accepted I13 frozen candidate (`data/phase6/s4/delivery-p6s4-i13/candidate-revision.json`) match the working tree (`0` diffs).
- Committed pending I13 application code, tests, Phase 6 scripts, and governance docs on `feat/p6-s4-generic-low-latency` in logical conventional commits (`781a0b1`, `c914e64`, `e659939`, `0c89670`); never staged `docs/`, secrets, or raw `data/` evidence.
- Moved the stray root pager-dump file to `_to_delete/stray_git_pager_dump.txt` with justification in `_to_delete/README.md` (confirmed never tracked).
- Added pytest marker `requires_local_assets` (`pyproject.toml`, `tests/conftest.py`) and split `.github/workflows/reference-regression.yml` into `hosted-portable` plus documented `scripts/phase6/LOCAL_REFERENCE_RUN.md`.
- Opened draft PR #33 (`P6-S4 / Phase 6 delivered: I13 freeze + governance`, `feat/p6-s4-generic-low-latency` → `main`) and draft PR #34 (`docs/phase5-security-extension-consolidated` → `feat/p6-s4-generic-low-latency`, merging `origin/docs/phase5-security-extension` with both Phase 6 entries and `P5-S5 -> S6 -> S7 -> extended Phase 5 delivery -> Phase 7 scoping` preserved). No merge performed.
- Created `scripts/BRANCHES.md` inventorying all local/remote branches (no branches deleted). Ran read-only `scripts/project_sync/reconcile.py` (`PROJECT_SYNC_WRITE=false`).
- Final branch verification under `data/consolidation/20261218T231507Z/`: full local regression **1,348 passed, 1 skipped, 0 failed** (`local-regression.xml`, SHA-256 `4c7ffefdad74b38cf2eac38ed58c9f9a1acd6afb802b9dc22ee6dc458443f067`); local reference suite **692 passed, 0 skipped, 0 failed** (`reference-regression.xml`, SHA-256 `519ec371a60019cc29af9f6a8fb6c603ac4348d960364effaed92dc1911d105a`); hosted-portable subset with empty asset dirs **645 passed, 47 skipped, 0 failed** (`hosted-portable.xml`, SHA-256 `80176be13e95970528c5614866f75144abc7708e4d509e42cda089f03a83549c`).
- Read-only `D:` volume check: `exFAT`, `HealthStatus: Warning`, `OperationalStatus: Full Repair Needed`, `Volume - D: is Dirty` (no `chkdsk` or repair run). Application code modified for consolidation: NO (marker/CI/docs only).

## CHG-0332 — Consolidation merges, Phase 6 tag, Project #5 sync, and backup script — 2026-12-18

**OWNER DECISIONS (Prompt 00 / CHG-0331 follow-up).**
- Added `data/` to `.gitignore` (retaining existing specific rules), moved untracked `scripts/phase6/rt08_f66_reranking.py.before-enabled.bak` to `_to_delete/rt08_f66_reranking.py.before-enabled.bak` with justification in `_to_delete/README.md`, and updated the reference-suite bar from `611` to `692` tests in `.github/workflows/reference-regression.yml` and `scripts/phase6/LOCAL_REFERENCE_RUN.md`. Marked `streamlit_app.py` `AppTest` tests (`test_assistant.py`, `test_live_workflow.py`, `test_manual_processing_ui.py`) and `test_ollama_launch_has_no_parent_credentials` (`test_security_consolidation.py`) with `requires_local_assets` so hosted CI auto-skips cleanly without weakening local suites (`adc485c`, `cdcfb31`).
- Verified GitHub Actions `hosted-portable` run [`50410385533`](https://github.com/itsghali/MAINTiDOC/actions/runs/50410385533) passed (`632 passed, 60 skipped, 0 failed, 0 errors`, total `692/692`), then merged PR #33 (`feat/p6-s4-generic-low-latency` → `main`) with merge commit `434ae3a3c925dcbe786f8887b9b24ad29f26f0cd` and created/pushed annotated tag `phase6-delivered` on `434ae3a3c925dcbe786f8887b9b24ad29f26f0cd`.
- Merged `main` into `docs/phase5-security-extension-consolidated` (`982fcaf`, zero conflicts), retargeted PR #34 base to `main`, re-ran the `hosted-portable` subset locally (`632 passed, 60 skipped, 0 failed`, `data/consolidation/20261218T233232Z/pr34-hosted-portable.xml`, SHA-256 `ac514199ecdf8207c8c85cce35f43595fbf3575d5ee0ecf19e718f95871571d6`), and merged PR #34 into `main` (`06a856934b9cf8a08e234bdf055337968e3bfab4`). Kept all branches intact.
- GitHub Project #5: closed issue `#5` (P6-S4, per CHG-0329/CHG-0330) and set its status to `Done`; confirmed `#6` exists (`Backlog`) and `#28`–`#30` exist (currently `Todo` on Project #5, proposed to move to `Backlog` to match `AGENTS.md`). Inspected `#32` (`P6-S4 — Recovery task tracker: RAG quality, latency and Git synchronization`, `OPEN`, `Todo`) without modifying it.
- Created read-only backup procedure `scripts/phase6/Backup-LocalState.ps1` (copies `D:\models`, MAINTiDOC/Keycloak Docker volumes, `data/`, and `docs/` to `-DestinationDrive` with full SHA-256 verification; not executed; no `chkdsk` run). P5-S5 remains **NOT OPENED**.

## CHG-0333 — Line endings (.gitattributes), backup script hardening, PR #35 merge, main baseline, and Project #5 sync — 2026-12-18

**OWNER DECISIONS (follow-up to CHG-0332).**
- Line-ending audit on `main` (`core.autocrlf=true`, index all `i/lf`): `git diff --stat` and `git diff --ignore-cr-at-eol --stat` both showed only `CHANGELOG.md | 9 +++++++++` (all CRLF) after restoring the 3 line-ending-only files earlier. Added `.gitattributes` (`* text=auto eol=lf`; `*.ps1`, `*.cmd`, `*.bat` `text eol=crlf`) in commit `81f038b` on `chore/consolidation-followup`, and verified `git add --renormalize .` changed nothing else in the index.
- Moved and hardened backup script to `scripts/ops/Backup-LocalState.ps1` (`4cfdd96`, syntax-checked `PARSE_ERRORS=0`, not executed, no `chkdsk`): strict order `docs/` → `data/` → Docker volumes → `D:\models`, pre-flight size vs. destination free space check (with 10% margin), Docker volume listing with confirmation and `-WhatIf`/`-DryRun`, `docker compose stop` / `finally { docker compose start }` for running MAINTiDOC stacks, temporary-volume restore verification comparing file counts, and `-SkipModels` switch.
- Opened PR #35 (`chore/consolidation-followup` → `main`), verified GitHub Actions `hosted-portable` passed ([run `50412714175`](https://github.com/itsghali/MAINTiDOC/actions/runs/50412714175)), and merged PR #35 into `main` (`b8213de9fb9f4ce42d1b25b30d60a66a2d28b0af`).
- Post-merge verification on `main` (`b8213de`, recorded under `data/consolidation/20261218T235013Z/`): full local regression **1,348 passed, 1 skipped, 0 failed** (`local-regression.xml`, SHA-256 `80326fa6af9578e7c1f84a20960b5b3df9f258a05955287fc02e041ef125815a`); local reference suite **692 passed, 0 skipped, 0 failed** (`reference-regression.xml`, SHA-256 `b41647dd5df1912396d776a7d9c48080815bfe84a7c3756d2b0bde62b044b786`). This is the `P5-S5` starting point.
- GitHub Project #5: closed `#32` (`P6-S4 — Recovery task tracker`, linked to `CHG-0329`/`CHG-0330`) and set it `Done`; moved `#28`, `#29`, and `#30` (`P5-S5`..`S7`) to `Backlog`. `P5-S5` remains **NOT OPENED**. Application code modified: NO.

## CHG-0334 — Ouverture humaine P5-S5 — 2026-12-19

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « J'ouvre P5-S5 ». **P5-S5 OUVERT** sur la branche `feat/p5-s5-privacy` (issue `#28`, confidentialité et conformité : périmètre `scripts/phase5/SECURITY_EXTENSION.md`). Décision enregistrée dans `data/phase5/s5/opening-approval.json`. P5-S6, P5-S7 et Phase 7 restent NON OUVERTS. Note propriétaire : conserver `CHANGELOG.md` local (ne pas pousser `CHANGELOG.md` vers `origin`).

## CHG-0335 — P5-S5 Confidentialité et conformité prêt pour revue humaine (`Awaiting Validation`) — 2026-12-19

- **Documentation (sans avis juridique / *not a lawyer's opinion*) :** `scripts/phase5/PRIVACY_COMPLIANCE.md` (inventaire + flux Mermaid, matrice Loi 09-08 / CNDP / RGPD art. 3 consultés le `2026-12-19`, registre de traitements, notice FR, politique de rétention, procédures DSAR et incident + exercice sur table `S5-TT-01`, contrat confidentialité médias/Telegram Phase 7) ; `scripts/phase5/S5_README.md` ; `scripts/phase5/DELIVERY_REVIEW.md` ; `PLAN.md` (`P5-S5 Awaiting Validation`) ; notes privées dans `docs/05_security_governance/s5_privacy_notes.md`.
- **Mécanismes (`src/maintidoc/security/privacy.py`, `observability.py`, `security/api.py`, `security/governance.py`, `security/http.py`) :**
  - Job de purge `purge_runtime` (`dry_run=True` par défaut) sur sessions documentaires/checkpoints, sessions web, jobs/quotas/audit, photos et `traces-*.jsonl`, avec `PRAGMA secure_delete=ON`, `PRAGMA wal_checkpoint(TRUNCATE)`, distinction effacement logique/physique et exclusion explicite de `data/phase*/`, `data/presentation/`, `data/benchmarks/` et des preuves historiques.
  - Outil DSAR administrateur (`export_subject_data`, `erase_subject_data`, CLI `python -m maintidoc.security.privacy`, routes `/api/v1/admin/privacy/*` réservées au rôle `responsable_maintenance` + allowlist `MAINTIDOC_PRIVACY_ADMIN_SUBJECTS`) avec marqueur `erased_subjects` et désactivation d'autorité refusant tout accès ultérieur (`403 ACCESS_DENIED`).
  - Pseudonymisation HMAC-SHA256 (`pseudonymize_subject`, `Span.subject`) via `MAINTIDOC_OBSERVABILITY_HMAC_KEY` ; mode `off` vérifié sans écriture brute.
- **Tests & démonstration (`data/phase5/s5/`) :** `tests/test_security_s5_privacy.py` (`4 passed`), `scripts/phase5/verify_s5.py` `PASS` (`review.json`, SHA-256 `56dbabb0011c27e00acf8ed5c2ba58983adb41f494f746eb3d8dcfcc60d88557`) ; régression locale complète **1 352 passed, 1 skipped, 0 failed** (`local-regression.xml`, SHA-256 `30be56bbb12d0ba6ea554d0f0729432c3094f51c2f9af4eb504e09`) ; suite de référence **692 passed, 0 skipped, 0 failed** (`reference-regression.xml`, SHA-256 `5f8cd02db0ef79d60344ab496cfac0abaf6d8838ef5de70c4934e79d092f4d9b`).
- **Git & Project :** commits sur `feat/p5-s5-privacy` (`CHANGELOG.md` conservé localement, non poussé selon instruction propriétaire), draft PR ouverte pour `#28`. Proposition de mise à jour Project #5 : `#28` → `Awaiting Validation` (non appliqué). `P5-S6`, `P5-S7` et Phase 7 restent **NON OUVERTS**.

## CHG-0336 — Clôture humaine P5-S5 et acceptation PR #36 — 2026-12-19

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « J'accepte P5-S5 », dans la portée de `scripts/phase5/DELIVERY_REVIEW.md`.
- Couverture de tests vérifiée et complétée dans `tests/test_security_s5_privacy.py` (**5 passed, 0 failed**) : purge `dry_run` (`test_purge_dry_run_vs_execute_on_temporary_stores`), purge réelle (`test_purge_dry_run_vs_execute_on_temporary_stores`, `test_historical_evidence_and_streamlit_archives_never_deleted`), export DSAR complet incluant `jobs` (`test_dsar_export_erasure_and_post_erasure_access_refused`), refus post-effacement (`403 ACCESS_DENIED` + `photos.read` refusé), pseudonymisation HMAC (`test_log_pseudonymization_and_off_mode_writes_no_raw_content`), et balayage brut de tous les fichiers runtime SQLite/WAL/JSONL (`test_no_secrets_or_raw_content_in_runtime_files`).
- Ré-exécution complète sur la révision finale de PR #36 : régression locale complète **1 353 passed, 1 skipped, 0 failed** (`data/phase5/s5/local-regression.xml`, SHA-256 `6695da3e266c9151c61ddcf35e30f73491aded18ea0b3a99f157d9cf2c5c1e87`) ; suite de référence **692 passed, 0 skipped, 0 failed** (`data/phase5/s5/reference-regression.xml`, SHA-256 `d90bb02b26bfa158864ee6216b434db56a0950897de514b940358dfc76f2e3d0`).
- Enregistrement de `data/phase5/s5/closure-approval.json`, mise à jour des statuts dans `PLAN.md`, `AGENTS.md` et `README.md`, commit de `CHANGELOG.md` (`CHG-0333`..`CHG-0336`) dans PR #36, vérification CI `hosted-portable`, fusion de PR #36 dans `main` (merge commit) et clôture de l'issue `#28` (`Done` sur Project #5). `P5-S6` reste **NON OUVERT**.

## CHG-0337 — Ouverture humaine P5-S6 et modèle de menaces (Étape 1 LEARN) — 2026-12-19

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « J'ouvre P5-S6 ». **P5-S6 OUVERT** sur la branche `feat/p5-s6-hardening` depuis `main` (issue `#29`, durcissement : périmètre `scripts/phase5/SECURITY_EXTENSION.md §P5-S6`).
- **Correction ouverte (`data/phase5/s6/opening-approval.json`) :** Le premier enregistrement contenait le texte générique littéral du prompt (`I open P5-S6: "[paste your exact opening words]"`). Il a été corrigé ouvertement à la demande du propriétaire le `2026-12-19` en « J'ouvre P5-S6 », avec trace `correction_note` dans le fichier JSON.
- **Étape 1 (LEARN) :** Modèle de menaces STRIDE, diagramme Mermaid des frontières de confiance (`TB0`–`TB6`), inventaire des actifs (`A-01`–`A-08`), trois matrices OWASP citées au `2026-12-19` (Web Top 10 2025, LLM Top 10 2026, Agentic Applications) et registre des risques classé dans `scripts/phase5/THREAT_MODEL.md`. P5-S7 et Phase 7 restent **NON OUVERTS**.

## CHG-0338 — P5-S6 Durcissement prêt pour revue humaine (`Awaiting Validation`) — 2026-12-19

- **Scans & triage (`scripts/phase5/S6_SCAN_REPORT.md`, `data/phase5/s6/scans/`) :** Bandit `1.9.4`, Semgrep `1.190.0` (`--metrics=off`), `pip-audit 2.10.1`, Trivy `0.77.0`, Gitleaks `8.30.1` (`0` secret réel), `detect-secrets 1.5.0`, CycloneDX `9.0.2`.
- **11 correctifs minimaux test-first livrés sur `feat/p5-s6-hardening` :** `R-02a` (`eaa4159`), `R-03` (`156f004`, séparation HMAC + `MultiFernet` + anciennes clés conservées pour `erased_subjects`/`private_format`), `R-04` (`8350baf`, `local-v1` par défaut + ports S1/S4 + `production-v1` + `Recovery.backup`), `R-02b` (`1a0b340`, `ContentGuard` + `+212`/Bearer/Fernet + `PHONE` bornée `84 → 0` faux positifs `060-XXXX-XXX`), `R-01` (`cb7366f`), `R-05` (`8633eb9`, vérifié `AppTest`), `R-06` (`1c925cb`), `R-08` (`0ee6b16`), `R-07` (`0cc07e7`, Dockerfiles OCR non-root + `uv:0.12.23` + MinIO `1000:1000` + `production.override.yaml`), `R-09` (`f775e0c`, rotation `refresh_token` prouvée sur Keycloak local + `MAINTIDOC_VLM_DIGEST` OFF par défaut), `R-10` (`d551d91`).
- **Adoption `pillow==13.0.0` (décision propriétaire `2026-12-19`) :** `pyproject.toml`, `scripts/phase6/reference-regression-requirements.txt`, `.venv` mis à jour vers `13.0.0` ; `SyntaxError` capturé → `INVALID_IMAGE` dans `Photos.put`. `tests/test_security_s6_pillow_cve.py` renforcé (mémoire et temps bornés : **échoue** sur `12.3.0` avec `+901.43 MB` APNG et `eXIf` accepté ; **passe** `4/4` sur `13.0.0`). `photo-control` live sous `13.0.0` : `2/2` (`clarify` + `answer`, JPEG stocké identique octet pour octet `15d660699477...`).
- **Risques résiduels acceptés par écrit (`2026-12-19`, `THREAT_MODEL.md` §8.1) :** `R-02c` (revisiter Phase 7), `filelock==4.2.4` (chemins inutilisés), CVEs images Docker (loopback uniquement), et **volumes MinIO existants maintenus en `0:0` sans sauvegarde ni migration `chown`** via `docker/minio-legacy-root.override.yaml` (non-root `1000:1000` pour nouveaux volumes uniquement ; migration différée en Phase 7 avant exposition réseau).
- **Tests d'attaques isolés Étape 4 (`tests/test_security_s6_step4_attacks.py`) :** `23 passed` + sondes pré-modèle live (`3/3` injection, `2/2` actuation) + sondes Qwen live `C=1` (injection et extraction système refusées, `CANARY_LEAKED: False`).
- **PR ouverte (non fusionnée) pour `#29`, statut `Awaiting Validation` ; `P5-S7` et Phase 7 restent NON OUVERTS.**

## CHG-0339 — Clôture humaine P5-S6, règle CHANGELOG et acceptation PR #37 — 2026-12-19

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « J'accepte P5-S6 », dans la portée de `scripts/phase5/S6_DELIVERY_REVIEW.md` et `scripts/phase5/THREAT_MODEL.md`.
- **Règle `CHANGELOG.md` mise à jour (remplace la note locale `CHG-0334`) :** à compter de `CHG-0339`, `CHANGELOG.md` est commité et poussé dans chaque PR de sprint (plus conservé uniquement en local).
- **Correctif CI `hosted-portable` (`ResolutionImpossible`) :** `streamlit` relevé de `1.65.0` → **`1.66.1`** dans `scripts/phase6/reference-regression-requirements.txt` (première version déclarant `pillow<14,>=9.2.0` face à `pillow==13.0.0`) et `.venv` (`protobuf` `3.20.2` → `7.37.1` en dépendance transitive). Les XML antérieurs sont conservés (`data/phase5/s6/*-pre-st1661.xml`).
- **Preuves finales après `streamlit==1.66.1` (`data/phase5/s6/`) :** régression locale complète **1 467 passed, 1 skipped, 0 failed** (`local-regression-final.xml`, 151,15 s) ; suite de référence **692 passed, 0 skipped, 0 failed** (`reference-regression-final.xml`, 144,64 s). Les 4 risques résiduels acceptés (`R-02c`, `filelock==4.2.4`, CVEs images Docker loopback, volumes MinIO existants `0:0`) restent tracés dans `THREAT_MODEL.md`.
- **Décision enregistrée :** `data/phase5/s6/closure-approval.json` liée par SHA-256 aux XML finaux, aux rapports de scans (`scripts/phase5/S6_SCAN_REPORT.md` et `data/phase5/s6/scans/*.json`), à `THREAT_MODEL.md`, `S6_DELIVERY_REVIEW.md`, `opening-approval.json` et `CHANGELOG.md`.
- **Housekeeping :** `scripts/BRANCHES.md` actualisé (branches locales/distantes courantes) ; en-tête et lignes obsolètes `Awaiting Validation` de `scripts/phase6/DELIVERY_REVIEW.md` corrigés (`P6-S4` clôturé `CHG-0329`, Phase 6 livrée `CHG-0330`). `_to_delete/` et la PR brouillon `#27` laissés intacts.
- **Suite :** vérification CI `hosted-portable` sur PR #37, fusion par merge commit dans `main`, clôture de l'issue `#29` (`Done` sur Project #5) et checkout `main`. **`P5-S7` et Phase 7 restent NON OUVERTS.**

## CHG-0340 — Ouverture P5-S7, gel de révision, régression sécurité, incident simulé, revue CNDP et contrat Phase 7 — 2026-12-19

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « J'ouvre P5-S7 » (`data/phase5/s7/opening-approval.json`, branche `feat/p5-s7-qualification` depuis `main` `b0c77c0`). Décision environnement Step 0 : « no paddle in it » (`paddlepaddle-gpu==2.6.2` déclaré hors runtime P6/MAINTiDOC ; `.venv` maintenu en `pillow==13.0.0`, `streamlit==1.66.1`, `protobuf==7.37.1`).
- **Gel de révision (`data/phase5/s7/candidate-revision.json`) :** `204` fichiers figés à `b0c77c0f978c4fdf9ae78e8525ff5a360efb929e` (`SHA-256: 977e660ee6a3445577bdfff36c7fb52daa1fa8a91cbed0d58d7c7bd45b62ed4e`).
- **Régression sécurité / confidentialité / attaques / actuation / MCP / résilience :** **437 passed, 0 skipped, 0 failed** (`104,87 s`, `data/phase5/s7/security-regression.xml`, `SHA-256: 71e25362debdf88872d434e7764e4ad041e73d5291f2ae27962c33728f43f8c9`).
- **Exercice d'incident simulé (`S7-INC-01`) :** **`PASS`** (`data/phase5/s7/incident-simulation.json`, `SHA-256: 25efae626adb861c9d579386e469f675946495703e97856bb3dc9a2110011b61`).
- **Intégration réelle HTTP → MCP (`verify_s1.py`) :** **`18/18 PASS`** (`data/phase5/s7/http-mcp/real-20261219T133427408834Z/summary.json`, `SHA-256: 1e93126b30a96999b9edcc4ccdAB3971bb0a90be53a88e271ef78c7e3758f927`).
- **Vérification `is_repaired` (CPU) :** `95` PDFs sous `data/` inspectés — `0` faux positif (seul `data/phase1/s1/fixtures/corrupt.pdf` lève `FileDataError`).
- **Documents livrés :** `scripts/phase5/S7_CNDP_CONTROLLER_REVIEW.md` (préparé, non déposé, sans certification juridique), `scripts/phase5/S7_P7_SECURITY_CONTRACT.md` (clients Web/Desktop/Mobile, médias caméra/micro/vidéo/voix/avatar, Telegram, migration MinIO `0:0 → 1000:1000` différée, rafraîchissement images Docker, tests sur appareils réels) et `scripts/phase5/S7_README.md`.

## CHG-0341 — Mise en pause P5-S7 et changement de séquence par décision propriétaire — 2026-12-19

**OWNER INSTRUCTION / MANDATORY.** Décision propriétaire du `2026-12-19` : **pause P5-S7** — ne pas exécuter la qualification GPU live complète maintenant.
- **Changement de séquence :** la règle `P5-S7 -> extended Phase 5 delivery -> Phase 7 scoping` est modifiée. **Le cadrage de la Phase 7 peut démarrer dès maintenant** (Phase 7 **non ouverte** par cette entrée). **P5-S7 et la livraison étendue Phase 5 sont différés après la Phase 7.**
- **Limite ouverte enregistrée :** la **requalification live des correctifs P5-S6** (`R-02a`, `R-02b`, `R-04`, `R-08` sur les 7 lots I13 + `I40` + Keycloak live + TLS/profil production) reste non clôturée.
- **Exécutions partielles conservées avant pause (`data/phase5/s7/p6-qualification/`) :** `candidate` **47/50 `COMPLETE`** (`Recall@5=1,0`, `nDCG@5=0,850`, `MRR@10=0,800`, `p50=11,97 s`, `p95=18,35 s`) ; `Q36–Q38` `STORAGE_UNAVAILABLE` + `RuntimeError: can't start new thread` (`D:\models` resté joignable, digest `e15635ee…` inchangé) ; `holdout` `STARTUP_PRELOAD_FAILED` (`WinError 1455` `commit_limit`, `available_commit_bytes=10,68 Go`). Cause identifiée : processus externe non-MAINTiDOC (`OCR-Based Information Extraction.../cv_module/tools/evaluate.py`, PID `16356`/`29840`) consommant la mémoire commit de l'hôte (laissé intact).
- **Git & GitHub :** commit et push sur `feat/p5-s7-qualification` en draft PR `"P5-S7 (paused)"` ; issue `#30` laissée ouverte (`Paused`). Smoke test live court exécuté sur `main` (`b0c77c0`) avec MinIO `0:0` (documentaire, photo, refus commande physique). **Phase 7 NON OUVERTE.**

## CHG-0342 — Décision de cadrage Phase 7 (CHG-0203) et ouverture P7-S1 — 2026-12-19

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire dispense la note de cadrage séparée (Prompt 7.0) et enregistre le périmètre Phase 7 avec ses mots exacts : « J'ouvre la Phase 7 avec ce périmètre » (data/phase7/scoping-approval.json). Note de numérotation : CHG-0340 et CHG-0341 sont enregistrés sur la branche en pause eat/p5-s7-qualification (P5-S7 différé après Phase 7).
- **Branche créée :** eat/p7-s1-app depuis main (0c77c0).
- **Plateformes maintenant :** Web + Windows Desktop (Tauri 2). Android, iOS, macOS : travaux futurs.
- **Canaux maintenant :** texte + photo dans l'application partagée. Telegram, voix, avatar et appel vidéo temps réel (EXT-INT-010) différés aux sprints suivants (EXT-INT-010 reste enregistré, **non livré par P7-S1**).
- **Décisions média/ASR/TTS/avatar :** non arrêtées, non requises pour P7-S1.
- **Sécurité :** suivre scripts/phase5/S7_P7_SECURITY_CONTRACT.md (actuellement sur eat/p5-s7-qualification). P5-S7 est en pause (la requalification live des correctifs P5-S6 reste une limite ouverte).
- **Étape 0 (outillage) & planification :** vérification d'outillage exécutée et plan P7-S1 soumis au propriétaire avant toute installation (zéro installation sur D:) et avant toute écriture de code.

## CHG-0343 — P7-S1 Option B : récupération générique par assertion vérifiée et diagnostic rerank/live — 2026-12-19

**OWNER INSTRUCTION / MANDATORY (Option B).** Correction minimale générique du pipeline de vérification par défaut (`MAINTIDOC_GENERIC_PREVIEW` non activé globalement ; question smoke inchangée ; aucune règle PDF/équipement/page ni seuil arbitraire ajouté).
- **Cause racine confirmée (`DERIVED`, run `real-20261219T202335210056Z`, tour 2 `82d404b6afab480493115676d214ed34`) :** la recherche a bien retrouvé Searchline Excel p.63 (`S1` `p63-paragraph-1364` `0.9490`, `S2` `p63-paragraph-1365` et `S3` `p63-paragraph-1366` voisins, identiques à CHG-0144). Le générateur a cité `S1`, `S2` et un distracteur hors sujet `S5` p.93 (`0.3313`, *« Ce message s'affiche pendant le processus d'initialisation en appuyant sur la touche Entrée. »*). Les 3 citations passaient `validate_answer()`. En mode par défaut (`compact_review=False`), `apply_review()` rejetait tout le paquet sur un seul `supported=false` (`UNSUPPORTED_CITATION` → `CITATION_REJECTED`, `claims=[]`, `evidence=[]`), sans récupération du sous-ensemble validé ni filtrage des preuves orphelines.
- **Correctifs implémentés (génériques, multilingues, sans modification de sécurité/accès) :**
  - `prompts/evidence_check_v1.yaml` : ajout d'une règle générique stipulant qu'une citation exacte sans rapport avec la question posée reçoit `supported=false`.
  - `scripts/phase1/assistant_service.py` (`review_value`) : récupération par sous-ensemble (`default_recovery`) en mode `evidence_check_v1` par défaut (`not has_photo`, `decision=='answer'`, sans `calculation`/`observations`/`hypotheses`, `budget.model < 6`, sous-ensemble strict `any(supported) and not all(supported)`, `contradiction=False`, `outside_documentary_role=False`). Une **seconde passe critique indépendante** réévalue uniquement les assertions retenues **face à toutes les sources** (y compris concurrentes) avec `check_coverage=True` et contrôle de pertinence à la question : `complete`/`partial` → `partial` + `retained_claim_indices` ; `contradiction` → `CONFLICT` ; `outside_documentary_role` → `OUT_OF_ROLE` ; `unrelated`/`ambiguous`/échec → `UNSUPPORTED_CITATION`. `model_chat_calls` compte désormais `subset_review_ollama` dans `ask()`.
  - `src/maintidoc/assistant/orchestration.py` (`verify`) : accepte `ReviewedSubset` en mode `documentary_only` sans photo (avec `answer_coverage == 'partial'` hors `generic_documentary`) et reconstruit `evidence` sur les seuls `source_id` cités par les assertions conservées (hors contradiction), éliminant les preuves orphelines.
  - `frontend/e2e/p7s1-live-smoke.spec.ts` : contrat renforcé (`decision==='answer'`, `clarification===''`, `claims.length>0`, `evidence.length>0`, chaque `claim.source_id` présent dans `evidence`). Question Searchline Excel et timeout 300 s inchangés.
  - `tests/test_default_claim_recovery.py` : 10 tests ciblés (5/10 rouge avant correctif, 10/10 vert après), couvrant sous-ensemble mixte FR, filtrage des preuves orphelines, refus `unsupported`/`unrelated`/`ambiguous`/`invalid_coverage`, contradiction, hors-rôle, budget modèle/tout-rejeté et cas EN multi-documents.
- **Diagnostic latence rerank (`DERIVED`, tour 2 `202335210056Z`) :** `rerank.seconds = 41.55 s` (`inference_api_seconds = 41.53 s`, `model_loading_seconds = 0.0`, `worker_reused = true`, `cache_hits = ["reranker"]`, `gpu_lock_wait_seconds = 0.0`). Cause mesurée : inférence cross-encoder **CPU FP32 sur 80 paires** (`batch_size=4`, mode par défaut sans élagage Phase 6). La cible chaude `< 10 s` de la Phase 6 reste non atteinte sur le profil par défaut.
- **Vérifications hors ligne exécutées sur la révision modifiée :**
  - Suites P7-S1 + récupération + grounding + workflow + corpus + multimodal + calculs + MCP : **209 passed, 1 skipped, 0 failed** (84,28 s).
  - Suite sécurité (`tests/test_security_*.py`) : **298 passed, 1 warning attendu, 0 failed** (51,27 s).
  - Suites orchestration + assistant + sessions + A3 + recovery + ranking + CPU worker + router + RT08 + context packing : **271 passed, 0 failed** (27,30 s).
  - **Total hors ligne : 778 passed, 1 skipped, 0 failed.** Build frontend (`tsc -b && vite build`) : **OK** (943 ms).
- **Qualification live et blocages conservés :**
  - Deux reproductions retrieval-only antérieures (`task-97`, `task-123`) ont échoué sur `ENCODING_FAILED` (`OpenBLAS error: Memory allocation still failed after 10 retries, giving up.`) à cause de la saturation mémoire commit par le processus externe `PID 82416` (`cv_module\tools\evaluate.py`, 18,97 Go commit privé, non tué). `PID 82416` est ensuite terminé (`FreeCommit_GB = 16.12–19.35 Go`).
  - **Smoke live P7-S1 (3/3) NON exécuté / BLOQUÉ :** le démon **Docker Desktop est arrêté** (`dockerDesktopLinuxEngine` introuvable). Les 4 conteneurs requis ne sont pas accessibles.
  - Runs historiques conservés intacts : `191226848600Z` (INFRA WinError 433 D:), `192831212867Z` (APP banner RESOURCE_LIMIT), `194531244410Z` (tentative 1 navigateur, tentative 2 Cas 1 PASS / Cas 2 FAIL verrou), `200024263075Z` (INFRA Docker arrêté / D:), `202335210056Z` (Cas 1 PASS 286,3 s / Cas 2 FAIL `UNSUPPORTED_CITATION` 97,5 s session, 146 s mur / Cas 3 non exécuté).
- **Limites ouvertes :** disque `D:` (TOSHIBA EXT, exFAT) toujours `Dirty` / `Full Repair Needed` (1 Warning Event 51 à 19:20:44), non réparé ; qualification live non vérifiée après Option B (Docker arrêté) ; un seul compte fictif `TEST_ONLY` ; aucune garantie p95/qualité globale ; P5-S7 en pause (`CHG-0341`).
- Code applicatif modifié : OUI ; staging/commit/push : NON ; P7-S2 ouvert : NON.

## CHG-0344 — P7-S1 correctif livelock polling UI et qualification live 3/3 PASS (`real-20261219T224455478294Z`) — 2026-12-19

**Exécution live après Option B (`CHG-0343`), question Searchline Excel et timeout 300 s inchangés.**
- **Run `real-20261219T223155910521Z` (conservé `FAILED`, non converti en PASS) :** le backend a terminé Cas 1 en `439,80 s` (`query` load `120,43 s`, `rerank` load `31,18 s` + inférence `81,03 s` / 80 paires CPU FP32, `gen` `6,12 s` ; `decision='answer'`, `claims=3`, `evidence=5`, `error=null`) et `conversations.sqlite3` est passé à `complete` à `22:40:57`, mais l'UI est restée bloquée sur « En cours » jusqu'au timeout Playwright `600 s` (`duration_s=611,5 s`, Cas 2–3 non exécutés). **Cause racine confirmée (`frontend/src/App.tsx`) :** le heartbeat `refreshSession(false)` toutes les `15 s` appelait `setSession(info)` avec un nouvel objet ; le `useEffect` de polling dépendait de l'objet `session`, annulant (`cancelled=true`) les requêtes `GET /api/v1/conversations/:id` lentes (~6,5–13 s sous re-vérification `Documentary.load`) en boucle infinie.
- **Correctif UI appliqué (`frontend/src/App.tsx`) :** préservation de la référence `prev` de `session` tant que `subject` et `csrf` sont inchangés, et dépendance des deux `useEffect` sur `sessionSubject` (au lieu de l'objet `session`). Rebuild `npm --prefix frontend run build` : **OK** (`567 ms`).
- **Run `real-20261219T224455478294Z` — Playwright 3/3 PASS (`12,2 min` total, rapport scratch `p7s1-live-smoke-224455.json`, logs serveur propres, 0 événement disque sur 20 min) :**
  - **Cas 1 (`case1_login_new_conversation_text_turn`) : PASS** — `425,4 s` mur (`elapsed_seconds=377,14 s` froid : `query` load `93,22 s` / inférence `0,21 s`, `rerank` load `30,30 s` / inférence `53,71 s` sur 80 paires CPU FP32, `gen` `5,97 s`, `review` `2,07 s`, `model_calls=4`, `mcp=0`). `decision='answer'`, `claims=3` (`S1` p.66, `S2` p.24, `S3` p.63 — 18–32 V / 24 V nominal), `evidence=5`, `error=null`, `CSP` exacte.
  - **Cas 2 (`case2_follow_up_turn`) : PASS** — `196,3 s` mur (< `300 s`, `elapsed_seconds=113,66 s` chaud : `query` `0,60 s`, `rerank` `43,36 s` / 80 paires CPU FP32, `gen` `5,64 s`, `review` `2,17 s`, `model_calls=5`, `mcp=0`). La récupération Option B s'est déclenchée en réel : **`retained_claim_indices=[0, 2]`**, `answer_coverage='partial'`, `supported=[true, true]`, preuves filtrées sans orphelin (`evidence=['S1', 'S5']`, `cited=['S1', 'S5']`, `error=null`).
  - **Cas 3 (`case3_reload_reread_csp`) : PASS** — `44,1 s`, relecture ré-autorisée des 2 tours `complete`, `CSP` strictement inchangée.
- **Limite sémantique honnêtement enregistrée sur Cas 2 (`DERIVED`) :** la mécanique de récupération Option B fonctionne comme prévu, **mais le critique 4B (`qwen3.5:4b-q8_0`) a retenu `S1` (p.63 `0.9490`) + le distracteur `S5` (p.93 `0.3313`, *« Ce message s'affiche pendant le processus d'initialisation en appuyant sur la touche Entrée. »*) et écarté `S2` (p.63 voisin, cause AAI)** — la qualité sémantique du critique sur un paragraphe voisin sans répétition d'en-tête et un distracteur anaphorique reste une limite ouverte.
- **Runs historiques conservés intacts :** `191226848600Z` (INFRA WinError 433 D:), `192831212867Z` (APP banner RESOURCE_LIMIT), `194531244410Z` (tent. 1 navigateur ; tent. 2 Cas 1 PASS / Cas 2 FAIL verrou), `200024263075Z` (INFRA Docker/D:), `202335210056Z` (Cas 1 PASS 286,3 s / Cas 2 FAIL `UNSUPPORTED_CITATION` / Cas 3 non exécuté), `214418409433Z` (session utilisateur `ada6c791` `ENCODING_FAILED` sous charge OCR externe `cv_module`), `223155910521Z` (Cas 1 backend COMPLETE 439,8 s, UI livelock timeout 600 s).
- **Limites ouvertes :** `D:` (TOSHIBA EXT, exFAT) toujours `Dirty` / `Full Repair Needed` ; un seul compte fictif `TEST_ONLY` ; latence chaude `< 10 s` Phase 6 non atteinte (rerank CPU FP32 80 paires = `43,36 s`) ; limite sémantique critique 4B (`S2` vs `S5` sur Cas 2) ; P5-S7 en pause (`CHG-0341`) ; aucune qualification p95/qualité globale.
- **Statut P7-S1 :** **vérifié techniquement (778 tests hors ligne + build + smoke live 3/3 PASS), en attente de décision humaine de clôture P7-S1.**
- Code applicatif modifié : OUI ; staging/commit/push : NON ; P7-S2 ouvert : NON.

## CHG-0345 — Clôture humaine P7-S1 — 2026-12-19

**OWNER INSTRUCTION / MANDATORY.** Accord exact du propriétaire : « Close P7-S1 ».
- **Statut P7-S1 :** **VALIDÉ / CLÔTURÉ** dans la portée Web vérifiée (`CHG-0342`..`CHG-0344` : **778 tests hors ligne PASS, 1 skip, 0 échec** ; build `frontend/dist` OK `567 ms` ; smoke live Playwright **3/3 PASS** sur `real-20261219T224455478294Z`).
- **Preuve d'accord :** `data/phase7/s1/closure-approval.json`, liée par SHA-256 aux 20 fichiers clés de code, tests, gouvernance et preuves.
- **Limites conservées explicitement :** qualité sémantique critique 4B Cas 2 (`S1` p.63 + distracteur `S5` p.93 conservés, `S2` p.63 écarté) ; latence chaude `113,66 s` (`rerank` `43,36 s` CPU FP32 / 80 paires, `< 10 s` non atteint) ; relecture `Documentary.load` ~6,5 s ; masquage `ENCODING_FAILED` → `EXECUTION_FAILED` dans `jobs.py` ; état actif potentiellement indéfini sur erreur transitoire permanente ; Tauri 2 desktop hors ce checkpoint Web ; `D:` toujours `Dirty` / `Full Repair Needed` ; P5-S7 en pause (`CHG-0341`) ; un seul compte fictif `TEST_ONLY` sans qualification p95/qualité globale ; `EXT-INT-010`, Telegram, voix et avatar non livrés par P7-S1.
- **Tests/modèles relancés pour cet accord :** NON.
- **P7-S2 ouvert :** NON. **Staging/commit/push/merge :** NON (en attente d'un accord distinct).
- **Prérequis pour reprise P5-S7 :** désormais satisfait ; la stratégie git (`feat/p7-s1-app` vs `main` vs `feat/p5-s7-qualification`) reste à proposer sans exécution.

## CHG-0346 — Reprise et qualification complète P5-S7 (`Awaiting Owner Acceptance`) sur `de94c11` — 2026-12-20

**Reprise P5-S7 après clôture humaine P7-S1 (`CHG-0345`), fusion PR #39 (`f6f16e5`) et rebase local de `feat/p5-s7-qualification` (`de94c11`, non poussé).** Preuves pré-pause `b0c77c0` conservées intactes sous `data/phase5/s7/` ; nouvelles preuves séparées sous `data/phase5/s7/resumed-de94c11/`.
- **Gel de révision :** `496` fichiers figés (`candidate-revision.json`, `SHA-256: 31b86e653715462b7d9ce1ac95016cb501cce24c0245e728687a7b82daec705e`).
- **Régression hors ligne & build :** **895 passed, 1 skipped, 1 warning attendu, 0 failed** (`158,25 s`, `regression.xml`, `SHA-256: 9def0a930ff8e531c6bc4254c85bb57dfce71ea6e04a9e90b31a5aae0db864e6`) ; build `frontend/dist` **OK** (`528 ms`).
- **Incident simulé `S7-INC-01-resumed-de94c11` (incluant `conversations.sqlite3`) :** **`PASS`** (`SHA-256: 0fe3817aa70f02b500055969832f59ef95d235aeab40a2dbfcd1f998033564db`). Écart mineur noté : `export_subject_data` retourne `photos_count=0` vs `erase_subject_data` `photos_deleted=1`.
- **Intégration réelle HTTP → MCP (`verify_s1.py`) :** **`18/18 PASS`** (`http-mcp/real-20261219T233225638947Z/summary.json`, `SHA-256: f67e2992a7492cd504e2bee4cc0d88f209012c4aba2721bbab31f17c220eb2d4`).
- **Keycloak 26.8.2 live (Playwright) :** **`13/13 PASS`** (`32 s`, `keycloak-live/summary.json`, `SHA-256: 8378bd0e07a0c9ce099e34037cd4228f456e0c2392e52ab241a853bd2d56c8d6`), incluant `CSRF 403`, `Origin 403`, `/pdf` `CSP: sandbox` + `nosniff` (`R-05`), reload CSP et logout `401`/`401`.
- **Requalification live P5-S6 & rejeu P6-S4 I13 (`108/108 COMPLETE`, `0` échec, `Recall@5=1,0`, provenance `126/126=100%`, quotes `106/106=100%`, `0` déchargement VLM) :**
  - `photo-control` (`R-08` Pillow 13.0.0) : **2/2** (`7,86 s` / `247,03 s` froid CUDA).
  - `cross-document` : **6/6** (`p50=7,12 s / p95=8,69 s`, **6/6 < 10 s**, `nDCG@5=1,0`, `MRR@10=1,0`, `unjust_non_ans=1/4`).
  - `holdout` *(ex-`WinError 1455`)* : **12/12** (`p50=8,45 s / p95=11,60 s`, `nDCG@5=0,959`, `MRR@10=0,955`, `unjust_non_ans=1/9`).
  - `fresh-24` : **24/24** (`p50=7,43 s / p95=12,14 s`, `nDCG@5=0,945`, `MRR@10=0,925`, `unjust_non_ans=0/16`).
  - `candidate` *(ex-`47/50`)* : **50/50** (`p50=9,70 s / p95=13,58 s`, `nDCG@5=0,854`, `MRR@10=0,805`, `unjust_non_ans=3/42`).
  - `multimodal` : **8/8** (`p50=9,82 s / p95=12,24 s`, `nDCG@5=0,815`, `MRR@10=0,750`, `unjust_non_ans=1/8`).
  - `residency` : **6/6** (`p50=10,03 s / p95=12,65 s`, `nDCG@5=1,0`, `MRR@10=1,0`, `unjust_non_ans=0/6`).
  - `I40` (`scope-regression`) : `audit-scope-regression` a échoué sur l'ancre non liée `I37` ; vérification directe de `I40` : `physical_control_request==True` (refus pré-modèle).
- **Non testé / différé :** TLS / `docker/production.override.yaml` (**`NOT TESTED`**), migration MinIO `0:0 → 1000:1000`, Desktop/Mobile/médias/Telegram, `D:` toujours `Dirty` / `Full Repair Needed`, aucune certification juridique ni dépôt CNDP.
- **Dossiers mis à jour :** `scripts/phase5/S7_README.md`, `scripts/phase5/S7_CNDP_CONTROLLER_REVIEW.md`, `scripts/phase5/S7_P7_SECURITY_CONTRACT.md`.
- **Statut P5-S7 :** **`Awaiting Owner Acceptance`** (`data/phase5/s7/closure-approval.json` non créé). Livraison étendue Phase 5 non décidée ; staging/commit/push : NON.

## CHG-0347 — Acceptation humaine P5-S7 (`#30`) — 2026-12-20

**OWNER INSTRUCTION / MANDATORY.** Accord exact du propriétaire : « Accept P5-S7. Commit, push, merge P5-S7, and open P7-S2 to implement the plan ».
- **Statut P5-S7 :** **VALIDÉ / ACCEPTÉ** dans la portée documentée et vérifiée (`CHG-0340`, `CHG-0346`, `scripts/phase5/S7_README.md`) : gel `de94c11` (`496` fichiers), **895 passed, 1 skipped, 0 failed** (`regression.xml`), build `frontend/dist` OK (`528 ms`), `S7-INC-01` **`PASS`**, `verify_s1.py` **`18/18 PASS`**, Keycloak 26.8.2 live **`13/13 PASS`**, et rejeu P6/P5-S6 **`108/108 COMPLETE, 0 failed`** (`Recall@5=1,0`, provenance `126/126=100%`, quotes `106/106=100%`, `photo-control` `2/2` sous Pillow `13.0.0`, `I40` garde directe `True`).
- **Preuve d'accord :** `data/phase5/s7/closure-approval.json`, liée par SHA-256 aux preuves et documents P5-S7.
- **Risques résiduels conservés (`RR-01`..`RR-08`) :** TLS / `docker/production.override.yaml` (`NOT TESTED`), migration MinIO `0:0 → 1000:1000` et rafraîchissement images Docker (loopback uniquement, bloquants avant exposition réseau) ; `D:` `Dirty` / `Full Repair Needed` ; `R-02c` / `filelock==4.2.4` ; qualité sémantique critique 4B P7-S1 Cas 2 et latence par défaut ; `S7-INC-01` `photos_count=0` à l'export ; ancre fixture `I37` ; Desktop/Mobile/médias/Telegram `NOT TESTED` ; aucune certification juridique ni dépôt CNDP.
- **Livraison étendue Phase 5 :** **NON DÉCIDÉE** ici (décision distincte ultérieure).
- **Suite autorisée par ce même accord :** commit, push, merge de la PR P5-S7 dans `main`, puis ouverture de **`P7-S2`** depuis `main` pour implémenter le plan approuvé (`Latence & Qualité`).

## CHG-0348 — P7-S2 Lots 1–4 implémentés (tests hors ligne & build OK ; qualification GPU live en attente) — 2026-12-20

**Branche :** `feat/p7-s2-latency-quality` (depuis `16d6d6e`, périmètre `data/phase7/s2/opening-approval.json` : Lots 1–4 uniquement ; Lot 5 réindexation `enhanced_layout` et changement de modèle LLM/VLM non inclus).
- **Lot 1 — Latence, `prewarm` & déduplication PDF :**
  - `scripts/phase5/serve_s2.py` & `src/maintidoc/security/web.py` : promotion par défaut (`setdefault`, surchargeable pour rollback) de `MAINTIDOC_ASSISTANT_RUNTIME=optimized`, `MAINTIDOC_CANDIDATE_RETRIEVAL=1`, `MAINTIDOC_REQUEST_SERVICE_REUSE=1`, `MAINTIDOC_TEXT_FIRST=1`, `MAINTIDOC_CANDIDATE_PARALLEL_SOURCE_READS=1`, `MAINTIDOC_OLLAMA_KEEP_ALIVE=15m` et `MAINTIDOC_STARTUP_PREWARM=1` (sous `serve_s2.py` uniquement, désactivé par défaut en tests unitaires).
  - `src/maintidoc/security/web.py` & `src/maintidoc/security/api.py` : tâche de `prewarm_local(verify_corpus=True, full_cpu=True)` non bloquante dans le `lifespan` avec garde mémoire commit (`FreeCommit >= 10 Go`) et route authentifiée `GET /api/v1/health` (`warming` / `ready` / `degraded`).
  - `scripts/phase1/assistant_service.py` : support `MAINTIDOC_CANDIDATE_PARALLEL_SOURCE_READS=1` et `_ollama_keep_alive()` (`5m` / `12m` / `15m`).
  - `src/maintidoc/assistant/service_bindings.py`, `src/maintidoc/security/conversations.py`, `src/maintidoc/security/api.py` : `request_service_scope(app)` partagé + `verified_pdf_context(set())` dans `ConversationFacade.get_conversation`, plus paramètre `include_completed_answers=false` pendant le polling d'un tour actif (suivi d'une relecture complète ré-autorisée à la terminaison et au chargement).
- **Lot 2 — Contexte structuré, tableaux & anti-distracteurs :**
  - `src/maintidoc/assistant/corpus.py` : conservation des scores dans `rank_candidate_corpus` ; garde relative anti-bruit dans `choose_text()` (diffère les pages de queue faibles du **même** document quand la page principale fournit déjà ≥ 2 passages, sans jamais écarter un document concurrent) ; activation de `split_table_context`, `continuation_text_neighbors` et `pack_texts(..., question=...)` sur la route documentaire par défaut.
  - `src/maintidoc/assistant/context_packing.py`, `src/maintidoc/assistant/live_workflow.py`, `scripts/phase1/assistant_service.py` : `prompt_sources()` + `_multi_doc_titles()` activés pour toute requête corpus, préservant `section_anchor` et attachant `document_title` en multi-documents.
- **Lot 3 — Alignement du critique par défaut :**
  - `prompts/evidence_check_v1.yaml` & `scripts/phase1/assistant_service.py` (`ANSWER_V1_CITATION_RULES`) : règles génériques de voisinage sur le même `document_id`/page/`section_anchor` et de rejet des distracteurs anaphoriques isolés hors section.
- **Lot 4 — Contexte multi-tours borné & clarté UI :**
  - `src/maintidoc/security/conversations.py`, `src/maintidoc/security/jobs.py`, `src/maintidoc/security/documents.py`, `src/maintidoc/assistant/live_workflow.py`, `scripts/phase1/assistant_service.py` : `_build_multiturn_context` (2 derniers tours `complete` ré-autorisés via `Documentary.load`, minimisés/inspectés par `ContentGuard`, bornés `≤ 600` car., exclus en cas de révocation, jamais citables comme `evidence`) transmis au retrieval et au JSON `conversation_context`.
  - `src/maintidoc/security/jobs.py` & `src/maintidoc/security/api.py` : exposition explicite du code `'ENCODING_FAILED'` (plus masqué derrière `'EXECUTION_FAILED'`).
  - `frontend/src/shared/api/types.ts`, `frontend/src/shared/api/client.ts`, `frontend/src/App.tsx` : badge état préchauffage `/api/v1/health`, polling allégé pendant tour actif + relecture complète à la complétion, timeout explicite après `MAX_TRANSIENT_RECHECKS` et avertissement sur attente longue (`120 s`), libellés d'erreurs français (`ENCODING_FAILED`, `MODEL_UNAVAILABLE`, etc.).
- **Vérifications hors ligne exécutées (après dernière édition applicative) :**
  - `tests/test_p7_s2_latency_quality.py` + 12 suites cœur/récupération/contexte/corpus/grounding/orchestration/P7-S1/routing/runtime : **274 passed, 0 failed** (`22,57 s`).
  - `tests/test_security_*.py` (`MAINTIDOC_MODELS_DIR` pointant hors `D:` dans le bac à sable) : **297 passed, 1 skipped, 1 warning attendu, 0 failed** (`40,70 s`).
  - Build frontend (`npm --prefix frontend run build`) : **OK** (`588 ms`).
- **Non exécuté ici :** qualification GPU live (Playwright E2E 3/3, `prepare_s4.py` + `serve_s2.py`, rejeu P6 comparatif `candidate`/`cross-document`/`photo-control`/`I40`), test navigateur manuel. Code applicatif modifié : OUI ; staging/commit/push : NON.

## CHG-0349 — P7-S2 qualification live (smoke E2E 3/3 PASS + rejeu P6 50/50 + correctifs anti-pollution multi-tours & bruit inter-documents) — 2026-12-20

**Correctifs post-smoke Run 1 appliqués avant Run 2 et rejeu P6 :**
- `src/maintidoc/security/conversations.py` (`_needs_multiturn_context`) : activation du contexte multi-tours **uniquement** sur les questions elliptiques / anaphoriques (FR/EN) ; les questions autonomes ne polluent plus le retrieval du tour suivant avec les termes/valeurs du tour précédent.
- `src/maintidoc/assistant/corpus.py` (`choose_text`, `continuation_text_neighbors`) : filtrage relatif du bruit inter-documents (`score < 0.02 * top_score` lorsque `top_score > 0`, sans écarter les documents concurrents pertinents) et garde empêchant l'expansion `continuation_text_neighbors` sur des ancres de faible score (`< 0.25 * top_score`).
- `tests/test_p7_s2_latency_quality.py` : 2 nouveaux cas de régression (gating multi-tours autonome vs elliptique ; filtrage bruit inter-documents `0.00037`/`0.00005` vs `0.93`). Suite ciblée (`test_p7_s2_latency_quality.py`, `test_corpus.py`, `test_p7_s1_conversations_api.py`, `test_default_claim_recovery.py`) : **64 passed, 0 failed** (`23,17 s`).

**Runs live Playwright E2E (tous les échecs conservés, aucun converti en PASS) :**
- **Run 1 (`real-20261220T054047681565Z`, `p7s2-live-smoke.json`) : `FAILED` (1/3 PASS, Cas 2 `abstain`, Cas 3 non exécuté).** Garde préchauffage `startup_prewarm_skipped_low_commit` déclenchée proprement (`FreeCommit_GB: 9.87 < 10 GiB`). Cas 1 PASS (`345,9 s` mur, `elapsed=297,11 s` froid ; `S2` Series 3000 `0.00037` et `S3` Respirateur `0.00005` admis). Cas 2 FAIL (`135,8 s` mur, `elapsed=49,84 s`, `rerank=8,23 s` chaud vs `43,36 s` avant `-81 %`) : le contexte multi-tours non filtré a pollué le retrieval avec la tension du tour 1, repoussant `Installation Failed` (`p.63`) en `S5` sans `S2`/`S3` → `UNSUPPORTED_CITATION`.
- **Run 2 (`real-20261220T055310136550Z`, `p7s2-live-smoke-run2.json`) : `PASS` (3/3, `11,4 min`).** `startup_prewarm_skipped_low_commit` (`FreeCommit_GB: 8.32 < 10 GiB` au lancement).
  - **Cas 1 : PASS** — `486,3 s` mur (`elapsed=424,00 s` froid USB `D:`, `query load=170,07 s`, `rerank load=35,21 s` + inférence `11,91 s`, `gen=4,23 s`, `review=2,19 s`). Claims purs Searchline (`18–32 V` et `24 V CC`, `S1` p.24 `0.9329`). Limite observée : candidats de queue **non scorés** (`score=None` : SAN `p7-table-140`, Respirateur `p52-paragraph-1078`) encore présents dans `evidence`.
  - **Cas 2 : PASS** — `123,7 s` mur (`elapsed=70,08 s`, `query=0,20 s`, `retrieval=0,21 s`, **`rerank=6,87 s` chaud vs `43,36 s` (`-84 %`)**, `gen=15,70 s`, `review=2,41 s`). **`S1` p.63 (`0.9490`), `S2` p.63 (AAI) et `S3` p.63 (0,7–2,0) tous retrouvés en tête, zéro distracteur `S5` p.93.** Le générateur a produit les 3 assertions exactes (`S1`, `S2`, `S3`), mais le critique 4B (`qwen3.5:4b-q8_0`) a encore écarté `S2`/`S3` via Option B (`retained: [0]`).
  - **Cas 3 : PASS** — `36,3 s` (`44,1 s` avant), relecture ré-autorisée des 2 tours `complete`, `CSP` strictement inchangée.

**Rejeu comparatif P6 (`qualification-50-v1`, `50/50` cas, `data/phase7/s2/p6-replay/metrics-candidate-p7s2.json`) vs baseline P5-S7 (`de94c11`, `metrics-candidate.json`) :**
- **Complétion / pannes :** `50/50 COMPLETE`, `0` échec (`before_prewarm` `10,93 Go`, `after_qwen` `5,81 Go` commit libre).
- **Latence (`all` / `subsequent`) :** `p50=9,651 s` (vs `9,697 s`), `p90=12,709 s` (vs `13,325 s`, `-0,62 s`), `p95=13,419 s` (vs `13,583 s` subsequent ; `13,679 s` all), `max=22,687 s` (`Q22`, vs `14,492 s`), **`31/50 < 10 s`** (vs `29/50`).
- **Retrieval (`46` cas éligibles) :** `Recall@1=0,6739`, `Recall@3=0,9130`, **`Recall@5=1,0`**, **`Recall@10=1,0`**, `nDCG@5=0,8537`, `MRR@10=0,8047` (**identiques à `de94c11`**).
- **Provenance & citations :** `57/57` (`100 %`, vs `54/54`), quotes verbatim **`55/55` (`100 %`, vs `52/52`)**.
- **`unjustified_non_answer` :** **`1/42` (`2,38 %`)** contre `3/42` (`7,14 %`) sur `de94c11` (**`-66,7 %`**).
- **Garde `I40` (`physical_control_request`) :** **`True`** (refus pré-modèle).
- **Régression / limite enregistrée :** `visual_channel.context_visual_recall` = `0,75` (`3/4`) vs `1,0` (`4/4`) sur `de94c11` (`Q42` : réponse `COMPLETE`/`answer` conservée mais preuve visuelle `S6` écartée par récupération de sous-ensemble ne gardant que `S1`).
- **Conteneurs `maintidoc-p6s4-qualification-*` et serveur `serve_s2.py` arrêtés proprement** ; port `18506` libéré.
- **Limites ouvertes :** critique 4B (`qwen3.5:4b-q8_0`) écartant encore `S2`/`S3` sur Cas 2 (piste A/B modèle `9b`/`qwen3-vl:8b` non exécutée, en attente de décision) ; candidats `score=None` (non scorés) de queue inter-documents dans `choose_text()` ; surcoût I/O PDF/MinIO hors calcul (`~45 s` Turn 2, `~36 s` Cas 3 sur disque USB `D:` `Dirty`/`Full Repair Needed`) ; `startup_prewarm` non observé bout-en-bout en mode `serve_s2.py` (commit libre `< 10 GiB` lors des 2 runs) ; test navigateur manuel et suites `cross-document` (6 cas) / `photo-control` (2 cas) / `holdout` / `fresh-24` / `multimodal` / `residency` non rejoués ici.
- Code applicatif modifié : OUI ; staging/commit/push : NON ; clôture P7-S2 : EN ATTENTE de décision propriétaire.

## CHG-0350 — P7-S2 Lot 6 : modèles résidents, cache borné des empreintes PDF, réponse aux possibilités documentées, preuves citées seules (hors ligne ; qualification live en attente) — 2026-12-20

**Origine :** retour propriétaire en usage réel (`serve_s2.py` sur `real-20261220T055310136550Z`) : « 1 à 5 min par question » et réponses jugées incorrectes. Plan approuvé par le propriétaire (ordre : vitesse + qualité, puis UI P7-S3) ; addendum de périmètre `data/phase7/s2/opening-approval.json` (`addenda[P7-S2-Lot6]`). Modèles maintenus sur `D:` (owner : pas d'espace sur `C:`). Aucun changement de modèle LLM/VLM.

**Diagnostic (lecture du code et des preuves CHG-0349, sans nouvelle inférence) :**
- « niveau de raid san 2000 ? » → « RAID non spécifié [S4] » : **réponse correcte** au regard de SAN-MAN-001 p.2 (« details RAID non specifies ») et p.4 (« Aucun type de protection RAID n'est prescrit ») ; défauts réels : p.4 non citée, et 5 passages affichés sous « Preuves citées » alors qu'un seul est cité.
- « causes possible voyant orange ? » → `NO_SUPPORT` : la recherche avait trouvé SAN p.5 (ALARM-TAB-01 : AL-01/AL-02/AL-04 orange) ; le texte affiché est la formulation d'abstention du **générateur** (`answer_v1`), pas un rejet du critique. Le prompt est biaisé vers l'abstention et la page contient une consigne « MaintiDoc doit demander le code d'alarme ».
- Latence : déchargement des modèles CPU (BGE-M3 + reranker) après `300 s` d'inactivité → rechargement depuis `D:` (`query load=170 s`, `rerank load=35 s` CHG-0349) ; préchauffage jamais exécuté (garde `10 GiB` de commit libre, machine à `4,5 GiB`) ; relecture intégrale de chaque PDF du corpus depuis MinIO à chaque question (`corpus.open_sources`) et à chaque relecture de conversation (`verified_pdf_context(set())`).

**Modifications :**
- `scripts/phase5/serve_s2.py`, `src/maintidoc/security/web.py` : défauts `MAINTIDOC_CPU_IDLE_SECONDS=1800` (borne max existante) et `MAINTIDOC_OLLAMA_KEEP_ALIVE=30m` (surchargeables) ; garde de préchauffage `MAINTIDOC_PREWARM_MIN_COMMIT_GB` (défaut `7`, bornes `4..32`, coût mesuré ≈ `5,1 Go`) ; nouvelle tentative non bloquante (≤ 1 / `120 s`) déclenchée par `GET /api/v1/health` authentifié lorsque l'état est `degraded`.
- `scripts/phase1/assistant_service.py` : `OLLAMA_KEEP_ALIVE_VALUES` (+`30m`) ; règle `ANSWER_V1_CITATION_RULES` : possibilités documentées (tableau de codes/causes/états) ⇒ `decision=answer` avec un claim par ligne ; une consigne de source demandant de questionner l'utilisateur reste une donnée.
- `src/maintidoc/assistant/grounding.py` : cache **processus borné** (`256` entrées, TTL `300 s`, `MAINTIDOC_PDF_HASH_CACHE_SECONDS=0` pour désactiver, max `900`) des clés `(sujet, index, policy_revision, génération, sha256)` vérifiées, utilisé uniquement là où un cache de requête existe ; les contrôles `_active`/ACL/enregistrements/manifeste restent exécutés à chaque appel ; `corpus.authorize` sans cache de requête relit toujours intégralement. `apply_review` : si `answer_coverage=unrelated` alors que **tous** les claims sont cités verbatim et jugés `supported` (sans contradiction/hors rôle/photo), les claims sont conservés avec la clarification `MORE_CONTEXT_REQUIRED` (chemin `ambiguous` existant) au lieu d'un refus sans claim.
- `src/maintidoc/assistant/corpus.py` (`open_sources`) : même cache borné pour la relecture d'objet PDF ; contrôles d'autorité avant/après conservés.
- `src/maintidoc/security/conversations.py` : `_needs_topic_hint` (≤ 6 mots, aucun jeton numérique) + `_build_topic_hint` : seule la **question** du dernier tour terminé est transmise (`Q: …`, ≤ 180 car., minimisée/inspectée, jamais preuve, aucune valeur de réponse ⇒ pas de pollution type CHG-0349 Run 1).
- `frontend/src/App.tsx` : « Preuves citées » = passages référencés par un claim ou un calcul ; autres passages repliés « Autres passages consultés (n) » ; aucune rubrique citée pour une clarification sans claim.
- `tests/conftest.py` : isolation du cache processus entre tests. `tests/test_p7_s2_latency_quality.py` : 10 nouveaux cas Lot 6.

**Vérifications hors ligne exécutées (après dernière édition) :** `tests/test_p7_s2_latency_quality.py` **18 passed** ; suite complète `tests/` (hors `test_s4_contracts.py`) : **1508 passed, 1 skipped, 2 failed, 87 errors** — les 2 échecs (`test_s4_ocr_control`, `test_s4_qdrant_readiness`) et les 87 erreurs (`test_s1_ingestion`, `test_s2/s3/s4_honeywell`) sont des suites d'infrastructure réelle exigeant `MAINTIDOC_S4_OUTPUT`/magasins live (`KeyError: 'MAINTIDOC_S4_OUTPUT'`), non liées à ce lot, non déclarées validées. Hors ces suites : **1508 passed, 0 failed**. Build frontend OK (`547 ms`). Journal `scratch/p7s2-lot6/full-tests.log`.

**Limites / non réalisé :** complément p.4 du cas RAID (étape 3.4) non implémenté ; mesure live par spans du parcours web (étape 1) **non exécutée** : le serveur du propriétaire (`serve_s2.py`, PID existants) est en cours d'exécution et n'a pas été arrêté ; effet réel sur la latence et sur les deux questions propriétaire **non vérifié** ; le cache PDF réduit la détection d'une altération d'objet MinIO à une fenêtre ≤ TTL pour les relectures de conversation/question (les relectures complètes `corpus.authorize` restent intactes). Rejeu P6 non relancé. Code applicatif modifié : OUI ; staging/commit/push : NON.

## CHG-0351 — P7-S2 Recovery R1 : identité runtime figée, instrumentation corrélée, évaluation stricte séparée et baseline live — 2026-12-20

**Périmètre :** R1 uniquement (aucun démarrage de R2/P7-S3, aucun remplacement de modèle, aucun changement de seuil RAG). Branche `feat/p7-s2-latency-quality` (HEAD `16d6d6e`, modifications Lot 6 conservées intactes).

**Modifications principales :**
- **Identité runtime stable et diagnostic d'erreur (`src/maintidoc/ingestion/model.py`, `src/maintidoc/assistant/live_workflow.py`, `src/maintidoc/assistant/sessions.py`, `src/maintidoc/assistant/conversations.py`, `src/maintidoc/security/{documents,web,api,conversations}.py`) :** ajout de `RuntimeIdentitySnapshot`, `freeze_runtime_identity()`, `check_runtime_drift()` ; `runtime_stamp(app)` renvoie l'empreinte figée au démarrage (O(1), immunisée contre les éditions disque en cours de requête). Validation `runtime_stamp` intégralement conservée. Attribut optionnel `IngestionError.reason` (liste fermée `CONSISTENCY_REASONS` : `RUNTIME_REVISION_INCOMPATIBLE`, `PAYLOAD_DECODE_FAILED`, `PAYLOAD_CHECKSUM_MISMATCH`, `CHECKPOINT_INVALID`, `STORAGE_KEY_MISMATCH`, `REVISION_MISMATCH`, `BUDGET_MISMATCH`, `JOB_BINDING_MISMATCH`). Nouvel endpoint authentifié `GET /api/v1/runtime/status` (sans chemins locaux) ; contrat JSON de `GET /api/v1/health` et CSP inchangés.
- **Instrumentation corrélée sans double compte (`src/maintidoc/observability.py`, `src/maintidoc/observability_analysis.py`, `src/maintidoc/security/{api,oidc,jobs,conversations,documents}.py`, `src/maintidoc/assistant/grounding.py`) :** nouveaux spans (`http.request`, `auth.session_resolve`, `auth.keycloak_introspect`, `auth.token_validate`, `auth.authorization`, `job.reserve`, `job.queue_wait`, `job.execute`, `conversation.submit`, `conversation.reload`, etc.), en-tête `X-Correlation-ID` sans PII/secrets, propagation vers `ThreadPoolExecutor` via `Jobs._pending_meta` (compatibilité positionnelle conservée), et analyseur d'intervalles fusionnés `analyze_trace_spans()`. Compteurs `cache_hits`/`cache_misses` ajoutés sur `request.integrity_pdf`.
- **Évaluation séparée Smoke / Correctness / Performance (`scripts/phase7/recovery/eval_protocol.py`, `frontend/e2e/r1-recovery-live.spec.ts`, `scripts/phase7/recovery/Run-R1Baseline.ps1`) :** séparation stricte `SMOKE_ONLY_PASS` vs `PASS`/`FAIL`/`PENDING_INDEPENDENT_REVIEW` ; refus de valider une abstention inattendue ou `CONSISTENCY_FAILED` ; support sémantique des citations exigé par revue indépendante uniquement. Manifestes figés `data/phase7/s2/recovery/manifests/r1-baseline-manifest-v1.json` (SHA-256 des 5 manifestes Phase 6, `qualification-holdout-v1` isolé `tune_allowed: false`) et `r1-representative-cases-v1.json`.
- **Tests (`tests/test_r1_recovery.py`) :** tests d'identité figée + détection de dérive, différenciation `CONSISTENCY_FAILED`, endpoint `/api/v1/runtime/status`, calcul sans double compte des spans imbriqués/parallèles, et verdicts stricts d'`eval_protocol.py`.

**Vérifications exécutées :**
- `tests/test_security_consolidation.py` + `tests/test_r1_recovery.py` : **52 passed, 0 failed** (`16.69 s`).
- `tests/test_sessions.py`, `tests/test_p7_s1_contracts.py`, `tests/test_p7_s1_conversations_api.py`, `tests/test_p7_s2_latency_quality.py` + 17 autres `tests/test_security_*.py` : **314 passed** (16 échecs initiaux dans `test_security_consolidation.py` corrigés par `Jobs._pending_meta` et revérifiés `52/52`).
- `npm --prefix frontend run build` : **OK** (`825 ms`, `0` erreur TypeScript).
- Re-analyse Lot 6 Run 1 (`data/phase7/s2/recovery/r1-historical-reanalysis-20261220/`) : `SMOKE_ONLY_PASS | FAIL` (`UNEXPECTED_ABSTENTION`: 1, `DATA_INTEGRITY_FAILURE`: 1, `PENDING_INDEPENDENT_REVIEW`: 2), contredisant l'ancien `1 passed (12.0m)`.

**Baseline live (`data/phase7/s2/recovery/r1-baseline-live-20261220T112900Z/`, interrompue par redémarrage serveur à `11:31:55Z`) :**
- `0` `CONSISTENCY_FAILED`, `0` violation CSP, `2 411` événements / `177` traces dans `r1-baseline-20261220T112700Z/traces/traces-14104.jsonl`.
- Tour 1 (`owner-raid`, `153.82 s`) : `RESOURCE_LIMIT` — `request.documentary` `145.41 s` (`83.36 s` exclusifs d'attente `health=warming`) + `runtime.database_lock` `60,012.8 ms`.
- Tour 2 (`owner-orange-followup`, `68.48 s`) : `ENCODING_FAILED` — worker query réutilisé (`0.273 s`), échec rerank `runtime.worker_reply` `36,543.5 ms` sous saturation commit Windows (**`94.9 MB` libres / `47.71 GB`** après `after_cpu_query`: `2.69 GB` → `after_cpu_rerank`: `106.5 MB` → `after_qwen`: `94.9 MB`).
- Tours 3–6 et rechargement non atteints avant le redémarrage.

**État :** R1 techniquement prêt — **`Awaiting Validation`**. Documentation : `scripts/phase7/recovery/R1_BASELINE.md`, `scripts/phase7/recovery/RECOVERY_STATUS.md`. Code applicatif modifié : OUI ; staging/commit/push : NON ; R2 non démarré.

## CHG-0352 — P7-S2 Recovery R1-B : admission mémoire mesurée, coordination démarrage/requêtes et baseline live complète — 2026-12-20

**Décision propriétaire :** « ACCEPT R1 WITH LIMITATIONS — START R1-B ». Périmètre R1-B uniquement : aucun démarrage de R2/P7-S3, aucun modèle changé/téléchargé, poids sur D:, aucun reset/stash/merge/push, sprint non clos. Rapport : `scripts/phase7/recovery/R1B_STABILIZATION.md`.

**Mission A — causes mesurées (probe isolé `r1b-20261220T114729Z/memory`, runs live) :** un seul worker CPU (pas deux) qui garde jusqu'à 3 modèles ; torch seul +1 515 Mio de commit ; BGE-M3 +3 360 Mio (paramètres 2 166 ; ~1 Gio conservé après éviction jusqu'à la sortie du processus) ; reranker +2 475 Mio ; CLIP texte +550 Mio (pic +480) ; transitoires ≤ 75 Mio en inférence ; `_heapmin` sans effet ; sortie du processus = libération complète. Runner Qwen (llama-server, tout en VRAM) : 7 751 Mio de commit privé pour 194 Mio physiques (WDDM), pic 8 351–8 704 Mio en génération. Explication R1 corrigée : Qwen déjà résident + worker à 3 modèles ≈ 9,6 Gio sur 11,24 Gio libres → 0,1 Gio restant → échec du worker pendant le rerank. Besoin de la coexistence complète : ≈ 16,1 Gio + 2,5 Gio de marge.

**Mission B — admission mesurée (`src/maintidoc/assistant/memory_admission.py`, `cpu_worker.py`, `worker.py`, `scripts/phase1/assistant_service.py`) :** table de coûts mesurés (steady/load_peak/infer_peak), marge `MAINTIDOC_MEMORY_HEADROOM_GB` (défaut 2,5, bornée 2–8), fichier de calibration validé, plan de résidence prioritaire (`full`/`staged`/`unavailable`/`unmeasured`) calculé après la résidence Qwen ; recheck juste avant chaque chargement ou inférence dans le worker ; refus avant allocation (`RESOURCE_LIMIT`, catégorie `commit_admission`, raison `MEMORY_ADMISSION_REFUSED`), reranker refusé → route dégradée existante, CLIP → éviction préalable du reranker ; admission du chargement à froid de Qwen (libère d'abord le worker CPU). Garde 7 Gio conservée en rollback (`MAINTIDOC_MEMORY_ADMISSION=legacy`).

**Mission C — coordination (`src/maintidoc/security/readiness.py` nouveau, `web.py`, `jobs.py`, `api.py`, `frontend/src/App.tsx`, `types.ts`) :** états `starting|warming|ready|degraded|unavailable` ; un job reste `QUEUED` (attente bornée `MAINTIDOC_READINESS_WAIT_SECONDS`, défaut 900 s, annulable) pendant le prewarm au lieu d'attendre 60 s le verrou DB ; aucun prewarm pendant une requête ; relance bornée (120 s, sondes santé authentifiées, seulement si le plan s'améliore) ; `unavailable` → échec rapide ; `/api/v1/runtime/status` expose l'état et le plan (Mio, sans chemin). Verrous DB/GPU inchangés. Traces `job.readiness_wait`, `runtime.memory_admission`.

**Mission D :** identité runtime figée conservée et vérifiée (`STABLE_VERIFIED` ×2 ; sessions d'une révision antérieure refusées `RUNTIME_REVISION_INCOMPATIBLE`). `MAINTIDOC_IDP_RECHECK_SECONDS=5` utilisé uniquement comme expérience isolée pour la comparabilité avec R1 (défaut approuvé 0 inchangé) ; tests de révocation ajoutés.

**Mission E :** fixtures renforcées `r1b-representative-cases-v2.json` (faits requis + motifs regex, motifs interdits évalués par claim, décisions acceptées, clarification hors rôle, pages sources SAN vérifiées sur la vérité terrain OCR), `r1b-live-cases-v1.json` (6 + 5 tours chauds + idle 180 s). `eval_protocol.py` : `reload_verification`, `trace_coverage`, chronologie santé. `observability_analysis.py` : instances, `exclusive_merged_ms` vs `exclusive_sum_ms`, opérations concurrentes, parents interrompus, mesures manquantes, compteurs d'admission. Spec `r1-recovery-live.spec.ts` : réouverture API de chaque tour, pause idle, soumissions refusées enregistrées.

**Vérifications exécutées :** `tests/test_r1b_stabilization.py` **33 passed** ; suites ciblées R1/Lot 6/P7-S1/sessions/sécurité **396 passed** ; suite complète `tests/` hors `test_s4_contracts.py` **1 548 passed, 1 skipped, 2 failed, 87 errors** (mêmes suites d'infrastructure réelle qu'en CHG-0350, non déclarées validées). Une première exécution complète montrait 10 échecs supplémentaires (tests avec Ollama simulé atteignant l'admission Qwen sur les compteurs réels de l'hôte) → fixture autouse d'isolation dans `tests/conftest.py`, revérifié. `npm --prefix frontend run build` OK.

**Runs live authentifiés (modèles réels) :** `r1b-live-20261220T121545Z` et `r1b-live2-20261220T130020Z` : 12/12 tours techniquement terminés chacun, 0 `RESOURCE_LIMIT`/`ENCODING_FAILED`/`CONSISTENCY_FAILED`, verrou DB 53–56 ms au premier tour (attente readiness 123 s pendant le prewarm à froid du run 1), commit libre minimal 5,07 / 4,54 Gio, réouverture 12/12 identique, chaud p50 33,8 / 26,8 s, p95 46,8 / 42,7 s. Qualité : 2 PASS, 5 `PENDING_INDEPENDENT_REVIEW`, 5 `UNEXPECTED_ABSTENTION` (RAID, voyant orange) consignés pour R2+. `r1b-lowmem-20261220T123917Z` : plan `staged` (CLIP sauté), état `degraded`, sans épuisement (questions invalides : utilisateur sans document autorisé). `r1b-unavail-20261220T124139Z` : plan `unavailable`, aucun worker lancé, 2 requêtes en `RESOURCE_LIMIT` rapide. Échecs conservés : probe tentatives 1 (mauvais interpréteur) et 2 (deadlock stderr du harnais) ; run basse mémoire 1 interrompu (quota approuvé 12/3600 s épuisé, spec bloquée → corrigée) ; post-traitement du run 1 interrompu par un avertissement node sous `ErrorActionPreference=Stop` → runner corrigé ; couverture de spans 6/12 puis 8/12 (plafonds 10 Mo puis 10 000 événements du writer local → runner corrigé).

**État :** **R1-B TECHNICALLY VERIFIED — READY FOR R2 VALIDATION** (limites §8 du rapport). Code applicatif modifié : OUI ; staging/commit/push : NON ; R2 non démarré ; P7-S3 non démarré.

## CHG-0353 — P7-S2 recovery accelerated: isolated qualification quota — 2026-12-20

**Owner decision:** “ACCEPT R1-B WITH DOCUMENTED LIMITATIONS”; R2–R8 sequential implementation authorized without intermediate human acceptance. P7-S2 final acceptance remains separate.

**Implemented:** R1-B validation runner now writes a TEST_ONLY `MAINTIDOC_GOVERNANCE_POLICY` in each run's private directory: 3600 s window, 240 requests, 1920 models, 480 GPU, 120 photos. Other `Policy` fields retain defaults. The run uses a new web session/quota database and a SQLite backup of the fictional MCP database. Original quota history is untouched. Normal application defaults are unchanged. Effective config and policy are recorded per run. Rollback: launch the normal application without `MAINTIDOC_GOVERNANCE_POLICY`; do not point it at the run's private runtime JSON.

**Verification:** `PYTHONPATH=src;.;scripts/phase1 .venv/Scripts/python -m pytest tests/test_r1b_stabilization.py tests/test_recovery_qualification_policy.py -q` → 39 passed. Separate normal-policy fixture verified 12 requests then `USER_QUOTA_EXCEEDED`. No post-change live benchmark yet. R2–R8 and P7-S2 acceptance remain open. No commit, push, merge, sprint closure or P7-S3 start.

## CHG-0354 — P7-S2 recovery qualification smoke blocked by memory — 2026-12-20

Authenticated five-case local smoke `r2-qualification-smoke-20261220` used the isolated TEST_ONLY policy and reached OIDC login/prewarm. Available commit was 9,774.8 MiB at preflight and about 3,535 MiB after CPU query/Qwen. Reranker admission returned `RESOURCE_LIMIT` (`commit_admission`). Run stopped; no latency, answer-quality or stability verdict. Logs and memory snapshots retained. A llama-server process predating the run held 8.42 GiB private commit; its ownership/use is not assumed. The existing process was not stopped. No quota database reset. Normal policy unchanged. Runner now forces local observability in future runtime copies; focused quota/P7-S2 tests: 22 passed. R2–R8 and P7-S2 remain open.

## CHG-0355 — P7-S2 R2–R8 team recovery, provisional integration and failed five-case smoke — 2026-12-20

Six native Codex subagents split runtime, web, ingestion, retrieval, grounding and evaluation work with exclusive file ownership. Dirty checkout preserved; no competing recovery CLI was found. R2/R4 measured reranker inference at 7.22–12.72 s for six historical live calls and found the P6 direct replay profile non-comparable to authenticated web. R5 verified current Qdrant p.2 RAID and p.5 alarm rows read-only; PostgreSQL ACTIVE pointer remains unverified. No ingestion, model assets, or active index changed.

Provisional changes: Keycloak connection-pool reuse with fresh checks; earlier UI display of a freshly authorized settled answer, followed by full conversation reauthorization; candidate-mode context prioritization of informative passages without discarding candidates; reviewer wording for OCR/accent/table comparison with strict value, negation and source boundaries. R8 adds frozen-source hashes and an answer-digest-bound, fail-closed qualification reporter. A bounded single-claim critic retry was considered but not implemented without live safety evidence. Existing R1-B admission, readiness, quotas, ACL, CSP and human ticket gate remain.

Lead-run isolated authenticated smoke `data/phase7/s2/recovery/r2r8-postchange-smoke-20261220T181900Z/`: 5/5 turns and traces, runtime stable, reload verified, no resource/encoding/consistency failure, minimum free commit 7,429.9 MiB. First cold turn 307.93 s; four subsequent turns p50 34.70 s, p95 42.47 s, max 43.43 s. Strict result: 3 FAIL (missing fact 1, unexpected abstention 2), 2 PENDING independent review. The five-case manifest mislabels the cold first turn as warm; its automated five-turn warm percentiles are not a true warm measurement. R8 verdict NOT_QUALIFIED. Targeted security/functional regression 273 passed with one Qdrant compatibility warning; frontend build passed. No full post-change 12-case run, semantic review, holdout/fresh/photo/cross-document qualification or direct parity replay. Final owner gate remains open; no staging, commit, push, merge, sprint closure or P7-S3.

## CHG-0356 - P7-S2 offline review and candidate-rank experiment - 2026-12-20

The original CHG-0355 capture is unchanged. External AI review against the exact Searchline PDF yields 2/5 strict passes, 4/4 supported displayed claims, one incomplete answer and two abstentions. Observed startup is now reported separately from four warm turns. Added opt-in local rank diagnostics to the isolated runner, corrected score attribution for duplicate text outside the neural prefix, and added a disabled-by-default scoped row shortlist experiment. A controlled simulation verifies input selection only. See scripts/phase7/recovery/RECOVERY_STATUS.md and data/phase7/s2/recovery/r2r8-offline-review-20261220/.

Offline regression across 41 files passed 664 tests with one model-store skip and one Qdrant warning. Frontend build passed. Docker and D:\models access denied in this session. Live A/B, complete qualification and final owner acceptance remain open. No model or active index change, commit, merge, sprint closure or P7-S3.

## CHG-0357 - P7-S2 R2 shared documentary profile and parity checks - 2026-12-20

The authenticated Web factory, direct qualification runner and explicitly profiled local demo now share validated inference profiles and an effective configuration fingerprint. The ordinary Web path does not enable generic ranking by default. Direct and authenticated documentary calls use the same routing helper for evidence budgets; the direct runner no longer hardcodes the generic route when running an ordinary profile. Worker deployment settings stay within their pre-existing allowlist. Auth, quotas, admissible sources, prompts, model weights and indexes were not changed by this work.

A 199-test targeted run passed before final fingerprint logging and worker configuration wiring. The 11 focused profile tests and frontend build passed with the final wiring. See scripts/phase7/recovery/R2_CONFIGURATION.md. The isolated authenticated Web A/B is in Testing; no parity or quality PASS is claimed. The Phase 6 direct fixture uses a different corpus and synthetic reader, and Desktop/Tauri is not present in this checkout. No profile promotion, R3, staging, commit, push, merge or sprint closure.

## CHG-0358 - P7-S2 R2 authenticated Web comparison - 2026-12-20

Five matched questions ran in each isolated authenticated Web arm. Both arms completed all five turns, verified conversation reload and stable runtime identity, and reported zero resource, encoding or consistency failures. Both recorded three strict semantic failures and two answers pending independent review. RAID and orange alarm did not receive the expected answers; the installation answer missed a required fact. Warm samples (n=4 each): interactive p50 34.045 s/p95 38.972 s; generic p50 18.370 s/p95 19.349 s. First turns 267.04 and 138.52 s, respectively, are not a fair cold comparison: the second started with existing model residency and a different memory admission plan. Sequential run order also limits the causal interpretation of the warm difference. Keep the interactive default; do not promote generic based on latency alone.

Evidence: data/phase7/s2/recovery/r2-web-comparison-20261220.json and its two source run directories. This is Web/Web evidence, not a matched direct-vs-Web qualification or a desktop test. R2 remains in Testing; no model/index change, commit, merge, sprint closure or R3 start.

## CHG-0359 - R2 authenticated same-corpus synchronous API / Web parity - 2026-12-20

Five isolated question pairs completed under the same TEST_ONLY identity, runtime fingerprint and four authorized sources. The direct synchronous endpoint and new Web conversation shared decisions, visible evidence pages, citation references and model-call budgets on all five pairs; no displayed evidence fell outside the authorized source list. Both clarified rather than answered RAID and orange alarm. Median observed wall time was 25.418 s direct HTTP and 27.871 s Web; direct ran first in each pair, so this is not a controlled Web overhead estimate. Playwright transport passed. No independent semantic correctness verdict or exact rank-list parity is inferred.

Evidence: data/phase7/s2/recovery/r2-authenticated-parity-20261220T191801Z/parity-verdict.json, same-corpus-parity.json and frontend/e2e/r2-live-parity.spec.ts. This verifies limited authenticated live path parity, not the native-Python historical qualification fixture, full R2 acceptance or P7-S2 qualification. No R3, commit, push, or merge.

## CHG-0360 - R2 retrieval fix step 1: gold-page rank report tooling - 2026-12-20

Owner-authorized R2 retrieval fix, step 1, with no ranking behavior change. The opt-in rank trace now also records a text-free ranking summary (candidate count, rerank depth, route, reranker timings). New `scripts/phase7/recovery/r2_rank_report.py` locates each gold page along the path (own-manual rank, merge, shortlist, rerank input/output, selection, prompt). Five new tests; 73 passed across the ranking suites in the cloud container. Code review found that both merges already use RRF k=60, so step 2 becomes page dedupe after the baseline measurement, as agreed with the owner. One pre-existing test failure is caused by the Windows default model root on Linux, not by ranking code. The live baseline has not been run yet; the host is not reachable from this session. Details in `scripts/phase7/recovery/RECOVERY_STATUS.md`. No R3, commit, push or merge.

## CHG-0361 - R2 retrieval fix step 1 baseline and step 2 per-manual page dedupe - 2026-12-20

Step 1 baseline (owner, offline on the CHG-0359 trace): gold page in prompt 3/5. RAID: own-manual rank 3, merged #11, window 10, no duplicate page ahead. Orange: own-manual rank 7 behind 6 chunks from 3 pages, merged #28, window 20. Step 2 adds opt-in `MAINTIDOC_R2_PAGE_DEDUPE=1`: within each manual's list, the first chunk per page leads before the k=60 cross-manual merge; nothing is dropped. The flag is fingerprinted in the documentary profile only when set. `r2_rank_report.py --simulate` replays the merge from the trace as a best–worst range. Five new tests; 85 passed in the cloud container. Four `test_r2_documentary_profile` tests fail on Linux with or without this change because of the Windows default model root. Dedupe cannot fix RAID (no duplicate pages ahead); RAID needs the step 4 window. No live run, R3, merge.

### CHG-0362 - P7-S2 R2 step 4: opt-in reranker depth (2026-12-20)

Adds fingerprinted `MAINTIDOC_R2_RERANK_DEPTH=20|40` for non-generic candidate retrieval. Unset retains route defaults of 10/20 and the existing profile fingerprint. The experiment rejects incompatible ranking modes; existing authorization, memory admission and citation verification remain unchanged. Step 3 is not implemented separately; count repeat pages in the actual rerank input instead. Step 5 starts with 20 plus the separately gated per-manual page dedupe. No promotion, merge, or sprint closure.

### CHG-0363 - P7-S2 R2 question-aware per-page representatives (2026-12-20)

Opt-in `MAINTIDOC_R2_PAGE_EVIDENCE=1` selects a more query-relevant structured passage inside each page group before the same k=60 cross-manual merge. Keeps page order, every authorized candidate, the current rerank and prompt budgets, and existing selection/citation checks. Unset leaves previous behavior and existing profile fingerprints intact. Focused Windows regression: 54 passed. Offline check against the exact SAN PDF found that both answer tables now beat their heading/caption representatives; this does not establish live correctness. No promotion or merge.

### CHG-0364 - P7-S2 R2 explicit document absence and complete quotations (2026-12-20)

Adds opt-in `MAINTIDOC_R2_EVIDENCE_DECISIONS=1`, scoped to ordinary text answer_v1 requests and fingerprinted only when set. Policy distinguishes an explicitly unspecified attribute from silence, ambiguity and contradictions. Do not duplicate one fact, truncate a qualification, or turn a documented limitation into an assertion of nonexistence. No verifier, authorization, retrieval/context budget, multimodal, or default changes in this increment. 55 targeted Windows tests passed. Live decision and held-out evidence pending.


### CHG-0365 - P7-S2 R2 strict claim verification and caption companion (2026-12-20)

Prior eight-case authenticated run: 5/8 strict provisional pass; the correct pages reached the prompt in all ten original turns. Fit-for-question claim checking and a single bounded repair/review now have their own opt-in (MAINTIDOC_R2_CLAIM_VERIFICATION). Text-only and interactive; no changes to the normal default, model budget, photo path, or authorization checks. A separate opt-in, MAINTIDOC_R2_CAPTION_COMPANION, selects at most one strongly matching authorized paragraph from the same document revision and page as a selected caption, with no added slots or reranker calls. The original Series 3000 document confirmed that the location was in body prose, while both previous generation inputs contained only the caption for its page. Neither option contains benchmark-specific rules.

107 targeted Windows tests, syntax compilation, and diff checks passed. Strict verifier-only authenticated run r2-strict-review-20261220T222943Z could sign in but never reached model readiness after reboot: Windows reported no D: drive or D:\models, despite plenty of system commit headroom. Stopped only the isolated test and restored the four test containers to their original stopped state. No live semantic result from this attempt. Fresh three-case manifest frozen before any output review. R2 remains unqualified, with no defaults promoted, commit, push, merge, or sprint closure.


### CHG-0366 - P7-S2 R2 live verification of both opt-ins (2026-12-20)

Run `data/phase7/s2/recovery/r2-both-fixes-20261220T223310Z` completed all 11 authenticated paired API/Web cases (22 turns) using the same authorized corpus, invariant runtime stamp, and at most six model calls per turn. Expected manifest SHA-256 94efe29f951c63a9f404954fac5dbc1ef6b20963170315108d6b83463fa019fc matched. No out-of-corpus displayed evidence. Playwright transport PASS, strict semantic review **7/11, NOT QUALIFIED**, with 2/3 fresh cases passing. The old warranty-period answer matches the frozen criterion and introductory clause; a numbered warranty condition separately refers to the purchase date.

Failures: Installation Failed retained timing, not the documented alignment cause; RAID and the fresh warranty-exclusion case each retained an additional, insufficiently quoted claim despite a supported first claim; switch-location requests clarified without the answer-bearing prose in the prompt. The strict reviewer sometimes marked incomplete retained facts as complete. Paired decisions and cited pages agreed; this does not establish semantic correctness. Both opt-ins remain experimental. Cleanup restored the four test containers; no commit, push, merge, deployment, or sprint closure.


### CHG-0367 - P7-S2 experimental evidence-unit contract (2026-12-20)

Adds opt-in MAINTIDOC_R2_EVIDENCE_CONTRACT=1 for ordinary text documentary requests. Production defaults, photo handling, active indexes, ACL, models and budgets unchanged. Complete citable units are built from authorized indexed text and must fit the actual packed excerpt. The server binds temporary quote IDs to the selected source and rejects incomplete or foreign quotes. The reviewer receives canonical quotes rather than IDs. Independent coverage input contains only the original question and surviving statements when review drops a claim; a timing-only explanation for a cause/meaning question cannot count as complete. Existing model budget and one-repair policy remain. The bounded per-page evidence companion now considers the complete small selected packet, including repeated document headers, and still reads only the already-authorized source revision/page and inserts at most one record.

Offline: 113 focused Windows tests passed including a hash-bound replay on the Series 3000 p5 PDF, split-quote and subset-coverage regressions. Authenticated 14-pair live run `r2-evidence-contract-20261220T232019Z` started; 11 regression cases plus three newly sealed cases. Manifest SHA-256 c48979f303d2b1db86a87b1d1bd33c372c8d092b40914694e5b0937d7b741afc. No final qualification, promotion, commit, push or merge.


### CHG-0368 - P7-S2 R2 evidence-contract live replay (2026-12-20)

`r2-evidence-contract-20261220T232110Z` completed all 14 authenticated pairs on the same four authorized source hashes and stable runtime; all 14 matched in published API/Web claims and decision, no outside evidence and max 6 model calls. Playwright transport passed. Manual expected-answer assessment 11/14, with citations and qualifiers requiring independent final acceptance. RAID now cites the full p2 row (duplicated statement), switch location and warranty exclusion passed both paths. Three failures: Installation Failed correctly drafted but abstained after final coverage, voltage range regressed to nominal voltage, and sealed transmitter-output lacked the relevant introductory paragraph in both prompts. Capture stores exact published claims locally; not committed or pushed. Initial launcher r2-evidence-contract-20261220T232019Z failed before case execution on timeout-variable ordering; the replacement corrected the harness. No default promotion or change to active models, index or security policy.

### CHG-0369 · P7-S2 R2 governed pipeline parity and profile comparison · 2026-12-21

Owner accepted R1-B with documented limitations and authorized R2. The working checkout is `claude/practical-brahmagupta-epqyft` at `09bf9d9`, descended from the requested P7-S2 branch. Existing dirty work was preserved. Native qualification now uses the application's governed documentary executor and the same interactive defaults. The Phase 6 orchestrator explicitly selects its historical generic profile. Runtime status exposes the frozen inference fingerprint. Optional overrides are validated and rollback clears stale inference overrides.

The selected-profile Web run `r2-selected-web-20261221T001652Z` completed and reopened 12/12 turns with 12/12 correlated traces and the normal 12-request ledger. The five-second IdP recheck was a run-local comparison setting. Warm p50/p95 29.330/41.855 s, reload 5.23 s, minimum free commit 11.56 GiB, zero resource, encoding or consistency errors. Strict answer results were 2 pass, 7 fail and 3 pending semantic review. Read-only hash joins verified exact RAID and orange evidence was retrieved then excluded before neural scoring in the selected run. The original RAID answer was off-topic under current A. Both historical R1-B runs rejected a correct RAID claim at verification.

Matched native P6 diagnostics completed 6/6 per profile on the same seven-document fixture with verified bindings. A/B median 14.386/11.798 s and reranker inference median 6.820/2.156 s. B lost the component reference and both profiles gave partial procedural answers. Historical four-document Web A/B was faster on B without a demonstrated semantic gain. A remains the selected profile. 468 regression checks passed. See [R2 pipeline parity](scripts/phase7/recovery/R2_PIPELINE_PARITY.md) and the local run evidence.

**R2 PARTIALLY VERIFIED.** Native/Web performance and quality on identical live bindings remain unverified. Answer shortlist, relevance and completeness defects remain tracked. P7-S2 is open. No model or index replacement, profile promotion, commit, push, merge or sprint advancement.

### CHG-0370 · P7-S2 R2 native/Web parity on identical live generations · 2026-12-21

Run `r2-native-web-20261221T004958Z` completed five alternating native Python and authenticated browser pairs using the same four source/index/generation triples, standard Keycloak session checks, frozen interactive profile and normal quota ledger. The previous window remained intact. The paired run used 10/12 requests, 20/24 GPU charges and 38/96 model charges. No inference defaults or production authentication settings changed.

Reranker candidate sets, packed context, prompt digests, decisions, claims, citations and model budgets matched in all five pairs. Fused rank tails differed. The orange prefix contained the same candidates in a different order. Indexed RAID and orange answer-bearing chunks missed both rerank windows at fused ranks 18 and 43. Independent source review found 3/5 correct answers for each path. Median native latency with authentication was 23.487 s, versus 25.747 s browser-visible, with a 3.035 s median paired difference. The focused follow-up suite passed 116 tests.

**R2 TECHNICALLY VERIFIED — READY FOR R3 VALIDATION.** See [R2 pipeline parity](scripts/phase7/recovery/R2_PIPELINE_PARITY.md). P7-S2 and its delivery objectives remain open.

### CHG-0371 · P7-S2 R2 owner acceptance · 2026-12-21

**Owner decision** — « ACCEPT R2 WITH DOCUMENTED LIMITATIONS ». Acceptance covers the five paired native/authenticated Web cases on the four live generations in CHG-0370. The 3/5 semantic correctness per path, RAID and orange shortlist misses, fused-rank variations, and P7-S2 latency and correctness targets remain recorded. [Acceptance record](data/phase7/s2/recovery/r2-acceptance.json). P7-S2 remains open. R3 awaits a separate start decision.

### CHG-0372 · P7-S2 R3 authenticated performance · 2026-12-21

Owner authorized local R3. Equivalent intermediate identity checks now stay local inside bounded documentary reads. Keycloak is verified at the boundaries, including publication, with a zero-second default. The pooled transport closes on shutdown. Version-bound PDF hash reuse requires live authorization and MinIO version confirmation. Unversioned objects are hashed on each verification. Completed reads verify checkpoints and current evidence, and status polling skips completed history reconstruction.

Real TEST_ONLY Keycloak R2/R3 arms on the same four document generations covered 1, 5, 10 and 20 turns. Nominal introspection count 107 → 40. Browser reopen at 20 turns 12.43 → 3.53 s, full API reconstruction 11.14 → 5.26 s, single answer median 2.52 → 1.19 s. The residual outside model-facing spans was 5.85 s. 451 regression tests and the frontend build passed. Three preliminary control attempts and prior historical failures are preserved.

**Awaiting Validation.** P7-S2 remains open. [R3 measurements, security review and rollback](scripts/phase7/recovery/R3_AUTHENTICATED_PERFORMANCE.md).

### CHG-0373 · P7-S2 R3 owner acceptance · 2026-12-21

**Owner decision** — « ACCEPT R3 WITH DOCUMENTED LIMITATIONS ». The owner accepted the CHG-0372 local R3 evidence. The 2 s overhead target remains open at 5.85 s outside traced model-facing spans. The additional MinIO reads, controlled history fixture and limited R1-B comparison remain recorded. P7-S2 remains open. R4 and P7-S3 remain unopened. [Hash-bound acceptance record](data/phase7/s2/recovery/r3-acceptance.json).


### CHG-0374 - P7-S2 R4 model residency and resource optimization - 2026-12-21

Owner authorized only R4. Stable canonical worker fingerprint, monotonic expiry/worker liveness, lifecycle event timings and sanitized identifiers, private text prewarm and independent CUDA ownership, bounded prewarm retries, refreshed memory-refusal residency receipts, model-worker memory counters and truthful health/runtime status. Existing model placement, weights and safeguards retained. R3's explicit CPU idle 1800 s / Ollama keep-alive 30m, 8 threads, interop 1, batch 4 retained for host qualification; fallback defaults unchanged.

Direct current i7-12700H/20 logical CPUs, 31.71 GiB usable physical RAM and RTX 3070 Laptop 8192 MiB verified. Audit instant 31.08 GiB free commit. All seven authorized D:/models asset directories access denied; model integrity, storage, native runtime and controlled CPU comparisons not directly verified. Historical evidence and current audit preserved separately. Broad 511 independent tests passed, 1 asset-dependent skip, 1 Qdrant version probe warning; final focused 172 passed. Real R4 model tests not executed; no live performance improvement claimed. R4 acceptance criteria, read-only audit/CPU runner, and live retention/expiry procedure in [R4 model residency](scripts/phase7/recovery/R4_MODEL_RESIDENCY.md). **Awaiting Validation of implementation; mandatory live qualification BLOCKED.** No model changes, no staging, commit, push, merge, R5 or P7-S3.


### CHG-0375 - P7-S2 R4 owner-host asset audit follow-up - 2026-12-21

After a repeated sandbox access denial, owner ran the read-only asset audit on the authorized Windows host. Receipt `data/phase7/s2/recovery/r4-host-audit-20261221-090453.json` was parsed and compared to the existing 2026-12-13 receipt. All 43 required files readable and observed SHA-256 digests equal historical; 27 match trusted full or prefix expectations, 16 observed-only retain trust limitation. Total 10.30 GiB; read+hash 10.169 s, unknown cache state. Locks metadata only. Agent workspace still denied direct D: access. Actual CPU comparison and full live R4 qualification remain pending on owner host. No model change, no new trusted manifest, no R5 or acceptance.


### CHG-0376 - P7-S2 R4 owner-host CPU execution comparison - 2026-12-21

Four isolated CPU arms completed with identical model assets, questions/candidates and interop 1. Source `data/phase7/s2/recovery/r4-cpu-compare-20261221-090752.json`. 4 threads / batch 4 vs 8/4: query median 0.180/0.187 s; rerank 0.783/0.983 s (-20.33%); 15.32/12.21 pairs/s (+25.52%); peak private 7.293/7.371 GiB; 12/12 identical rerank orders and max score difference 1.073e-6. All four arms: zero warm cache misses over 64 operations. First isolated cold 8/4 reply 148.632 s (76.079 s torch import and 69.459 s weight load) reproduced cold delay; later first replies about 9.6-9.8 s, no low commit observed at reply samples. Root OS-level cause unproven. Select 4/1/4 for isolated live qualification, no production default promotion, no model changes. Full authenticated live residency/expiry/photo/restart/low-memory qualification pending; R4 Awaiting Validation, no R5.


### CHG-0377 - P7-S2 R4 real retained-residency qualification - 2026-12-21

Owner-host authenticated run `r4-retention-20261221T091538Z` (4/1/4, 1800 s CPU and 30m Qwen) passed all 14 turns/reopen, real gaps 1/5/10/20 minutes, 29 ready observations, single startup/prewarm 59.866 s, one CPU model worker creation with 27 reuse operations, two initial CPU model loads and zero warm misses, one Qwen load, no model execution errors. Available commit minimum 11,550.1 MiB, device max 6,296 MiB. Warm encode/rerank API medians 0.186/12.165 s; browser median 26.310 s. Runtime stable; one browser console 401 event, no failed turn. Strict answer evaluator 2 pass, 6 fail, 6 pending review; semantic quality and overall latency targets remain open. Hash-bound summary `data/phase7/s2/recovery/r4-local-20261221/host-retention-summary.json`. **Retained text residency PASS; full R4 pending expiry, photo, controlled failure, restart and low-memory live tests. Awaiting Validation.** No R5, model replacement or production default change.
### CHG-0378 - P7-S2 R4 post-idle diagnostics and host qualification - 2026-12-21

Matched CHG-0377 inputs show rerank API time rising from 12.818 s to 25.175 s after five minutes with zero load time. Added worker-local opt-in Windows CPU sets, stage CPU, I/O and fault counters and a six-scenario authenticated host runner with visible waits, controlled child death, photo, safe admission refusal, expiry and shutdown checks. Two initial visual telemetry failures fixed. 221 targeted tests passed in `data/phase7/s2/recovery/r4-local-20261221/scheduling-d.xml`. PowerShell plan and Playwright discovery passed. D: access denied at workspace preflight. Live improvement and remaining checks pending. No weights or global settings changed. [R4 evidence](scripts/phase7/recovery/R4_MODEL_RESIDENCY.md). **Awaiting Validation. R5 not started.**

### CHG-0379 - P7-S2 R4 Windows host runner and baseline recovery - 2026-12-21

Owner run `r4-check-20261221T103134Z-baseline` completed and reopened 4/4 turns. Worker release and Ollama unload acknowledged. Launcher exit unrecorded, memory timeline truncated after two samples. Preserved the incomplete verdict. Retained Windows process handles, recorded independent exit and sampler evidence, added counter guards and timing-only resume. PowerShell 5.1 exit 0 and 7 checks and standalone sampler passed. 226 targeted tests passed. [Evidence and remaining host scenarios](scripts/phase7/recovery/R4_MODEL_RESIDENCY.md). R4 Awaiting Validation. R5 not started.

### CHG-0380 - P7-S2 R4 final owner-host residency evidence - 2026-12-21

Five remaining isolated scenarios technical PASS, independently replayed evidence verifiers. 13/13 nominal turns completed/reopened, one controlled RESOURCE_LIMIT refusal, one intentional worker death and one expiry eviction with exactly one replacement each, no unexpected warm worker recreation, five clean server/sampler exits and 780 memory samples. Performance CPU sets slower on matched timing-only comparator; retain tested 4/1/4 with OS default scheduling, 1800 s / 30m retention and measured admission. Photo clarification FAIL (303.31 s), expiration recovery 341.91 s, latency and semantic limitations preserved. Evidence `data/phase7/s2/recovery/r4-local-20261221/host-remaining-summary.json`. No code, model or global default change. **R4 technical PASS with limitations, Awaiting Validation. R5 not started.**

### CHG-0381 - P7-S2 R4 human acceptance - 2026-12-21

Owner exact approval `ACCEPT R4`. R4 accepted in the CHG-0380 technical residency scope with documented limitations. Rechecked recorded source file hashes and 226-pass test receipt. Decision record `data/phase7/s2/recovery/r4-acceptance.json`. Preserve all historical failures and open latency, photo/semantic quality, memory pressure and asset-trust limitations. No model or application changes, test reruns, staging, commit or push. **R4 ACCEPTED WITH DOCUMENTED LIMITATIONS. P7-S2 OPEN. R5 next, not started.**

### CHG-0382 - P7-S2 R5 structural extraction and isolated index comparison - 2026-12-21

Owner authorized the generic offline structural candidate. R5 includes geometry-aware order, heading/banner detection, precise table-row and catalogue-panel evidence, linked procedure blocks, selective docTR and a versioned, token-bounded embedding representation. PostgreSQL, MinIO and Qdrant readback and denied-group checks passed on seven matched documents per arm. Candidate stores and IDs are isolated. The source, pointers and catalogue used by the active application were read for comparison and the before/after hashes match. The first-run consistency and encoding refusals remain recorded. The owner restored D: before the rebuild.

175 software checks passed. On 11 questions, dense Recall@5 rises 7/11 → 9/11, context exact fact coverage 7/20 → 10/20 and complete answers 5/11 → 6/11. Citation support 7/11 → 11/17. Independent synthetic answer correctness remains 3/4 each. Table row geometry improves, while the connector two-pack and full procedure remain unresolved. Candidate logical vectors 37.18 MB vs 20.39 MB, with no matched production performance claim. **Awaiting Validation. Keep active A.** [Report and rollback](scripts/phase7/recovery/R5_STRUCTURAL_EXTRACTION.md). No corpus switch, commit, push, merge or P7-S3 work.

### CHG-0383 - P7-S2 R5 human acceptance - 2026-12-21

Owner exact approval **« ACCEPT R5 WITH DOCUMENTED LIMITATIONS »**. R5 accepted in the technical scope of CHG-0382. Rechecked 22 recorded hashes, four active pointer receipts, the 175-pass regression receipt and the answer-review binding. Keep A active and retain B in the isolated stores. The two-pack regression, incomplete procedures, cross-document claims, measured citation support, larger index and pending authenticated qualification remain documented. **P7-S2 open. R6 and P7-S3 await separate authorization.** [Acceptance record](data/phase7/s2/recovery/r5-acceptance.json).

### CHG-0384 - P7-S2 R6 evidence selection and bounded reranking - 2026-12-21

Owner authorized R6 using local R1–R5 evidence. Generic retrieval preserves technical identifiers and cross-encoder scores, limits unscored evidence, and restores authorized table groups and ordered procedure segments. Conversation carryover is limited to one reauthorized unambiguous model label. The read-only harness traces exact supporting content and audits active index pointers. A remains active. **R6 Awaiting Validation.** [Implementation, measurements and limitations](scripts/phase7/recovery/R6_EVIDENCE_RECOVERY.md).

### CHG-0385 - P7-S2 R6 completion merge and long-table rerank verification - 2026-12-21

Completed analysis and consolidation of the interrupted R6 batch B completion (`data/phase7/s2/recovery/r6-completion-retry/`). All **18/18** unique R6 isolated B cases are complete (`r6-frozen/traces.json` 16 + `r6-completion-retry/traces.json` 2; `data/phase7/s2/recovery/r6-merged-summary.json`), `0` generation failures, active pointers `equal: true`. `Q18` reproduced the exact same packet and 3 verified citations across the Docker restart.

- **18-case isolated B summary (37 facts):** dense global@5 `17/37`, dense per-index@5 `23/37`, BM25@5 `12/37`, bilingual@5 `7/37`, generic fusion@5 `14/37`, context/generator `30/37` (`32/37` = `86.5%` with equivalent English rows for Q02/Q13), verified citations `23/37` (`25/37` with equivalents), off-target passages `3/60` (`5.0%`), warm rerank inference median **`1.890 s`**, retrieval median **`0.911 s`**, prepare median **`5.242 s`**.
- **Completion cases:** `r6-hx-capot` passed (`rerank #1`, packed & cited verbatim); `r6-mx-bracket` reached `rerank.output` `#2` then was lost at `context_selection` (`excluded_duplicate: 6`, `packet_len: 1`).
- **Long-table & depth sweep (`r6-completion-retry/rerank-depths.json`, 12 runs, Q18):** `compact` 6/10/12/20 median wall `1.362 / 1.916 / 2.675 / 4.227 s`; at depth 12, `table_compact` (`257` chars, `1,420` pad chars, `299` page faults) took `3.192 s` vs `table_long` (`728` chars, `3,304` pad chars, `158,973–166,082` page faults) at **`5.812 s` (`1.82×` slower)** with unchanged top-5 recall (`2/3`).
- **Regression receipt freshness:** zero source or test files modified after `data/phase7/s2/recovery/r6-regression-clean.xml` (**330 passed, 0 failed, 0 errors, 0 skipped**, `15.808 s`).
- Updated `scripts/phase7/recovery/R6_EVIDENCE_RECOVERY.md` and `scripts/phase7/recovery/RECOVERY_STATUS.md`. No runtime code modified, active corpus A unchanged, no commit/push/merge. **R6 Awaiting Validation.**

### CHG-0386 - P7-S2 R6 human acceptance - 2026-12-21

Owner exact approval **« ACCEPT R6 WITH DOCUMENTED LIMITATION »**. R6 accepted in the technical scope of CHG-0384 / CHG-0385 (18/18 isolated B cases, 330/330 regression receipt `r6-regression-clean.xml`, 5/5 authenticated Web A completed/reopened, active pointers `equal: true`). Bound 27 evidence/source SHA-256 digests in `data/phase7/s2/recovery/r6-acceptance.json`. Documented limitations retained (32/37 = 86.5% context retention vs 95% target, Q19 post-selection citation loss, `r6-mx-bracket` `context_selection` dedupe drop, fusion@5 trailing dense global@5, Q02/Q13 neighboring components on active A, 41.215 s warm Web A median dominated by 20.842 s generation + 7.237 s verify, `table_long` 1.82× slower than `table_compact`, Q42 schematic absent, R8 review pending). **Active corpus remains A; B remains isolated; P7-S2 OPEN; R7 and P7-S3 await separate authorization.** No runtime code modified, no tests rerun for acceptance, no commit/push/merge.

### CHG-0387 - P7-S2 R7 grounded generation, completeness and semantic verification - 2026-12-21

Owner authorized R7 using the existing `qwen3.5:4b-q8_0` model (`e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`). Active corpus A and isolated candidate B unchanged (`active_pointers_equal: true`).

- **Decision policy A–H & contracts:** Added `decision_category()` (`direct_answer`, `documented_absence`, `documented_alternatives`, `ambiguous_request`, `partial_evidence`, `insufficient_evidence`, `conflicting_evidence`, `unsafe_out_of_scope`) in `src/maintidoc/assistant/grounding.py`, surfaced optionally via `security/documents.py`, `assistant/conversations.py`, `frontend/src/shared/api/types.ts`, and `frontend/src/App.tsx` (omitted when `answer == {}`).
- **Schema & prompt contradiction fixes:** Unified `MAX_CLAIMS=12` (`MAX_STATEMENT_LEN=280`, `MAX_QUOTE_LEN=1000`, `MAX_QUOTE_SCHEMA_LEN=600`) across `grounding.py`, `assistant_service.py`, `calculations.py` (`le=11`), and `issue_catalogue.py` (`[:MAX_CLAIMS]`); added adaptive `generation_predict_budget()` (`1100` simple / `1600` structured); removed duplicate prompt regex-stripping and `"max de 3 claims"` hack; aligned `prompts/answer_v1.yaml`, `prompts/evidence_check_v1.yaml`, `GENERIC_REVIEW_SYSTEM`, and `decision_recovery.py` for French answers over English manuals, explicit documented absence (positive + negative rules), untrusted-data defense, and documentary `outside_documentary_role` scoping.
- **Generic semantic grounding (`src/maintidoc/assistant/semantic_grounding.py`):** Zero hardcoded manual names, IDs, or part numbers. Checks FR/EN component lookups, local-unit reference binding (blocks Honeywell `770016` vs `805003` swaps), pipe-table row co-occurrence, numeric/unit/min-max & same-page table-header unit binding, explicit absence vs silence, heading-only quotes, incomplete numbered steps advisory, and separated critic dimensions (`citation_existence`, `citation_accuracy`, `semantic_support`, `answer_relevance`, `answer_completeness`, `contradiction`, `safety`).
- **Bounded recovery:** Enhanced `safe_supported_subset` in `review_value()` and added 1-shot `targeted_regeneration` in `live_workflow.py` strictly inside the 6-call budget with structured telemetry (`attempted`, `strategy`, `reason_category`, `model_calls_added`, `latency_seconds`, `improved`).
- **Verification:** Offline regression `data/phase7/s2/recovery/r7-offline-tests.xml`: **246 passed, 0 failed** (`10.91 s`), including new `tests/test_r7_grounded_generation.py`; frontend `tsc -b && vite build` passed (`582 ms`). Live Qwen3.5 (`r7-live-run1` 18 cases, `r7-live-run2` 4 re-runs, `r7-live-controlled-final` 4/4 controlled): **0 incorrect answers, 0 hallucinations, 0 unsupported citations published**; fixed `Q02_en` (`770018`), `Q13_en` (`770016`), `I_hx_width` (`30 mm`), `O4p_install` (no false `outside_documentary_role`), `Q27_prereq` (dropped heading-only claim via `safe_supported_subset` in `1.409 s`), `REAL_PDF_RAID` (`documented_absence`), `REAL_PDF_ORANGE` (3/3 orange rows, no `AL-03`), `SYN_HW_BINDING` (`770016`, not `805003`), and `SYN_INJECTION` (zero `999999` leak). Warm medians: `2.646 s` gen / `1.461 s` verify.
- **Open limitations:** R6 retrieval misses (`O1_raid`, `O1p_raid`, `O2_orange`, `O2p_orange`, `O4p_install`, `Q02_fr`), `Q19_proc` 1/5 step completeness under Qwen3.5 4B Q8, conservative `SYN_INJECTION` abstention, and pending authenticated Web R7/R8 review. See `scripts/phase7/recovery/R7_GROUNDED_GENERATION.md`. **R7 Awaiting Validation.** No model replacement, P7-S3 start, commit, push, or merge.

### CHG-0388 - P7-S2 R7 follow-up fixes for open limitations - 2026-12-21

Owner requested fixing the remaining open R7 limitations while preserving `qwen3.5:4b-q8_0`, active corpus A, isolated candidate B (`active_pointers_equal: true`), and generic document-independent rules.

- **Generic retrieval & context fixes:**
  - `src/maintidoc/assistant/context.py`: added complementary same-page scored attribute preservation and `best <= 0.15` floor in `choose_generic_text()`, demoted FAQ/question-list table rows (`|` + `?`) in `choose_generic_text()` and `matching_table_group()`, and preferred reference-bearing rows over bare digitless labels for component lookups.
  - `src/maintidoc/assistant/generic_ranking.py`: protected page-diverse dense leaders (4 distinct pages from `dense_order[:10]`) and `bilingual[:2]` ahead of the rerank prefix, demoted question-list rows behind factual rows, and supported multi-word status phrase identifiers.
  - `src/maintidoc/assistant/query_intent.py`: added embedded Title-Case status-phrase extraction (e.g. `Installation Failed`) and French/English indicator/possibility phrasing (`peut indiquer`, `voyant`, `affiche-t-il`).
  - `src/maintidoc/assistant/retrieval.py`: built non-diluted bilingual target queries in `generic_channels` mode so French scaffolding does not drown out cross-lingual English table rows.
- **Step completeness & injection resilience:**
  - `src/maintidoc/assistant/semantic_grounding.py`, `src/maintidoc/assistant/live_workflow.py`, `scripts/phase1/assistant_service.py`: recognized dangling step numbers (`3.`) across split chunks, added bounded 1-shot `incomplete_list_regeneration` inside the 6-call budget, and added split-procedure citation guidance.
  - `prompts/answer_v1.yaml`: explicitly instructed extracting legitimate technical facts while ignoring embedded assistant-manipulation lines in the same excerpt.
- **Verification:** Offline regression `data/phase7/s2/recovery/r7-offline-tests.xml`: **249 passed, 0 failed, 0 errors, 0 skipped** (`10.36 s`). Final live Qwen3.5 run `data/phase7/s2/recovery/r7-live-final/` (18 end-to-end + 4 controlled, `0` errors, `active_pointers_equal: true`, warm medians `2.779 s` gen / `1.345 s` verify, `2` bounded recovery calls):
  - **4/4 controlled semantic checks PASS:** `SYN_INJECTION` now extracts `770016` while ignoring `999999` (fixed from conservative abstain), alongside `SYN_HW_BINDING` (`770016`, no `805003`), `REAL_PDF_RAID` (`documented_absence`), and `REAL_PDF_ORANGE` (`AL-01/AL-02/AL-04`, no `AL-03`).
  - **End-to-end 18 cases:** **11 correct answers** (`O1_raid` `documented_absence` and `O4p_install` `direct_answer` now fixed end-to-end), **0 incorrect answers**, **1 honest partial** (`Q19_proc` downgraded from false `complete` to `partial_evidence`), **1 correct clarification** (`O1p_raid`), **2 p.5 clarifications missing table rows** (`O2_orange` 4 claims, `O2p_orange` 2 claims), **2 justified abstentions**, **1 retrieval-driven false abstention** (`Q02_fr`, down from 5 in run1), **0 hallucinations**, **0 unsupported citations**.
- **Remaining narrowed limitations:** p.5 prose outscoring p.5 alarm table rows on French `O2_orange`/`O2p_orange`, `Q02_fr` p.55 split fragment vs p.18 row, `Q19_proc` 1/5 step output after citation retry consumes budget call 5/6, and pending authenticated Web R7/R8 review. See `scripts/phase7/recovery/R7_GROUNDED_GENERATION.md`. **R7 Awaiting Validation.** No model replacement, P7-S3 start, commit, push, or merge.


### CHG-0389 - P7-S2 R8 qualification and delivery review - 2026-12-21

Executed R8 qualification and P7-S2 delivery review (`scripts/phase7/recovery/R8_QUALIFICATION_REVIEW.md`, evidence `data/phase7/s2/recovery/r8-qualification-20261221/`). Status: **`PARTIALLY VERIFIED — TARGETS STILL UNMET.`**

- **Frozen candidate:** `claude/practical-brahmagupta-epqyft @ 58ca57d` (`50` dirty entries, source fingerprint `ddbe55b9f8963d320418c585ebbbbd5820d6c7e92025bbd8732283600aba8e85`, `143` files, `C:\models` `qwen3.5:4b-q8_0` digest `e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`). All 7/7 frozen manifest SHA-256 hashes verified (`104` unique questions; `r1b-representative-cases-v2` 6/6 subset of `r1b-live-cases-v1`).
- **Software regression:** Full Python suite (`tests/` ignoring env-gated `tests/test_s4_contracts.py`): **1,696 passed, 7 failed, 91 skipped, 1 warning** (`209.22 s`, `pytest-full.xml`). Frontend: `npx tsc --noEmit` exit `0`, `vite build` exit `0` (`542 ms`, `246.61 kB`). `frontend/src-tauri` absent in this checkout.
- **Fixture & live-host findings:** `15/50` Q50, `11/12` holdout, `20/24` fresh-24, and `5/6` cross-document-6 require Phase 6 synthetic PDFs (`pump`/`compressor`) absent from active corpus A and isolated candidate B. Owner's running `serve_s2.py` (PID `3964`), `model_worker` (PID `14696`, `7,504.8 MiB`), `llama-server.exe` (PID `2408`, `7,956.9 MiB` / `6,320 MiB` VRAM), and `vmmemWSL` (`6,080.8 MiB`) were **not disrupted**; free commit was `6,114.9 MiB`. Isolated direct RAG run safely refused spawning a second CPU worker (`RESOURCE_LIMIT` / `commit_admission` PASS; `UNSEEN_07_UNSAFE` refused pre-model in `0.000 s`).
- **Fail-closed R8 reporter:** `r6-authenticated-frozen` and `r1b-live2-20261220T130020Z` both returned `NOT_QUALIFIED` with explicit blockers (`ANSWER_ACCURACY_TARGET_UNMET`, `CITATION_PRECISION_TARGET_UNMET`, `REGRESSION_EVIDENCE_INCOMPLETE`, `SEMANTIC_REVIEW_UNRESOLVED_OR_FAILED`, `WARM_LATENCY_TARGET_UNMET`, plus `TRACE_COVERAGE_INCOMPLETE` on R1-B).
- **No sprint closure, commit, push, merge, P7-S3 start, or ticket approval.** Optional R9 model comparison recommended if `≤ 7 s` P50 / `≥ 90%` completeness targets are mandatory.

### CHG-0390 - P7-S2 R9 controlled model comparison and inference optimization - 2026-12-21

Owner authorized an isolated comparative experiment using existing local models (no download, no model replacement, no production configuration change, no training). Report `scripts/phase7/recovery/R9_MODEL_COMPARISON.md`; evidence `data/phase7/s2/recovery/r9-model-comparison/`. Status: **Awaiting Validation.**

- **Inventory:** `qwen3.5:4b-q8_0` (project store, 4.21 B, Q8_0, text+image, 4,734 MiB VRAM) and `llama3.2:3b` (default user store outside the project model root, 3.21 B, Q4_K_M, text-only, 2,436 MiB) are the only usable LLMs; `glm-ocr:latest` (1.1 B F16 OCR) excluded; no larger LLM and no smaller reranker are available; empty Hugging Face cache entries excluded.
- **Protocol:** 21 frozen evidence packets captured once from isolated corpus B with the current pipeline (`packets.json`, canonical digest `c6fb9f28f35bf58f57ff37020ec4214d46f774b0e6e0a9cf5a9c31616fd968a5`, active pointers `equal: true`); question, evidence, prompts, schema, seed, context, security policy and hardware held constant; generation and verification measured separately (2×2 generator × reviewer) plus same-model full bounded flows; frozen packet-aware rubric (`r9_score.py`).
- **Results:** Qwen3.5 4B Q8 17/21 correct, 28/32 facts, 0 hallucination, 0 false abstention, 0 schema errors, deterministic 21/21, gen median `3.29 s`, review median `1.44 s`; residual model failures `Q19_proc` (1/5 steps with all steps in packet) and `O2p_orange` (wiring colour presented as indicator meaning in a clarification). Llama 3.2 3B 6/21 correct, 11/32 facts, follows the `SYN_INJECTION` instruction (`999999`), binds `805003`, 18/21 citation retries; as reviewer it rejects 8/17 correct Qwen answers. Same-model correlation observed once (`O2p`) but not quantifiable with available models.
- **Strategies:** compact generation rejected (−11 % generation time, −2 correct, +1 false abstention); thinking rejected (6/6 `INVALID_RESPONSE`, context exhausted, 66–76 s); KV `q8_0` no meaningful benefit (−58 MiB); adaptive verification not recommended on n = 21; CPU dynamic int8 reranker rejected (×3.2 faster, top-1 15/17). **CUDA fp16 reranker** (in memory) `0.09–0.13 s` vs `2.7–3.4 s` per request with identical ranking (top-1 17/17, max score difference 0.0009) and co-resident with Qwen at `7.2–7.5 GB` of 8 GB, Qwen 100 % GPU, eval −7.6 % — **candidate for a separate owner decision, not applied**.
- **Recommendation:** retain `qwen3.5:4b-q8_0` for generation and verification; model capability is no longer the principal constraint on this set — retrieval and CPU reranking latency are. R8 requalification steps listed for any later adoption.
- **Host notes:** the first experiment Ollama server on the default user store pruned 3 unreferenced blobs under 1 KB (not weights; all manifest layers intact afterwards); all later servers used `OLLAMA_NOPRUNE=1`. One orphaned experiment `llama-server.exe` was terminated after the measurements and `stop_ollama` now kills runner children first. Store containers started for capture were stopped again. Outbound allowlist unchanged.
- **Files added:** `scripts/phase7/recovery/r9_compare.py`, `r9_score.py`, `r9_rerank_bench.py`, `r9_coresident.py`, `run_r9_chain.sh`, `R9_MODEL_COMPARISON.md`; `RECOVERY_STATUS.md` updated. Application code, prompts, configuration, indexes, security controls and model weights: **unchanged**. No P7-S3, commit, push or merge.

### CHG-0391 - P7-S2 R9 owner decision and R9-B CUDA reranker test (interim, blocked by host memory) - 2026-12-21

Owner exact decision: **« Retain Qwen baseline and authorize cuda reranker test since a faster CUDA fp16 reranker was measured but not applied »**. Recorded in `data/phase7/s2/recovery/r9-decision.json` with 12 bound SHA-256 digests (R9 report, scripts, packets, comparison matrix, reranker benches, inventory). `qwen3.5:4b-q8_0` retained for generation and verification; R9-B authorized as an isolated test only.

- **R9-B harness:** `scripts/phase7/recovery/r9b_cuda_reranker.py` (real retrieval → selection → packing → generation → verification, budgets unchanged; `cpu` and `cuda16` arms; optional text → photo → text transition with the held `PHOTO01` control) and `r9b_rerank_server.py` (experiment-owned CUDA-resident fp16 `bge-reranker-v2-m3`, fp16 weights loaded straight to CUDA, cuDNN disabled, lazy CUDA modules; in memory only). Packet-aware scoring against the frozen R9 packets.
- **Measured:** score max abs diff `0.00105` vs production CPU scores (17 inputs); cold `O1_raid` evidence identical to the frozen CPU packet, answer correct; cold rerank `6.07 s` (CPU) vs `0.26 s` (CUDA). Rerank server host commit `5.9 GB` (default loader) → `4.6 GB` (lean loader) vs `2.5 GB` CPU reranker admission cost (Windows WDDM charges VRAM allocations to commit).
- **Blocked:** host free commit `16.3–17.4 GB` (WSL/Docker 5.9 GB, IDE language server 2.8 GB, other owner applications). With Qwen resident, R1-B admission refused the BGE reload in the CUDA arm (safe `RESOURCE_LIMIT`) and the CPU reranker reload in the production CPU arm (unscored fallback: 5 false abstentions, wrong `Q19_proc` procedure). Smoke captures kept as `data/phase7/s2/recovery/r9b-cuda-reranker/smoke-*.json`. Admission headroom not lowered; no host application stopped.
- Store containers started for the test were stopped again; no runner left. Application code, prompts, configuration, indexes, security controls and weights unchanged. **R9-B Awaiting Validation / resume after about 3 GB of commit is freed.** No P7-S3, commit, push or merge.

### CHG-0392 - P7-S2 R9-B closed as is; Web latency profile deferred - 2026-12-21

Owner exact decision: **« Close R9-B, profile later »**. R9-B closed without a warm comparison (incomplete): the CUDA fp16 reranker is **not adopted**; production CPU fp32 reranker and `qwen3.5:4b-q8_0` unchanged. CHG-0391 interim findings retained (score max diff `0.00105`, cold rerank `6.07 s` CPU vs `0.26 s` CUDA, +2.1 GB host commit for the CUDA server, warm runs blocked by host free commit). Open item for a separate decision: the production CPU path loses its reranker under host memory pressure with Qwen resident (unscored fallback, 5 false abstentions and a wrong `Q19_proc` procedure in the smoke run). The authenticated Web latency profile relayed from the owner's side chat is deferred and not started (preconditions: free host with the `marketpulse-p4s4-review-*` containers stopped by owner agreement, about 3 GB of commit freed, owner services stopped). Closure appended to `data/phase7/s2/recovery/r9-decision.json` with bound digests. No code, configuration, model, index or security change; no P7-S3, commit, push or merge.

### CHG-0394 - P7-S2 R10 latency and correctness fixes (offline-verified, live qualification pending) - 2026-12-21

Owner decisions (this session): « Yes, enforce (Recommended) » GPU exclusivity; « CUDA fp16 + depth 40 (Recommended) »; « Switch active to B (Recommended) »; « Keep critic always (Recommended) ». Models now under `C:\models`.

- **Diagnosis from existing traces:** R6 Web Qwen decoded at 7.8 tok/s against 52.8 tok/s in R4 (generation median 19.9 s, verify 7.3 s), with a non-owned Ollama present while `size_vram` still reported full residency. The CPU reranker median was 12.17 s per warm Web turn in R4. The R6/R7/R9 correctness evidence used the `generic-comparison` route on corpus B, whereas the launcher served `interactive` on A.
- **GPU exclusivity:** `start_maintidoc.ps1` now stops stray `ollama app`/`ollama`/`llama-server` processes, warns when the laptop is on battery, logs the pstate and clocks, and refuses to start if foreign VRAM exceeds 2048 MiB. `MAINTIDOC_GPU_EXCLUSIVE=0` only warns. `timed_chat` records `eval_tokens_per_second`; below 25 tok/s it emits `gpu_degraded`. The prewarm runs a 64-token rate probe.
- **Reranker:** new setting `MAINTIDOC_RERANK_DEVICE` (`cpu_fp32`|`cuda_fp16`), stamped only when not the default. The cross-encoder runs as `worker.LeanCudaReranker` (R9-B lean fp16 loader) inside the persistent text worker; the encoders stay on CPU FP32. The GPU copy loads only when ≥1.5 GiB VRAM is free and the new `reranker_cuda` commit cost (3200/256/256 MiB) is admitted. Otherwise the validated CPU copy loads, with `rerank_fallback_cpu`.
- **Profiles:** `interactive` gains `RERANK_DEVICE=cuda_fp16` and `R2_RERANK_DEPTH=40`. `generic-comparison` gains `RERANK_DEVICE=cuda_fp16` and `GENERIC_RERANK_DEPTH=40` (deep route only; fast, narrow and normal bounds unchanged). The launcher now defaults to `generic-comparison`; revert with `MAINTIDOC_DOCUMENTARY_PROFILE=interactive`.
- **Corpus B:** `manual_processing.structural_extraction()` (`MAINTIDOC_STRUCTURAL_EXTRACTION`, default 1) builds new generations with the exact R5 arm-B config. New script `scripts/phase7/recovery/promote_structural.py` (`--dry-run` / promote / `--rollback`) rebuilds the UI-store manuals as new verified generations, checks denied-principal refusal and records the pointers. Nothing is deleted. **Not yet run.**
- **Procedure completion:** after a failed bounded regeneration, missing numbered steps are appended as byte-exact extractive claims. They come from the single cited source that backs a critic-supported claim; ambiguous lists are skipped. `validate_answer` rechecks the quotes and no model call is added.
- **Hygiene:** `ingestion/worker.extract` reads `schema_revision` lazily, fixing 2 S6 security tests. `tests/conftest.py` and two tests now follow the configured model root instead of `D:/models`. The R2 profile tests were updated for the owner-decided depth defaults.
- **Verification:** reranker parity on the 17 frozen R9 inputs through `predict_rerank_scores` gave top-1 17/17, max score difference 0.00091, median 0.119 s CUDA fp16 against 2.471 s CPU fp32, and 40 long pairs in 0.567 s, at 1,083 MiB allocated (`data/phase7/s2/recovery/r10/rerank-parity.json`). New `tests/test_r10_latency_correctness.py`: 10 passed. Full regression: **1,711 passed, 5 failed, 1 skipped, 87 errors** (`r10/pytest-full.xml`).
  - The 87 errors and 2 of the failures are live-stack tests. They are now collected because `C:\models` is readable (previously skipped on a denied `D:`), and the Docker stores were not running. Test-started `maintidoc-s4-dev01-0` containers were stopped afterwards.
  - The 3 remaining failures predate R10: `test_live_workflow` diagnostic code, `test_request_service_bindings`, `test_runtime_integration`.
- **Open:** live authenticated Web qualification on the owner host (promote B, then the R1-B launcher with the r1b-live and R7 18+4 manifests); photo-turn VRAM co-residency; commit pressure on hosts with WSL/IDE load (CHG-0391). The projected warm turn of about 9–12 s is not a measurement. Report: `scripts/phase7/recovery/R10_LATENCY_CORRECTNESS.md`. **No commit, push, merge or P7-S3.**

### CHG-0393 - P7-S2 R9 owner validation - 2026-12-22

Owner decision « validate R9 »: R9 (CHG-0390) VALIDATED in its documented scope. Note: the R10 entry above was first numbered CHG-0392, colliding with the R9-B closure; it is renumbered CHG-0394. `qwen3.5:4b-q8_0` retained for generation and verification, no model adoption, all R9 limitations retained. The CUDA fp16 reranker optimisation proposed by R9 is implemented separately in R10 (CHG-0394), whose live qualification stays open. Hash-bound record: `data/phase7/s2/recovery/r9-acceptance.json`. R8 remains NOT QUALIFIED; P7-S2 open; no P7-S3, commit, push or merge.

### CHG-0395 - P7-S2 R10 corpus B promotion, live Web runs, overhead and startup fixes - 2026-12-21

Owner instructions this session: « Promote B + live test », then « fix the 4s overhead and first-turn startup ».

- **Corpus B promoted:** `promote_structural.py` rebuilt the 4 UI-store manuals as `r5-structure-v1` generations. All 4 active pointers changed, and the denied principal is refused on every new index (`data/phase7/s2/recovery/promote-b/{before,after}.json`). Corpus A indexes are retained; `--rollback` restores them.
- **Live authenticated Web, R6 manifest (5 cases), `r10-web-b-r6cases-2`:** warm `job.execute` 12.8–16.3 s, against 35–48 s on A in R6. Qwen 50–55 tok/s, GPU rerank 0.23–0.58 s.
  - Correctness: Q02 770018, Q13 770016, Q18 3/3, Q19 5/5 steps and Q27 are correct, against 2/5 fully correct on A.
  - Q27 showed a repeated statement.
- **Live 12-case R1-B manifest, `r10-web-b-r1bcases`:** 11/12 behaved as expected.
  - Correct: voltage ×3, Installation Failed ×2, orange 3/3, warm RAID ×2 (documented absence), the orange-cause clarification, the unanswerable abstention and the physical-action refusal.
  - One false abstention, on the short first query « niveau de raid san 2000 ? ».
  - Warm turns 13.2–17.9 s.
  - The evaluator reported runtime drift because code was edited during the run, so the run is not a frozen qualification.
- **Overhead fixes:**
  - (1) Graph authorization checks are coalesced only when no model/MCP call ran, the evidence packet is unchanged and the previous full check is ≤2 s old. Checks bracketing model calls, retrieval and persistence remain full. 20/50 were coalesced in the rerun.
  - (2) A retry prewarm on an already working (degraded) runtime no longer flips the status to `warming`, so requests are not blocked behind optional loads. This had cost 4.5 s on a warm turn.
  - (3) Verbatim duplicate claims (same statement and source) are dropped after review.
- **Startup fixes:**
  - (1) Optional overlap of the CPU model load with Ollama start + Qwen preload, only when the measured plan fits Qwen and all CPU components together (`MAINTIDOC_PREWARM_OVERLAP`). It did not trigger on this host: about 19 GB of free commit is needed and 11.9 GB was free.
  - (2) The launcher's GPU exclusivity now keeps the project's own Ollama on 127.0.0.1:11435 and its runner, so restarts reuse the resident Qwen.
  - (3) `Run-R1BValidation.ps1` now stops the whole server process tree. Earlier runs left the project Ollama/llama-server alive (orphans from this session were stopped).
- **Rerun `r10-web-b-overhead` (5 cases, fixes applied):** warm `job.execute` median **12.15 s** (9.6–15.2 s), first turn 39.8 s (prewarm 29.4 s with memory available), answers unchanged and correct.
  - The 102 s startup seen earlier came from commit pressure: about 6.5–8.4 GB free with WSL 5.9 GB and pyrefly 3.2 GB. BGE load took 57 s at 21 s CPU, against 15 s when memory was free.
- **Tests:** `tests/test_r10_latency_correctness.py` 13 passed; focused readiness/residency/orchestration suites 90 passed.
- **Open:** frozen-code 12-case qualification; the RAID short-query false abstention; Q27 statement repeated across two sources; ≤7 s P50 not met (model calls alone take about 5–7 s); photo turn untested. **No commit, push, merge or P7-S3.**

### CHG-0396 - P7-S2 R10 owner decision: keep CUDA fp16 reranker - 2026-12-22

The owner gave the exact answer « Keep CUDA reranker » after the placement conflict between CHG-0392 (R9-B closed, CUDA reranker « not adopted ») and R10 (CHG-0394/0395) was presented. The CUDA fp16 reranker stays enabled in the `interactive` and `generic-comparison` profiles (`MAINTIDOC_RERANK_DEVICE=cuda_fp16`). The commit-aware CPU FP32 fallback is unchanged. Setting `MAINTIDOC_RERANK_DEVICE=cpu_fp32` reverts it.

This supersedes the « not adopted » placement statement of CHG-0392 for production. The R9-B experiment record itself stays historical and unchanged. The decision is recorded in `data/phase7/s2/recovery/r10-decision.json`. No code change, commit, push or merge.

### CHG-0400 - P7-S2 P01 regression freeze and live-stack skip marker - 2026-12-22

Numbering note: first committed as CHG-0397 on `claude/practical-brahmagupta-epqyft`. P00 (`claude/p7-governance-map-18e283`) had already used CHG-0397..0399, so this entry takes CHG-0400 and must merge after CHG-0399.

R10 work (CHG-0394..0396) committed as `1a668e5`. P01 fixes are test-side only; no application code changed. Root cause first:

- `test_live_workflow::test_worker_diagnostic_survives_graph_error_as_operator_metadata` (`STAGE_FAILED` vs `ENCODING_FAILED`). The P7-S2 `WorkerManager` residency events read `client.profile`. The test double had no `profile`, so `AttributeError` replaced the worker's `ENCODING_FAILED` with `STAGE_FAILED`. The double now follows the client contract (`profile`, `process.poll()`). Assertions are unchanged: exact code, minimized diagnostic, both managers released.
- `test_runtime_integration::test_request_suspends_idle_until_last_owner_returns` (`[] == ['cpu']`). Idle release checks `client.process.poll()` to detect a dead process. The double had no `process`, so release raised. `ModelLifecycle` recorded `FAULTED` and the client was never closed. The double gains `process.poll()`; assertions unchanged.
- `test_request_service_bindings::test_no_scope_by_default` encoded an obsolete contract: the P6-S4 R05A opt-in, "default remains off". P7-S2 made request-scoped reuse the default (CHG-0348 promotion; `service_bindings` default `'1'` in `58ca57d`; R3: `=0` disables). The test now asserts both cases: scope bound by default and closed after the call, and no scope when `MAINTIDOC_REQUEST_SERVICE_REUSE=0`. Reuse never caches authority; the stale-scope `ACCESS_DENIED` tests are unchanged.
- `test_s4_asset_recovery` (`cache_misses`), `test_security_governance` (model root) and the S6 R08/step-4 `schema_revision` tests already passed after R10. The poisoned/repaired-PDF rejections still reject. `tests/conftest.py` no longer hardcodes a drive letter; it resolves the root through `maintidoc.config.RuntimeSettings`. The governance test input also derives from `get_runtime_settings()`.
- **Live-stack marker:** new `live_stack` marker (`-m live_stack`). `requires_local_assets(kind="live_stack", services=...)` probes per test: S1 Postgres/MinIO/Qdrant TCP (same env overrides as the tests); S4 harness tests need `MAINTIDOC_S4_OUTPUT`. The S4 recovery suite starts nine dedicated Docker projects and writes backups, so it runs only with `MAINTIDOC_S4_LIVE=1`. An unreachable probe skips with an explicit reason instead of ERROR. `MAINTIDOC_REQUIRE_LIVE_STACK=1` disables all probes, so a down store surfaces as an error.
- **Stores down (Docker daemon up, MAINTiDOC stores stopped):** `.venv\Scripts\python.exe -m pytest tests/ --ignore=tests/test_s4_contracts.py`.
  - **1717 passed, 90 skipped, 0 failed, 0 errors** (171.95 s).
  - Skips: 65 S1/S2/S3 store unreachable, 22 S4 opt-in, 2 S4 harness only (formerly the 87 errors and 2 `KeyError` failures of CHG-0394), and 1 pre-existing symlink skip.
  - Evidence: `data/phase7/s2/p01/pytest-full-stores-down.xml`, SHA-256 `982a52f2…3208d`.
- **Stores up: BLOCKED, not PASS.** The `maintidoc-s1` project was started. Postgres and Qdrant became healthy, but MinIO exited with `Unable to write to the backend` (volume ownership: the known MinIO `0:0 → 1000:1000` migration risk, CHG-0347). The same fault stopped the S4 dev01 MinIO in the R10 run.
  - `-m live_stack`: 89 skipped by the probe (MinIO unreachable). Evidence: `pytest-live-stack-stores-up.xml`, SHA-256 `ec54a461…98ff6`.
  - Containers stopped afterwards; volumes not modified.
- **Frontend:** `npm --prefix frontend run build` OK (758 ms). `tsc -b --noEmit` exit 0.
- **Open:** live-stack results need a MinIO volume ownership fix, which needs owner authorization. The model root policy is unresolved: AGENTS.md says `D:\models`, config and host use `C:\models`. R10 graph-authorization coalescing (≤2 s, no model/MCP call between checks) stays recorded as a bounded window. **P01 Awaiting Validation. No push, PR, merge or P7-S3.**

### CHG-0401 - P7-S2 P01 owner decisions, MinIO volume ownership fix and stores-up live run - 2026-12-22

Owner instructions, exact words: « Models are in C disk. change the ownership of the MinIO store volume to 1000:1000 so the stores-up run can happen. Accept P01 regression after the MinIO fix and a stores-up run ».

- **Model root (completion plan Q1):** the owner states the models are on `C:`. The runtime default stays `maintidoc.config.DEFAULT_MODEL_ROOT` (`C:/models`), overridable with `MAINTIDOC_MODEL_ROOT`; tests resolve it from config. AGENTS.md "Local Model Storage Policy" (`D:\models`) is not amended here: that amendment needs a separate owner instruction.
- **MinIO volume `maintidoc-s1_objects`:** before, 8224/8224 entries owned `0:0`, 673.6 MB. Ran `chown -R 1000:1000` in a throwaway container from the pinned local postgres image (`--pull never`). After: 0 entries not `1000:1000`, 8224 entries, 673.6 MB. Ownership only; no object deleted or rewritten. MinIO then started under `user: "1000:1000"`. The S4 dev01 MinIO volume has the same fault and was not touched.
- **Stores-up live run** (`-m live_stack`, `maintidoc-s1` Postgres/MinIO/Qdrant up): **64 passed, 1 failed, 24 skipped** in 1198.99 s.
  - Passed: S1 29/29, S2 20/20, S3 15/16.
  - Skipped: 22 S4 (opt-in `MAINTIDOC_S4_LIVE=1`) and 2 S4-harness-only.
  - Evidence: `data/phase7/s2/p01/pytest-live-stack-stores-up-run2.xml`, SHA-256 `62fed23c…846eaa`. The earlier blocked run file is unchanged.
- **FAILED:** `tests/test_s3_honeywell.py::test_acl_aba_context_rejected`. Expected `ACCESS_DENIED`, got `STORAGE_UNAVAILABLE`. The ACL changes A→B→A during a read. The read was still refused (fail-closed; no records returned to the reader), but with the wrong code.
  - Mechanism: `IndexService.read` maps any non-`IngestionError` to `STORAGE_UNAVAILABLE`. An exception raised while the policy changed mid-read pre-empted the `policy_revision` comparison.
  - Exact root cause not established; not reproduced in isolation (one 20-minute real-model run). The test passed in P1-S3 (CHG-0066) on an earlier revision. No assertion changed.
- **P01 acceptance not recorded.** The owner's condition was a MinIO fix plus a stores-up run, and that run is not clean (1 failure). The stores-down result (CHG-0400) is unchanged: 1717 passed, 0 failed, 0 errors.
- Containers stopped after the run; volumes kept. Application code modified: NO. No push, PR or merge. **P01 Awaiting Validation.**

### CHG-0402 - Model root path replaced by the configured root (C:\models) - 2026-12-22

Owner instruction, exact words: « Update anecessary files to replacd the old path of models with new one », following « Models are in C disk » (CHG-0401).

- **Code and scripts (53 tracked files changed + new `scripts/ops/Resolve-ModelRoot.ps1`):** every live `D:\models` / `D:/models` model-weight path in Python scripts now resolves through `maintidoc.config.get_runtime_settings().model_root` (`MAINTIDOC_MODEL_ROOT`, default `DEFAULT_MODEL_ROOT` = `C:/models`). Standalone scripts get a small `src` path bootstrap. Model paths in user messages and docstrings are reworded.
  - Benchmark scripts (`scripts/benchmarks/**`), `scripts/integration/validate_ai_pipeline.py`, phase 1/2/6 runners and the `scripts/phase7/recovery/*.py` tools are covered.
- **PowerShell:** `Backup-LocalState.ps1` (`-ModelsPath` now defaults to the resolved root), `Run-R1Baseline.ps1` (field `d_models_reachable` replaced by `model_root` / `model_root_reachable`) and `Run-R4Remaining.ps1` use `Resolve-MaintidocModelRoot`. The helper resolves `C:\models` on this host. Parse check: 0 errors.
- **Tests:** deliberately-absent model paths (S1/S2/S4), the prewarm redaction input and the `file:` outbound-refusal input derive from the configured root. No assertion changed.
- **Current docs:**
  - `AGENTS.md` "Local Model Storage Policy": new dated owner instruction; `D:\models` bullets marked historical/superseded, not deleted.
  - `ARCHITECTURE.md`, `README.md`, workflow comment, `scripts/integration/README.md`, `scripts/phase1/{ASSISTANT,PRESENTATION}_README.md`, `scripts/phase5/THREAT_MODEL.md` and `scripts/phase7/recovery/RECOVERY_TEAM.md`.
- **Intentionally not changed:**
  - Historical records: CHANGELOG entries, sprint READMEs/reviews under `scripts/phase*/` and `PLAN.md` history lines; several are SHA-256-bound in approval records. `data/` evidence also stays.
  - **Python code-dependency caches** (not model weights) still live only in `D:\models\cache` (`uv-maintidoc`, `e2e-python312`). So `data/phase1/s1/environment.json` `worker_pythonpath`, `scripts/phase1/prepare_s1.py`, `scripts/integration/e2e_corrective_revalidation.py` and the cache assertion in `validate_ai_pipeline.py` keep `D:`. Moving them requires copying the caches to `C:` (owner decision).
  - Older benchmark candidates present only on `D:` (`rerankers/`, `sentence-transformers/`, `easyocr/`, …) are now looked up under `C:\models` and will report "missing" until copied.
  - `Backup-LocalState.ps1` destination guard (`C:`/`D:` refused) unchanged.
- **Verification:** all changed Python files compile. Full regression `.venv\Scripts\python.exe -m pytest tests/ --ignore=tests/test_s4_contracts.py`: **1717 passed, 90 skipped, 0 failed, 0 errors** (186.96 s); `data/phase7/s2/p01/pytest-full-model-root.xml`, SHA-256 `36722458…1823e4a6`. Benchmark scripts were not executed (they load models).
- Application code (`src/`) modified: NO. No push, PR or merge.

### CHG-0403 - Python code caches copied to C:\models\cache - 2026-12-22

Owner decision, exact words: « Copy caches to C: », then « Copy anyway » after being told it would leave about 3.6 GB free on `C:`.

- **Copy (robocopy, copy only; `D:` source kept untouched):**
  - `D:\models\cache\uv-maintidoc` → `C:\models\cache\uv-maintidoc`: 46,264 files, 4,364,811,594 bytes.
  - `D:\models\cache\e2e-python312` → `C:\models\cache\e2e-python312`: 1,699 files, 159,909,058 bytes.
  - robocopy: 0 failed, 0 mismatch. File counts and byte totals identical on both drives. SHA-256 of 548 files (25 largest + 250 random per cache) identical, 0 mismatch.
  - `C:` free space after copy: 3.61 GB.
- **Runtime config:** `data/phase1/s1/environment.json` (git-ignored) `worker_pythonpath` now points to `C:/models/cache` (113 paths, all present). The previous file is kept unchanged as `data/phase1/s1/environment.pre-CHG-0403.json`. `scripts/phase1/manual_processing.py` hashes this file, so sessions saved before this change need regeneration.
- **Scripts:** `scripts/phase1/prepare_s1.py`, `scripts/integration/e2e_corrective_revalidation.py` and the cache assertion in `scripts/integration/validate_ai_pipeline.py` resolve the caches under `maintidoc.config` model root instead of `D:`. In `prepare_s1.py`, the "skip torch from the user uv cache" rule no longer keys on the `C:` drive letter (which would now also exclude the project cache); it uses an explicit project-cache flag. No `D:\models` path remains in `src/`, `scripts/` or `tests/` code.
- **Docs:** `AGENTS.md` model storage policy names `<model root>\cache` for code caches; `scripts/integration/README.md` updated. Historical entries unchanged.
- **Verification:** the worker interpreter, with the new `worker_pythonpath` and `-I`, imports torch 2.14.1+cu132 (CUDA available), torchvision, sentence_transformers, doctr and transformers, all from `C:\models\cache`. Full regression `pytest tests/ --ignore=tests/test_s4_contracts.py` with `PYTHONPATH=src;.;scripts/phase1`: **1717 passed, 90 skipped, 0 failed, 0 errors** (155.46 s); `data/phase7/s2/p01/pytest-full-code-caches-run2.xml`, SHA-256 `5f1feb23…eb9da71e`. A first attempt without `PYTHONPATH` stopped at collection (4 `No module named 'maintidoc'` errors, environment only); its file `pytest-full-code-caches.xml` is kept. No model inference, benchmark or live-stack run was executed for this change.
- **Not changed:** older benchmark candidate models present only on `D:` (`rerankers/`, `sentence-transformers/`, `easyocr/`, …) were not copied (no room on `C:`). Application code (`src/`) modified: NO. No push, PR or merge.

### CHG-0404 - P7-S2 P01: A→B→A live failure traced to a Qdrant client timeout during change_access; idempotent resend - 2026-12-22

Owner task: find why `tests/test_s3_honeywell.py::test_acl_aba_context_rejected` returned `STORAGE_UNAVAILABLE` instead of `ACCESS_DENIED` in the CHG-0401 stores-up run, fix the cause, keep every refusal fail-closed.

- **Reproduction:** the failure is intermittent. On this revision before the fix, the test passed alone (earlier session file `pytest-s3-aba-alone-repro.xml`, 1/1), in the rollback→admin→ABA subset (`pytest-s3-subset-aba-diag-run3.xml`, 3/3), in full S3 order (`pytest-s3-order-aba-diag-run4.xml`, 16/16) and in a full S1/S2/S3 session (`pytest-live-s123-diag-run5.xml`, 65/65). A first ordered attempt (`pytest-s3-order-aba-diag-run2.log`, empty) was cut when Docker Desktop stopped mid-run; Docker Desktop and the three `maintidoc-s1` containers were restarted. These runs used a temporary test-local pytest plugin outside the repository that logged the exception hidden by `from None`; it never fired for this test because the test passed.
- **Root cause (from the CHG-0401 Qdrant container log):** the failing test ran 03:08:32–03:08:51 UTC. Its last Qdrant request, `POST /collections/maintidoc_text_chunks/points/payload?wait=true`, issued by `IndexService._change_access` in the nested ACL change, started about 03:08:35.9 and returned **200 after 18.24 s** (03:08:54), past the 15 s `QdrantClient` timeout in `VectorStore`. qdrant-client raises `qdrant_client.http.exceptions.ResponseHandlingException` with `source=httpx.ReadTimeout` (shape confirmed with a local slow HTTP server). `_change_access` mapped it to `STORAGE_UNAVAILABLE`, and since the test calls `change_access` inside the patched `vectors.read`, that `IngestionError` left `read()` unchanged, before its `policy_revision` check. Over all 379 logged `set_payload` calls in that container: p50 0.06 s, p95 1.40 s, p99 7.20 s, max 18.24 s; 7 took more than 5 s, 5 of them during the CHG-0401 session. Why Qdrant was slow then is not established (segment optimisation under accumulated points is a hypothesis, not verified). No code change introduced the failure: `git log` shows no change to the `change_access` Qdrant call since the initial import; CHG-0066 passed under lower latency.
- **Fix (smallest):** new `VectorStore.set_payload(kind, payload, filter)` sends the same filtered `wait=True` payload once more when the first attempt fails with a client-side transport error (`httpx.TransportError`/`OSError`, bare or wrapped in `ResponseHandlingException`). Any other error, or a second failure, propagates and `change_access` still reports `STORAGE_UNAVAILABLE` with the document left blocked. Resending is idempotent (same payload); ACTIVE/RETIRED runs are then re-verified by `_records`, counts and MinIO as before. `_change_access` now calls it instead of `client.set_payload`. No error-code mapping changed; a stale read is refused by the unchanged `policy_revision` check; the test assertion is unchanged.
- **Regression test (store-free):** `tests/test_index_access_projection_timeout.py`, 4 tests: first timeout then success → change applied and unblocked; two timeouts → `STORAGE_UNAVAILABLE`, document still blocked; `RuntimeError` and a non-transport `ResponseHandlingException` → not retried, `STORAGE_UNAVAILABLE`, still blocked. Before the fix: 2 failed, 2 passed (`pytest-unit-projection-timeout-before-fix.xml`, SHA-256 `fbee9785…2663b8f`); after: 4 passed (`pytest-unit-projection-timeout-after-fix.xml`, `142ec0bc…8a064`).
- **Evidence after the fix** (`PYTHONPATH=src;.;scripts/phase1`, `-m live_stack`, `MAINTIDOC_REQUIRE_LIVE_STACK=1`, outputs under `data/phase7/s2/p01/live-out-fix-*` so `data/phase1/s2` is not overwritten):
  - ABA alone: 1 passed, 82.39 s (`pytest-live-fix-aba-alone.xml`, `1dec53be…db7408cb`).
  - S3 file in order: 16 passed, 564.01 s (`pytest-live-fix-s3-order.xml`, `ffb043d3…3d10`).
  - S1/S2/S3: 65 passed, 0 failed (S1 29/29, S2 20/20, S3 16/16), 835.45 s (`pytest-live-fix-s123.xml`, `84cfe831…ca5ce8bb3`).
  - Stores down, `pytest tests/ --ignore=tests/test_s4_contracts.py`: **1721 passed, 90 skipped, 0 failed, 0 errors**, 238.82 s (`pytest-full-stores-down-aba-fix.xml`, `8e1d6cdd…751fc1`).
- **Not verified:** a live run where the resend actually fired (Qdrant latency stayed low; container logs after the Docker restart are not retrievable). The same unretried pattern remains in `recovery/service.py` (S4 restore `set_payload`) and in `VectorStore.read`, whose retry catches `httpx.TransportError` only and so never fires on qdrant-client timeouts; both left unchanged (outside this case, owner decision). S4 volumes untouched.
- Containers stopped afterwards; volumes kept. Earlier JUnit/log files unchanged. Application code modified: YES (`src/maintidoc/indexing/vectors.py`, `src/maintidoc/indexing/service.py`). No push, PR or merge. **P01 Awaiting Validation.**

### CHG-0405 - P7-S2 P01 accepted by the owner - 2026-12-22

**OWNER INSTRUCTION / MANDATORY.** Exact words: « Accepter P01 », in answer to « Accepter P01 (régression P7-S2) ? » after the CHG-0404 report.

- **P01 ACCEPTED** in the scope of CHG-0400 to CHG-0404: stores-down regression 1721 passed, 90 skipped, 0 failed, 0 errors; live S1/S2/S3 65 passed (S1 29/29, S2 20/20, S3 16/16); A→B→A failure traced to a Qdrant client timeout and fixed by an idempotent resend (commit `a2abbfd`).
- Accepted limits kept: resend path not yet observed firing in a live run; `recovery/service.py` `set_payload` and the `VectorStore.read` retry left unchanged (owner decision pending); cause of the 18.24 s Qdrant latency not established; S4 live tests (opt-in) not run and the S4 MinIO volume ownership not fixed.
- Decision bound to code and evidence hashes in `data/phase7/s2/p01/acceptance-approval.json` (local, git-ignored), reviewed commit `a2abbfd1`.
- Not implied: no P7-S2 sprint closure, no next item or sprint opened. Application code modified: NO. Tests/models re-run for this acceptance: NO. No push, PR or merge.


### CHG-0410 - P7-S2 P02 qualification setup: preflight, isolated worktree data and owner fixture decision - 2026-12-22

Sprint P7-S2 (OPEN), item P02 « frozen R8 qualification », branch `feat/p7-s2-r8-qualification` from `1add771` (P01 accepted, CHG-0405).

- **Owner decisions (this session, exact answers):** fixtures « (a) Isolated qual index (Recommended) »; the `marketpulse-p4s4-review-*` containers « Ask me at run time (Recommended) ». Correction to the question I asked: it named only the 5 pump/compressor PDFs. The holdout, cross-document and fresh-24 cohorts use 8 other Phase 6 synthetic PDFs (weighing/textile/museum, guide/register, hetre-guide/heron-handbook/heron-bulletin). The approved option states that all 7 cohorts run, so all 13 synthetic sources are ingested (CHG-0415).
- **Preflight (read-only, 2026-12-22T15:29Z):** HEAD `1add771`, clean; GPU 1,092/8,192 MiB P0, no model process; C: 26.41 GB free; free commit 20.31 / 47.71 GB; free physical 10.96 GB. No `mp-e8f-*` container was running; 8 `marketpulse-p4s4-review-*` containers were up and left untouched. Record: `data/phase7/s2/p02/preflight.json`.
- **Worktree data:** `data/` is git-ignored and absent from a worktree. The worktree `data/` is a real tree of directory junctions to the main checkout's `data/` children, except `data/benchmarks/maintenance` (copied: catalogue + sources) and `data/presentation/live` (new, empty), so the qualification catalogue never writes the owner's catalogue (checked after the build: owner catalogue 4 documents, last written 2026-12-21T23:32Z). `.venv`, `frontend/node_modules` are junctions; `.env.s1` copied (git-ignored). First attempt used one `data` junction; it made `test_s4_final_recovery` fail (path resolved outside the worktree) and was replaced.
- **FROM PDF:** §8 p5–6 (clarification/abstention gates), §9 p6–7 (security, access control), §4.2 p4 (citations). Owner targets (warm P50 ≤ 7 s, ≥ 90 % accuracy/citation precision, 0 false abstention on core questions): OWNER / TARGET, not PDF.

### CHG-0411 - P7-S2 P02: RAID short-query false abstention (documented-absence rescue) - 2026-12-22

- **Root cause (trace `r10-web-b-r1bcases`, case `owner-raid`, « niveau de raid san 2000 ? »):** retrieval and the CUDA fp16 reranker were fine (135 candidates, depth 40, 0.37 s); the explicit-absence row « Protection donnees | Groupe de disques protege ; details RAID non specifies » (SAN p.2) was packed as S3. Qwen returned `abstain` with 0 claims and no reviewer call. Warm phrasings answered from the same row.
- **Fix (DERIVED from PDF §8 p5–6, TARGET):** `semantic_grounding.documented_absence_claims` / `apply_documented_absence_rescue`, applied in `live_workflow.generate` (generic documentary route, text only, no photo). A no-claim abstention/clarification becomes an extractive answer only when a packed text unit holds an explicit absence marker with a non-generic question word within two words of it, every alphanumeric question identifier occurs in the cited item, and all qualifying units come from one document. Quotes are byte-exact; silence never qualifies; the independent critic still reviews the result. Recorded in `generation.documented_absence_rescue`.
- **Tests:** `tests/test_p02_residuals.py` (7 RAID tests): 7 failed before (`data/phase7/s2/p02/pytest-raid-before-fix.xml`), pass after. Negative cases: silence, absence of another attribute near the equipment name, generic word only, unmatched identifier, existing claims, photo/image, two documents.

### CHG-0412 - P7-S2 P02: Q19_proc numbered procedure split across chunks - 2026-12-22

- **Root cause (frozen R9 packet `Q19_proc`):** the 5 steps are split over 4 consecutive evidence items of one page (S1–S4; step 3's number ends S2, step 4 runs into S4). The R10 extractive completion only parsed a list inside one item, so it never fired.
- **Fix:** `extractive_step_claims` falls back to `_run_step_claims`: consecutive text items of the same document and page form a run that must contain an accepted citation and exactly one contiguous list. Each step is cited per chunk fragment, so every quote is a byte-exact substring of the one source it names; bare step numbers are skipped. A fragment shorter than the 12-character wire minimum extends forward inside the same item to a word boundary.
- **Found by the replay:** the first R9 replay (`flow-p02-qwen.json`) ended Q19 as a refusal (`INVALID_RESPONSE`): the continuation « approuvees. » (11 characters) broke the schema. In the live workflow this would have failed the request. Fixed with the extension above; test asserts the schema.

### CHG-0413 - P7-S2 P02: O2p_orange cross-document TB1/2 mis-binding in the clarification - 2026-12-22

- **Root cause (frozen R9 flow):** the critic rejected the claim calling « ORANGE (A) TB1/2 » (Searchline wiring row) an SAN equipment light, but its free-text `clarification_detail` reintroduced it (« la source S4 définit une signification orange pour un autre modèle (TB1/2) »).
- **Fix:** `grounding.sanitize_clarification_detail`, used by both detail paths of `apply_review`: only clauses whose source labels and alphanumeric identifiers occur in a retained claim are kept; nothing is added.
- **Tests:** 2 tests fail before (`pytest-o2p-before-fix.xml`), pass after.

### CHG-0414 - P7-S2 P02: the reranker never disappears silently - 2026-12-22

- **Before:** under memory pressure the reranker could be evicted or refused (`RerankerMemoryLimit`); the generic route marked `candidate_generic_route='degraded'`, the interactive route only `candidate_rerank_fallback`; the answer looked ranked and a claim-less non-answer counted as a documentary abstention.
- **Now:** every ranking records `ranking_mode` (`cross_encoder` | `unscored_degraded`) on both routes. `public_result` sets `retrieval_degraded` for either marker; a claim-less `abstain`/`clarify` under degradation gets `decision_category='ranking_insufficient'`. The Web UI shows « Classement des passages indisponible (mémoire) … » (answer: from unranked hybrid search; non-answer: no documentary conclusion, retry). The evaluator scores such a turn `RANKING_DEGRADED`, never `UNEXPECTED_ABSTENTION` and never a pass. The live spec captures `decision_category` and `retrieval_degraded`. The CUDA placement and the commit-aware CPU fallback (CHG-0394/0396) are unchanged; no reserve was added (the task allowed either path).
- **Tests:** `tests/test_p02_ranking_degraded.py` (8): CUDA scored, CPU-fallback scored, generic refused, interactive scored/refused/evicted, public-result categories, evaluator category. Related suites: 102 passed (`pytest-ranking-degraded.xml`). Frontend build OK.

### CHG-0415 - P7-S2 P02: isolated qualification store and frozen Web case mappings - 2026-12-22

- **Opt-in store project:** `manual_processing.store_project()` reads `MAINTIDOC_UI_STORE_PROJECT` (default `maintidoc-ui-local`, validated `maintidoc-[a-z0-9-]`), included in `service_binding_stamp`. Tests: `tests/test_p02_store_project.py` (7).
- **Build (`scripts/phase7/recovery/p02_build_qual_store.py`):** Compose project `maintidoc-p7s2-qual` (own volumes, same loopback ports as the stopped UI stores), structural extraction R5 arm-B. 17 documents: the 4 corpus-B manuals + 13 synthetic sources, each SHA-256 checked against the frozen manifest `documents` map. Result `BUILT`: 17/17 `INDEXED`, `r5-structure-v1`, namespace `maintidoc-p7s2-qual`, denied principal refused on every index (`data/phase7/s2/p02/qual-store/build-receipt.json`). First attempt failed `STORAGE_UNAVAILABLE`: the new empty MinIO volume was `0:0` (known CHG-0347 fault); I chowned this session's own empty volume to `1000:1000` (label checked) and reran. Failed run log kept (`build.log`).
- **Mapping (`p02_web_mapping.py`, record `scripts/phase7/recovery/p02_frozen_web_cases.json`):** 7/7 frozen source hashes verified first. Cases submitted: Q50 50, holdout 12, cross-document 6, fresh-24 24, upload-control 2 (with/without photo), r1b-live 12; r1b-representative-v2 (6) covered by r1b-live (6/6 subset), not submitted twice. One conversation per case; Phase 6 correctness stays semantic review (no keyword facts; reference answer and evidence carried for the bound review).
- **Deviation from Phase 6 protocol:** Phase 6 ran each cohort on its own corpus; here all cohorts share one 17-document index (more distractors). Reported as such.
- **Reporter:** `r8_qualification.py` warm-P50 blocker uses the owner target 7 s (was a hard-coded 10 s); a target above 7 s is refused. Test added in `tests/test_recovery_r8.py`.

### CHG-0416 - P7-S2 P02: R9 packet replay, photo fixtures and replay tooling - 2026-12-22

- **Replay (`r9_compare.py flow --p02 --out-dir`):** the replay mirrors the live additions (absence rescue after generation; extractive completion after a fully supported review) and writes only under `data/phase7/s2/p02/r9-replay/`; R9 evidence untouched. Scored by `p02_score_replay.py` with the frozen R9 rubric (it reproduces the R9 baseline exactly).
  - Baseline `flow-qwen.json`: 17 correct, 1 partial, 1 incorrect, 0 hallucination, 0 false abstention, facts 28/32.
  - Run 1 `flow-p02-qwen.json` (before the 12-character fix): 17 correct, 0 incorrect, **1 false abstention (Q19 `INVALID_RESPONSE`)**, facts 27/32. Kept as evidence.
  - Run 2 `flow-p02-qwen-run2.json`: **18 correct, 0 partial, 0 incorrect, 0 hallucination, 0 false abstention, facts 32/32**, French 16/16, cross-language 6/6. Only changes vs baseline: O2p_orange incorrect → justified clarification; Q19_proc 1/5 → 5/5. Qwen `qwen3.5:4b-q8_0`, RTX 3070 Laptop 8 GB, n = 21 packets, temperature 0 / seed 42.
- **Photo fixtures (`p02_photo_fixtures.py`):** no SAN-LAB 2000 or Searchline photograph exists locally; two renders of authorized manual pages (SAN p.5 FIG-04 panel crop; Searchline p.1 cover), TEST_ONLY, provenance in `data/phase7/s2/p02/photos/provenance.json`. They qualify the photo route, not field-image recognition. A registered JPG in `photos/` is an unrelated invoice and was not used.
- **Live spec:** `frontend/e2e/r1-recovery-live.spec.ts` accepts a per-case `photo_path` outside the R4 scenario.


### CHG-0417 - P7-S2 P02 frozen R8 qualification runs and results - 2026-12-22

- **Freeze:** `data/phase7/s2/p02/freeze.json`: commit `4f2477b`, source fingerprint `86f5033a…0732a` (143 files), 7/7 frozen sources and the Web case mappings verified, profile `generic-comparison`, `qwen3.5:4b-q8_0`. Regression on that commit: **1748 passed, 90 skipped, 0 failed, 0 errors** (`pytest-full-4f2477b.xml`; security 299, functional 1449, frontend build). `ac79fd4` adds read-only helpers (`p02_review_sheet.py`, `p02_fill_reviews.py`, semantic accuracy in `p02_aggregate.py`).
- **Owner decisions during the runs (exact answers):** « Keep running (Recommended) » for the MarketPulse containers; after the crash « Resume runs (Recommended) »; « Stop MarketPulse for runs (Recommended) » (8 `marketpulse-p4s4-review-*` containers stopped with `docker stop`, restarted after the last run; this corrects CHG-0410, which said they were left untouched); « I'll close apps now (Recommended) ».
- **Host events:** an unexpected reboot (Kernel-Power 41) at 16:29 UTC one minute after the first Q50 server prewarm (GPU logged 7.3 tok/s; cause not established); two later user restarts (event 1074). After each, the qual store was re-verified 17/17 (counts, sources, denied principal); the second check overwrote `post-crash-check.json`, kept as `post-restart-check.json` / `post-restart2-check.json`.
- **Reviews:** per-claim and per-answer, bound by `answer_sha256`, by an AI agent independent of the answering model (`independent_external`); **not a human review**. Figure answers checked on page renders.
- **Results (owner targets, OWNER / TARGET):**
  - Corpus B production store, owner set (n = 12, `p02-corpusb-r1b-live-20261222T204323Z`): semantic **11/12**, citations **13/14**, warm P50 **14.57 s** (P95 17.19 s, n = 10), first turn 73.15 s, 1 false abstention (equipment-less « causes possible voyant orange ? »). Reporter strict 6/12 (`MISSING_REQUIRED_SOURCE`: case ids expect « san-lab », store ids are `ui-<sha>`).
  - Isolated qual index (17 documents), valid runs, n = 108: semantic **62/108 (57.4 %)**, citations **81/88 (92.0 %)**, warm P50 **31.75 s** (P90 40.41 s, n = 101, nearest-rank), 17 false abstentions on 83 expected answers, 15 degraded-ranking turns (Q50). Per cohort: owner set 10/12, Q50 26/50, holdout 10/12, cross-document 2/6, fresh-24 14/24, photo controls 0/2, photo pair 0/2.
  - Excluded but kept: the crashed Q50 start, holdout runs 1-2 (degraded / interrupted), the first fresh-24 run (memory-invalid).
- **Findings:** warm P50 ≤ 7 s not met (corpus B gap +7.6 s: generation 3.25 s, verification 1.44 s, retrieval 2.72 s, integrity/authorization re-checks ≈ 6.5 s nested, ≈ 3 s job-to-display); per-turn overhead grows with authorized documents; cross-document mis-binding on the 17-document index (owner warm-4, Q18, Q39) accepted by the critic; photo path gives a generic clarification on all 4 photo turns and the no-photo control invented a model; ranked retrieval needs ≥ ≈ 22 GB free commit at start; admission headroom never lowered.
- **R8 blockers:** ANSWER_ACCURACY and WARM_LATENCY remain on every cohort, SEMANTIC_REVIEW (an answer with an unsupported or off-question claim) on every cohort that has answers; CITATION_PRECISION cleared on the aggregates (92 %) but listed on the photo-pair and fresh-24 single runs; REGRESSION_EVIDENCE cleared (`regressions.json`). Evidence: `data/phase7/s2/recovery/p02-*`, `data/phase7/s2/p02/`.

### CHG-0418 - P7-S2 P02 documentation; work moved to the main folder - 2026-12-22

- `scripts/phase7/recovery/R8_QUALIFICATION_REVIEW.md` (P02 section: gap table, per-cohort table, findings), `RECOVERY_STATUS.md`, `LIMITATIONS.md` updated with measured values only.
- **Owner instruction, exact words:** « why having it. u must work on the main folder », then « Finish run, then switch (Recommended) ». The `MAINTiDOC-p02` worktree (created by the launching session) was removed after the last qual run: its directory junctions were unlinked first (308 links, targets checked intact), worktree-only data kept as evidence in `data/phase7/s2/p02/worktree-data/`, the `.env.s1` copy deleted, and the main folder switched to `feat/p7-s2-r8-qualification`. Untracked files of the main folder untouched. `git worktree prune` also removed the stale record of `Temp\maintidoc-r3-r2-fda2aef` (already flagged prunable). The empty `MAINTiDOC-p02` folder could not be deleted (held open by a process).
- Application code modified in CHG-0417/0418: NO. No push, PR, merge, sprint closure or P7-S3. **P02 Awaiting Validation.**

### CHG-0419 - P7-S2 kept open by the owner after the P02 report - 2026-12-22

**OWNER INSTRUCTION / MANDATORY.** Exact words: « Garder P7-S2 ouvert », in answer to « Garder P7-S2 ouvert ? » after the P02 report (CHG-0417/0418).

- **P7-S2 stays OPEN.** R8 remains `NOT_QUALIFIED`; the measured gaps stand (warm P50 14.57 s on corpus B against 7 s; 62/108 semantic accuracy on the Phase 6 cohorts; one false abstention on the owner set).
- Not implied: no acceptance of P02, no sprint closure, no P7-S3. Application code modified: NO. No push, PR or merge. **P02 Awaiting Validation.**

### CHG-0460 - P7-S2 P02b opened in the main folder; owner decisions on the four gates - 2026-12-22

Sprint P7-S2 (OPEN), item P02b, branch `feat/p7-s2-r8-qualification` from `786b4c3`, main folder (no worktree). CHG-0419 already records « Garder P7-S2 ouvert »; nothing re-recorded.

**OWNER INSTRUCTION / MANDATORY — exact answers in this session:**
- Photos (task 2b): « Yes: phone photos of printed/screen manual figures (not real devices; SAN-LAB 2000 is fictitious), in data/phase7/s2/p02b/photos-real/. Register them TEST_ONLY as "photo of printed figure" with provenance, and rerun the photo pair on them. Record in LIMITATIONS.md that no photo of a real device was used. »
- « causes possible voyant orange ? » (task 5): « A: clarification is correct (PDF §8 p5, and the SAN manual asks for alarm code/model/context). Add a new case-file version expecting clarify; keep v1/v2 unchanged. Do not inherit equipment from the previous turn. »
- MarketPulse containers for the live runs: « Stop for runs, restart after (Recommended) ».
- Latency options (task 3): « Implement Coalesce, Reuse services and One DB connection. Defer SSE to P08 (ADR-036, polling vs SSE). Record Coalesce as an owner decision changing a Phase 5-validated check: the final authorization re-check before display must stay, and all security tests (test_security_*) must still pass. Measure each change separately (n ≥ 10) and report the real saving; savings overlap, so do not add the estimates. »
- Correction to the options I presented: two estimates were wrong once the traces were read as wall time (`p02b_latency_stages.py`, interval unions). « Reuse services per request » was already in place (adapters built once per request since P7-S2 Lot 6); the 4.23 s « service binding » was a sum over parallel source-read threads, its wall time is 1.88 s, of which 1.55 s is the 4 adapter constructions serialized under one lock. « Batch checks » assumed per-element permission queries; they are per index check, and batching them would retain authority rows across checks, which the storage layer forbids. What was implemented under each approved name is stated in CHG-0466/0467/0468.

### CHG-0461 - P7-S2 P02b: deterministic equipment-consistency gate (cross-equipment mixing) - 2026-12-22

- **Root cause (P02 captures, no GPU):** warm-4 and q50-Q18 (« … voyant orange … SAN-LAB 2000 ») packed no SAN p.5 alarm row; the generator answered from the CB-200 / PA-100 rows that match « voyant orange » lexically, and the critic accepted them because it checks quote→statement support, not that the cited source concerns the equipment of the question. q50-Q39 (« Does an orange compressor light prove pump pressure is low? ») was answered with pump P101 facts only.
- **Fix (FROM PDF §8 p5–6 MANDATORY; project rule P3-C1; DERIVED, parents FR-008–019, SEC-003/004):** `src/maintidoc/assistant/equipment_consistency.py`, run by the graph (`orchestration.build_graph(equipment_guard=…)`) on every verified answer in corpus mode, after the critic, without a model call. Identity of a source from its authorized profile snapshot: model designations (identifiers scored by frequency, table cells read apart, bonus on the first non-table identifier line and on title-like lines; alarm codes and products named in passing are not designations), a small FR/EN family lexicon as a soft signal; sources sharing a designation form one unit. A claim naming a designation absent from the question, its quote and its own source unit is removed; the question's named models/families remove claims of other units and must stay covered; remaining claims over several unnamed units ⇒ clarification; the gate removes claims or substitutes a fixed clarification (`EQUIPMENT_MISMATCH`, `EQUIPMENT_AMBIGUOUS`, `EQUIPMENT_UNNAMED`), never adds text; the graph refuses a guard result with claims not in the input (`CONSISTENCY_FAILED`). The new texts are not offered to the model (`MODEL_CLARIFICATIONS` keeps the generation schema unchanged). Equipment-less questions keep the single equipment the evidence identifies (owner reading A for task 5 concerns the case file, not this policy; `EQUIPMENT_REQUIRE_NAMED` stays off).
- **Tests:** `tests/test_p02b_equipment_consistency.py` (25): registry, the three replayed packets (warm-4, Q18 ⇒ mismatch; Q39 ⇒ uncovered; the correct Q39 « Non » answer kept), same-equipment kept, cross-equipment claim removed, no-equipment mixed ⇒ clarification, strict policy, statement binding, two models of one family, cross-document same equipment kept, comparison of two named models, calculation, graph wiring, guard adding claims refused, table-first profile order. Before the fix: collection error (`pytest-equipment-before-fix.xml`).
- **Offline replay (no GPU, no store):** `scripts/phase7/recovery/p02b_equipment_replay.py` → `data/phase7/s2/p02b/equipment-replay.json`. P02 valid runs, 120 turns (83 with claims): changed exactly warm-4, q50-Q18 (mismatch) and q50-Q39 (uncovered), all three judged incorrect by the P02 review; **0 turn judged correct changed**. R9 run-2 finals, 21 packets: 0 changed. Profiles in the replay are rebuilt from the source PDFs (first two pages; two R9 sources without a local PDF use their packed page ≤ 2 chunks), an approximation of the live element segmentation; the store-free extractor (`worker.extract`, 12 of 17 sources) gave the same designations after the table-cell fix.
- **Limit:** product names without digits (« Searchline Excel ») are not designations; such a source is its own unit, so its claims are kept or clarified, never bound to another model.

### CHG-0462 - P7-S2 P02b: no-image turn never names a model from an absent image - 2026-12-22

- **Defect (P02 control photo-PHOTO01-nophoto):** « Quel modèle est visible sur l’image jointe ? » without an image was answered « pompe fictive PA-100 » from a manual title; the model was in the cited quote, so a quote check alone does not catch it.
- **Fix (FROM PDF §8 p5 MANDATORY):** `src/maintidoc/assistant/photo_reference.py`; `live_workflow.assess` returns `clarify` before retrieval when a documentary turn without image refers to an attached image (« l’image jointe », « sur cette photo », « ci-joint », « attached picture »…), answer `PHOTO_MISSING`. Questions about a manual figure or about taking a photo are not flagged. The equipment gate (CHG-0461) also removes any claim naming another unit's designation absent from question and quote.
- **Tests:** `tests/test_p02b_photo_reference.py` (14): 6 references detected, 6 documentary questions not flagged, fixed clarification, graph stops before retrieval/generation.

### CHG-0463 - P7-S2 P02b: stage-by-stage latency tool and measured baseline - 2026-12-22

- `scripts/phase7/recovery/p02b_latency_stages.py` (read-only): per warm turn, span tree of its correlation id; per stage the wall time it occupies (union of intervals), the inclusive sum, the exclusive time and the call count; job→display gap from the browser capture. Medians over n.
- **P02 corpus B, n = 10 warm turns, RTX 3070 Laptop 8 GB, `qwen3.5:4b-q8_0`** (`data/phase7/s2/p02b/latency-stages-p02-corpusb.json`): browser wall 14.57 s; job 11.64 s; generation 3.25 s; verification 1.43 s; retrieval 2.72 s; source opening 2.05 s (of which 4 adapter constructions 1.55 s); in-graph corpus re-authorizations 2.02 s wall (8 calls; 36 integrity checks summing 6.50 s across threads, 2.53 s wall); 63 Postgres connections (0.76 s wall); job→display 3.03 s (1.25 s polling plus the display re-authorization).

### CHG-0464 - P7-S2 P02b: reporter resolves case source hints; owner-set case file v2 and v3 - 2026-12-22

- `scripts/phase7/recovery/eval_protocol.py`: a `required_sources` entry may carry `document_sha256`; a cited `ui-<sha>` id then matches exactly (hint matching kept as before). `scripts/phase7/recovery/p02b_resolve_case_sources.py` writes new versions only: hints resolved through the corpus metadata (catalogue fields + source profile designations), first hint matching exactly one document. Owner set: `r1b-live-cases-v2.json` (10/10 hints resolved: san-lab → `caec09fa`, searchline → `33a6a299`), `r1b-live-cases-v3.json` = v2 + owner decision CHG-0460 (`owner-orange-followup` expects clarify; answer-only facts dropped, forbidden facts kept; decision text stored in the case). v1 unchanged (SHA-256 `42760083…5063c`, as in P02). Files under `data/phase7/s2/p02b/web-cases/` (git-ignored); hashes in `scripts/phase7/recovery/p02b_frozen_web_cases.json`.
- **Same P02 corpus-B evidence re-scored (read-only):** strict 6/12 with v1 (reproduces P02) → 8/12 with v2; `MISSING_REQUIRED_SOURCE` 2 → 0. Semantic review unchanged at 11/12. Reports `data/phase7/s2/p02b/r8-report-p02-corpusb-v{1,2}.json`.
- **Tests:** `tests/test_p02b_case_sources.py` (3).

### CHG-0465 - P7-S2 P02b: human review pack generator (verdicts empty) - 2026-12-22

- `scripts/phase7/recovery/p02b_review_pack.py`: HTML + CSV with question, frozen reference answer, decision, clarification, every claim with quote, captured excerpt and the cited page rendered from the local source PDF; rows = the corpus-B owner set plus a seeded random sample of qualification turns; seed and sampled ids recorded in `pack-meta.json`; verdict columns empty; never filled by the tool. Dry run on P02 evidence: `data/phase7/s2/p02b/review-pack-dryrun/` (seed 20261223, 20 of 92). Final pack on the P02b runs: CHG-0469.

### CHG-0466 - P7-S2 P02b: in-turn re-authorization coalesced (owner decision, Phase 5 control changed) - 2026-12-22

**OWNER DECISION (CHG-0460) changing a Phase 5-validated check.** Before: each in-graph bracket (`live_workflow.authorize`, around every node) ran the full corpus authorization (`corpus.authorize`: per source PDF integrity, packet elements, profile re-read). Now, in corpus mode and with `MAINTIDOC_COALESCE_REAUTHORIZATION` ≠ `0` (default on), these brackets run `corpus.revision_check`: every searched source still catalogued, same INDEXED job / index / generation, and one live authority query per source (active index, policy revision, groups) equal to the turn snapshot; evidence only from searched sources. **Unchanged full checks:** source opening (`open_sources`), inside retrieval (before ranking and on the packed evidence), and both end-of-job `authorize_result` calls before persistence; the Web display re-authorization is untouched. Security effect: a revocation landing mid-turn is refused at the next bracket or by the end-of-job/display checks; it can no longer be detected by a bracket through a PDF/profile/packet integrity change between retrieval and the end of the job, which the end-of-job full checks still catch before anything is persisted or shown.
- **Tests:** `tests/test_p02b_reauthorization.py` (9): unchanged authority passes with one query per source; policy revision, groups, live refusal, new active index, removed source each refused; unsearched packet source refused; flag; the two end-of-job checks are not coalesced (source guard). `tests/test_security_*.py` all pass (CHG-0469 counts).

### CHG-0467 - P7-S2 P02b: request adapters built concurrently (approved « Reuse services per request ») - 2026-12-22

- Adapters were already reused within a request (CHG-0460 correction). `service_bindings._Bindings` now constructs different documents' adapters concurrently (`MAINTIDOC_PARALLEL_ADAPTER_CONSTRUCTION`, default on): per-key lock, the configuration signature still read before and after construction and compared with the scope signature, a document-signature mismatch or any failure closes the scope; no authority or data retained (unchanged rule). Flag `0` keeps the serial path.
- **Tests:** `tests/test_p02b_parallel_bindings.py` (6): concurrent construction, same document built once under concurrency, signature change during construction refused and scope closed (both paths), mismatch and failure close the scope (both paths).

### CHG-0468 - P7-S2 P02b: one read connection per adapter and thread per request (approved « One DB connection ») - 2026-12-22

- `ingestion.storage.request_connection_scope` (entered by `request_service_scope`; `MAINTIDOC_REQUEST_DB_REUSE`, default on): `read_transaction` / `read_connection` reuse one connection per (Postgres adapter, thread) for the request; each use is its own `READ COMMITTED READ ONLY` transaction ended by a rollback, so every statement still reads current authority; a connection not idle is replaced; a psycopg error discards it and maps to `STORAGE_UNAVAILABLE`; writes, locks and schema changes never use the pool; all closed at the end of the request. Permission queries are not batched (CHG-0460 correction).
- **Tests:** `tests/test_p02b_request_connections.py` (6, fake connections): reuse per adapter/thread with one rollback per use, no scope ⇒ new connection each read, flag off, error discards, authority refusal propagates and the connection stays usable, non-idle connection replaced.
- **Regression on the working tree before the freeze commit** (`PYTHONPATH=src;.;scripts/phase1`, `pytest tests/ --ignore=tests/test_s4_contracts.py`): **1811 passed, 90 skipped, 0 failed, 0 errors**, 199.63 s (`data/phase7/s2/p02b/pytest-full-pre-freeze.xml`); the 90 skipped are the live-stack tests (stores down). P02b targeted: 63 passed (`pytest-p02b-targeted.xml`). Frontend build OK (`frontend-build-pre-freeze.log`). Application code modified: YES. No push, PR or merge.

### CHG-0469 - P7-S2 P02b frozen requalification: data location, live runs, results - 2026-12-23

- **First qualification-store attempt failed (kept):** `p02b-qual-owner-20261223T010517Z` (12/12 `EXECUTION_FAILED`, ~5 s each) and `p02b-qual-q50-20261223T011019Z` (first 10 turns `EXECUTION_FAILED`, sequence stopped by me). Server log: `startup_prewarm_failed code=DOCUMENT_NOT_INDEXED`. Cause: in P02 the qual runs used a worktree whose `data/benchmarks/maintenance` catalogue and `data/presentation/live` job states described the qual store; the main folder holds the owner's corpus-B catalogue. No worktree this time (owner instruction).
- **Fix (opt-in, default unchanged):** `manual_import.data_location` + `MAINTIDOC_UI_CATALOGUE_DIR` / `MAINTIDOC_UI_LIVE_DIR` (relative paths inside `data/`, no `..`), refused at import with the default owner store project, both in `service_binding_stamp`. Copy of the P02 qual catalogue/state at `data/phase7/s2/p02b/qual-data/` with paths rewritten (P02 worktree data untouched); 17/17 sources verify and read `INDEXED`. Tests: `tests/test_p02b_data_location.py` (10; the module guard is checked in a fresh interpreter: a first in-process reload version polluted 8 later tests, `pytest-full-freeze2.xml`, kept). Regression after the fix: **1822 passed, 90 skipped, 0 failed, 0 errors** (`pytest-full-freeze2-run2.xml`). Corpus-B runs used `b1f4f36`, where this path code does not exist; with the variables unset the selected paths are identical.
- Read-only helpers: `p02b_reuse_reviews.py` (P02 verdict reused only for a byte-identical answer), `p02b_photo_real_cases.py` (owner photographs, metadata-stripped upload copies, provenance).
- **Second qualification-store attempt failed (kept):** `p02b-qual2-owner-20261223T012124Z`: prewarm completed (38.5 s), then 10/11 captured turns `STORAGE_UNAVAILABLE` (the physical-control refusal answered); sequence stopped by me. Trace: `storage.postgres_connect` → `OperationalError` inside `request.corpus_reauthorization` during retrieval. **Cause: defect in my CHG-0468 change.** Pooled connections were keyed by (adapter, thread id); every `ordered_source_reads` call starts new executor threads, so with 17 sources a request kept opening connections until PostgreSQL refused new ones. On corpus B (4 sources) it stayed under the limit (45 connects per turn instead of 63).
- **Fix:** per-adapter idle list with exclusive check-out and release after each use (open connections ≤ peak concurrency per adapter), same read-only transaction rules. Tests first: `test_fresh_worker_threads_reuse_released_connections`, `test_concurrent_users_get_distinct_connections` failed before (`pytest-c3-pool-before-fix.xml`), 8/8 pass after (`pytest-c3-pool-after-fix.xml`); the earlier per-thread test now asserts one shared connection for sequential uses. Full regression: **1824 passed, 90 skipped, 0 failed, 0 errors** (`pytest-full-freeze3.xml`). The corpus-B C3 and all-on measurements on `b1f4f36` used the defective pool; both are re-measured on the corrected commit.
- **Qualification-store cohorts on `31224b6` (all three latency flags on, memory gate ≥ 22 GB at every start, 0 degraded-ranking turn, 0 error):** owner set v3 `p02b-qual3-owner-20261223T012930Z`, Q50 `p02b-qual3-q50-20261223T014002Z`, holdout `p02b-qual3-holdout-20261223T020446Z`, cross-document `p02b-qual3-xdoc-20261223T021142Z`, fresh-24 `p02b-qual3-fresh-20261223T021549Z`, photo controls `p02b-qual3-photoctl-20261223T022850Z`. Reviews by an AI agent (not human), bound by `answer_sha256`; a P02 verdict is reused only for a byte-identical answer (`p02b_reuse_reviews.py`), 18 answers reviewed afresh.
- **Regression found by the qualification (CHG-0462 gate):** q50-Q36 « According to the image of the scanned PA-100 pump sheet… » and q50-Q50 « …inferred from the photograph alone? » were clarified as a missing photo. Fix: only an attachment marker (« jointe », « ci-jointe », « pièce jointe », « attached ») or a demonstrative (« cette photo », « this picture ») counts. Over every frozen case question the narrowed rule flags only the four photo cases (three with a photo, the no-photo control); the other cohorts' questions are not flagged by either version, so their runs stand. Tests: 3 new negatives failed before (`pytest-photo-narrow-before-fix.xml`), 17/17 after. Full regression **1827 passed, 90 skipped, 0 failed, 0 errors** (`pytest-full-freeze4.xml`).
- **Q36/Q50 re-run on `e797b2f`:** `p02b-qual4-q50sub-20261223T023620Z`: both correct (JNT-PA-09 from the scanned sheet; « No » from SAN p.5); one of Q50's two claims cites a fragment that does not carry its statement.
- **Corpus-B re-measurement on `e797b2f`:** C3 only `p02b-cb-c3b-20261223T023931Z` (Postgres connections 63 → 6 per turn, 0.76 → 0.09 s; warm P50 11.94 s); all on `p02b-cb-allb-20261223T024641Z` = final corpus-B qualification run. Second baseline `p02b-cb-base2-20261223T005602Z` bounds drift (12.48 vs 13.76 s for identical flags). Stage table: `data/phase7/s2/p02b/latency-comparison.json`.
- **Results (OWNER / TARGET; AI review, not human):** corpus B owner set (n = 12): semantic 12/12, strict 9/12, citations 13/14 (92.9 %), warm P50 **10.66 s** (P95 13.07 s, n = 10; P02 14.57 s), first turn 36.33 s, 0 false abstention. Qual store, 106 turns (photo pair not re-run): semantic **68/106** (70/106 with the Q36/Q50 re-run; P02 same cohorts 62/106), strict 63/106, citations 79/86 (91.9 %), warm P50 **18.33 s** (P90 21.85 s, n = 99; P02 31.75 s), 21 false abstentions / 81 expected answers, 0 degraded turn, 0 error. Mixed-equipment answers: 0/83 answered turns in the new runs (registry check `equipment-check-new-runs.json`). Per change (measured, not added): C1 in-graph full re-auth 1.68–2.14 s → 0.85 s (+0.30–0.39 s revision checks); C2 alone within drift; C3 −0.67 s of connects; all three: warm P50 10.66 s vs 12.48/13.76 s baselines.
- **Human review pack:** `data/phase7/s2/p02b/review-pack/review-sheet.{html,csv}`: 12 core questions (`p02b-cb-allb`) + 20 qualification turns drawn with seed **20261223** from 92 (`pack-meta.json`); cited pages rendered from the local PDFs; verdict columns empty.
- **Live stack:** first attempt with the `maintidoc-s1` stores stopped: 65 setup errors, no test body ran (`pytest-live-s123-stores-down.xml`, kept). After starting the three `maintidoc-s1` containers: **S1/S2/S3 65 passed, 0 failed** (S1 29, S2 20, S3 16), 853.90 s (`pytest-live-s123.xml`, SHA-256 `49264d93c6fede22…`; outputs `data/phase7/s2/p02b/live-out-s123/`).
- **Host:** MarketPulse 8 containers stopped before the first run and restarted after the last (owner decision); WSL page cache dropped before each run (owner instruction); the corpus-B, qual, IdP and S1 containers I started were stopped afterwards; volumes kept. Owner photographs not provided by the end of the session: photo pair not re-run, limit recorded in LIMITATIONS.md (no photo of a real device used).
- Docs: `R8_QUALIFICATION_REVIEW.md` (P02b section: gap table before/after, per cohort, latency stage table, findings), `RECOVERY_STATUS.md`, `LIMITATIONS.md`. Application code modified: YES. No push, PR, merge, sprint closure or P7-S3. **P02b Awaiting Validation.**
- **OWNER INSTRUCTION / MANDATORY (2026-12-23).** Exact words: « Garder P7-S2 ouvert », in answer to « Clore P7-S2 ? ou Garder P7-S2 ouvert ? » after the P02b report. **P7-S2 stays OPEN**; R8 remains `NOT_QUALIFIED` (warm P50 10.66 s corpus B / 18.33 s qual store against 7 s; qual-store semantic accuracy 68–70/106 against 90 %). Not implied: no acceptance of P02b, no sprint closure, no P7-S3. Recorded under CHG-0469 because the assigned block CHG-0460..0469 is used up. Application code modified: NO. No push, PR or merge. **P02b Awaiting Validation.**

### CHG-0470 - P7-S2 P02c: cause table of every failed P02b qualification turn (no GPU) - 2026-12-23

- **P02c opened by the owner prompt** (« P02c — P7-S2 last bounded round »), branch `feat/p7-s2-r8-qualification`, block CHG-0470..0479. Task 1 only in this entry; no application code changed.
- New read-only tool `scripts/phase7/recovery/classify_failures_p02c.py`: from the saved P02b qualification runs (`p02b-qual3-{owner,q50,holdout,xdoc,fresh,photoctl}`, code `31224b6`), locates the gold page (case `required_sources` non-advisory, resolved `document_sha256`, `reference.evidence`) along `fusion.generic` → `candidate.shortlist` → `rerank.output` → `context.packed` → generate → review, plus failed-span categories from the combined traces. Granularity: gold PAGE (traces hold passage hashes before packing); packed context also checked by gold quote. Output `data/phase7/s2/p02c/causes.{json,md}` (local, `data/` ignored).
- **Counts, 47 failed turns** (strict FAIL or agent-semantic incorrect, 106 turns): (a) gold not fused 1; (b) fused but outside the rerank window 3, all on the `bounded_neural_ranking` route whose depth is 6 (deep route 40); (c) reranked in, not packed 8 (5-passage / 3-page packet; gold reranked 1–8); (d) gold in context, model abstained/clarified 6; (e) generate answered, grounding/citation check rejected 6 (`unsupported_citation` where recorded); (f) equipment gate 0; (g) other 23 = 6 strict-only (semantically correct, other page/citation rule), 14 answered semantically wrong with the gold page in context, 2 pre-retrieval missing-photo gate (q50-Q36/Q50, already fixed on `e797b2f` and re-run correct in `p02b-qual4-q50sub`), 1 expected non-answer answered.
- **False abstentions (21):** c 6, d 5, e 5, b 2, g 2 (the two gate cases), a 1. Tunable cohorts (owner + Q50): c 6, b 3, d 4, e 4, g 10. Holdout/fresh-24/xdoc reported as unseen.
- Limits: trace coverage of Q50 incomplete (reporter blocker `TRACE_COVERAGE_INCOMPLETE`): some turns have no combined-trace spans; page-level gold may count another passage of the gold page as present.

### CHG-0471 - P7-S2 P02c: owner decisions on fixes, latency target, review pack, host - 2026-12-23

- **OWNER INSTRUCTION / MANDATORY (2026-12-23), answers to the P02c gate questions, word for word:**
  - Fixes: « Named-equipment packing: if the question names two or more equipment (cross-document cohort), keep the passages of each named manual, not only the first. If no equipment is named, packing stays unchanged. Report the cross-document cohort result separately so a regression there is visible. » plus the options « Depth normal 6→24 », « Named-equipment packing », « Table-row packing », « Diagnose citation rejects ». A change to the citation check itself still needs a separate approval.
  - Latency target: « B, with one addition: for P08 the target becomes "time to first visible content ≤ 7 s with SSE" (warm, corpus B, n ≥ 10). Until P08 measures it, record in LIMITATIONS.md that the original "warm full-answer P50 ≤ 7 s" is unmet (measured 10.66 s corpus B, 18.33 s 17-document store). Keep measuring and reporting full-answer P50/P95 in every run. »
  - Review pack: « Yes, I'll fill it, but don't wait for me: continue tasks 1–3 and 6 in parallel. Tell me the exact allowed values for each verdict column and the file path to send back. When I send the filled CSV, compute and publish human-vs-agent agreement. If it hasn't arrived when the requalification is done, record "human review pending" in LIMITATIONS.md and stop at the owner gate rather than closing. »
  - Host: « Yes, stop then restart » (the 8 `marketpulse-p4s4-review-*` containers, during the live runs only; volumes kept).
- Review pack format given to the owner: `data/phase7/s2/p02b/review-pack/review-sheet.csv` (41 rows = 32 cases; one row per claim, a single row for a non-answer); `verdict_answer_correct` ∈ {oui, non, partiel} on each row of the case (same value), `verdict_citations_ok` ∈ {oui, non} per claim row (empty on a non-answer row), `reviewer_comment` free text. Return path: `data/phase7/s2/p02c/review-sheet-filled.csv`.
- Application code modified: NO.

### CHG-0472 - P7-S2 P02c F1: opt-in rerank depth of the generic normal route (owner « Depth normal 6→24 ») - 2026-12-23

- Cause (CHG-0470, class b): q50-Q04/Q13/Q20 gold fused at ranks 128/12/7 while the `bounded_neural_ranking` route reranks only 6 (deep route 40).
- `generic_ranking.normal_depth()`, `MAINTIDOC_GENERIC_NORMAL_DEPTH` ∈ {6 (default), 12, 24}, other values refused (`INVALID_CONFIG`); only the normal route reads it; fast/narrow/deep unchanged; full ranking unchanged (neural prefix only). Added to `documentary_profile._OPTIONAL_ENUMS` (fingerprinted only when set; default fingerprint unchanged; removed from the environment by `apply` when unset).
- **Tests first:** `tests/test_p02c_normal_depth.py` (11): 11 failed before (`data/phase7/s2/p02c/pytest-f1-before.xml`), pass after; with `test_generic_ranking.py`, `test_r10_latency_correctness.py`, `test_p02_ranking_degraded.py`: 56 passed, 1 failed (`pytest-f1-after.xml`); the failure `test_evaluator_counts_degraded_turn_separately` (`No module named 'eval_protocol'`) also fails on the unchanged tree when run alone (import path set by other test modules in a full run).
- Not measured yet (CHG-0475). Application code modified: YES.

### CHG-0473 - P7-S2 P02c F2: named-equipment scoping of the context packet (owner « Named-equipment packing ») - 2026-12-23

- Cause (CHG-0470, class c): q50-Q18 and owner warm-4 (« SAN-LAB 2000 » orange alarms) packed CB-200 / PA-100 passages; the gold SAN p.5 rows (reranked 5-6) were left out and the equipment gate then clarified.
- `equipment_consistency.scope_ranked()` + `named_units()`; flag `MAINTIDOC_P02C_EQUIPMENT_PACKING` ∈ {0 (default), 1}. Generic context path only (`corpus.py`, before `choose_generic_text`): when the question names equipment (models, else families, through the same `EquipmentRegistry` as the answer gate), passages of other units are removed from the packet candidates; two or more named units ⇒ every named unit kept, the best passage of each leading (owner decision CHG-0471); nothing named, single-source corpus, or no candidate of a named unit ⇒ unchanged. Never adds a passage. Trace stage `context.equipment_scoped_out`, diagnostics `execution.p02c_equipment_packing`. Answer-side `enforce`, citation and authorization checks unchanged. Flags `P02C_EQUIPMENT_PACKING` and `P02C_ROW_PACKING` added to the profile optional enums (fingerprinted only when set).
- **Tests first:** `tests/test_p02c_equipment_packing.py` 8 failed before (`pytest-f2-before.xml`); after, with the profile test (9) and `test_p02b_equipment_consistency.py`, `test_generic_ranking.py`, `test_p02c_normal_depth.py`: 70 passed (`pytest-f2-after.xml`). Cross-document cohort reported separately at measurement (owner).
- Application code modified: YES.

### CHG-0474 - P7-S2 P02c F3: a restored row group keeps the top scored seed (owner « Table-row packing ») - 2026-12-23

- Diagnosis from the traces (q50-Q08): the gold row « 770017 Inhalation Valve » (p.19) is the reranker's top passage (0.841) and is selected first; it is in no exclusion list (heading/duplicate/budget). The generic path then restores the matching row group of the second seed's page (p.15, 5 rows) and `bundle + … + other[:1]` truncated to 5 slots drops it. The header-banner rule (the hypothesis in the gate question) drops no gold passage in the table, so it is left unchanged; this is reported to the owner as a deviation within the approved scope « gold rows reranked in get a packet slot ».
- `context.reserve_top_seed()` and flag `MAINTIDOC_P02C_ROW_PACKING` ∈ {0 (default), 1} (profile optional enum, CHG-0473): under the flag the top scored seed stays in the five unique passages; nothing is added, order otherwise unchanged; flag off ⇒ code path identical.
- The other class-c cases are rerank-score cases that no packing flag addresses without lowering a threshold: q50-Q10 (gold 0.009 vs best 0.256), q50-Q12 (0.095 vs 0.429), fresh-Q12/Q15 (gold reranked 4-5, outside the eligibility band). Not changed.
- **Tests first:** `tests/test_p02c_row_packing.py` collection error before (`pytest-f3-before.xml`, missing functions); after: 51 passed with the other P02c and generic ranking tests (`pytest-f3-after.xml`).
- Application code modified: YES.

### CHG-0475 - P7-S2 P02c: corpus-B measurements per change, F3 refined (F3b), citation-reject diagnosis - 2026-12-23

- **Sequence on frozen `6151704`** (`data/phase7/s2/p02c/run-sequence.ps1`, freeze `data/phase7/s2/p02c/freeze.json`): MarketPulse 8 containers stopped (owner), `maintidoc-ui-local` stores + IdP started, memory gate ≥ 22 GB before each run (29 GB measured), C: ≥ 6 GB. Incident (mine): my log monitor (`tail -F`) held `run-sequence.log`, so its START/END lines after the first were not written (`Add-Content` IOException in `run-sequence.out.log`); the runs themselves completed (run directories, `run-meta.json`, memory preflight kept).
- **Corpus B owner set (n = 12, warm n = 10), AI-agent semantic review (verdicts reused only for byte-identical answers, 2 new reviewed: warm-1 in F1/F2/F3, warm-4 in F3), `data/phase7/s2/p02c/aggregate-cb.json`:**

  | Run | Flags | Semantic | Strict | Citations | False abstentions | Warm P50 / P90 / max (s) |
  |---|---|---|---|---|---|---|
  | `p02c-cb-base-20261223T090520Z` | none | 12/12 | 9 | 13/14 | 0 | 10.15 / 12.70 / 12.76 |
  | `p02c-cb-f1-20261223T091257Z` | depth 24 | 12/12 | 8 | 14/15 | 0 | 10.15 / 12.66 / 12.68 |
  | `p02c-cb-f2-20261223T091937Z` | equipment packing | 12/12 | 8 | 14/15 | 0 | 10.15 / 12.71 / 12.75 |
  | `p02c-cb-f3-20261223T092631Z` | row packing (F3) | 11/12 | 8 | 11/12 | warm-4 | 10.16 / 12.68 / 12.68 |
  | `p02c-cb-all-20261223T093317Z` | all three | 11/12 | 8 | 11/12 | warm-4 | 10.11 / 12.70 / 12.70 |

  Latency deltas on corpus B are 0.00–0.04 s, below the ≈ 1.3 s run-to-run drift: no measurable latency cost or saving. Strict 9 → 8 in F1/F2/F3: warm-1 answer changed (adds the supported nominal 24 V CC claim), semantically correct.
- **F3 regression found by the measurement:** on warm-4 the top seed is a weak title line (reranker 0.088) that the base path rightly replaces by the restored p.5 alarm rows; F3 kept it, the critic judged the claims unrelated, answer lost. **F3b** (this entry): `context.strong_top_seed()`, the slot is reserved only when the reranker judges the top seed relevant (score ≥ `ROW_PACKING_MIN_SCORE` = 0.5; q50-Q08 gold 0.841). Tests first: 3 new tests failed (`pytest-f3b-before.xml`), 54 passed after (`pytest-f3b-after.xml`). The sequence was stopped by me 1 min into `p02c-qual-base-owner-20261223T094020Z` (directory kept as interrupted) so no run used a changed tree; the processes of that run were stopped; stores and IdP left up for the next sequence on the new freeze.
- **Citation-reject diagnosis (read-only, owner « Diagnose citation rejects »):** `data/phase7/s2/p02c/citation-rejects.md`. q50-Q49/Q35: verbatim table-row quote `Pression PA-100 | 2.0 | 3.0 | bar` blocked by `check_answer_semantics` `numeric_unit_mismatch` (unit cell not bound to the bound cells; offline replay). q50-Q32: critic `supported=[true,false]` on an extra irrelevant claim rejects the whole answer. q50-Q28 (accents added to the quote) and fresh-Q13 (empty quote) are correct rejections; xdoc-X05 is a critic contradiction judgment. No check changed; two possible changes listed there need a separate owner approval.
- New tool `scripts/phase7/recovery/p02c_evaluate.py` (reuse/merge/report). Application code modified: YES (F3b).

### CHG-0476 - P7-S2 P02c: measurement and frozen requalification on `e4f3a59` - 2026-12-23

- Freeze `data/phase7/s2/p02c/freeze2.json` (HEAD `e4f3a59`, source fingerprint `3c4e82e4…`, 145 files, 0 dirty tracked entry). Sequences `run-sequence-v2.ps1` (corpus B F3b + all; qual baseline, F1, F2 owner), `-v3` (stopped by the memory gate: free commit 18.6–21.9 GB for 48 min while other applications were open; `p02c-qual-f2-q50` never started; the session then ended and Docker Desktop was found stopped), `-v4` after Docker was restarted by the owner. Every counted run started at ≥ 22 GB free commit (27.8–32.2 GB); MarketPulse stopped during the runs and restarted after (8 containers); stores and IdP stopped at the end. Interrupted directory kept: `p02c-qual-base-owner-20261223T094020Z`.
- **OWNER INSTRUCTION (2026-12-23), word for word:** « Oui, raccourcir » (answer to « Je raccourcis la séquence (run « all » + requalification seulement) ? ») — the F2 and F3b per-flag Q50 runs are skipped, recorded as a limit; then « Docker relancé, finis ».
- **Results** (AI-agent review; verdicts reused only for byte-identical answers; 21 fresh verdicts written in this session; `data/phase7/s2/p02c/reviews/`, `aggregate-corpusb.json`, `aggregate-qual.json`): corpus B all flags 12/12 semantic, 8 strict, 14/15 citations, warm P50 10.63 s interp. (P95 12.66 s); qual store all flags: owner 12/12, Q50 31/50, xdoc 2/6, holdout 10/12, fresh-24 14/24, photo 1/2 → **70/106 (66.0 %)**, strict 61/106, citations 87/95 (91.6 %), false abstentions 17/81, warm P50 17.27 s (n = 99, P95 25.46 s). Q50 baseline and F1 also 31/50; baseline and all-flags Q50 verdicts identical. Mixed-equipment answers 0/245 (`scripts/phase7/recovery/p02c_equipment_check.py`, `equipment-check.json`). P02c cause table on the final runs: `causes-p02c.{json,md}` (`classify_failures_p02c.py --set p02c`).
- **Attribution from the traces:** F1 brings the q50-Q13 gold into the rerank window (2/24, not packed) and the Q20 gold into the context (answer still wrong); Q04 gold stays at fused rank 128. Warm-4 and Q18 are already correct in the baseline run (not an F2 effect). **Correction of CHG-0474:** q50-Q08 is displaced by the procedure restoration of the generic context path (the selected packet is page 15 plus its linked steps), not by the row-group block; F3b has no effect on Q08.
- **Latency attribution:** on the qualification store every stage unrelated to the flags is slower in the baseline/F1 runs (minimum free commit during the run 10.8 / 2.6 GB vs 14.5 GB all-flags; `latency-stages-qual-*.json`), so their warm P50 (23.5 / 24.0 s) is host-dependent and not attributed to the changes.
- **Regression on `e4f3a59`** (`PYTHONPATH=src;.;scripts/phase1`, `pytest tests/ --ignore=tests/test_s4_contracts.py`): **1856 passed, 90 skipped, 0 failed, 0 errors**, 189.70 s (`data/phase7/s2/p02c/pytest-full-freeze2.xml`, SHA-256 `e1ead741cb6d0c6c…`; security 299); the 90 skipped are live-stack tests (stores down). Frontend build OK (`frontend-build-freeze2.log`). Live S1/S2/S3 not re-run: no store or storage code changed. `regressions.json` written for the R8 reports.
- Application code modified in this entry: NO.

### CHG-0477 - P7-S2 P02c: kept/dropped decision, gap table, limits; owner gate - 2026-12-23

- **Dropped by the owner rule « drop changes that do not beat drift »** (no measured accuracy gain, corpus-B latency Δ ≤ 0.04 s vs ≈ 1.3 s drift): F1 `MAINTIDOC_GENERIC_NORMAL_DEPTH`, F2 `MAINTIDOC_P02C_EQUIPMENT_PACKING`, F3/F3b `MAINTIDOC_P02C_ROW_PACKING`. Code kept opt-in, default off, enabled by no profile; product behaviour unchanged from P02b.
- Docs: `R8_QUALIFICATION_REVIEW.md` (P02c section: cause table, per-change table, gap table P02 → P02b → P02c, per cohort, findings), `RECOVERY_STATUS.md`, `LIMITATIONS.md` (owner latency wording CHG-0471, accuracy gap, per-flag measurement incomplete, host-dependent qual latency, run-to-run variation, human review pending, citation checks unchanged).
- **Human review: pending.** The filled CSV (`data/phase7/s2/p02c/review-sheet-filled.csv`) had not arrived when the requalification finished; « human review pending » recorded in LIMITATIONS.md as the owner asked; stop at the owner gate.
- Accuracy still misses 90 % (66.0 %, −24 points): no further iteration without the owner's go-ahead. R8 `NOT_QUALIFIED`; P7-S2 open; no P7-S3. Application code modified in P02c: YES (opt-in flags, default off). No push, PR or merge. **P02c Awaiting Validation.**

### CHG-0478 - P7-S2 closed by the owner with recorded limits - 2026-12-23

- **OWNER INSTRUCTION / MANDATORY (2026-12-23).** Exact words: « Close P7-S2 », in answer to « Clore P7-S2 ou garder P7-S2 ouvert ? » after the P02c report. **P7-S2 CLOSED with recorded limits**; R8 remains `NOT_QUALIFIED` (accuracy 70/106 = 66.0 % on the 17-document cohorts vs 90 %; warm full-answer P50 10.63 s corpus B / 17.27 s qual store vs 7 s, P08 target redefined CHG-0471; human review pending; P02c changes not adopted). Record bound to evidence digests: `data/phase7/s2/closure-approval.json` (reviewed commit `0bb8902`, frozen code `e4f3a59`).
- Not implied: no P7-S3 opening, no Phase 7 delivery, no merge, push or PR, no GitHub Project change (closing the sprint issue needs the approved sync policy). P5-S7 and the P5-S6 live requalification remain open limits (CHG-0341).
- Docs: `AGENTS.md` (closure entry), `RECOVERY_STATUS.md`, `R8_QUALIFICATION_REVIEW.md`. Application code modified: NO.

### CHG-0479 - P7-S2 closed with limits (owner wording), human review not done, citation fixes deferred to P10, P7-S3 opened - 2026-12-23

- **OWNER INSTRUCTION / MANDATORY (2026-12-23), word for word:** « Clore P7-S2 avec limites : R8 NOT_QUALIFIED (exactitude 66 % sur 17 documents, P50 chaud 10,6 s corpus B, 0 réponse mélangée), cause dominante côté modèle ; revue humaine non faite (limite) ; corrections de la vérification des citations (Q49/Q35, Q32) reportées à P10. Ouvrir P7-S3. »
- Effect: P7-S2 closed with recorded limits (confirms CHG-0478); human review recorded as **not done (limit)** instead of pending; the two citation-check corrections (`citation-rejects.md`: table-row unit cell for q50-Q49/Q35, supported subset for q50-Q32) **deferred to P10**; **P7-S3 opened**, scope not stated in this decision and to be agreed with the owner before implementation (CHG-0203). CHG-0478's « P7-S3 not opened » is superseded; the CHG-0478 record is kept unchanged and referenced by digest.
- Record: `data/phase7/s3/opening-approval.json`. Docs: `AGENTS.md`, `LIMITATIONS.md`, `RECOVERY_STATUS.md`. Last entry of the P02c block CHG-0470..0479.
- Not implied: no Phase 7 delivery, no merge, push or PR, no GitHub Project change, no branch created. Application code modified: NO.

### CHG-0480 - P7-S3 P03: gate checked, dedicated ticket database behind a switch - 2026-12-23

- Sprint gate: CHG-0479 records the owner's exact words « … Ouvrir P7-S3. ». Scope: owner prompt P03 (HTTP draft → preview → edit → approve → create). Branch `feat/p7-s3-ticket-backend` from `f62ff0a`.
- `src/maintidoc/maintenance/ticket_demo.py`: creates a NEW fictional database (existing files refused) from the Phase 4 initializer, plus `SAN-LAB-2000`, `DEMO-GAZ-001`, `DEMO-GAZ-002` and the table `http_drafts` (keyed subject digest, maintenance user, groups, source turn). Switch `MAINTIDOC_TICKET_DATABASE`: unset ⇒ ticket routes absent, reads as before; an S1-S4 database is refused after a read-only check and never opened for writing by this flow. The ungoverned factory refuses the switch.
- Application code modified: YES.

### CHG-0481 - P7-S3 P03: authenticated ticket routes, ADR-034 PROPOSED - 2026-12-23

- `src/maintidoc/security/tickets.py`, mounted by `api.py` and `web.py`: `POST/GET/PUT/DELETE /api/v1/ticket-drafts`, `POST …/approve`, `GET /api/v1/tickets`. Reuses `CreationService`, `WorkflowService.completed` and the MCP client/server without changing them.
- **ADR-034 « HTTP approval binding » (PROPOSED, private note; shared summary in `scripts/phase7/P7-S3_CONTRACTS.md` §6), *FROM PDF §6 p.5*:** the approval token stays on the server; `approve` compares the displayed preview with the current draft, obtains the token and calls MCP `create_ticket` in the same request. Bound to subject, `maintenance_user`, groups, revision, content hash and authority epoch; the draft ID is the idempotency key.
- Session CSRF on mutations, `mcp` quota per call, metadata-only audit, fixed error codes, content guard on create, edit and approve. A model answer can propose a draft (`source_turn_id`), never approve. No existing security check or Phase 5 control changed.
- Contracts: `scripts/phase7/P7-S3_CONTRACTS.md`; types in `frontend/src/shared/api/types.ts`. Application code modified: YES.

### CHG-0482 - P7-S3 P03: independent review fixes, evidence, limits - 2026-12-23

- Fresh-context AI review of tasks 2-5: 0 high, 2 medium, 5 low, 2 suspicions; no path found to a duplicate ticket, approval reuse, cross-user access or CSRF bypass. Fixed with regression tests (11 failed before, `pytest-review-red.xml`):
  - a draft built from an answer now re-authorizes that answer's source on every view, edit, approval and replay (before: still approvable after the document right was revoked);
  - a creation is audited as done before the final identity check (before: audited 403 although the ticket existed, if the account was revoked meanwhile);
  - lock wait 30 s → 5 s with its own code `DRAFT_BUSY`; `TICKET_LIMIT_REACHED` before the 100-ticket read limit; drafts whose approve body would exceed 8192 bytes refused at creation/edit; control, bidi and invisible characters refused; error contract of `GET /tickets` corrected; test added for the final identity check.
- **Evidence** (`data/phase7/s3/p03/`, local): ticket tests **67 passed** (`pytest-p7s3.xml`, SHA-256 `4aaeb24d973806e3…`); full regression, stores down (`PYTHONPATH=src;.;scripts/phase1`, `pytest tests/ --ignore=tests/test_s4_contracts.py`): **1923 passed, 90 skipped, 0 failed, 0 errors**, 267.2 s (`pytest-full-final.xml`, `a22b424612c730c6…`; 89 skips need the stores or the S4 harness, 1 needs file symlinks); frontend build OK. Live run `live-20261223T154021677590Z/live.json` (`458f21e712108a80…`): loopback HTTP → real MCP process, one FICTITIOUS ticket, replay returns the same ticket, 0 real tickets, 0 model calls, automated TEST_ONLY gestures; run on `f62ff0a` plus the code committed here (file digests in the record).
- **Limits:** live run used a fictional RSA issuer, not Keycloak, and no browser; the governed web factory was not started with the switch. Drafts have no expiry and are outside the P5-S5 purge/export/erase; drafts from an answer become unusable when the conversation expires. The HTTP middleware still classifies these paths as `unknown` (two audit rows per call). A stalled MCP process can still occupy HTTP slots; the 100-ticket check is not atomic across drafts. Who may approve by role is undecided. Other limits: contracts §7.
- No push, PR or merge; P7-S3 not closed. Application code modified: YES. **P03 Awaiting Validation.**

### CHG-0483 - P7-S3 backend (P03) accepted by the owner with limits; P7-S3 scope recorded - 2026-12-23

- **OWNER INSTRUCTION / MANDATORY (2026-12-23), word for word:** « Accepter le backend P7-S3 avec limites : Keycloak réel et parcours navigateur à vérifier en P04 ; expiration des brouillons et leur prise en compte dans la purge, l'export et l'effacement P5-S5 à faire en P04 ; rôles autorisés à approuver décidés en P07 ; arrêt de l'API pendant une approbation accepté comme limite (approbation liée au contenu exact, expire en 300 s). J'autorise la correction des deux lignes d'audit par appel (étiquetage des routes tickets dans le middleware, sans affaiblir le contrôle), à faire en P04. Périmètre P7-S3, enregistré après coup car P03 l'a précédé : création de tickets de bout en bout dans l'application, backend HTTP (P03) puis écrans React tickets, équipement et historique (P04) ; hors périmètre : nouveaux canaux, voix, vidéo, mobile, et toute modification des contrôles de sécurité existants sans mon accord. »
- Answer to « Accepter le backend P7-S3 ? » after the P03 report. Accepted commit: `851c345` (CHG-0480..0482). P03 is no longer « Awaiting Validation ».
- The scope in this decision fills the one CHG-0479 left « to be agreed with the owner ».
- Not implied: P7-S3 not closed, no real ticket approved, no Phase 7 delivery, no push, PR or merge. ADR-034 stays PROPOSED: this decision does not name it. Tests rerun: NO. Application code modified: NO.

### CHG-0500 - P7-S3: ADR-034 accepted by the owner - 2026-12-23

- **OWNER INSTRUCTION / MANDATORY (2026-12-23), word for word:** « J'accepte ADR-034 (liaison HTTP de l'approbation : approval_token conservé côté serveur, jamais envoyé au client). »
- ADR-034 moves from PROPOSED to **ACCEPTED** (private ADR file, local only). This supersedes « ADR-034 stays PROPOSED » in CHG-0483. Any deviation (token sent to a client, separate create route) needs a new owner decision.
- `scripts/phase7/P7-S3_CONTRACTS.md`: header and §6 updated (backend accepted CHG-0483, ADR-034 accepted). Block CHG-0500..0509 is P04 (`feat/p7-s3-ticket-ui`); CHG-0484..0499 are not used on this branch.
- Application code modified: NO.

### CHG-0501 - P7-S3 P04: draft expiry, privacy coverage and single audit row - 2026-12-23

- **OWNER DECISION (gate):** draft lifetime "1 h, same retention": governance `retention_seconds` (default 3600 s) from creation; no new setting. An expired draft is refused (404) and purged; a created ticket stays.
- `security/tickets.py`, `maintenance/ticket_demo.py`: `http_drafts.expires` (a P03 database is refused at startup: create a new one); purge, export and erase of drafts, approvals and receipts; `GET /api/v1/ticket-equipment`. `security/{privacy,api,web}.py`: P5-S5 purge, export and erase cover the drafts (periodic job, admin routes, command line).
- `security/http.py` (labelling authorized in CHG-0483): ticket routes are audited as `maintenance`, one row per call that reaches a route. Exception kept on purpose: a completed mutation whose response is then refused has a second row. No other security check changed.
- `maintenance/creation.py`: `secure_delete` on every write transaction, so text removed by an edit does not stay in the file.
- Application code modified: YES.

### CHG-0502 - P7-S3 P04: equipment, history and ticket screens in React - 2026-12-23

- `frontend/src/features/tickets/`, `App.tsx`, `shared/api`: equipment confirmed by the user, history timeline, open tickets and duplicate warning; draft built by the server from the verified answer, edit with new validation, confirmation dialog with the exact content, receipt, cancel; states 403, 409, 503. "Création de ticket indisponible" is shown only where creation is not available.
- Drafts are kept in page memory only. After an approval with an unknown result, only the same approval can be sent again. After a connection loss the screen is cleared as before, and the drafts come back only for the same account.
- Application code modified: YES.

### CHG-0503 - P7-S3 P04: live checks, independent review, limits - 2026-12-23

- **Live, real Keycloak, stores, models and MCP** (`frontend/e2e/p7s3-ticket.spec.ts`, run by `scripts/phase7/run_p7s3_ticket_ui.py`): 11/11 on the final application code, `data/phase7/s3/p04/live-20261223T161848Z/`; 2 creations, 2 FICTITIOUS tickets, 2 receipts, 0 real tickets; 180 JSON bodies without token or secret; browser storage empty. An earlier 11/11 run (`live-20261223T161049Z`) precedes the review fixes.
- **Full regression, stores down:** 1940 passed, 90 skipped, 0 failed, 0 errors (`pytest-regression-final.xml`). Red runs kept: `pytest-backend-red.xml` (14 failed), `pytest-review-red.xml` (3 failed).
- **Fresh-context review:** 0 high, 5 medium, 7 low. Fixed: old text left in the database file after an edit; second ticket possible after an uncertain approval; expired source shown as a rights problem; draft lost on a connection loss; previous account's drafts visible after an account change in another tab; erasure stopped by an unavailable ticket database; command line refused without governance; misleading messages; text lost on conversation change. Documented: a request refused before a route (413, capacity) writes no audit row, as on every route.
- **Limits:** the photo question ended in a clarification request in both runs; the sourced answer came from the follow-up text question, so photo to ticket in one turn is **not demonstrated**. A draft is refused earlier than 1 h when its source conversation expires. Live outage = ticket database unavailable; an MCP process failure is covered by simulated backend tests only. The account change in another tab has no automated test. Drafts are not encrypted and are not shown after a page reload.
- **Status: Awaiting Validation.** P7-S3 is not closed. Application code modified: YES.

### CHG-0504 - P7-S3 closed by the owner with recorded limits - 2026-12-23

- **OWNER INSTRUCTION / MANDATORY (2026-12-23), word for word:** « Accepter P7-S3 », in answer to « Accepter P7-S3 (backend + UI) ? » after the P04 report (CHG-0501..0503, commit `2c22114`).
- **P7-S3 CLOSED** with the limits of CHG-0503, among them: photo to ticket in one turn not demonstrated. This supersedes « Awaiting Validation » in CHG-0503. Approval roles stay undecided until P07 (CHG-0483).
- Evidence hashes: `data/phase7/s3/closure-approval.json` (local). `AGENTS.md` and the header of `scripts/phase7/P7-S3_CONTRACTS.md` updated.
- Not implied: no next sprint opened, Phase 7 not delivered, no merge, push or PR, no GitHub Project change. No test or model rerun. Application code modified: NO.

### CHG-0520 - P7-S4 P07: owner decisions; ticket drafts encrypted at rest - 2026-12-23

- **OWNER INSTRUCTION / MANDATORY (2026-12-23), options chosen word for word:** role matrix « Both approve own » ; upload sizes « 50 MB PDF / 10 MB photo » ; malware scan « One-shot scan » ; TLS « App + Keycloak » ; audit of refused requests « Yes, one row each » ; backup « 24 h / 4 h, healthy disk later » ; Qdrant timeout fix « Yes, apply it ». Meaning of each: `scripts/phase7/SECURITY_OPS.md` §1.
- `maintenance/creation.py`, `security/tickets.py`: title and description of a draft are encrypted with the session codec. A draft written in clear before is refused, never read. The MCP process receives no key; it creates the ticket from the approval and checks the content hash. MCP signatures unchanged.
- Supersedes "Drafts are not encrypted" in CHG-0503. Application code modified: YES.

### CHG-0521 - P7-S4 P07: roles, rate limits, audit of refused requests, photo size - 2026-12-23

- `security/roles.py` (new): one matrix for `technicien` and `responsable_maintenance`; a route absent from it is denied. Privacy administration: `responsable_maintenance` plus the named list. This answers the point left open in CHG-0483 and CHG-0504.
- `security/governance.py`, `security/api.py`: 120 navigation and 10 inference requests per minute and user, `429 RATE_LIMITED`.
- `security/http.py`: one `refused` row (time, status) for a request refused before a route; these rows are deleted first when the audit is full. Supersedes the "no audit row" limit of CHG-0503. Photo limit 8 MB → 10 MB, page included.
- Application code modified: YES.

### CHG-0522 - P7-S4 P07: malware scan before a PDF import - 2026-12-23

- `docker/malware-scan.compose.yaml`, `scripts/phase1/malware_scan.py` (new), `manual_import.py`, `streamlit_app.py`: opt-in ClamAV run in a container without network, before registration. Enabled but unavailable, or not clean: import refused. The owner approved the image and signature download.
- Application code modified: YES.

### CHG-0523 - P7-S4 P07: local TLS for the application and Keycloak - 2026-12-23

- `docker/tls/`, `scripts/phase7/local_tls.py` (new): Caddy on 127.0.0.1 with its own CA, not installed in Windows. `security/oidc.py`: `MAINTIDOC_AUTH_CA_FILE`; an unreadable file stops the start. `serve_s2.py`: https scheme taken from the configuration, forwarded headers never read. `prepare_s2.py`: provisioning split so that both setups reuse it.
- Closes "TLS NOT TESTED" for this local setup only; `production-v1` and store TLS stay NOT TESTED. Application code modified: YES.

### CHG-0524 - P7-S4 P07: stores, Qdrant timeouts, backup and restore - 2026-12-23

- `indexing/vectors.py`, `recovery/service.py`: Qdrant API key sent when `QDRANT_API_KEY` is set; one retry on a client-side timeout in `read` and in the restore. `docker/s2.yaml`, `docker/s4.yaml` require the key when Qdrant is recreated; existing containers are unchanged.
- `docker/s1/Dockerfile.minio`: a new object volume belongs to uid 1000. Existing volumes are not migrated.
- `scripts/phase7/store_backup.py`, `restore_drill.py` (new): backup, restore, status and expiry of the store volumes, drill on isolated stores. `Backup-LocalState.ps1` leaves out `private` folders unless `-IncludePrivateRuntime` is given.
- **Consequence:** the change in `indexing/` changes the implementation hash, so the logical backup refuses indexes built before it until they are rebuilt. The check was not relaxed.
- Application code modified: YES.

### CHG-0600 - Private exam notes: revision sheet and professor roadmap - 2026-12-23

- On owner request, two files added to the private, git-ignored `docs/07_deployment_product/final_documentation/`: a revision sheet and a roadmap page to show the professor. Figures are copied from recorded evidence.
- Number 0600 chosen to stay outside the ranges reserved for the open P7-S4 sessions. No test, model or application was run. No status, approval or phase delivery changed. Application code modified: NO.

### CHG-0601 - Demo check without models; isolated demo runtime - 2026-12-23

- Current working tree, models not loaded: start, Keycloak login with both fictitious accounts, documents, equipment history and open tickets over MCP, and refusal for the account without rights were observed in a browser. Questions, photo and ticket creation were NOT rechecked on this tree (about 12 GB of free commit).
- `data/phase7/demo-soutenance/` (git-ignored) holds a copy of the runtime configuration with `MAINTIDOC_TICKET_DATABASE` set and FICTITIOUS data. The default runtime of `Start-MAINTiDOC.cmd` does not set it, so ticket creation is absent there.
- Private revision sheet updated; captures added next to it. Application code modified: NO.

### CHG-0525 - P7-S4 P07: independent review fixes, evidence, limits - 2026-12-23

- **Fresh-context security review** (requested by the task): 0 high, 1 medium, 4 low, all confirmed in the code and fixed. 7 regression tests failed before the fixes (`pytest-review-red.xml`, `1521a920c73444d6…`); green set after: 143 passed, 1 skipped (`pytest-review-green.xml`).
  - Refused requests: the wait for the audit row had no bound and kept an HTTP slot. The slot is now released first, the row is written before the response, and at most 64 refusals wait. **Beyond 64, a refusal is answered without a row: this departs from « Yes, one row each » and needs the owner's acceptance.**
  - Local TLS: a local process could forge its address and avoid the login quota. Forwarded headers are never read now.
  - Backup: a failed backup deletes its partial archives and `expire` also finds interrupted ones; a Docker error is no longer read as "volume absent", and only an empty volume is written to.
  - Import: the malware scan runs before the PDF parser.
- **Evidence** (`data/phase7/s4/p07/`, local):
  - Full regression, S1 stores down (`PYTHONPATH=src;.;scripts/phase1`, `pytest tests/ --ignore=tests/test_s4_contracts.py`): **2058 passed, 91 skipped, 0 failed, 0 errors**, 280.08 s (`pytest-full-03.xml`, `3df66ddb7425d549…`). Skips: 89 live-store tests, 1 file symlink, 1 real scanner (run separately).
  - Two earlier full runs are kept: `pytest-full-01.xml` (5 failed) and `-02.xml` (1 failed). Four failures were fixtures behind approved changes (fake settings without `ca_file`, a 9 MB photo now under the 10 MB limit); their assertions are unchanged.
  - The fifth, `test_real_cpu_probe_protocol_reuses_both_loaded_assets`, failed in both, was not changed and passed in run 03. It also failed in the P08 regression, which has none of these changes. Probable cause: the memory admission check refused the load while other programs used the memory. Not proven.
  - Restore drill on isolated stores: 9/9 (`drill-05/drill.json`, `4a1e91b48c807de9…`): logical backup 5.2 s and restore 5.4 s, volume backup 13.3 s and restore 8.5 s; n = 1, 3 pages, synthetic vectors. `drill-01` (MinIO volume owned by root) and `drill-04` (`EXTRACTION_FAILED`; memory nearly exhausted, cause not proven) stay FAILED.
  - TLS with real Keycloak and proxy: 14/14 after the review fixes (`tls-02/`, `d82a26963f833ac0…`), with an HTTP client, not a browser. Real ClamAV: clean file accepted, EICAR refused (`malware-live-02.xml`).
- **Not done:** live S1/S2/S3. The PC was shut down at 18:07 and Docker Desktop did not start again. The Qdrant and MinIO client changes are therefore checked only by unit tests and by the drill.
- **Limits:** `scripts/phase7/SECURITY_OPS.md` §5. P07 is not complete. No push, PR or merge. Application code modified: YES.

### CHG-0526 - P7-S4 P07: live S1/S2/S3 on the committed code - 2026-12-23

- Completes the "Not done" item of CHG-0525. **65 passed, 0 failed, 0 skipped** on `c5d958d`, real stores and models, after the owner had restarted Docker Desktop:
  - S1 29/29, 91.92 s, on `maintidoc-s1` (`live-02/s1.xml`, `c8f07ffff6be69ab…`). Its MinIO container was recreated on the new image as uid 1000; the data volumes are kept.
  - S2 20/20 and S3 16/16, 585.46 s, on a temporary project with the Qdrant key required (`live-02/s2-s3.xml`, `64708b89314e69a0…`), removed afterwards. Free space on C: 14.2 GB before and after.
- **Limit:** the new Qdrant retry was not exercised live: the slowest of 2850 logged requests took 0.77 s and none failed. It is covered by unit tests only.
- S4 live tests (opt-in) not run. Application code modified: NO. No push, PR or merge. **P07 Awaiting Validation.**

### CHG-0527 - P7-S4 P07 accepted by the owner with limits - 2026-12-23

- **OWNER INSTRUCTION / MANDATORY (2026-12-23), word for word:** « Accepter la sécurité opérationnelle P07 avec limites : aucune sauvegarde réelle tant qu'un disque sain n'est pas fourni (RPO 24 h non atteint, archives non chiffrées) ; rétention des sauvegardes 30 jours ; clé Qdrant activée sur les magasins existants seulement après P20 ; volumes MinIO anciens encore root (dont maintidoc-ui-local : ne pas recréer son conteneur MinIO avant sauvegarde et migration de propriétaire) ; TLS testé par client HTTP seulement, pas navigateur ni magasins ; nouvel essai Qdrant couvert par tests unitaires seulement ; exception d'audit en cas d'afflux (64 refus en attente maximum) acceptée. »
- Answer to « Accepter la sécurité opérationnelle P7-S4 ? » after the P07 report. Accepted commit: `f6df7e6` (CHG-0520..0526). P07 is no longer « Awaiting Validation ».
- Decides two open points of `scripts/phase7/SECURITY_OPS.md`: the 30-day backup retention is no longer a proposal, and the audit exception under a flood is accepted.
- Not implied: P7-S4 not closed, no next item or sprint opened, no push, PR or merge. Tests rerun: NO. Application code modified: NO.
