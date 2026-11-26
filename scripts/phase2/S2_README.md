# P2-S2 — calibration et combinaison des preuves

2026-11-09 · CHG-0096/0097. **VALIDÉ HUMAINEMENT CHG-0098.**
S1 approuvé CHG-0095 ; lancement S2 autorisé par « go ahead ». S3 non ouvert.
FROM PDF / MANDATORY : recherche autorisée, combinaison et reranking (§4.2 p4),
incertitude (§8 p5–6), accès (§9 p6). Organisation et paramètres DERIVED / TARGET,
sans nouvelle obligation PDF. Modèles et VLM inchangés ; aucune adaptation.

## Résultats et limites

- 120 tests ciblés PASS, zéro échec/erreur/skip, regression03.xml.
- 18 questions,12développement/6contrôle,14variantes par question :252recherches
  natives. Encodage et scores sur GPU réels, réutilisation uniquement pour la
  même question, les mêmes textes et la même configuration. Snapshots conservés.
- Grille hybride10/20/40 × k20/60/61/100 ; dense/BM25 seuls comparateurs.
  Baseline hybride20/k60 conservée : aucun réglage hybride satisfait la règle de
  gain annoncée sur développement. Décision écrite avant les résultats de contrôle.
- Les métriques sont des ancres partielles vérifiées par agent, pas des
  annotations humaines exhaustives. Hybride20/k60 après reranker : Hit@5 d'ancre
  7/12 sur développement,2/6 sur contrôle. BM25 seul fait8/12 et3/6 ; ne pas
  cacher ce résultat ni affirmer la supériorité générale de l'hybride.
- Images associées par document/version/génération/page, puis par rang visuel,
  sans addition de scores ; pages dédoublonnées et budget photo respecté.
  Petit signal de développement seulement :1association utile sur2cas visuels,
  contre0pour la sélection indépendante. Pas de validation visuelle représentative.
- OCR docTR CUDA et indexation réelle d'une vue mixte S4 : native Honeywellp19
  puis raster de sa couverturep1. Deux recherches GPU passent : question
  française sur la valve du tableau anglais, puis modèles de masques dans le
  texte OCR. Une recherche image utilise l'image exacte de la page : contrôle
  d'identité documentaire, pas généralisation aux photographies terrain.
- Révocation totale/restauration vérifiées dans les magasins S2 : refus avant
  transport réseau, nouvelle révision de droits après rétablissement.
- Une réponse complète réelle, citations/soutien et rendu Streamlit vérifiés :
  alimentation18–32V, image associée aux textes,139,406s observées. Un seul cas
  ne démontre ni percentile, ni gain de latence, ni qualité globale.

Preuves autonomes : data/phase2/s2/review-20261109.json ; calibration-20261109T151207Z-cc15f48a/,
ocr-20604a479d6f4d4388c85bb15be11c8f/ et application-d86e477b6d5042ac87386d639247a6c7/.
Le bilan est utilisable sans notes privées docs/. Les18cas figés contiennent
leurs sources/ancres et sont sous data/phase2/s2/cases.json. Les références sont
déjà vues ; ce lot n'est pas un test final séparé par document/famille.

## Reproduction

Utiliser l'environnement existant, les images Docker épinglées déjà présentes,
les sources autorisées et modèles non-VLM sous D:/models. Aucun téléchargement.
Les manuels UI doivent déjà être indexés ; le banc ne les réingère pas.

```powershell
.venv/Scripts/python.exe -m pytest tests/test_calibration_metrics.py tests/test_evidence_context.py tests/test_retrieval.py tests/test_retrieval_verifier.py tests/test_assistant.py tests/test_presentation.py tests/test_manual_import.py tests/test_manual_processing_ui.py tests/test_image_import.py -q
.venv/Scripts/python.exe scripts/phase2/calibrate_retrieval.py
.venv/Scripts/python.exe scripts/phase2/verify_ocr_retrieval.py
.venv/Scripts/python.exe scripts/phase2/verify_context_application.py
```

Les trois dernières commandes sont séquentielles, font de vraies inférences et
créent de nouveaux dossiers de preuves. Le dernier lance aussi le VLM local.
Les résultats reproduits peuvent varier ; ne jamais les substituer aux traces
historiques. prepare_calibration.py a servi à constituer les cas locaux depuis
la préparation privée ; il refuse d'écraser les cas figés et n'est pas requis
pour rejouer ce banc à partir de cases.json.

## Environnement et préservation

Magasins OCR dédiés au projet Docker maintidoc-p2-s2, volumes propres ; ports
loopback PostgreSQL15491, MinIO19192/19193, Qdrant16391. Les images/configurations
existantes sont réutilisées ; aucun module backend de phase1 modifié. Ne pas
supprimer ces volumes ou les anciennes preuves pour relancer une vérification.

56/56 empreintes S4 inchangées. Code approuvé S1 historique conservé dans ses
snapshots ; retrieval.py et l'adaptateur sont modifiés intentionnellement par S2,
sans prétendre qu'ils ont encore les empreintes de la révision S1. Calibration,
tests et démonstration conservent leurs versions exactes : l'intégration finale
ajoute le raccordement et des refus d'arguments invalides après le banc initial.
OCR et application complète ont été exécutés sur la révision finale inchangée.

Échecs initiaux conservés : context-red01.xml (module encore absent), regression02.xml
(118PASS/2échecs, identité de fixture erronée), audit01.txt (séparateurs de chemin
Windows dans le contrôle documentaire). Corrections et résultats finaux distincts.

**T01–T04 achevées ; T05 attend revue humaine. S2 NON VALIDÉ HUMAINEMENT,
S3/S4 NON OUVERTS ; phase2 NON LIVRÉE.** Code applicatif modifié : OUI ;
backend figé et modèles : NON. Aucun staging/commit/push ; docs/ reste privé.


## Clôture humaine P2-S2 — 2026-11-09 — CHG-0098

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire approuve « valide », en réponse à la demande explicite de clôture P2-S2 après bilan CHG-0097. **P2-S2 VALIDÉ dans le périmètre présenté**, avec ses limites publiées :120tests ciblés PASS,18cas de calibration/252recherches natives,2cas OCR/français→anglais GPU et1parcours applicatif VLM complet avec rendu vérifié. Empreintes des preuves, tests, révision applicative finale et snapshots de calibration recontrôlées inchangées ; sources et56empreintes S4 intactes. Aucun test ni modèle relancé.

Accord lié aux empreintes : `data/phase2/s2/human-approval.json`. **T05 clôturée ; 5/5 tâches S2 achevées. P2-S3 admissible, NON DÉMARRÉ ; P2-S4 NON OUVERT ; phase2 NON LIVRÉE / NON VALIDÉE globalement.** ADR-022 accepté dans la portée locale de S2 : baseline hybride20/k60 conservée, association des images par provenance/page, sans supériorité générale affirmée.

Les résultats faibles restent publiés (2/6ancres du contrôle dans le top5), sans gain hybride démontré, ni qualité globale/p95/corpus final certifié. Cet accord de livraison ne transforme pas les annotations par agent en revue humaine des exemples ; leurs statuts PENDING et toutes les preuves/échecs historiques restent intacts. Les mentions antérieures d'attente S2 décrivent l'historique avant cet accord. **Code applicatif modifié : NON. Tests/benchmarks/modèles relancés : NON. Staging/commit/push : NON.** Notes privées sauvegardées séparément.
