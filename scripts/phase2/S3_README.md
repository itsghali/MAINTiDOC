# P2-S3 — preuves, citations et incertitude

Lancement autorisé « go ahead », après S2 CHG-0098. **S3 testé/démontré CHG-0100, revue humaine en attente** ;
S4 non ouvert, phase2 non livrée. Contrat FROM PDF / MANDATORY : §4.2 p4,
§7 p5, §8 p5–6, §9 p6 ; parents FR-008–014, DATA-004/008, SEC-003/004.
Conventions de validation DERIVED / TARGET, pas nouvelles exigences PDF.

## Comportement

- Paquet typé : modalités text/visual, IDs uniques, document/version/page et
  provenance d'extraction/index. Les fragments transmis portent leur empreinte.
- Validation Pydantic des réponses, quotes textuelles effectivement présentes
  dans les sources transmises, refus des citations ambiguës ou inventées.
- Contrôle de soutien séparé : assertions, observations photo, hypothèses,
  contradiction, adéquation documentaire et identité/lecture de la photo.
  Même page ou ressemblance ne prouve pas le soutien sémantique.
- Clarification/abstention sans assertions documentaires ni hypothèses libres.
  Conflit détecté : demander quelle source fait autorité, sans choisir une valeur.
- Empreinte de cohérence liant réponse/question/preuves/révision/contrôle.
  Ce n'est ni signature, ni autorisation, ni approval_token MCP ; un acteur
  pouvant réécrire tous les fichiers peut recalculer une empreinte.
- Droits relus après lecture des sources et après les contrôles, avant affichage.
  Une révocation suivie du retour aux mêmes groupes ne réhabilite pas l'ancien
  résultat. Les anciennes réponses sans nouvelle vérification sont à régénérer ;
  leurs fichiers historiques ne sont pas modifiés.
- Prompts actifs answer_v1.yaml et evidence_check_v1.yaml sous prompts/,
  snapshots distincts génération/revue et empreintes conservés. Changement de
  prompt entre les deux étapes refusé. Modèles/VLM inchangés, pas de fine-tuning.

## Reproduction

Environnement local existant, modèles non-VLM sous D:/models, Docker Desktop,
index UI existants et photo autorisée déjà enregistrée. Aucun téléchargement.
Versions Python de validation : pydantic2.14.2 et PyYAML6.0.3, épinglées dans
scripts/phase1/requirements-presentation.txt. Les calculs neuronaux restent CUDA.

```powershell
.venv/Scripts/python.exe -m pytest tests/test_grounding.py tests/test_calibration_metrics.py tests/test_evidence_context.py tests/test_retrieval.py tests/test_retrieval_verifier.py tests/test_assistant.py tests/test_presentation.py tests/test_manual_import.py tests/test_manual_processing_ui.py tests/test_image_import.py -q
.venv/Scripts/python.exe scripts/phase2/verify_grounding.py
```

Lancer la suite réelle après les tests réussis. Elle effectue les cas en série,
prend plusieurs minutes, crée un nouveau dossier data/phase2/s3/real-*/ et garde
les échecs. Des noms de cas en arguments permettent un diagnostic ciblé : risk,
known, absent, photo_mismatch, model_controls, authority. Un diagnostic ciblé ne
remplace pas une passe complète. Le rendu AppTest ne relance pas la génération.

Magasins S3 dédiés : projet Docker maintidoc-p2-s3 ; PostgreSQL15492,
MinIO19194/19195, Qdrant16392 sur loopback, volumes séparés. Une vue mixte réelle
Honeywell S4 est ingérée/indexée pour le contrôle des droits ; aucun index UI ou
S2 n'est révoqué. Les sources constructeur et anciennes preuves restent intactes.

## Qualification des essais

La suite distingue : parcours réels connus/absents/photo, refus direct de commande
physique, droits réels ; contrôles de données contradictoires/candidat faux au
point de vérification VLM ; absence de preuves et image de test d'un pixel.
Les deux derniers sont des contrôles sans appel de génération, pas des réussites
de reconnaissance visuelle. Le candidat volontairement faux n'est pas affiché.

**Aucun couple de notices constructeur réellement contradictoires n'est établi.**
L'injection contradictoire porte la mention TEST_ONLY, n'est pas un nouveau manuel
et ne prouve pas une récupération de notices contradictoires réelles. La photo
enregistrée montre un respirateur ; sa comparaison au manuel Searchline teste un
mauvais rapprochement documentaire, pas une garantie générale d'identification.

Le même VLM sert au générateur et au contrôleur : leurs accords ne sont pas une
preuve sémantique indépendante. Les résultats, refus injustifiés et limites sont
à publier ; aucune promesse de zéro hallucination, ≥90% global ou p95 certifié.
Les tests de phase1 ne sont pas relancés implicitement. Aucune orchestration
LangGraph, MCP ou IAM HTTP final livré dans cet incrément. Aucun staging/push.


## Bilan P2-S3 soumis à revue humaine — 2026-11-09 — CHG-0100

**159 tests ciblés PASS**, zéro échec/erreur/skip. Paquet de preuves et réponses Pydantic stricts, citations liées aux extraits transmis, empreinte de cohérence question/réponse/preuves/contrôle et relecture finale des droits. Cette empreinte n'est ni signature ni jeton MCP. Prompts de réponse/contrôle sous prompts/, snapshots et versions liés aux traces. Les réponses antérieures sans nouvelle vérification doivent être régénérées ; historiques intacts.

Suite réelle principale PASS : quatre parcours applicatifs avec rendu (commande physique refusée sans modèle ; réponse18–32V ; référence absente sans faits ; capture de notice respirateur incompatible avec Searchline sans faits), conflit TEST_ONLY au contrôle VLM, candidat faux42V refusé malgré vraie quote32V, absence de preuves et image1pixel sans chat ; révocation/restauration et ancien état refusés sur magasins S3 dédiés. Nouvelle inférence photo après correction : modèle/version non identifiable sur un recadrage de pixels réels sans étiquette → demande de plaque lisible, aucun fait affirmé.

Les notices constructeur n'ont pas été modifiées et aucune paire de notices réellement contradictoires n'est établie. Le conflit est une injection contrôlée, pas un nouveau manuel. Même VLM aux deux étapes, classifieur de rôle sujet aux faux positifs ; priorité de clarification photo appliquée sans autoriser une action. Durées applicatives neuronales278–363s ; aucun p95 ou taux global de qualité certifié.

Révisions distinctes : suite principale avant la dernière priorité photo ; snapshots intacts, cinq sorties enregistrées équivalentes sous la règle finale et quatre réponses réautorisées sans nouvelle inférence ;159tests et nouveau cas photo sur la règle finale. Premiers échecs conservés, dont STORAGE_UNAVAILABLE avant affichage (cause fine non établie), faux refus de rôle et première clarification photo inadéquate. 56/56empreintes S4 intactes ; worker/retrieval/contexte S2 et modèles inchangés.

**T01–T04 achevées ; T05 attend accord humain. P2-S3 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; P2-S4 NON OUVERT ; phase2 NON LIVRÉE.** Code applicatif modifié : OUI (grounding/adaptateur/UI/prompts/configuration) ; backend figé et modèles : NON. Preuves : data/phase2/s3/review-20261109.json ; guide partagé scripts/phase2/S3_README.md ; ADR-023 PROPOSED pour revue. Notes privées sauvegardées séparément ; aucun staging/commit/push.


## Clôture humaine P2-S3 — 2026-11-09 — CHG-0101

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Valider S3 et lancer S4 », réponse à la demande explicite de clôture après bilan CHG-0100 et limites. **P2-S3 VALIDÉ dans ce périmètre ; T05 clôturée, 5/5 tâches achevées.** Empreintes des preuves, révision finale et tests recontrôlées inchangées ; 56 empreintes S4 intactes. Pas de test/modèle relancé pour cet accord. Anciens résultats PENDING et échecs conservés. ADR-023 accepté dans la portée locale testée ; aucune garantie sémantique ni p95 global certifié. Accord lié aux empreintes dans data/phase2/s3/human-approval.json. **P2-S4 autorisé ; phase2 NON LIVRÉE. Code applicatif modifié : NON.** Aucun staging/commit/push ; notes privées sauvegardées séparément.
