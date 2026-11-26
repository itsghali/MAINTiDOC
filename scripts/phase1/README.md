# Phase 1 / Sprint 1 — ingestion locale

Périmètre : extraction native/OCR, provenance, PostgreSQL et MinIO, accès autorisés aux sources. Générations EXTRACTED pour revue seulement : aucun index Qdrant, aucune activation de recherche, aucun VLM/MCP. Contrats métier : PDF officiel §4.1 P.3, §4.2 P.4, §9 P.6 ; conventions techniques locales dans le code.

## Environnement

Exécuter depuis la racine MAINTiDOC sous PowerShell, Docker Desktop disponible. Python applicatif 3.11 ; extraction OCR testée dans l’environnement Python 3.12 CUDA existant. Dépendances supplémentaires épinglées dans les extras ingestion/test de pyproject.toml : psycopg[binary] 3.3.6, minio 7.2.20, pytest 9.2.0. PyMuPDF 2.0 testé. OCR docTR 1.1.0 + Torch 2.14.1+cu132 / torchvision 0.29.2+cu132, RTX 3070 Laptop 8 Go, poids existants sous D:/models/ocr/doctr. Aucun téléchargement de modèles autorisé par ces scripts.

Le résolveur prepare_s1.py utilise les caches de bibliothèques Python déjà disponibles sur cette station ; leurs chemins sont écrits dans data/phase1/s1/environment.json. Ce résolveur local n’est pas un installateur universel pour une nouvelle machine. Sur un autre environnement, fournir worker_python et worker_pythonpath adaptés dans la configuration Config après installation des dépendances compatibles. L’absence des poids/CUDA doit échouer ; aucun repli CPU.

Créer .env.s1 à partir de docker/s1/.env.template avec des secrets locaux aléatoires ; ne jamais remplacer les secrets d’un environnement existant sans procédure dédiée. Ce fichier est ignoré par Git. Ne pas publier le rendu complet de docker compose config ou docker inspect : il peut contenir des secrets.

## Commandes vérifiées

Construire puis démarrer les seuls magasins du sprint, isolés des autres projets :

```powershell
docker build -f docker/s1/Dockerfile.minio -t maintidoc-minio:s1-20251015 docker/s1
docker compose -p maintidoc-s1 --env-file .env.s1 -f docker/s1/compose.yaml up -d --wait
.venv/Scripts/python.exe scripts/phase1/prepare_s1.py
$env:PYTHONPATH='src'
.venv/Scripts/python.exe -m pytest tests/test_s1_ingestion.py -vv --tb=short --junitxml=data/phase1/s1/final-tests.xml
```

MinIO est construit depuis le tag officiel de source RELEASE.2025-10-15T17-29-55Z, pas depuis un miroir tiers ; l’image publique historique n’était plus accessible. PostgreSQL est épinglé par digest dans compose.yaml. Ports loopback : PostgreSQL 55431, MinIO 59001, console 59002. Volumes nommés maintidoc-s1_pgdata et maintidoc-s1_objects ; jamais de suppression automatique. Les tests redémarrent ces deux conteneurs et préservent les données ; ne pas les lancer contre un environnement de production.

La démonstration reproductible utilise scripts/phase1/demo_s1.py avec PYTHONPATH=src. Elle ingère trois fixtures, relit exactement les originaux, vérifie le refus intergroupes et écrit data/phase1/s1/demo-summary.json. Résultats de tests : JUnit ; configuration effective, hashes et images : final-manifest.json ; avant/après redémarrage : restart-evidence.json. Aucun secret dans ces rapports.

## Frontière d’identité et limites

Le service reçoit un sujet issu d’une couche d’authentification de confiance puis résout ses groupes dans un annuaire injecté côté serveur. La démo emploie uniquement des sujets/groupes fictifs ; aucun endpoint public ni validation de jeton Keycloak livrés en S1. Ne jamais traiter un identifiant fourni librement par une requête HTTP comme identité authentifiée.

Les PDF et OCR restent des données non exécutables, aucun shell/outil métier appelé depuis leur contenu. Tableau natif à grille testé ; tableaux fusionnés/complexes et corpus industriel étendu non certifiés. Les schémas vectoriels sans découpage fiable restent rendus de page, sans identification visuelle inventée. Les fixtures ne prouvent ni familles industrielles finales ni couverture du corpus de 30–50 documents (volume PDF indicatif).

Les tests du sprint ne valident ni retrieval, ni cohérence vectorielle, ni concurrence inter-magasins, ni restauration complète : ces travaux restent S2–S4. Les contrôles de sécurité de base sont déjà inclus. Tests réussis et validation technique ne constituent pas l’accord humain de clôture du sprint.

## Essai complémentaire Honeywell

Script scripts/phase1/validate_honeywell_s1.py : évaluation du fichier fabricant existant de 76 pages. Refus attendu au plafond par défaut 50 ; configuration locale de test 100 pages sans changement du défaut. Exécution vérifiée avec PYTHONPATH=src et argument `--output data/phase1/s1/honeywell-run01` ; choisir un nouveau dossier pour une nouvelle exécution. Résultats : result.json, ingestion.json, page-audit.json, validation-manifest.json. Couverture native/provenance et actifs échantillonnés, pas certification experte de toutes les tables/figures ni OCR Honeywell. Aucun téléchargement de source ni redistribution effectués.
