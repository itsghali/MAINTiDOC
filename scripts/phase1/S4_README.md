# P1-S4 — sauvegarde, reprise et régression finale

**S4 VALIDÉ HUMAINEMENT, CHG-0077 (« valide S4 ») ; preuves CHG-0076 recontrôlées. Livraison phase1 EN ATTENTE séparément.** Autorisation propriétaire « go ahead S4 », après clôture S3 CHG-0068. Ce guide reste utilisable sans les notes privées sous docs/.

Contrat local DERIVED / TARGET : DATA-004/008, SEC-003/004, AC-001 ; PDF §4.1 p.3, §4.2 p.4, §9 p.6, §11 p.8. Tables/snapshots et protocole de maintenance sont des choix d'ingénierie locaux ; PostgreSQL/MinIO/Qdrant restent les sélections existantes.

## Périmètre et sécurité de reprise

- `Recovery.backup(subject, directory)` : opérateur local ingest couvrant tous les groupes du namespace ; répertoire neuf exigé. Fenêtre de maintenance exclusive, partagée par les écritures normales. Sept tables applicatives PostgreSQL exportées en JSON logique, chaque objet référencé MinIO vérifié et sauvegardé par SHA, snapshots des deux collections Qdrant, manifeste complet. Les secrets et poids des modèles ne sont pas copiés.
- `Recovery.restore(subject, directory, expected_manifest_sha256, source, rebuild=False)` : nouvelle cible vide, distincte de l'autorité source. Le hash du manifeste doit provenir du relevé de sauvegarde conservé séparément ; les hashes assurent l'intégrité, sans inventer de protocole de signature.
- Garde globale persistante pendant import, réconciliation, vérification, reconstruction et activations préparatoires. Une connexion administrative interne au module de reprise peut examiner cet état sous verrou exclusif ; aucun paramètre de requête utilisateur ne la sélectionne. Les contrôles document/version/groupes restent appliqués. Les connexions applicatives ordinaires sont refusées jusqu'au dernier point de publication.
- Droits actuels relus depuis l'autorité source disponible et verrouillée. Une ACL ancienne du snapshot n'accorde aucun droit. Documents totalement révoqués ou absents de l'autorité actuelle restent bloqués. Une source de même version avec autre hash fait échouer la reprise. La démonstration réalise une bascule isolée à un instant donné ; aucune synchronisation distribuée continue ou promotion réseau publique automatique n'est livrée.
- Mode snapshot : import des deux collections puis vérification des vecteurs/payloads/comptes et objets, projection des ACL actuelles et activation après validation. Mode `rebuild=True` : métadonnées/objets restaurés, réencodage CUDA réel des générations actives avec mêmes modèles/configurations ; comparaison exacte des IDs/comptes/hashes. Les anciennes générations restent conservées non servies et seront reconstruites séparément si nécessaire.
- Archive, objet, modèle ou autorité indisponible : refus. Import partiel : garde maintenue, réessai sur cible non vide refusé ; conserver la cible pour analyse et choisir une nouvelle cible. Aucune purge, réinitialisation ni écrasement d'un magasin existant.

## Environnement local isolé

`docker/s4.yaml` utilise les images déjà épinglées S1/S2. `scripts/phase1/s4_runtime.py` crée des projets `maintidoc-s4-<run>-<numéro>` et volumes dédiés, numéros 0–8. Ports loopback : PostgreSQL 15441–15449 ; MinIO 19101/19102 puis +10 par numéro ; Qdrant 16347–16355. Ces ports bas évitent les exclusions Windows rencontrées après redémarrage Docker ; aucun port réseau système n'est modifié.

Secrets : .env.s1 local/ignoré. Runtime GPU : relevé existant data/phase1/s1/environment.json ; modèles non-VLM et caches sous D:/models, fichiers locaux uniquement, sans téléchargement ni repli CPU. Bibliothèques test supplémentaires : psutil==7.2.2, déjà présent sur cette station. Ce guide n'est pas le déploiement reproductible final de phase7.

## Validation

Choisir un ID alphanumérique neuf et un dossier inexistant. Les anciennes exécutions et leurs volumes restent conservés. Arrêter uniquement les anciens conteneurs S4 concernés s'ils occupent les mêmes ports ; ne supprimer aucun volume.

```powershell
$env:PYTHONPATH='src;scripts/phase1'
.venv/Scripts/python.exe scripts/phase1/run_s4_validation.py --output data/phase1/s4/final01 --run-id final01
```

Le lanceur fige les hashes source/tests/scripts/configuration, exécute tests/test_s4_honeywell.py puis les suites S2 et S3 avec ports/projet/bucket isolés. Il conserve logs, JUnit, mesures et état d'exécution. Une suite échouée arrête la séquence ; utiliser une nouvelle exécution après correction, jamais écraser une preuve. `--s4-only` est destiné au développement et ne vaut pas régression finale complète.

Les mesures RSS sont des maxima observés par échantillonnage du processus de test et ses enfants ; le GPU mesuré par nvidia-smi inclut l'affichage et les autres processus. Les pics d'allocation CUDA des workers sont conservés séparément. Disque : tailles mesurées des sauvegardes/volumes, sans promesse RPO/RTO. La cible PDF p95 <30 s concerne les demandes simples, pas l'ingestion ou une reconstruction batch.

## Corpus et oracles

Seul PDF documentaire réel : data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf, 76 pages, SHA-256 eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391. Configuration explicite max_pages=100 ; défaut applicatif 50 inchangé.

Les scans d'essai sont des rendus exacts de la page1 ; le PDF mixte combine page19 native et page1 rendue. La variante illisible sous-échantillonne cette page réelle à un pixel. Les copies chiffrées/tronquées et injections de contrôle sont des variantes de test étiquetées ; aucune n'est une nouvelle édition fabricant ni un manuel fictif. Source originale conservée ; provenance des vues dans derived-view-provenance.json. Les défauts hostiles injectés à la frontière d'extraction restent des données de test, sans création MCP ni exécution d'instruction. Ce contrôle ne vaut pas audit d'un agent/VLM futur.

La couverture finale T01–T14 associe ingestion native/scan/mixte, provenance, index, réingestion, redémarrage, incidents, autorisation/révocation, restauration/reconstruction, retour arrière, erreurs, données hostiles et concurrence. Un PASS ne constitue pas une garantie générale de sécurité. Le corpus complet à deux familles, la qualité OCR générale, le ranking, l'assistant VLM, MCP et la livraison produit finale ne sont pas déduits de ces essais sur un manuel.

## Exploitation minimale

La restauration est une opération administrative locale. Construire source/cible via `s4_runtime.service`, initialiser les schémas puis fournir la preuve de sauvegarde à `Recovery.restore`. `IngestionService.initialize()` assure la migration additive de la garde sur un magasin existant avant utilisation de cette révision ; ne pas exposer une cible pendant sa préparation. La source d'autorité est requise pour la réconciliation des ACL ; si elle est perdue, ne pas réactiver un ancien état sans revue explicite des habilitations.

Conserver le manifeste et son hash séparément, les objets, métadonnées, snapshots, versions modèles/runtime et la révision correspondante. Un snapshot Qdrant seul n'est jamais la sauvegarde complète. Sauvegardes de notes privées indépendantes : C:/Users/ghali/.codex/backups/MAINTiDOC/ ; aucune inclusion de docs/ dans Git.


## Assemblage des preuves pour la démonstration

Une exécution complète neuve produit manifest.json, resource-measurements.json et run-status.json pour les quatre suites (22 S4, 18 contrats, 20 S2, 16 S3). Avant démonstration, publier des alias identiques sous cumulative-manifest.json, cumulative-resource-measurements.json et cumulative-status.json ; ces alias normalisent l'interface avec une exécution poursuivie, sans modifier les données ni les résultats. Pour une exécution déjà poursuivie, garder ses fichiers cumulative existants. Ne jamais écraser un fichier de preuve.

La démonstration se lance ensuite avec `scripts/phase1/demo_s4_honeywell.py --evidence-dir <dossier>`. Elle relit source, cible restaurée et cible reconstruite, compare IDs/hashes/comptes et PDF/page19, vérifie les refus des cibles révoquées/incomplètes, mesure les volumes et conserve les limites. Les modèles/corpus doivent correspondre au manifeste et à la révision ; une ancienne révision exige l'environnement correspondant ou une migration revue, jamais une substitution silencieuse.


### Garde de publication

```mermaid
flowchart TD
    A[Autorité source verrouillée] --> B[Métadonnées + objets + snapshots sauvegardés]
    B --> C[Cible vide : accès applicatif bloqué]
    C --> D[Droits actuels et sources vérifiés]
    D --> E[Snapshots vérifiés ou reconstruction CUDA réelle]
    E --> F[Activations préparatoires invisibles aux lecteurs]
    F --> G[Tous contrôles réussis : publication interne]
```

La garde reste persistante jusqu'à G. Les opérations de reprise n'approuvent ni le sprint ni la livraison phase1 : ces décisions restent humaines.


Complément de sécurité OCR : exécuter `tests/test_s4_ocr_control.py` avec MAINTIDOC_S4_OUTPUT fixé au dossier vérifié et MAINTIDOC_S4_RUN à son identifiant. Ce test effectue un OCR CUDA réel sur le rendu Honeywell p1, injecte un marqueur de contrôle dans le résultat OCR et vérifie absence d'appel réseau à un récepteur local, absence d'exécution hors worker et absence de contenu brut dans les logs. Aucun texte fabricant ni original n'est modifié ; ce complément reste distinct des 76 cas de suites.


## Résultats livrés pour revue — 2026-11-03

Dossier vérifié : **data/phase1/s4/final02/** ; `final-summary-complete.json`, `cumulative-manifest.json` et `demonstration.json`. **77 scénarios effectifs validés** : 22 S4 +18 contrats +20 S2 (19 PASS initiaux et son unique scénario de reprise corrigé/rejoué PASS) +16 S3 +1 OCR hostile. Deux auxiliaires et démonstration PASS. L'ancien JUnit S2 19 PASS/1 FAIL et le premier harnais correctif erroné sont conservés ; aucun résultat n'est réécrit pour fabriquer une suite verte. Les autres corps de tests S2/globaux sont comparés par AST, application/configuration strictement inchangées.

Correction reproductible du cas de disponibilité : `tests/test_s4_qdrant_readiness.py` appelle le scénario S2 complet sur le même vrai index conservé ; attente bornée après redémarrage uniquement pour STORAGE_UNAVAILABLE, jamais pour erreur d'accès/intégrité. La commande `recheck_s4_regressions.py --evidence-dir <dossier>` est un outil de correction de la trace historique précisément vérifiée, pas un moyen de sauter un échec arbitraire. Une exécution complète neuve inclut la version corrigée du test S2.

Mesures : RSS arbre Python max observé ~3,569 GiB ; GPU total max observé 3372 MiB ; 24 volumes mesurés ~1,287 GiB ; archive complète 56 045 135 octets, dont charge utile 55 976 139. Détails et limites dans les JSON de ressources. Images/services vérifiés par IDs d'images, PostgreSQL 18.6 et Qdrant 1.20.0 ; modèle/runtime des workers enregistrés. Aucun objectif de latence de réponse n'est déduit du batch.

Les refus de création de cibles final01 provenaient des sous-réseaux Docker épuisés : seuls anciens ponts S4 inactifs à zéro endpoint ont été inventoriés puis retirés, sans suppression de données/volumes/conteneurs. Pour de nombreux nouveaux essais, surveiller cette ressource et consigner toute remise en état limitée aux ponts de test inactifs ; ne jamais purger les réseaux/volumes d'autres projets.

**Code applicatif modifié : OUI. T01–T05 achevées ; clôture humaine S4 puis phase1 EN ATTENTE séparément. Phase2 non ouverte.** Corpus testé : seul Honeywell réel et vues de contrôle, sans certification finale à deux familles ; auth HTTP complète, VLM/RAG/MCP et produit final restent leurs phases respectives. Notes privées non nécessaires à l'exploitation de ce guide, non versionnées.

## Clôture humaine P1-S4 — 2026-11-03 — CHG-0077

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire approuve explicitement « valide S4 ». **P1-S4 VALIDÉ** dans le périmètre présenté CHG-0076 : seul Honeywell réel 76 pages et vues traçables, 77 scénarios effectifs validés, deux auxiliaires et démonstration PASS. Révision applicative/configuration, manifestes et preuves recontrôlés par SHA-256 : inchangés. Aucun test ni modèle relancé ; les JUnit en échec et résultats historiques portant PENDING restent intacts.

Accord exact, date, portée et empreintes liés dans `data/phase1/s4/final02/human-approval.json`. T01–T05 achevées ; volet clôture S4 de T06 achevé, **T06 reste partiellement ouverte pour la décision distincte de livraison phase1**. Aucune affirmation de 6/6 tâches achevées. **Phase1 NON VALIDÉE ; phase2 NON OUVERTE.** Les mentions antérieures d'attente S4 décrivent l'historique avant cet accord. Corpus final à deux familles, auth HTTP complète et produit RAG/VLM/MCP non certifiés par ce sprint.

**Code applicatif modifié dans cette clôture : NON. Tests/benchmarks relancés : NON. Staging/commit/push : NON.** Notes privées conservées localement et sauvegardées séparément.
