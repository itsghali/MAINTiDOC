# Fiche de Limites — MAINTiDOC

## Limites mesurées P7-S2 P02c (requalification gelée) — CHG-0470..0477

Code gelé `e4f3a59`, mêmes magasins, modèle (`qwen3.5:4b-q8_0`), profil et cas que P02b. Revue par agent IA indépendant du modèle qui répond, **pas une revue humaine**.

- **Cible de latence (OWNER INSTRUCTION, CHG-0471) :** pour P08, la cible devient « temps jusqu’au premier contenu visible ≤ 7 s avec SSE » (chaud, corpus B, n ≥ 10). D’ici là, **la cible d’origine « P50 chaud de la réponse complète ≤ 7 s » n’est pas atteinte** : 10,63 s sur le corpus B (P95 12,66 s, n = 10) et 17,27 s sur le magasin de 17 documents (n = 99). Le P50/P95 de la réponse complète reste mesuré et publié à chaque run.
- **Exactitude :** 70/106 (66,0 %) sur les cohortes du magasin de 17 documents (Q50 31/50, croisé 2/6, holdout 10/12, fresh-24 14/24) ; corpus B 12/12. **Cible 90 % non atteinte (−24 points).** Les causes dominantes relèvent du modèle (abstention avec la page attendue dans le contexte, réponse fausse avec la bonne page, citation rejetée), pas de la recherche.
- **Correctifs P02c non retenus :** profondeur de la route normale, empaquetage limité à l’équipement nommé, place réservée au premier passage. Aucun gain mesuré au-delà de la dérive (latence corpus B Δ ≤ 0,04 s ; verdicts Q50 identiques à la base). Ils restent dans le code, désactivés par défaut.
- **Mesure par changement incomplète :** F2 et F3b n’ont pas été mesurés seuls sur Q50 (décision du propriétaire « Oui, raccourcir ») ; leur effet sur les cas visés est établi par les traces du run avec tous les correctifs.
- **Latence du magasin de 17 documents dépendante de l’hôte :** pendant les runs base/F1/F2, la mémoire libre est tombée à 10,8 / 2,6 Go (applications ouvertes) contre 14,5 Go pour le run final ; toutes les étapes indépendantes des correctifs ralentissent. Ces écarts ne sont attribués à aucun changement.
- **Variation d’un run à l’autre :** à code égal, q50-Q17/Q18 et warm-4 passent de faux à justes, et Q42/Q43/Q50 de justes à non-réponses, entre P02b et P02c (y compris en base). Une différence de 1 à 3 réponses sur Q50 n’est pas significative avec un run unique.
- **Revue humaine non faite (limite)**, décision du propriétaire CHG-0479 : la fiche `data/phase7/s2/p02b/review-pack/review-sheet.csv` (32 cas) n’a pas été remplie ; aucun accord humain-agent publié ; toutes les exactitudes P02c sont des revues par agent IA.
- **Contrôles de citation inchangés :** les deux corrections possibles (cellule d’unité d’une ligne de tableau, Q49/Q35 ; sous-ensemble validé quand une affirmation annexe est rejetée, Q32) sont **reportées à P10** (décision du propriétaire CHG-0479).
- Mélange d’équipements : 0 réponse sur 245 tours avec affirmations. Précision des citations 87/95 (91,6 %), légèrement sous P02b (91,9 %).

[Revue R8, section P02c](scripts/phase7/recovery/R8_QUALIFICATION_REVIEW.md#p02c-frozen-requalification---chg-0470--chg-0477-2026-12-23)

## Limites mesurées P7-S2 P02b (requalification gelée) — CHG-0469

Mesures du 2026-12-22/23, code `e797b2f` (corpus B) et `31224b6` (cohortes de qualification ; Q36/Q50 rejouées sur `e797b2f`), `qwen3.5:4b-q8_0`, RTX 3070 Laptop 8 Go, Web authentifié. Revue par un agent IA indépendant du modèle de réponse, **pas une revue humaine** (fiche humaine à remplir : `data/phase7/s2/p02b/review-pack/`, graine 20261223). Cibles du propriétaire (OWNER / TARGET, pas PDF).

- **Corpus B, 12 questions du propriétaire :** exactitude sémantique 12/12, stricte 9/12, citations 13/14, P50 chaud **10,66 s** (n = 10, P95 13,07 s), premier tour 36,3 s, 0 fausse abstention (la question « causes possible voyant orange ? » attend désormais une clarification, décision du propriétaire CHG-0460). **P50 ≤ 7 s non atteint (écart 3,66 s).** Reste par tour : génération 2,87 s, vérification 1,30 s, recherche 1,73 s, affichage 2,34 s (sondage + réautorisation d’affichage ; SSE reporté à P08).
- **Index de qualification (17 documents), 106 tours :** exactitude sémantique 68/106 (64 %), 70/106 après la correction du filtre photo ; citations 79/86 ; P50 chaud **18,33 s** (n = 99) ; 21 fausses abstentions sur 81 réponses attendues, dont les alarmes orange du SAN-LAB 2000 : la recherche ne remonte pas la page 5 sur cet index, la réponse est maintenant une clarification « autre équipement » au lieu d’un mélange.
- **Mélange d’équipements :** filtre déterministe (CHG-0461) ; 0 réponse mélangée observée (rejeu de 120 tours P02, 83 réponses P02b). Les noms de produit sans chiffre (« Searchline Excel ») ne sont pas des désignations : une telle source forme sa propre unité.
- **Contrôles d’autorisation en cours de tour :** allégés par décision du propriétaire (CHG-0466) ; les contrôles complets restent à l’ouverture des sources, dans la recherche, deux fois en fin de tâche et à l’affichage.
- **Photo :** aucune photographie d’un équipement réel n’a été utilisée. Le propriétaire a autorisé des photos au téléphone de figures imprimées / à l’écran (`data/phase7/s2/p02b/photos-real/`), **non fournies à la fin de la session : la paire photo n’a pas été rejouée**. Le tour photo de contrôle (rendu de page TEST_ONLY) reçoit toujours une clarification générique ; sans image jointe, l’assistant demande l’image au lieu de nommer un modèle.

[Revue R8, section P02b](scripts/phase7/recovery/R8_QUALIFICATION_REVIEW.md#p02b-frozen-requalification---chg-0460--chg-0469-2026-122223)

## Limites mesurées P7-S2 P02 (qualification R8 gelée) — CHG-0418

Mesures du 2026-12-22, code gelé `4f2477b`, `qwen3.5:4b-q8_0`, RTX 3070 Laptop 8 Go, Web authentifié. Revue sémantique par un agent IA indépendant du modèle de réponse, **pas une revue humaine**. Cibles du propriétaire (OWNER / TARGET, pas PDF).

- **Corpus B de production (4 manuels), 12 questions du propriétaire :** exactitude sémantique 11/12, précision des citations 13/14 affirmations, P50 chaud 14,57 s (n = 10, P95 17,19 s), premier tour 73,15 s. Une fausse abstention : « causes possible voyant orange ? » sans équipement → clarification (le cas gelé attend AL-01/02/04). **P50 ≤ 7 s non atteint (écart ≈ 7,6 s).** Médianes par tour : génération 3,25 s, vérification 1,44 s, recherche 2,72 s, contrôles d’intégrité/autorisation ≈ 6,5 s (spans imbriqués), affichage ≈ 3 s.
- **Index de qualification isolé (17 documents : B + 13 synthétiques Phase 6), 108 tours valides :** exactitude sémantique 62/108 (57 %), précision des citations 81/88 (92 %), P50 chaud 31,75 s (n = 101, P90 40,41 s), 17 fausses abstentions sur 83 réponses attendues. Le surcoût par tour croît avec le nombre de documents autorisés (intégrité/autorisation ≈ 17–20 s cumulés).
- **Mélange interdocumentaire :** sur l’index à 17 documents, des questions SAN-LAB 2000 « voyant orange » ont reçu les alarmes du compresseur CB-200 / de la pompe PA-100, et une question compresseur des faits de la pompe ; le critique les a acceptées. Non observé sur le corpus B seul.
- **Photo :** les 4 tours photo (images rendues depuis des manuels autorisés, TEST_ONLY) ont reçu une clarification générique « photo nette » ; sans photo, une question « modèle visible sur l’image » a reçu un modèle inventé (PA-100). Pic VRAM 7,25 Go / 8.
- **Mémoire hôte :** le classement neuronal est perdu quand il reste < ~4,5 Go de commit après préchauffage (≈ 22 Go libres requis au départ ; l’hôte en utilise ≈ 26 Go hors MAINTiDOC). Le marqueur `retrieval_degraded` / `ranking_insufficient` l’affiche désormais. Une exécution a coïncidé avec un arrêt brutal de l’hôte (Kernel-Power 41, cause non établie).

[Revue R8](scripts/phase7/recovery/R8_QUALIFICATION_REVIEW.md#p02-frozen-qualification---chg-0417--chg-0418-2026-12-22)

## Limites mesurées P6-S4 — I13

- Exactitude stricte de 39/50 sur Candidate-50 et 3/6 sur les questions interdocumentaires. L’indépendant I12 reste à 27/40. Les comparaisons, la complétude sur plusieurs passages et l’attribution des faits restent sensibles au contexte.
- Le p95 chaud Candidate-50 vaut 16,62 s. Le démarrage jusqu’à disponibilité a pris de 222 à 778 s sur les cohortes I13. Une première tentative Fresh-24 a échoué au préchauffage. La pression mémoire, le stockage et le chargement à froid restent à isoler. Première question avec photo déposée : 272 s, dont 130,9 s de chargement CUDA BGE/CLIP non préchauffé. Le volume D: (USB) signale « Full Repair Needed ».
- Le contrôle d’ancres est distinct du jugement de soutien. Candidate-50 comprend 48/53 citations soutenues et l’indépendant I12 40/47. Le contrôle sémantique applicatif utilise le VLM de génération dans un second passage.
- OCR régional et géométrie enrichie ont des limites d’orientation, de contraste, de petits caractères et de tableaux atypiques. Les essais photo utilisent des documents ou vues de contrôle autorisés. La représentativité terrain reste ouverte.

[Dossier de livraison I13 et critères](scripts/phase6/DELIVERY_REVIEW.md#gate-g1--dossier-consolidé-i13)

## Limites de l’extension Telegram, voix et avatar — CHG-0189

[Revue d’intégration](scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md) : besoins locaux enregistrés, fonctionnalités non implémentées et non testées. Aucune conversation vocale fluide, compatibilité média Tauri/OS, build mobile/desktop ou confidentialité fournisseur certifiés. Sessions d’exécution actuelles ≠ fil partagé entre appareils ; création/approbation HTTP non exposées dans le code examiné. Telegram et éventuels prestataires reçoivent les contenus transmis ; une révocation ultérieure n’efface pas leurs copies. Pas de diagnostic vidéo continu ni d’enregistrement d’appels ajoutés par cette demande. `PROPOSED / TARGET`, choix encore candidats ; le VLM et les limites physiques/documentaires restent inchangés.


> **Statut :** Cadrage initial non approuvé (`PROPOSED`)  
> **Livrable officiel :** Livrable 5 — Fiche de limites (*FROM PDF §13, P.9*)  
> **Source de référence :** `Projet IA Générative Multi Modale V2.pdf` (Sections 1, 2, 8, 9, 11, 13)

---

## 1. Objet du Document

Cette fiche définit les conditions d'exploitation, les usages autorisés, les interdictions strictes, le périmètre d'équipements couverts et les limites techniques de MAINTiDOC.

---

## 2. Usages Autorisés (*FROM PDF §1, §2, P.1-2*)

MAINTiDOC est strictement un **outil d'aide documentaire** destiné aux techniciens et responsables de maintenance habilités :
1. Recherche sémantique et documentaire dans les manuels officiels du corpus autorisé.
2. Interprétation visuelle indicative de photographies d'équipements (ex. voyants de commande, plaques, câblages).
3. Consultation de l'historique d'interventions et des tickets ouverts via le service MCP de démonstration.
4. Préparation et prévisualisation d'un brouillon de ticket de maintenance.
5. Création de ticket dans la GMAO de démonstration **uniquement après approbation explicite** de l'utilisateur.

---

## 3. Usages Strictement Interdits (*FROM PDF §1, §2, P.1-2*)

Les usages suivants sont formellement exclus du système :
- **AUCUN pilotage physique de machine :** MAINTiDOC ne dispose d'aucun actionneur, bus industriel (Modbus, Profinet, etc.) ni commande directe d'équipement. L'approbation humaine ne rend **JAMAIS** le pilotage physique autorisé.
- **AUCUNE intervention autonome :** Le système ne peut déclencher aucune modification physique ou reconfiguration d'équipement.
- **AUCUN remplacement des procédures de sécurité :** Le système ne se substitue pas aux consignations (LOTO), règles de sécurité électrique ou équipements de protection individuelle (EPI).
- **AUCUN remplacement de technicien habilité :** Les réponses ne constituent pas une habilitation légale à intervenir.

---

## 4. Limites de Fiabilité & Gestion de l'Incertitude (*FROM PDF §1, §8, P.1, P.5-6*)

- **Absence de diagnostic garanti :** Le système émet des pistes documentaires. Une ressemblance visuelle ne suffit pas à confirmer un diagnostic (*FROM PDF §8, P.6*).
- **Obligation de clarification ou d'abstention :** Le système doit formellement s'abstenir ou demander des précisions lorsque :
  - La photographie est floue, illisible ou l'équipement non identifiable.
  - Aucune source documentaire pertinente n'est accessible dans le corpus.
  - Les documents disponibles se contredisent.
  - La demande présente un risque dépassant le cadre documentaire.
- **Interdiction des pourcentages de confiance artificiels :** Le système n'affiche aucun score de probabilité inventé par le modèle ; il explicite les preuves disponibles et les informations manquantes (*FROM PDF §8, P.6*).
- **Validité des citations :** Les citations sont limitées aux pages et figures réellement extraites et doivent effectivement soutenir l'affirmation (*FROM PDF §4.2, P.4*).

---

## 5. Périmètre des Équipements Couverts (*FROM PDF §2, P.1*)

- **Corpus initial :** 30 à 50 documents autorisés.
- **Familles d'équipements :** Exactement deux familles d'équipements industriels sélectionnées pour la démonstration.
- **Nature des données :** Documents synthétiques ou réutilisés avec autorisation contractuelle. Utilisateurs et tickets fictifs. Données personnelles expurgées ou anonymisées (*FROM PDF §2, P.2*).
- **Comportement hors périmètre :** Toute requête portant sur un équipement hors des deux familles couvertes doit faire l'objet d'un refus poli pour absence de sources autorisées.

---

## 6. Budgets Opérationnels & Limites Matérielles (*FROM PDF §9, §11, P.7-8*)

- **Matériel cible prototype réel :** Station de travail réelle disponible dotée d'un GPU NVIDIA GeForce RTX 3070 Laptop (8 Go VRAM), 32 Go de RAM système, processeur Intel Core i7, Windows 11 (`ACTUAL / AVAILABLE` — contrainte matérielle primaire de conception).
- **Hypothèse de référence 24 Go du PDF :** La mention d'un GPU de 24 Go dans le PDF §11 est classée strictement comme `FROM PDF` / `REFERENCE / INITIAL PLAUSIBILITY HYPOTHESIS` / `NOT AVAILABLE ON CURRENT PROJECT HARDWARE` / `NOT THE MAINTiDOC LOCAL DEPLOYMENT TARGET`. Elle ne pilote pas le prototype actuel.
- **Budget temps source / dérogation locale :** PDF §9 p7 :60s hors attente humaine. **Plafond global retiré localement par instruction propriétaire CHG-0110**, aucun remplacement fixé. Délais techniques des connexions/verrous distincts.
- **Budget modèle :** 6 appels au modèle maximum par demande (*FROM PDF §9, P.7*).
- **Budget MCP :** 3 appels MCP maximum par demande (*FROM PDF §9, P.7*).
- **Restrictions réseau :** Destinations réseau et outils accessibles strictement restreints (*FROM PDF §9, P.7*).
- **Contexte & Tokens :** Plafonds stricts sur la taille des images, le contexte injecté et les tokens générés (*FROM PDF §9, P.7*).


## Écart observé phase2 — CHG-0108

NFR-003 plafond60s obligatoire non appliqué globalement ; dépassements observés sur parcours intégré S4. NFR-002 p95<30s non certifié, demandes simples mesurées au-dessus de30s. La mesure réussie ne prouve pas la conformité. Remédiation watchdog/annulation avant conformité produit, sans modification du VLM. Détail : scripts/phase2/DELIVERY_REVIEW.md.


## Livraison humaine Phase 2 et retrait du plafond global60s — 2026-11-09 — CHG-0110

**OWNER INSTRUCTION / MANDATORY.** Accord exact « valide phase et retire 60s plafond obligatoire », réponse à la décision distincte de livraison après S4 CHG-0109 et dossier CHG-0108. **PHASE2 — Améliorer la recherche VALIDÉE ET LIVRÉE dans le périmètre testé S1–S4.** T05 S4 intégralement clôturée,5/5tâches S4 achevées. Accord lié aux empreintes dans data/phase2/phase2-delivery-approval.json ; anciens FAILED/PENDING et accords historiques intacts.

**Dérogation locale explicite NFR-003 / volet temps CON-010 : plafond global60secondes RETIRÉ des obligations locales**, sur instruction propriétaire. Le PDF §9 p7 prescrit bien60s : cette information reste FROM PDF / MANDATORY DANS LA SOURCE, avec OWNER OVERRIDE / RETIRÉ LOCALEMENT pour l'exécution du prototype. Aucune réécriture du PDF, aucune conformité à cette prescription source revendiquée. Aucun plafond global de remplacement inventé ; l'absence actuelle de watchdog60s ne constitue plus un écart local bloquant. Les compteurs modèle/MCP, limites de contexte/images et délais techniques propres aux connexions/verrous restent des règles distinctes. Les champs60s des anciens rapports et du harnais sont des observations par rapport à la prescription d'origine, pas un nouveau verrou local.

Réserves conservées :167tests ciblés et5parcours réels PASS ; latences neuronales128,156–195,422s, médiane empirique149,1485s, p95 empirique195,422s sur4cas de développement, aucune certification globale. Objectif p95<30s et qualité globale non certifiés ; faible contrôle d'ancres S2 (2/6top5), annotations non revues humainement, très petit échantillon visuel et même VLM pour génération/contrôle restent documentés. Poids/VLM, prompts et backend phase1 inchangés.

**Phase3 admissible pour cadrage, NON DÉMARRÉE ; aucune livraison ultérieure validée.** Code applicatif modifié dans cette décision : NON (aucun plafond global60s n'était implémenté) ; tests/modèles relancés : NON. Preuves et révision testée recontrôlées inchangées. Aucun staging/commit/push ; notes privées et décision sauvegardées séparément. Les mentions antérieures de plafond60s obligatoire/écart ouvert ou de phase2 non livrée décrivent l'état historique avant cette instruction.


## Sécurité opérationnelle P7-S4 — CHG-0520..0526

Limites détaillées : [SECURITY_OPS.md](scripts/phase7/SECURITY_OPS.md) §5. Principales : sauvegarde réelle non faite faute de disque sain ; TLS testé en local seulement (application et Keycloak), sans TLS pour PostgreSQL, MinIO et Qdrant ; la plupart des anciens volumes MinIO appartiennent encore à root ; index antérieurs exclus de la sauvegarde logique jusqu'à reconstruction. Aucune certification.
