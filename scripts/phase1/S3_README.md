# P1-S3 — incidents, droits actuels et concurrence

Autorisation propriétaire « go ahead for S3. », 2026-11-03 ; clôture S2 CHG-0064. Réalisation S3 en cours ; clôture humaine en attente ; S4 fermé, phase 1 non validée.

Contrats locaux DERIVED / TARGET (DATA-004/008, FR-004/005, SEC-003/004 ; PDF §4.1 p.3, §4.2 p.4, §9 p.6, §11 p.8). PostgreSQL/MinIO/Qdrant restent les sélections existantes.

- Verrou de session PostgreSQL `document:<id>` commun ingestion, indexation, changement ACL, retour arrière. Attente bornée 600 s ; libération sur fermeture de connexion. Verrou `gpu` partagé extraction/OCR et embeddings. Pas de verrou conservé dans une transaction longue.
- Reprise du même run/génération : source et objets existants vérifiés sans écrasement ; points présents comparés avant insertion des manquants. Divergence = CONSISTENCY_FAILED ; aucune réparation silencieuse ou purge. Seules les générations complètes vérifiées sont activées. Après une perte de réponse post-activation, relancer build vérifie l'actif sans doublons.
- `IndexService.change_access(subject, document_id, groups)` : opération administrative locale réservée à un principal ingest couvrant droits actuels et nouveaux. Aucun endpoint HTTP livré. Le document est bloqué durablement AVANT modification ; blocage commun aux versions techniques, lectures vectorielles et accès source. Révision d'autorité incrémentée pour refuser un contexte périmé, même si les groupes finaux redeviennent identiques.
- Liste vide : révocation totale, document bloqué. Liste non vide : synchronisation des métadonnées/points/manifeste et vérification avant déblocage. En cas d'échec, blocage maintenu ; répéter explicitement le changement après correction. Les données retirées restent conservées.
- `IndexService.rollback(subject, index_id)` : génération conservée ACTIVE/RETIRED seulement ; droits actuels, objets, vecteurs et provenance revérifiés avant activation transactionnelle. Source manquante/corrompue ou révocation = refus. Le retour arrière ne restaure jamais les anciens droits.

## Exécution

Même environnement que [S2_README.md](S2_README.md) : services isolés maintidoc-s1, modèles et caches sous D:/models, CUDA local sans téléchargement/repli CPU. Utiliser un dossier de preuves neuf pour chaque exécution.

```powershell
$env:PYTHONPATH='src'
$env:MAINTIDOC_S2_OUTPUT='data/phase1/s3/final-run01'
.venv/Scripts/python.exe -m pytest tests/test_s3_honeywell.py -vv --tb=short --junitxml=data/phase1/s3/final-run01/tests.xml
.venv/Scripts/python.exe scripts/phase1/demo_s3_honeywell.py --evidence-dir data/phase1/s3/final-run01
```

La variable S2_OUTPUT est réutilisée pour les fixtures partagées ; elle ne change pas le sprint vérifié. Régression séparée tests/test_s2_honeywell.py sur la même révision, dossier distinct. Seul vrai manuel Honeywell 76 pages ; aucun faux manuel, vecteur aléatoire ou nouvelle édition fabricant. Les injections de panne modifient uniquement l'exécution/les champs de contrôle des inscriptions isolées. Source originale préservée.

Ce sprint ne couvre pas la restauration complète S4, l'authentification HTTP, un corpus final multi-familles, la recherche/ranking, VLM ou MCP. Les opérations administratives utilisent l'annuaire serveur local de démonstration, pas une API exposée. Les contrôles PostgreSQL supposent les services appelés par leurs points d'entrée autorisés, pas un accès administratif direct aux magasins.


Compléments exécutables : `validate_s3_gpu_lock.py --output <nouveau-json>` vérifie le verrou fichier hérité des workers entre processus, y compris terminaison du détenteur ; `validate_s3_point_integrity.py --evidence-dir <dossier-suite>` injecte un défaut de champ de contrôle dans un point de test isolé puis le restaure exactement, pour vérifier le refus d'écrasement à la reprise.

Les tests de panne stockage S3 utilisent un cache de test indexé par paramètres sémantiques et octets exacts des textes/images : premier encodage CUDA réel, réutilisations signalées dans `encoding-provenance.json` et les manifestes de générations. Aucune sortie synthétique ; ces réutilisations ne sont pas de nouvelles mesures GPU. Les workers conservent aussi leur verrou fichier commun `D:/models/locks/maintidoc-gpu.lock`, détenu dans le processus GPU ; le verrou PostgreSQL du service s'y ajoute.


## Résultats vérifiés — 2026-11-03

**16 tests S3 PASS (803,48 s) +20 tests régression S2 PASS (380,08 s)**, sans échec/erreur/skip ; deux contrôles complémentaires PASS, démonstration PASS (1457 texte/184 visuels, page19 et PDF intacts, groupe révoqué refusé après retour arrière). Preuves figées : data/phase1/s3/final-run01/summary.json et manifest.json ; régression sous regression-s2/. La suite S2 inclut la régression native S1 sur le même vrai manuel.

Code applicatif modifié : OUI ; tests finaux sur même révision figée. CHG-0065/0066. **Clôture humaine S3 EN ATTENTE, S4 NON OUVERT, phase1 NON VALIDÉE.** Ne pas écraser les dossiers existants pour rejouer.


## Clôture P1-S3 — 2026-11-03

Le propriétaire valide explicitement « valider cloture », en réponse à la demande de clôture P1-S3 après présentation du bilan. Accord enregistré CHG-0068 et lié par empreintes aux preuves dans data/phase1/s3/final-run01/human-approval.json. Révision et preuves recontrôlées inchangées : 16 PASS S3 +20 PASS régression S2, deux contrôles complémentaires et démonstration Honeywell PASS. Aucun test relancé ; résultats historiques portant PENDING conservés.

**P1-S3 VALIDÉ, T06 clôturée, 6/6 tâches achevées. P1-S4 admissible, NON DÉMARRÉ ; phase1 NON VALIDÉE.** Les mentions antérieures d'attente S3 sont historiques. Code applicatif modifié dans cette clôture : NON. Staging/commit/push : NON.
