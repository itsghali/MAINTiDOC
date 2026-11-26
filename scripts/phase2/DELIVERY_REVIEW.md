# Phase 2 — dossier de revue de livraison

2026-11-09. **PHASE2 VALIDÉE/LIVRÉE CHG-0110 dans le périmètre testé ; S1–S4 validés, réserves documentées. Plafond global60s retiré localement.**
S1/S2/S3 validés respectivement CHG-0095/0098/0101. La validation S4 puis la
livraison phase2 exigent des décisions humaines distinctes ; aucun accord déduit
de ce document. Roadmap unique : PLAN.md, phases du professeur1–7.

## Portée et preuves existantes

FROM PDF / MANDATORY : §4.2 p4 (recherche autorisée, reranking, preuves et
citations soutenant les assertions), §7 p5 (prompts/versions/schéma), §8 p5–6
(incertitude) ; accès §9 p6. Choix locaux DERIVED / OPTIONAL : BGE-M3/BM25/RRF,
CLIP séparé, reranker préentraîné, top20/k60, association visuelle par provenance.
VLM inchangé ; adaptation réservée à la phase6 (§5 p4).

| Sprint | Preuves dans data/phase2/ | Portée et réserves |
|---|---|---|
| S1 | s1/human-approval.json, revue CHG-0093 | 101tests,5essais CUDA retrieval/reranking, contrôles d'autorité/provenance/parité sur Honeywell76 et Searchline110 |
| S2 | s2/human-approval.json, review-20261109.json | 120tests,18questions/252recherches,2cas OCR/FR→EN CUDA,1parcours VLM/rendu ; pas de gain hybride démontré |
| S3 | s3/human-approval.json, review-20261109.json | 159tests, réponses/preuves typées, contrôles VLM/droits/rendu et photo inconnue ; révisions distinctes explicitement conservées |
| S4 | s4/opening.json, regression01/02/03.xml | 159régressions puis167tests après corrections du runtime et connexion ; cinq parcours intégrés PASS, revue humaine en attente CHG-0108 |

S4 corrige la sélection des bibliothèques du helper après un démarrage échoué
RESOURCE_LIMIT :97chemins contre510, mêmes cinq versions contrôlées, poids et
prompts inchangés. Les métadonnées historiques et le backend phase1 sont intacts.
Les bibliothèques requises peuvent être sur C:, tous poids/caches non-VLM sont
explicitement sous D:/models. Aucun téléchargement ou import SAN.

## Limites à conserver dans toute décision

- Calibration sur jeu de développement déjà vu et jugements par agent, sans
  annotation humaine validée. Ancres partielles après reranker :7/12développement,
  2/6contrôle dans le top5 ; BM25 seul meilleur sur plusieurs mesures. Aucune
  supériorité hybride globale ni mesure finale Recall/nDCG représentative déduite.
- Très petit contrôle d'association visuelle :1association utile sur2cas.
  Images de contrôle traçables ; aucune généralisation aux photos terrain prouvée.
- Conflit injecté TEST_ONLY ; pas de paire de notices constructeur réellement
  contradictoires établie. Générateur et contrôleur utilisent le même VLM ; leur
  accord ne constitue pas une validation sémantique indépendante.
- Pas de corpus final30–50documents/deux familles certifié, ni taux global de
  citations soutenues ≥90% (FROM PDF / TARGET, §10 p8).
- NFR-003 : PDF §9 p7 prescrit60s (FROM PDF / MANDATORY dans la source).
  **OWNER OVERRIDE CHG-0110 : plafond global retiré des obligations locales.**
  Aucun seuil de remplacement inventé ; observations historiques conservées.
  Aucune conformité à cette prescription du PDF affirmée. Les délais techniques
  et les compteurs d'appels sont distincts ; ils ne sont pas supprimés.
- NFR-002 : p95<30s FROM PDF / TARGET (§10 p8), pas de certification globale sur
  quelques cas connus ; aucun ancien p95 de banc isolé substitué au produit actuel.
- IAM HTTP complet, orchestration LangGraph, MCP et produit final restent dans
  leurs phases. Aucune action physique, aucun ticket ou message externe exécuté.

Guides reproductibles : README.md, S2_README.md, S3_README.md, S4_README.md dans
ce dossier. Notes privées docs/ locales seulement ; ce guide reste autonome.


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
