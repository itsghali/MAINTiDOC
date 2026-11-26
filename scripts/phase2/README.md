# Phase 2 — recherche intégrée

P2-S1 validé CHG-0095 ; P2-S2 validé CHG-0098 ; P2-S3 validé CHG-0101 ; P2-S4 validé CHG-0109 ; phase2 livrée CHG-0110 avec réserves, plafond global60s retiré localement. Instruction propriétaire du 2026-11-09 : poursuivre
la phase2 sprint par sprint, tester avant validation. Phase1 livrée CHG-0090.

Ordre prévu : S1 moteur et contrôles/parité ; S2 calibration et combinaison
multimodale ; S3 preuves/citations/incertitude ; S4 performances et livraison.
Chaque sprint exige tests, démonstration et accord humain avant le suivant.

S1 reprend ADR-017/018 et la démo CHG-0091 : BGE-M3+BM25→RRF→reranker
préentraîné, canal CLIP distinct. top20/k60 sont des paramètres de baseline,
non optimisés. Sources réelles déjà enregistrées seulement ; aucun manuel fictif.
Rattachement : FROM PDF / MANDATORY §4.2 p4 et §9 p6 pour accès/recherche,
§8 p5–6 pour incertitude ; organisation et détails S1 DERIVED / TARGET.

Notes privées locales : docs/02_retrieval/sprints.md. Aucun besoin de ces notes
pour exécuter les contrôles partagés. Aucun fine-tuning/VLM modifié ou MCP.

## Contrôles S1

Depuis la racine, environnement local existant et Docker Desktop disponible :

```powershell
.venv/Scripts/python.exe -m pytest tests/test_retrieval.py tests/test_assistant.py tests/test_presentation.py tests/test_manual_import.py tests/test_manual_processing_ui.py tests/test_image_import.py -q
.venv/Scripts/python.exe scripts/phase2/verify_retrieval.py
```

Le deuxième contrôle exige D:/models et exécute réellement BGE-M3, CLIP textuel
et BGE-v2-m3 sous CUDA. Il lit les index locaux déjà actifs des deux manuels
Honeywell76/Searchline110, sans réingestion. Cinq questions de contrôle, sorties
neuronales, classement natif, scores reranker et temps sont conservés dans un
nouveau dossier data/phase2/s1/real-*/. Pas d'inférence VLM. Les cas connus sont
des contrôles de développement, pas un jeu de test final ni une mesure globale.

Mode distinct, sans inférence neuronale nouvelle :

```powershell
.venv/Scripts/python.exe scripts/phase2/verify_retrieval.py --replay
```

Ce mode lit les sorties CHG-0091, vérifie les recherches sur Qdrant vivant et
compare la fusion à une formule indépendante. Il ne réutilise les scores
reranker que si question et textes candidats correspondent exactement ; sinon
le reranking est marqué non couvert, jamais complété par des scores fictifs.
Cette vérification partielle ne clôture pas S1.

La [documentation Qdrant](https://qdrant.tech/documentation/search-tuning/how-to-tune-hybrid-search/)
précise que ses rangs RRF commencent à zéro : k60 natif n'est pas identique au
RRF60 à rangs commençant à un du benchmark historique. S1 garde la baseline
native existante et constate cette différence ; calibration/comparaison en S2,
sans réécrire les anciens résultats ni déclarer une équivalence non mesurée.


## Bilan P2-S1 — 2026-11-09 — CHG-0093

101 tests ciblés PASS (zéro échec/erreur/skip), cinq nouveaux essais CUDA retrieval/reranker sur Honeywell76 et Searchline110, parité RRF native vérifiée avec traitement explicite des ex æquo. Quatre pages attendues retrouvées sur les quatre cas connus, diagnostic limité ; la référence absente n’est pas un test d’abstention VLM. Temps retrieval/reranking observés31,33–46,33s sur la passe finale, sans VLM ; aucun p95 produit certifié. 56/56 empreintes S4 intactes. T01–T04 achevées, T05 attend accord humain : **P2-S1 NON VALIDÉ HUMAINEMENT ; P2-S2+ NON OUVERTS ; phase2 NON LIVRÉE.** Preuves : data/phase2/s1/review-20261109.json et real-20261109T145111Z-a1803e5e/summary.json. Échecs initiaux préservés ; aucun staging/commit/push.


## Clôture humaine P2-S1 — 2026-11-09 — CHG-0095

**OWNER INSTRUCTION / MANDATORY.** Accord exact du propriétaire : « valide p2 s1 ». **P2-S1 VALIDÉ**, dans le périmètre présenté CHG-0093 : moteur retrieval intégré et contrôles d’autorité/provenance, 101 tests ciblés PASS et cinq essais CUDA retrieval/reranking réels sur Honeywell76 et Searchline110. Empreintes du code et des preuves recontrôlées inchangées ; sources et56empreintes S4 intactes. Aucun test ni modèle relancé. Les preuves historiques, échecs initiaux et revue portant PENDING restent intacts.

Accord lié aux empreintes dans `data/phase2/s1/human-approval.json`. **T05 clôturée, 5/5 tâches S1 achevées. P2-S2 admissible, NON DÉMARRÉ** ; protocole/données/critères nouveaux restent proposés pour revue avant implémentation. Phase2 NON LIVRÉE / NON VALIDÉE globalement ; aucune validation S2–S4 ni qualité globale/p95 produit/corpus final déduite. Les mentions précédentes d’attente S1 sont historiques. **Code applicatif modifié : NON. Tests/benchmarks relancés : NON. Staging/commit/push : NON.** Notes privées sauvegardées séparément.


## Bilan P2-S2 soumis à revue humaine — 2026-11-09 — CHG-0097

**T01–T04 achevées ; T05 attend accord humain. P2-S2 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; P2-S3/S4 NON OUVERTS ; phase2 NON LIVRÉE.** 120tests ciblés PASS, zéro échec/erreur/skip ;18questions figées (12développement/6contrôle) ×14variantes,252recherches natives. Baseline hybride20/k60 conservée : aucun réglage hybride ne satisfait la règle de gain fixée avant mesures. Ancres partielles après reranker :7/12 en développement et2/6 en contrôle dans le top5. BM25 seul fait mieux sur plusieurs mesures ; aucune supériorité globale de l'hybride affirmée. Jeu déjà vu, annotations source vérifiées par agent, revue humaine des annotations en attente.

Association des images par document/version/génération/page, dédoublonnage et budget photo appliqués dans le parcours existant, sans somme de scores intermodaux. Preuve visuelle de développement très petite (1association utile sur2cas, contre0indépendante), pas de certification générale. OCR/indexation CUDA réels et deux recherches sur une vue anglaise Honeywell mixte traçable, magasins S2 dédiés ; révocation/restauration réelles refusant la recherche avant transport. Un parcours VLM complet réel et rendu Streamlit PASS :18–32V, citations/soutien vérifiés,139,406s observées ; pas p95 ou qualité globale certifiés.

56/56empreintes S4 intactes ; versions historiques S1 et erreurs conservées. Snapshots séparés : calibration avant raccordement final/ajout de refus de types invalides ; OCR et application complète sur la révision finale figée. Modèles/VLM et backend phase1 inchangés ; code assistant/adaptateur modifié : OUI. Preuves : data/phase2/s2/review-20261109.json. Guide partagé : scripts/phase2/S2_README.md ; ADR-022 proposé pour revue ; notes privées locales sauvegardées. Aucun staging/commit/push.


## Clôture humaine P2-S2 — 2026-11-09 — CHG-0098

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire approuve « valide », en réponse à la demande explicite de clôture P2-S2 après bilan CHG-0097. **P2-S2 VALIDÉ dans le périmètre présenté**, avec ses limites publiées :120tests ciblés PASS,18cas de calibration/252recherches natives,2cas OCR/français→anglais GPU et1parcours applicatif VLM complet avec rendu vérifié. Empreintes des preuves, tests, révision applicative finale et snapshots de calibration recontrôlées inchangées ; sources et56empreintes S4 intactes. Aucun test ni modèle relancé.

Accord lié aux empreintes : `data/phase2/s2/human-approval.json`. **T05 clôturée ; 5/5 tâches S2 achevées. P2-S3 admissible, NON DÉMARRÉ ; P2-S4 NON OUVERT ; phase2 NON LIVRÉE / NON VALIDÉE globalement.** ADR-022 accepté dans la portée locale de S2 : baseline hybride20/k60 conservée, association des images par provenance/page, sans supériorité générale affirmée.

Les résultats faibles restent publiés (2/6ancres du contrôle dans le top5), sans gain hybride démontré, ni qualité globale/p95/corpus final certifié. Cet accord de livraison ne transforme pas les annotations par agent en revue humaine des exemples ; leurs statuts PENDING et toutes les preuves/échecs historiques restent intacts. Les mentions antérieures d'attente S2 décrivent l'historique avant cet accord. **Code applicatif modifié : NON. Tests/benchmarks/modèles relancés : NON. Staging/commit/push : NON.** Notes privées sauvegardées séparément.


## Bilan P2-S3 soumis à revue humaine — 2026-11-09 — CHG-0100

**159 tests ciblés PASS**, zéro échec/erreur/skip. Paquet de preuves et réponses Pydantic stricts, citations liées aux extraits transmis, empreinte de cohérence question/réponse/preuves/contrôle et relecture finale des droits. Cette empreinte n'est ni signature ni jeton MCP. Prompts de réponse/contrôle sous prompts/, snapshots et versions liés aux traces. Les réponses antérieures sans nouvelle vérification doivent être régénérées ; historiques intacts.

Suite réelle principale PASS : quatre parcours applicatifs avec rendu (commande physique refusée sans modèle ; réponse18–32V ; référence absente sans faits ; capture de notice respirateur incompatible avec Searchline sans faits), conflit TEST_ONLY au contrôle VLM, candidat faux42V refusé malgré vraie quote32V, absence de preuves et image1pixel sans chat ; révocation/restauration et ancien état refusés sur magasins S3 dédiés. Nouvelle inférence photo après correction : modèle/version non identifiable sur un recadrage de pixels réels sans étiquette → demande de plaque lisible, aucun fait affirmé.

Les notices constructeur n'ont pas été modifiées et aucune paire de notices réellement contradictoires n'est établie. Le conflit est une injection contrôlée, pas un nouveau manuel. Même VLM aux deux étapes, classifieur de rôle sujet aux faux positifs ; priorité de clarification photo appliquée sans autoriser une action. Durées applicatives neuronales278–363s ; aucun p95 ou taux global de qualité certifié.

Révisions distinctes : suite principale avant la dernière priorité photo ; snapshots intacts, cinq sorties enregistrées équivalentes sous la règle finale et quatre réponses réautorisées sans nouvelle inférence ;159tests et nouveau cas photo sur la règle finale. Premiers échecs conservés, dont STORAGE_UNAVAILABLE avant affichage (cause fine non établie), faux refus de rôle et première clarification photo inadéquate. 56/56empreintes S4 intactes ; worker/retrieval/contexte S2 et modèles inchangés.

**T01–T04 achevées ; T05 attend accord humain. P2-S3 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; P2-S4 NON OUVERT ; phase2 NON LIVRÉE.** Code applicatif modifié : OUI (grounding/adaptateur/UI/prompts/configuration) ; backend figé et modèles : NON. Preuves : data/phase2/s3/review-20261109.json ; guide partagé scripts/phase2/S3_README.md ; ADR-023 PROPOSED pour revue. Notes privées sauvegardées séparément ; aucun staging/commit/push.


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
