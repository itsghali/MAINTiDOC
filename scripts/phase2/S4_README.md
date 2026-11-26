# P2-S4 — performances intégrées et dossier de livraison

2026-11-09. Autorisation explicite « Valider S3 et lancer S4 », CHG-0101/0102.
S3 validé dans la portée CHG-0100. **S4 VALIDÉ CHG-0109 ; PHASE2 LIVRÉE CHG-0110, réserves conservées ; plafond global60s retiré localement.** L'historique des preuves reste intact.

## Contrat avant mesures

DERIVED / TARGET : parents FR-008–014, DATA-004/008, SEC-003/004, NFR-002/003/006.
FROM PDF : recherche et citations §4.2 p4, versions §7 p5, incertitude §8 p5–6,
droits/budgets §9 p6–7, mesures/objectifs §10 p7–8. Le plafond automatique60s
est MANDATORY ; p95<30s est TARGET. Aucun statut PASS ne certifie ces deux points.

- T01 : revue du contrat, sources, révision et accord S3.
- T02 : observations du vrai parcours intégré, temps par étape et échantillons mémoire.
- T03 : régression et démonstration ; publier les échecs et écarts.
- T04 : dossier de livraison et limites, empreintes, sauvegarde indépendante.
- T05 : revue humaine S4 puis décision distincte de livraison phase2.

Aucun nouveau modèle, poids, prompt, paramètre de recherche ou import SAN.
Instrumentation dans le harnais seulement ; l'application observée reste figée.
Le protocole utilise les manuels/photos existants, sans nouvelle fausse notice.

## Reproduction

```powershell
.venv/Scripts/python.exe -m pytest tests/test_assistant_runtime.py tests/test_grounding.py tests/test_calibration_metrics.py tests/test_evidence_context.py tests/test_retrieval.py tests/test_retrieval_verifier.py tests/test_assistant.py tests/test_presentation.py tests/test_manual_import.py tests/test_manual_processing_ui.py tests/test_image_import.py -q
.venv/Scripts/python.exe scripts/phase2/verify_performance.py
```

Serveurs locaux/index UI existants et modèles locaux requis, aucun téléchargement.
Calculs neuronaux CUDA, modèles non-VLM sous D:/models ; VLM inchangé.
Le script crée un nouveau dossier data/phase2/s4/performance-* et conserve l'échec.
Il s'arrête au premier scénario applicatif échoué ; un diagnostic ciblé ne
remplace pas la passe complète. Les tests unitaires n'effectuent pas d'inférence.

## Qualification

Ordre fixé avant résultats : Searchline alimentation18–32V au démarrage modèles,
même requête répétée, référence absente, photo respirateur incompatible Searchline,
commande physique refusée sans inférence. Les assertions de citations/soutien,
droits finaux et rendu Streamlit utilisent le vérificateur S3.

« Froid » signifie helper arrêté et VLM déchargé ; caches disque/OS non purgés.
« Répété » signifie même serveur/index. L'application décharge ses modèles
à chaque requête : aucune prétention à un pipeline entièrement résident chaud.
Les durées des wrappers sont inclusives et imbriquées ; ne pas les additionner.
Temps CUDA internes et durées serveur Ollama sont distingués du temps mural.

RSS échantillonné : processus du harnais et descendants, hors services Docker et
Ollama préexistants, somme RSS avec éventuelles pages partagées comptées plusieurs
fois. VRAM : mémoire totale GPU observée, autres processus inclus, sans attribution
exclusive. Échantillonnage demandé1s ; appels système ajoutent du délai ; pas de
garantie de pic instantané ni de consommation propre au modèle. Échecs de mesure
conservés, jamais remplacés par0.

Petit jeu de développement déjà vu : aucune certification p95 globale, qualité
≥90%, généralisation photographique, corpus final ou phase6. Les observations
>30s et >60s doivent figurer dans le bilan avec leur statut exact.


## Correction après premier échec — CHG-0103

Le premier démarrage échoue après300s d'attente query (RESOURCE_LIMIT), preuve conservée. Correction locale de la sélection des bibliothèques du helper, sans modification des versions/poids/prompts : racines configurées D:/models et premiers chemins des distributions épinglées, ordre conservé, absence/version différente refusée. Bibliothèques torchvision sur C: autorisées ; aucun poids/cache non-VLM sur C:. Environnement historique inchangé. 163tests PASS dont159régressions ; nouvelle passe intégrée obligatoire sur la révision corrigée. Le protocole initial « application inchangée » s'applique au premier essai seulement ; les snapshots distinguent les révisions.


## Préparation des métadonnées de bibliothèques — CHG-0104

La répétition du deuxième essai échoue encore à300s ; suite entière FAILED conservée malgré son premier parcours PASS. Diagnostic faulthandler : balayage des fichiers installés par importlib.metadata pendant l'import Transformers. Préparation additive de56top_level.txt manquants à partir de l'inférence exacte de Python, avec inventaire avant/après identique et aucun fichier existant modifié. Rapport : data/phase2/s4/metadata-repair01.json (hashes/chemins). Code/poids/versions des bibliothèques et modèles inchangés. Lecture finale de l'inventaire0,234s ; nouvelle suite complète requise, pas de réussite globale déduite du diagnostic. Sur une reconstruction d'environnement, cette préparation se reproduit avec scripts/phase2/prepare_runtime_metadata.py dans le Python exact et ses chemins listés ; ne pas supprimer ou écraser les métadonnées existantes.


## Erreur disque et reprise autorisée — CHG-0105

Troisième suite FAILED : query/rerank réussis, chargement VLM impossible ; journal « A device which does not exist was specified » lors d'une lecture D:. Windows déclare le volume TOSHIBA EXT Warning/Full Repair Needed, disque physique Online/Healthy ; aucune réparation automatique ni causalité unique affirmée pour les lenteurs précédentes. Accord exact propriétaire « D: vérifié, reprendre » ; intégrité du blob VLM à recontrôler avant nouvelle passe complète. Preuves disque/Ollama conservées sur C: ; aucun modèle déplacé ou téléchargé.


## Connexion avant verrou — CHG-0107

Cinquième suite : deux réponses connues/rendus PASS, puis refus sûr avant inférence sur ConnectionTimeout PostgreSQL ; suite entière FAILED conservée. Dix sondes lecture seule suivantes PASS, cause fine non établie. Correction adaptateur : jusqu'à3tentatives uniquement sur ConnectionTimeout à l'entrée du verrou GPU, avant toute étape du corps ; aucune inférence rejouée ni refus d'accès masqué. Le backend et les délais existants restent inchangés. Quatre nouveaux tests puis régression et nouvelle passe complète requis ; aucune conformité du plafond global60s déduite.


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
