# P1-S2 — index persistants du manuel Honeywell

**État : 20 tests et démonstration Honeywell PASS ; clôture humaine S2 validée le 2026-11-03 (CHG-0064).** S2 désigne le deuxième sprint de phase 1, pas la phase 2 de recherche.

Le service maintidoc.indexing construit deux projections : maintidoc_text_chunks (BGE-M3 dense 1024/Cosine), maintidoc_visual_assets (tour image CLIP ViT-B/32, 512/Cosine). PostgreSQL reste autorité documentaire et pointeur actif ; MinIO garde les octets. Client/server Qdrant 1.20.0 épinglés, index texte BM25 scoré préparé, filtres indexés et mode strict. Aucun classement hybride/RRF/reranking, VLM ou MCP exécuté dans cet incrément.

## Environnement utilisé

Même PostgreSQL/MinIO isolés que S1 et nouveau service qdrant, volume maintidoc-s1_vectors, port loopback 6337. Aucun volume supprimé ni ancien conteneur de benchmark modifié. Secrets .env.s1 restent locaux/ignorés. Dépendance qdrant-client==1.20.0 ajoutée à l’extra ingestion ; code GPU Python 3.12/CUDA existant utilisé par processus borné. Modèles/poids/caches non-VLM sous D:/models, local_files_only et modes offline ; pas de téléchargement ni repli CPU.

Commande de démarrage effectivement utilisée :

```powershell
docker compose -p maintidoc-s1 --env-file .env.s1 -f docker/s1/compose.yaml -f docker/s2.yaml up -d --wait
```

## Données et invariants

Essais S2 et régression S1 : uniquement data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf, 76 pages, hash eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391. Configuration spécifique max_pages=100 ; défaut applicatif S1 50 inchangé. Aucun faux manuel, aucune fausse réponse et aucun vecteur aléatoire. Les groupes de validation fictifs et révisions techniques du registre ne prétendent pas être des éditions supplémentaires du fabricant. L’ajout d’un octet en mémoire ou la modification d’un champ de contrôle servent exclusivement aux essais de refus d’intégrité, sans modifier le PDF original.

Une génération d’index a ses IDs déterministes, modèle/configuration/empreintes et références d’extraction. Les écritures vectorielles restent non servies tant que les deux collections, points/payloads/vecteurs et objets n’ont pas passé la vérification. Bascule transactionnelle du pointeur actif PostgreSQL ; ancienne génération conservée, jamais effacée par la mise à jour. Relecture et no-op vérifiés sur les comptes/IDs et l’intégrité.

Lecture via IndexService.read : sujet résolu par annuaire serveur de démonstration, autorité actuelle vérifiée, requête Qdrant préfiltrée par ACL ET index/génération/document/version, puis provenance/empreintes recontrôlées et état actif revérifié. Ouverture source via IndexService.source réapplique les droits et l’intégrité MinIO. Les identités injectées ne constituent pas encore une authentification HTTP/Keycloak : aucune API publique livrée.

Les six champs métier et les empreintes restent exacts. Seules les coordonnées PDF bbox acceptent un écart absolu ≤1e-9 point pour le round-trip JSON numérique du serveur ; PostgreSQL conserve les coordonnées originales. L’échec initial dû à cette différence a été conservé et n’a activé aucun index.

## Vérification

Suite dédiée tests/test_s2_honeywell.py, à lancer explicitement ; ne pas lancer les anciennes fixtures synthétiques S1 pour cette demande. Elle couvre corpus réel, vecteurs CUDA, provenance complète, filtres/refus, réingestion, nouvelle révision technique/configuration, génération incomplète non servie, redémarrage des trois magasins et pannes Qdrant/autorité/source. Un serveur déclaré running ne suffit pas à prouver la récupération des données ; les IDs et hashes sont relus après readiness.

La préparation/ranking BM25, le tokenizer et les paramètres RRF restent à évaluer en phase 2. La restauration, les scénarios exhaustifs de révocation/concurrence et les reprises avancées restent S3/S4 ; ces limites ne reportent pas les contrôles d’accès de base.

## Exécution vérifiée et résultats

Commande de la suite finale (dossier à conserver ; en choisir un nouveau pour rejouer) :

```powershell
$env:PYTHONPATH='src'
$env:MAINTIDOC_S2_OUTPUT='data/phase1/s2/final-run01'
.venv/Scripts/python.exe -m pytest tests/test_s2_honeywell.py -vv --tb=short --junitxml=data/phase1/s2/final-run01/tests.xml
.venv/Scripts/python.exe scripts/phase1/demo_s2_honeywell.py --evidence-dir data/phase1/s2/final-run01
```

Résultat observé : 20 PASS, 0 échec/erreur/skip ; récupération de 1457 points texte/184 visuels, original intact, p19 ouverte et accès non autorisé refusé. Preuves : tests.xml, manifest.json, idempotence.json, new-version.json, new-config.json, restart.json, demonstration.json dans ce dossier. Les 76 pages source sont réellement utilisées ; ne pas lancer la suite générale des anciennes fixtures synthétiques S1 pour cette instruction propriétaire.

La préparation runtime utilise les bibliothèques compatibles déjà présentes sur cette station (voir guide S1). Les versions d’exécution et fichiers tokenizer/processor sont contrôlés, pas seulement les poids. Une autre machine doit installer ces versions et fournir un environnement explicite ; aucun téléchargement de modèles ou de PDF n’est automatique. Ce guide ne prétend pas être le déploiement reproductible final de phase 7.
