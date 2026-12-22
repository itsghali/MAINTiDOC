# MAINTiDOC — Roadmap unique selon les phases du professeur

## État courant consolidé — CHG-0397 — 2026-12-22

**Synthèse documentaire (aucune décision nouvelle).** Cette section remplace, pour l'état courant uniquement, les mentions d'attente, de pause ou de non-ouverture des sections datées ci-dessous, qui restent historiques et inchangées. Seuls les accords enregistrés au `CHANGELOG.md` sont repris.

- **Phases 1–6 : VALIDÉES / LIVRÉES** dans leurs portées documentées (CHG-0090, CHG-0110, CHG-0166, CHG-0184, CHG-0199, CHG-0330).
- **Extension Phase 5 :** P5-S5 VALIDÉ (CHG-0336) ; P5-S6 VALIDÉ (CHG-0339) ; P5-S7 mis en pause (CHG-0341), puis repris après la clôture de P7-S1 (CHG-0346) et **VALIDÉ** (CHG-0347, « Accept P5-S7 … », `data/phase5/s7/closure-approval.json`), avec les risques résiduels RR-01..RR-08 conservés. **Livraison étendue Phase 5 : NON DÉCIDÉE** (décision distincte à venir). Issue `#30` encore ouverte sur GitHub (écart de synchronisation, voir le plan de complétion).
- **Phase 7 : OUVERTE** (CHG-0342, « J'ouvre la Phase 7 avec ce périmètre »). **P7-S1 VALIDÉ / CLÔTURÉ** (CHG-0345, portée Web). **P7-S2 (Latence & Qualité) OUVERT** (autorisé par CHG-0347), **non clôturé** :
  - R2, R3, R4, R5 et R6 acceptés (CHG-0371, CHG-0373, CHG-0381, CHG-0383, CHG-0386) ; R7 implémenté (CHG-0387/0388), sans acceptation enregistrée.
  - R8 : `PARTIALLY VERIFIED — TARGETS STILL UNMET`, rapporteur `NOT_QUALIFIED` (CHG-0389).
  - R9 VALIDÉ (CHG-0393, `qwen3.5:4b-q8_0` conservé) ; R9-B clôturé en l'état (CHG-0392).
  - R10 : correctifs latence/exactitude, corpus B promu, médiane Web chaude 12,15 s non figée (CHG-0394/0395) ; reranker CUDA fp16 conservé par décision « Keep CUDA reranker » (CHG-0396). Qualification figée encore ouverte ; P50 ≤ 7 s non atteint. CHG-0394..0396 figurent dans la copie de travail principale, pas encore commités.
- **P7-S3 et sprints suivants : NON OUVERTS.** Cartographie de tout le travail restant : [plan de complétion Phase 7](scripts/phase7/PHASE7_COMPLETION_PLAN.md) — **APPROUVÉE** par le propriétaire (CHG-0399, « Approve plan ») comme feuille de route ; aucun sprint ouvert par cet accord, chaque sprint reste à ouvrir explicitement ; questions Q1–Q10 encore ouvertes.
- Hors périmètre maintenu : aucun pilotage machine, aucune intervention autonome, aucun diagnostic garanti (*FROM PDF §1, §2, P.1–2*).

## Cadrage Phase 7 (CHG-0203 / CHG-0342) et ouverture P7-S1 — 2026-12-19

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « J'ouvre la Phase 7 avec ce périmètre » (`data/phase7/scoping-approval.json`), dispensant le dossier de cadrage séparé (Prompt 7.0). **Phase 7 OUVERTE ; P7-S1 actif sur `feat/p7-s1-app` (depuis `main` `b0c77c0`).**
- **Plateformes maintenant :** Web + Desktop Windows (Tauri 2). Android, iOS, macOS : travaux futurs.
- **Canaux maintenant :** Texte + photo dans l'application partagée. Telegram, voix, avatar et appel vidéo temps réel (`EXT-INT-010`) : différés aux sprints ultérieurs (`EXT-INT-010` reste une exigence obligatoire enregistrée, **non livrée par P7-S1**).
- **Choix média/ASR/TTS/avatar :** non décidés, non requis pour P7-S1.
- **Sécurité :** contrat `scripts/phase5/S7_P7_SECURITY_CONTRACT.md` (sur la branche en pause `feat/p5-s7-qualification`). **P5-S7 en pause (`CHG-0341`) :** la requalification live des correctifs P5-S6 reste une **limite ouverte enregistrée**.

## Extension sécurité, confidentialité et conformité — décision propriétaire du 2026-12-08

**OWNER INSTRUCTION / MANDATORY (périmètre):** « add all of security suggestions in phase 5 ». Les validations historiques P5-S1–S4 et la livraison CHG-0199 restent valides uniquement dans leur portée initiale. Extension P5-S5–S7 : **P5-S5 (`#28`) VALIDÉ (`CHG-0336`)** ([guide S5](scripts/phase5/S5_README.md), [dossier confidentialité](scripts/phase5/PRIVACY_COMPLIANCE.md), `data/phase5/s5/closure-approval.json`) ; **P5-S6 (`#29`) VALIDÉ (`CHG-0339`)** ([revue S6](scripts/phase5/S6_DELIVERY_REVIEW.md), [modèle de menaces](scripts/phase5/THREAT_MODEL.md), `data/phase5/s6/closure-approval.json`) ; **P5-S7 (`#30`) EN PAUSE (`CHG-0341`, [état S7](scripts/phase5/S7_README.md))**. **Décision propriétaire du `2026-12-19` (`CHG-0341`) :** la séquence `P5-S7 -> extended Phase 5 delivery -> Phase 7 scoping` est modifiée : **le cadrage de la Phase 7 peut démarrer dès maintenant** (Phase 7 non ouverte) ; **P5-S7 et la livraison étendue Phase 5 sont différés après la Phase 7**. La requalification live des correctifs P5-S6 reste une **limite ouverte enregistrée**. Voir [périmètre détaillé](scripts/phase5/SECURITY_EXTENSION.md).

Le [suivi de livraison](scripts/phase6/DELIVERY_REVIEW.md#suivi-de-livraison-du-16-décembre) porte les tâches restantes, les preuves et les validations. Priorité active **P6-S4** (clôturé par CHG-0329; Phase 6 livrée par CHG-0330).

## P6-S4 — Stratégie de reprise du 14 décembre 2026

Le [dossier de reprise courant](scripts/phase6/S4_MASTER_RECOVERY.md#current-p6-s4-recovery) suit les travaux de qualification autorisés le 15 décembre 2026.

L'instruction du propriétaire impose l'ordre ci-dessous. Repartir des preuves existantes et du point de retour vérifié. Changer une variable à la fois quand possible après identification du premier stade en échec. Conserver une correction seulement après un passage réel sans régression. Après deux essais infructueux sur la même hypothèse, réexaminer les preuves. Les [plans A–C](scripts/phase6/MAINTiDOC-P6-S4-Recovery-Plan.md) et [R01–R07](scripts/phase6/S4_MASTER_RECOVERY.md) décrivent les essais antérieurs. P6-S4 reste **In Progress** (historique antérieur à CHG-0329).

| Priorité | Statut | Preuve ou condition |
|---|---|---|
| 1 · Exactitude | Vérifiée sur le lot de développement | Le [lot texte réel](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/integrated-text/review.json) passe 11/12 contrôles automatiques. La relecture confirme aussi « toutes les secondes » pour le pictogramme. Les 14 citations soutiennent les faits des 12 cas. La [photo Honeywell](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/integrated-diagram-final/review.json) répond 7600 avec la page 19 grâce au recadrage identique. |
| 2 · Stabilité | Vérifiée sur les parcours contrôlés | La [coexistence isolée](data/phase6/s4/coexistence-isolated-20261213T215635018941Z.json) passe 7/7. Le profil optimisé termine les 12 cas texte, la paire photo et le rejeu photo final. La référence avec le profil original avait atteint le délai du worker CUDA. |
| 3 · Latence | Objectif non qualifié | Le [banc apparié](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/latency-depth-pair-resumed/review.json) mesure 153,38 s après réinitialisation des modèles sur Series 3000. Sur quatre paires chaudes, la profondeur 5 améliore la médiane mais le maximum reste proche de 43 s. La [comparaison CPU](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/latency-cpu-threads/review.json) gagne 0,63 s à 12 threads sur Searchline. [Sans reclassement](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/latency-no-rerank/review.json), le pictogramme n'atteint plus la génération. Profondeur de référence et 8 threads conservés. |
| 4 · Validation finale | Contrôles fonctionnels réussis, latence ouverte | [680 tests réussis](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/frequency-regression.xml). Le [formulaire Streamlit](scratch/p6-s4-recovery/sequential-baseline-20261214T180830787462Z/live-streamlit/review.json) affiche les citations Searchline, reprend la session et clarifie une référence absente. Le lot réel couvre aussi tableaux, pièces et image. Revue de clôture du sprint et livraison de Phase 6 en attente de décisions distinctes. |

Configuration locale exercée. `MAINTIDOC_ASSISTANT_RUNTIME=optimized`, `MAINTIDOC_CANDIDATE_RETRIEVAL=1`, `MAINTIDOC_REQUEST_SERVICE_REUSE=1` et 8 threads CPU. Le test photo porte sur un recadrage de manuel reconnu par égalité de rendu. Les autres photos suivent le parcours documentaire courant.

## Appel vidéo temps réel obligatoire en Phase 7 — CHG-0201 — 2026-11-21

**OWNER INSTRUCTION / MANDATORY.** Instruction propriétaire exacte : « non appel video is a must ». L'appel vidéo interactif en direct (`EXT-INT-010`) est intégré en cible obligatoire pour le produit final en Phase 7 (Web, Desktop, Mobile). L’agent analyse des images de la caméra dans le contexte du dialogue oral. WebRTC et les réglages d’analyse restent des pistes de conception précisées par CHG-0202. Cadrage technique mis à jour dans `scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md` et `docs/07_deployment_product/`. Phases 6 et 7 non ouvertes pour l'implémentation.

## Livraison humaine Phase 5 — CHG-0199 — 2026-11-21

**Phase 5 LIVRÉE.** Accord propriétaire « Phase 5 validaated ».

## Clôture humaine P5-S4 — CHG-0198 — 2026-11-20

**S1–S4 validés.** Accord propriétaire « j valide » pour la clôture S4 dans la portée CHG-0197. La régression compte 608 tests réussis et les preuves réunissent 19 contrôles web distincts. Le nominal a duré 307,844 s. Le p95 reste non qualifié. L'annulation est coopérative et 16 fichiers techniques subsistent après les coupures testées. L'accord est lié au dossier vérifié dans `data/phase5/s4/human-approval.json`.

Le volet clôture S4 de T05 est achevé. T05 reste ouverte pour la **décision distincte de livraison Phase 5**, conformément à la règle 9. Phase 5 non livrée. Phases 6 et 7 non ouvertes. Les mentions d'attente de clôture S4 dans les entrées précédentes décrivent leur état historique.

## P5-S4 testé — CHG-0197 — 2026-11-17

**S1–S3 VALIDÉS. S4 :47nouveaux tests, régression608PASS**, zéro échec/erreur/skip ; avertissement attendu sur la sentinelle de redirection Qdrant. Profil réseau applicatif loopback, clients sans proxy/redirection et DSN vérifié ; lanceur Ollama corrigé par liste d'environnement autorisée. Demandes UI admises202, file privée chiffrée, quotas sans double compte, annulation coopérative, publication liée au travail et absence de replay des demandes interrompues.

**19contrôles réels web/Keycloak/MCP PASS consolidés sur la même révision finale figée** : nouveau nominal Searchline cité et page source réellement chargée après rechargement UI,4modèles/0MCP,307.844s,3sources, CUDA sans repli CPU. Admission1226ms mesurée, pas p95. Annulation depuis le bouton, révocation, coupure réelle/nouveau processus, compteurs inchangés et reprise du résultat terminé sans modèle. Deux démonstrations MCP sensibles séparées : idempotence/contenu/édition/révocation et4refus de liaison principal/contenu ; un nouveau ticket FICTIF dans la seule démonstration finale dédiée,0ticket réel,0création HTTP. Gestes/comptes TEST_ONLY.

Échecs intermédiaires conservés : course d'expiration reproduite puis renouvellement anticipé30s sans prolongation de session ; liste tentant de lire une session RUNNING verrouillée, corrigée avant le nouveau parcours ; encodage de libellés normalisé UTF8. Le premier diagnostic de lectures concurrentes était incomplet, rectification publiée. Contrôleur du nominal arrêté sur délai de redémarrage manuel120s ; fin reprise ensuite sur le même résultat,17contrôles PASS, fenêtre de contrôle300s. Les19contrôles distincts consolident ces preuves, sans nouvel appel modèle pour reprendre le nominal. Aucun ancien FAILED/PENDING/INCOMPLETE converti en PASS.

Limites : pas de p95/qualité/photo/PII/injections globale ni isolation OS/native arbitraire ; annulation aux frontières, ressources natives non préemptées immédiatement. Après coupure,16fichiers techniques restent ; aucun secret/sujet brut retrouvé dans les fichiers runtime inspectés, traces brutes désactivées. Archives historiques/Streamlit hors politique automatique ; frontend final/médias Phase7. [Guide S4](scripts/phase5/S4_README.md), [dossier de livraison](scripts/phase5/DELIVERY_REVIEW.md), preuves `data/phase5/s4/review.json`. T01–T04 achevées ; **T05 attend clôture humaine S4 puis décision distincte de livraison Phase5**. Phase5 NON LIVRÉE, Phases6/7 NON OUVERTES. Code applicatif modifié OUI ; aucun poids/source/index/dépendance modifié, staging/commit/push NON.

## Validation P5-S3 et ouverture P5-S4 — CHG-0195 — 2026-11-17

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide P5-S3 ; ouvrir S4. » S3 VALIDÉ dans sa portée CHG-0194 :561tests/49nouveaux,15contrôles réels,0création ; nominal406s sans p95, premier vérificateur incomplet et reprise UI indépendante réussie. Empreintes code/preuves/documents/tests recontrôlées identiques ; accord `data/phase5/s3/human-approval.json`. T05 clôturée,5/5S3 ; aucun test/modèle relancé pour cet accord, aucun ticket réel approuvé.

**P5-S4 seul OUVERT** : restrictions réseau applicatives locales, consolidation intégrée/pannes/reprise/annulation et frontière sensible multi-utilisateur ; dossier de livraison. Tests/démonstration puis validation humaine de S4, suivie d'une décision distincte de livraison Phase5. Phase5 NON LIVRÉE, Phases6/7 NON OUVERTES. Frontend final et médias restent Phase7.

## P5-S3 testé — CHG-0194 — 2026-11-17

**S1/S2 VALIDÉS. S3 :49nouveaux tests, régression561PASS**, zéro échec/erreur/skip. Surface authentifiée : sessions/checkpoints/métadonnées chiffrés et expirables, traces brutes désactivées, secrets exclus des helpers, minimisation textuelle bornée, quarantaine d'instructions explicites, quotas persistants réservés avant effet et audit fermé.20cas locaux texte/OCR/MCP, pas certification universelle.

**15contrôles réels PASS** :13Keycloak/HTTP/MCP/reprise/quotas/purge, OCR CUDA sur vue de contrôle dérivée d'une page autorisée, purge périodique d'une photo de contrôle expirée. Nominal Searchline enregistré puis repris/affiché avec citations :4modèles/0MCP,406s ; quatre lectures MCP séparées (dont une hostile refusée),0création. Nouveau processus API reprend l'état chiffré sans modèle, quotas persistent, sessions expirées refusées puis purgées. Gestes/comptes TEST_ONLY. Premier vérificateur navigateur incomplet, arrêté après absence de terminaison malgré sauvegarde serveur ; cause transport/finalisation non établie, jamais converti en PASS. Reprise UI indépendante réussie et capturée ; pas de preuve JSON brute du nominal après sa purge volontaire.

Limites : pas de qualification p95/qualité/photo/PII/injections globale, quota GPU par admissions et effacement logique ; hôte/clé de confiance. Interface de démonstration, frontend final Phase7. Anciens historiques/Streamlit restent hors politique automatique. [Guide et limites](scripts/phase5/S3_README.md), preuves `data/phase5/s3/review.json`. T01–T04 achevées ; **T05 validation humaine EN ATTENTE**. S4 NON OUVERT, Phase5 NON LIVRÉE, Phases6/7 NON OUVERTES. Code applicatif modifié OUI ; aucun poids/modèle/source/index ni dépendance modifié, staging/commit/push NON.

## Validation P5-S2 et ouverture P5-S3 — CHG-0192 — 2026-11-17

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide P5-S2 ; ouvrir S3. » S2 VALIDÉ dans sa portée CHG-0191 :512tests,21contrôles réels, nominal256s sans qualification p95, interface de démonstration et limites conservées. Empreintes code/preuves recontrôlées inchangées ; accord `data/phase5/s2/human-approval.json`. T05 clôturée,5/5 tâches S2 ; aucun test/modèle relancé pour cet accord, aucun ticket réel approuvé.

**P5-S3 seul OUVERT** : injections texte/OCR/MCP, secrets, minimisation/journalisation/conservation/chiffrement et budgets/quotas. Tests/démonstration puis validation humaine avant S4. S4 NON OUVERT ; Phase5 NON LIVRÉE, Phases6/7 NON OUVERTES. Frontend final et extension d'interactions restent Phase7 ; aucun développement média déduit.

## P5-S2 testé et démontré — CHG-0191 — 2026-11-17

**S1 VALIDÉ. S2 :28nouveaux tests, régression512PASS**, zéro échec/erreur/skip. Keycloak26.8.2 réel, code+PKCE, cookies opaques et jetons chiffrés serveur ; identité/groupes propres à la requête documentaire. Parcours réel sur trois index autorisés : réponse Searchline citée affichée,4appels modèle/0MCP ;21contrôles navigateur/révocation/reprise PASS au total, deux lectures MCP UI réelles séparées,0création. Révocation groupe/IdP, ancien cookie refusé après restauration, reprise dans nouveau processus sans nouvelle inférence. Gestes TEST_ONLY et comptes fictifs. Durée nominale locale255,94s ; aucune conformité p95/qualité/photo globale déduite, override60s CHG-0110 conservé.

Interface S2 = **démonstration de sécurité**, frontend final React/TypeScript/Vite/Tauri2 web/desktop/mobile en Phase7 (CHG-0190). Streamlit propriétaire local préservé. Échecs d'audiences, d'intégration, de ressources CUDA/pagination et essais partiels conservés ; propriétaire a libéré des ressources avant reprise. Aucun modèle/poids/index/PDF ni dépendance Python changé ; image Keycloak locale ajoutée. [Guide et limites](scripts/phase5/S2_README.md), preuves `data/phase5/s2/review.json`. T01–T04 achevées ; **T05 validation humaine EN ATTENTE**. S3/S4 NON OUVERTS, Phase5 NON LIVRÉE. Code applicatif modifié OUI ; staging/commit/push NON.

## Rattachement de l’interface finale à la Phase 7 — CHG-0190 — 2026-11-16

**Clarification propriétaire / MANDATORY pour l’organisation locale :** le frontend **React + TypeScript + Vite + Tauri 2**, commun **web, desktop et mobile**, relève de la **Phase 7 — Déploiement et produit final**. La pile est déjà retenue dans la conception locale ; sa réalisation et sa livraison restent futures. Les modes voix/avatar et le canal Telegram demandés sont rattachés à cette intégration produit, avec choix techniques média encore candidats et revue du périmètre avant code.

La Phase 5 construit et vérifie les contrôles d’identité, d’accès et d’actions sensibles. Son interface de démonstration sert aux tests de sécurité ; elle ne vaut pas début ou livraison du frontend final React/Tauri. La Phase 6 porte l’évaluation et l’adaptation exclusive du reranker ; elle ne devient pas une phase de construction du frontend. P5-S2 seul ouvert ; Phase 7 toujours non ouverte. Voir la section Phase 7 ci-dessous et la [revue d’intégration](scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md).


## Préparation des interactions multiplateformes — CHG-0189

[Revue d’intégration](scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md) : demande locale Telegram, voix et avatar dans le frontend commun React/Vite/Tauri prévu (web/desktop/mobile). Besoins EXT-INT et lots techniques préparatoires `PROPOSED / TARGET`, pas de nouvelle phase ni sprint ouvert. Dépendances : identité/canaux/approbation distante à traiter dans les périmètres Phase 5 autorisés ; évaluation complémentaire à cadrer en Phase 6 ; intégration produit/packaging envisagés en Phase 7 après ses prérequis et revue humaine. **P5-S2 seul ouvert**, sans élargissement silencieux à Telegram ou au média ; aucun passage S3/S4/Phase 6/Phase 7 induit. Aucun délai de livraison ou coût ferme engagé.


## Validation P5-S1 et ouverture P5-S2 — CHG-0187 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide P5-S1 ; ouvrir S2. » S1 VALIDÉ dans la portée CHG-0186 :484tests,18contrôles HTTP/MCP réels, émetteur RSA fictif et limites conservées. Empreintes code/preuves recontrôlées identiques ; accord `data/phase5/s1/human-approval.json`. T05 clôturée,5/5 tâches S1 ; aucun test/modèle relancé pour cet accord, aucun ticket réel approuvé.

**P5-S2 seul OUVERT** : Keycloak réel, identité documentaire/recherche/affichage/sessions et interface. Tests/démonstration puis validation humaine avant S3. S3/S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. États antérieurs d'attente S1 historiques.

## P5-S1 testé — CHG-0186 — 2026-11-16

**59nouveaux tests PASS ; régression consolidée484PASS**, zéro échec/erreur/skip. Démonstration vrai HTTP → vrai MCP :18contrôles PASS (identités, signatures, refus, révocations, panne),0modèle/0création. Frontière FastAPI en lecture seule, droits courants et liaison MCP individuelle ; émetteur RSA de test FICTIF, pas de connexion Keycloak réelle. Interface Streamlit existante toujours propriétaire local de confiance ; raccordement identité/documentaire/UI en S2. Deux dépendances ajoutées, aucune remplacée ; anciens fichiers applicatifs/tests/prompts et trois PDF sources recontrôlés inchangés. [Guide et limites](scripts/phase5/S1_README.md), preuves `data/phase5/s1/review.json`.

T01–T04 achevées ; **T05 validation humaine EN ATTENTE**. S2–S4 NON OUVERTS ; Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Échec d'import initial et régression interrompue conservés, aucun verdict global fabriqué. Code applicatif modifié : OUI, nouveau module sécurité isolé ; aucun modèle/poids/source/index ni parcours UI existant modifié. Aucun staging/commit/push.

## Livraison Phase4 et ouverture P5-S1 — CHG-0184/0185 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide la livraison Phase 4 ; ouvrir P5-S1. » Phase4 VALIDÉE/LIVRÉE dans la portée du dossier partagé, S1–S4 et compléments CHG-0181/0183, limites publiées conservées. Empreintes des preuves historiques et du complément applicatif recontrôlées ; accord `data/phase4/phase4-delivery-approval.json`, snapshot courant séparé. Les412/425tests restent historiques sur leurs révisions ; aucun test/modèle relancé pour l'accord. T05 P4-S4 intégralement clôturée,5/5 tâches. Aucun ticket réel approuvé.

Instruction exacte : « Phase 5 sprint by sprint. don t go next sprint until tested and I validated ». **P5-S1 seul OUVERT**, frontière FastAPI authentifiée, identité et droits serveur, lectures MCP. [Cadrage partagé](scripts/phase5/SCOPING_REVIEW.md), [décisions S1](scripts/phase5/S1_DESIGN.md). Tests/démonstration puis validation explicite avant S2. P5-S2–S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Streamlit existant reste démonstration locale de confiance ; aucune sécurisation globale déduite de la nouvelle API. Anciens états d'attente Phase4 historiques.

**Complément propriétaire Phase4 — CHG-0182/0183 :** références des trois manuels reliées à cinq fiches MCP fictives, dont Searchline sous `DEMO-GAZ-001` ; sélection par nom, sources vérifiées, droits et anciens tickets préservés. [Guide](scripts/phase4/CATALOGUE_README.md). Complément de Phase4, aucune phase ni approbation de livraison supplémentaire déduite ; livraison humaine Phase4 en attente, Phase5 non ouverte.

## Clôture humaine P4-S4 — CHG-0179 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « approuve », réponse à la demande de clôture P4-S4 après CHG-0178. **P4-S4 VALIDÉ dans la portée présentée** :412tests PASS et parcours réel final achevé par reprise de sa pause, données/ticket fictifs et gestes AppTest TEST_ONLY ; toutes limites publiées conservées. Empreintes du code, du manifeste final et des preuves recontrôlées identiques, accord data/phase4/s4/human-approval.json ; aucun test/modèle relancé, aucun résultat historique FAILED/PENDING réécrit. Volet revue humaine S4 de T05 achevé ; **T05 reste partielle pour la décision distincte de livraison Phase4**, pas de5/5global affirmé. **Phase4 NON LIVRÉE, livraison humaine EN ATTENTE ; Phase5 NON OUVERTE.** Cet accord de sprint n'approuve aucun ticket réel. [Dossier de livraison](scripts/phase4/DELIVERY_REVIEW.md). Code applicatif modifié dans cette clôture : NON ; staging/commit/push : NON. Les anciennes attentes de clôture S4 décrivent l'historique.

## P4-S4 prêt pour revue humaine — CHG-0178 — 2026-11-16

**S1–S3 VALIDÉS. S4 :18 nouveaux tests, régression finale412PASS**, zéro échec/erreur/skip. Coupures de processus avant/après commit, concurrence, révocation, stockage et injections MCP contrôlés dans la portée publiée. Correction unique : refus connus du SDK conservés malgré leurs enveloppes d'erreurs, sans exposer les détails inconnus. Démonstration finale sur code figé achevée par reprise de sa pause : réponse Searchline sourcée, injection MCP isolée des prompts, accord AppTest TEST_ONLY puis un seul ticket FICTIF, reçu relu dans nouveau processus ;4appels modèle enregistrés dans le parcours initial,0nouveau lors de la reprise,3MCP au total. FAILED/anciens résultats intacts ; D: restauré par le propriétaire avant revalidation des sources/droits. [Dossier de livraison](scripts/phase4/DELIVERY_REVIEW.md), preuves data/phase4/s4/review.json. T01–T04 achevées ; T05 partielle, attend **clôture humaine S4 puis décision distincte de livraison Phase4**. Phase4 NON LIVRÉE, Phase5 NON OUVERTE. Code applicatif modifié : OUI, workflow.py seulement ; aucun modèle/poids/source/index modifié ni nouvelle dépendance. Limites locales et absence de qualification qualité/p95/photographique globale conservées.

## Validation P4-S3 et ouverture P4-S4 — CHG-0175 — 2026-11-16

OWNER INSTRUCTION / MANDATORY : « go ahead », réponse à « Valider P4-S3 ? ». S3 VALIDÉ dans la portée CHG-0174 :394tests, nominal réel avant la dernière garde d'affichage et refus UI réel final, gestes TEST_ONLY et limites conservées. Empreintes code/preuves recontrôlées inchangées ; accord data/phase4/s3/human-approval.json et snapshot approuvé conservé. T05 clôturée,5/5 tâches S3 ; aucun test/modèle relancé pour cet accord. S4 autorisé : consolidation intégrée, pannes/reprise, révocation/injections et dossier de livraison. Deux décisions distinctes après preuves : clôture S4 puis livraison Phase4. Phase4 NON LIVRÉE ; aucune ouverture Phase5 ni approbation d'un ticket réel.

## P4-S3 testé et démontré — CHG-0174 — 2026-11-16

**S1/S2 VALIDÉS CHG-0169/0172. S3 :18 nouveaux tests, régression finale394PASS**, zéro échec/erreur/skip. Parcours maintenance explicite raccordé au graphe et au vrai MCP : recherche globale, historique/tickets séparés des preuves, brouillon si demandé, pause, édition puis clic exact et création idempotente. Démonstration réelle modèles/magasins/Streamlit PASS : réponse Searchline citée, un ticket FICTIF créé par gestes AppTest TEST_ONLY, reprise depuis nouveau processus sans nouvel effet. Dernier changement limité à l'affichage des demandes arrêtées avant lecture :394tests et refus UI réel final0modèle/0MCP PASS ; nominal neuronal conservé sur sa révision précédente, pas réexécuté après ce changement d'affichage. Aucun accord humain d'un ticket réel prétendu. [Guide S3](scripts/phase4/S3_README.md), preuves data/phase4/s3/review.json. Base UI locale fictive prête, aucun ticket nouvellement créé dans cette base utilisateur. T01–T04 achevées ; T05 attend validation humaine. **S4 NON OUVERT, Phase4 NON LIVRÉE.** Code applicatif modifié : OUI ; modèles/poids/sources/index et backend stockage inchangés, aucune nouvelle dépendance.

## Validation P4-S2 et ouverture P4-S3 — CHG-0172 — 2026-11-16

OWNER INSTRUCTION / MANDATORY : « go ahead », réponse à « Valider P4-S2 ? », suivie de « continue ». S2 VALIDÉ dans la portée CHG-0171 :376tests, démonstration MCP réelle avec gestes TEST_ONLY/ticket fictif, limites conservées. Empreintes code/preuves recontrôlées inchangées, accord data/phase4/s2/human-approval.json et snapshot approuvé séparé. T05 clôturée,5/5 tâches S2 ; aucun test/modèle relancé pour cet accord. P4-S3 autorisé : parcours maintenance, MCP réel, prévisualisation/édition/geste humain/création via UI ; tests et démonstration puis validation humaine avant S4. S4 NON OUVERT, Phase4 NON LIVRÉE. Aucun ticket approuvé par cet accord de sprint.

## P4-S2 testé et démontré — CHG-0171 — 2026-11-15

**S1 VALIDÉ CHG-0169, 5/5 tâches. S2 : 30 nouveaux tests, 53 ciblés avec S1, régression consolidée376PASS**, zéro échec/erreur/skip. Trois outils MCP exacts en mode création opt-in ; approbation interne de confiance liée au contenu/utilisateur/révision/droits, jeton opaque et idempotence transactionnelle. Démonstration réelle stdio : deux processus concurrents créent un seul ticket FICTIF TEST_ONLY, reconnexion retrouve le même ; altération/édition-retour/révocation-restauration refusées. Gestes d'approbation simulés, aucun accord humain d'un ticket réel déduit ; UI/graphe maintenance restent S3. Durée locale candidate300s, pas prescription PDF. [Guide S2](scripts/phase4/S2_README.md), preuves data/phase4/s2/review.json. T01–T04 achevées ; T05 validation humaine EN ATTENTE. **S3/S4 NON OUVERTS, Phase4 NON LIVRÉE.** Code applicatif modifié : OUI, module maintenance isolé ; socle documentaire/modèles/sources/index inchangés, aucune nouvelle dépendance.

## Validation P4-S1 et ouverture P4-S2 — CHG-0169 — 2026-11-15

OWNER INSTRUCTION / MANDATORY : « ok », réponse à « Valider P4-S1 ? ». S1 VALIDÉ dans la portée CHG-0168 (346 tests dont 23 S1, démonstration réelle, limites conservées). Empreintes du code et des preuves recontrôlées identiques ; accord data/phase4/s1/human-approval.json, snapshot approuvé conservé. T05 clôturée, 5/5 tâches S1. Aucun test/modèle relancé pour cet accord. Selon l'autorisation séquentielle CHG-0167, S2 autorisé : approbation serveur, création/idempotence ; tests/démonstration puis accord humain avant S3. S3/S4 NON OUVERTS, Phase4 NON LIVRÉE. Aucun ticket approuvé par cet accord de sprint.

## P4-S1 testé et démontré — CHG-0168 — 2026-11-15

**P4-S1 : 23 tests dédiés PASS ; régression consolidée 346 PASS, zéro échec/erreur/skip.** Démonstration réelle client/serveur MCP stdio PASS : catalogue exact de deux lectures, historique/tickets fictifs, vide, refus, révocation à chaud, panne et création refusée. Identité de lancement locale de confiance ; pas d'authentification HTTP ni de création/jeton livré. 131/132 empreintes du socle Phase3 inchangées, seule pyproject.toml ajoute la dépendance MCP ; dix preuves antérieures intactes. Premier échec de lancement du processus conservé puis corrigé ; sept dépendances ajoutées, aucune remplacée. [Guide autonome](scripts/phase4/S1_README.md), preuves data/phase4/s1/review.json. T01–T04 achevées ; T05 attend validation humaine. **S2–S4 NON OUVERTS ; phase4 NON LIVRÉE.** Code applicatif modifié : OUI, nouveau module MCP isolé ; aucun modèle/source/index ni parcours UI existant modifié.

## Ouverture P4-S1 — CHG-0167 — 2026-11-15

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire autorise Phase4 sprint par sprint, sans démarrer le suivant avant tests et validation humaine du courant. Phase3 livrée CHG-0166. **P4-S1 seul autorisé** : vrai serveur/client MCP et lectures historique/tickets ouverts ; décisions locales stdio/SDK2.3.0/SQLite démo dans scripts/phase4/S1_DESIGN.md et ADR-026. S2 création/approbation/idempotence, S3 graphe/UI et S4 consolidation restent NON OUVERTS. La consultation documentaire reste indépendante. Aucun accord de clôture S1 ni livraison Phase4 déduit.

## Livraison humaine Phase 3 — CHG-0166 — 2026-11-15

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « phase 3 validé ». **Phase 3 VALIDÉE / LIVRÉE dans le périmètre documenté et testé**, S1–S4 et compléments documentaires/recherche globale, LangSmith et simplification UI, avec les limites publiées. L’accord de phase couvre la revue du complément P3-C1 présentée comme encore attendue ; T05 de P3-S4 intégralement clôturée, 5/5 tâches. Les tests historiques portent sur leurs révisions ; les 31 tests ciblés CHG-0164 ne constituent pas une nouvelle régression complète ni une nouvelle inférence réelle. Aucun résultat qualité/p95/corpus final/IAM HTTP ou qualification globale LangSmith supplémentaire déduit. Historique/équipements/gestes maintenance Phase 3 restent TEST_ONLY ; aucun ticket ni jeton MCP créé.

Décision liée aux empreintes des preuves existantes et à un instantané du code courant : `data/phase3/phase3-delivery-approval.json`. Historiques FAILED/PENDING et accords précédents intacts ; aucune égalité de toutes les révisions historiques affirmée. **Phase 4 admissible pour cadrage/revue des décisions ; implémentation non démarrée par cet accord.** Intention de serveur MCP conservée CHG-0165. Les anciennes mentions d’attente de livraison Phase 3 sont historiques. Code applicatif modifié : NON ; tests/modèles relancés : NON ; staging/commit/push : NON.

**Clarification propriétaire Phase3 — CHG-0162 :** zéro présélection de PDF ; recherche dans tous les index actifs autorisés pour chaque question/listage ; descriptions extractives disponibles sans filtrage exclusif. Complément de CHG-0160/0161, pas de nouvelle phase ni validation humaine déduite. [Portée actuelle](scripts/phase3/ISSUE_LISTS_README.md).

**Complément Phase3 — CHG-0160 :** propriétaire autorise correction du diagnostic CHG-0159, choix documentaire automatique et listes citées. Parcours structuré local de listes et contexte factuel habituel corrigés ; [portée et preuves](scripts/phase3/ISSUE_LISTS_README.md). Pas de nouvelle phase/sprint ni livraison humaine déduite ; validations historiques conservées.

**P3-LS — bilan courant CHG-0157, 2026-11-15 :** essai nominal réel depuis formulaire Streamlit/AppTest jusqu'à réponse sourcée, rendu/reprise et relecture de 13spans LangSmith EU PASS. 4appels modèle/0MCP ; relecture finale sans nouvelle inférence. [Preuves/limites](scripts/phase3/LANGSMITH_README.md). Ce seul scénario ne clôt pas la qualification multi-scénarios, les campagnes qualité/performance ni la livraison humaine Phase3. Les anciennes attentes SaaS ci-dessous sont historiques.

## P3-LS — état de réalisation CHG-0148

Implémentation autorisée « vas implemente langsmith ». Pile résolue et verrouillée, modes et redaction, instrumentation, évaluateurs offline et tests locaux disponibles. [Bilan et limites](scripts/phase3/LANGSMITH_README.md). Restent : validation SaaS sur compte autorisé, corpus/qrels revus humainement et campagne qualité/GPU/surcoût, réglage rétention/quotas d'exploitation ; FastAPI/MCP ultérieurs. Ne pas cocher globalement la DoD de qualification du plan sur la seule base de fixtures. Phase3 non livrée humainement par cette intervention. Le cadrage CHG-0147 suivant reste historique.

## Complément P3-LS — LangSmith (planifié, CHG-0147)

La numérotation reste celle du professeur : **Phase 2 — Améliorer la recherche ; Phase 3 — Ajouter l'orchestration agentique**. La demande LangSmith rejoint Phase 3 comme observabilité/évaluation du retrieval déjà raccordé. S1–S4 ne sont pas renumérotés ni rouverts ; P3-C1 est testé/démontré, livraison humaine Phase 3 en attente.

Lots du complément : L0 compatibilité → L1 sécurité/modes → L2 spans extraction/retrieval → L3 corrélation graphe/reprise → L4 datasets/métriques/baseline → L5 résilience/rollback → L6 dossier de livraison. Prérequis et critères vérifiables : [plan P3-LS](scripts/phase3/LANGSMITH_PLAN.md#10-lots-de-mise-en-œuvre-et-preuves-attendues). Tous restent **à implémenter/tester** ; cette édition autorisée porte uniquement sur les Markdown. Les raccordements ultérieurs FastAPI/MCP et l'adaptation du reranker restent dans leurs périmètres respectifs.

## 1. Autorité et lecture

**Organisation locale : OWNER INSTRUCTION / MANDATORY — 2026-11-02.** Le découpage du professeur est adopté sur instruction explicite du propriétaire. Il remplace les 20 étapes documentaires et 25 sprints comme ordre opérationnel. Le PDF officiel reste la source primaire des exigences ; ses sections ne sont pas des numéros de phases.

Le point de départ « État actuel » précède les phases 1–7. Le planning de six semaines du PDF §12 P.8–9 reste FROM PDF / INDICATIVE ; aucune équivalence automatique « une phase = une semaine ». Chaque revue hebdomadaire présente le jalon convenu et ses preuves.

Les technologies candidates gardent leur qualification PDF ; les sélections locales restent justifiées par les ADR et benchmarks. La roadmap visuelle ne transforme pas ses exemples (notamment clients Telegram/Discord) en exigences approuvées. Les extensions non arbitrées restent PROPOSED / OPTIONAL — hors livraison engagée.

## 2. État actuel — MAINTiDOC Honeywell

**Cadrage propriétaire CHG-0079 — 2026-11-03 / OWNER INSTRUCTION / MANDATORY.** « État actuel » décrit les capacités réelles de MAINTiDOC ; la colonne du professeur et le prototype SAN restent historiques. Le découpage des sept phases est conservé.

- Corpus testé : vrai Honeywell 76 pages et vues de contrôle traçables. Extraction PyMuPDF, OCR docTR et provenance ; aucun corpus final à deux familles certifié.
- Modules disponibles : ingestion, métadonnées/droits PostgreSQL, objets MinIO, index texte/visuel Qdrant séparés et reprise isolée. Démonstration : 1457 points texte/184 visuels ; guides et scripts partagés `scripts/phase1/`.
- Phase1 : S1–S4 validés, 77 scénarios effectifs CHG-0076, accord S4 CHG-0077, et livraison globale phase 1 validée par le propriétaire CHG-0090 (« phase 1 terminé ») ; T06 S4 intégrale (6/6 tâches achevées). Phase 2 désormais OUVERTE.
- Modèles/configurations du projet : docTR, BGE-M3, CLIP, BGE-reranker-v2-m3 ; VLM retenu Qwen3.5-4B Q8_0 via Ollama (ADR-020), ordonnancement GPU par phases C=1 (ADR-021), RTX 3070 Laptop 8 Go VRAM/32 Go RAM. Les sélections exactes restent locales, pas des obligations PDF.
- Banc IA Honeywell distinct : revalidation corrective CHG-0054 CLOSED, 10/10 cas ; p95 chaud observé 13,04 s sur cette suite compacte. Échec initial CHG-0052 conservé. Pas de livraison de l’application complète ni de connexion démontrée de ce banc aux nouveaux magasins de phase1.
- Interface actuelle : page Streamlit locale unique ingestion/indexation (CHG-0086), avec raccordement RAG/VLM local explicitement demandé CHG-0091 (question, recherche texte/visuelle, photo, citations et contrôles ; démonstration partielle, pas livraison de phase), sélection et traitement explicite des manuels via services existants dans un espace local dédié ; Searchline110pages réellement ingéré/indexé, ancien export Honeywell76 daté conservé séparément. Profil propriétaire de démonstration, sans validation de phase ou du corpus final ; guides/scripts conservés. Interface web MAINTiDOC finale non livrée. Ancien notebook/Streamlit SAN préservé dans `../lab2/MaintiDoc_SAN/`, sans import ; ses défauts audités CHG-0078 ne définissent pas l’état du projet actuel et sa réparation n’est pas un prérequis ajouté.
- Socle documentaire des exigences approuvé par le propriétaire (CHG-0215). Les extensions de Phase 7 suivent leur propre décision de cadrage dans l’[issue #6](https://github.com/itsghali/MAINTiDOC/issues/6).

Synthèse partagée autonome ci-dessus ; détails et historique privés disponibles localement : `docs/etat_actuel.md` et `docs/etat_actuel_verification_20261103.md`. Code applicatif modifié par ce recadrage : NON.

## 3. Phases et avancement

Les dossiers `docs/` ci-dessous sont privés, disponibles seulement dans le workspace local. Ce plan partagé expose les travaux et critères sans dépendre de leur présence dans un clone.

| Phase | Intitulé du professeur | Dossier local sous docs/ | Statut de livraison |
|---|---|---|---|
| **1** | Industrialiser le stockage vectoriel | `01_vector_storage/` | VALIDÉE / LIVRÉE (P1-S1 à P1-S4 validés, accord CHG-0090, 6/6 tâches T06) |
| **2** | Améliorer la recherche | `02_retrieval/` | VALIDÉE / LIVRÉE CHG-0110 dans le périmètre testé ; S1–S4 validés ; réserves conservées ; plafond60s retiré localement |
| **3** | Ajouter l’orchestration agentique | `03_agentic_orchestration/` | VALIDÉE / LIVRÉE CHG-0166 ; S1–S4 et compléments dans leurs portées documentées ; limites conservées |
| **4** | Connecter MCP | `04_mcp/` | VALIDÉE / LIVRÉE CHG-0184, S1–S4 et compléments CHG-0181/0183 dans leurs portées publiées |
| **5** | Sécurité et gouvernance | `05_security_governance/` | S1–S4 livrés CHG-0199 ; extension : S5 VALIDÉ CHG-0336, S6 VALIDÉ CHG-0339, S7 en pause CHG-0341 puis VALIDÉ CHG-0347 ; livraison étendue Phase 5 NON DÉCIDÉE |
| **6** | Évaluation et fine-tuning ciblé | `06_evaluation_finetuning/` | VALIDÉE / LIVRÉE CHG-0330 ; P6-S1..S4 clôturés (CHG-0214/0230/0240/0329) ; reranker original retenu ; limites publiées conservées |
| **7** | Déploiement et produit final | `07_deployment_product/` | OUVERTE CHG-0342 ; P7-S1 VALIDÉ CHG-0345 ; P7-S2 OUVERT (CHG-0347), non clôturé — R9 VALIDÉ CHG-0393, reranker CUDA conservé CHG-0396, R8 NOT QUALIFIED CHG-0389 ; P7-S3+ NON OUVERTS ; NON LIVRÉE |

## 4. Cycle de travail et validation

Pour chaque phase : **documents nécessaires → décisions et revue humaine → développement par sprints → tests → démonstration → bilan et validation humaine de livraison**.

- Les exigences et décisions nécessaires au périmètre livré doivent être revues avant son implémentation. Leur approbation n’est pas déduite de la présence d’un Markdown.
- Les validations de livraison suivent l’ordre 1→7. Une préparation documentaire ou un benchmark anticipé ne clôture pas une phase ultérieure.
- Les contrôles d’accès, la confidentialité, la provenance, l’abstention et les tests s’appliquent dès le premier incrément. La phase 5 consolide et audite la sécurité.
- Les sprints sont des incréments internes à une phase, identifiés `P1-S1`, `P1-S2`, etc. La phase 1 est découpée en quatre sprints (ci-dessous) ; leur durée et le découpage des autres phases restent TBD. Les anciens 25 sprints ne sont plus une seconde roadmap.
- **Instruction propriétaire du 2026-11-03 / MANDATORY :** aucun passage au sprint suivant avant tests réussis, démonstration et validation humaine explicite du sprint courant ; tout échec reste à corriger dans ce sprint. Les régressions des incréments précédents doivent rester réussies. Une approbation ne se déduit pas d’un statut PASS.
- Pour chaque sprint : périmètre, exigences parentes, documents, décisions ouvertes, résultat attendu, preuves de test, statut et validation humaine. Les critères ci-dessous sont une proposition opérationnelle locale DERIVED / PROPOSED — TARGET, non une nouvelle norme PDF.
- Aucun pilotage physique, aucune intervention autonome ; VLM inchangé ; création de ticket MCP après approbation explicite du contenu exact seulement.

## 5. Périmètre et critères des phases

### Phase 1 — Industrialiser le stockage vectoriel

**Rattachement PDF :** §3 P.2–3 ; §4.1 P.3.

Ingestion PDF native/scannée, extraction texte/tableaux/figures, OCR local, métadonnées et provenance, index textuel et visuel distincts, persistance et mise à jour.

Critères locaux proposés pour la revue :

- PDF numérique et scanné traités ; sources originales conservées.
- Éléments reliés à document_id, version, page, element_id, equipment_type et authorized_groups.
- Index texte/visuel persistants et récupérables après redémarrage.
- Réingestion et mise à jour vérifiées, sans doublons incontrôlés ; erreurs explicites.

#### Sprints internes de phase 1 — découpage du 2026-11-03

Organisation détaillée PROPOSED / OPTIONAL / CANDIDATE, critères DERIVED / TARGET des exigences ci-dessus ; règle séquentielle OWNER INSTRUCTION / MANDATORY. Les deux incréments S1/S2 proposés initialement sont précisés et complétés par S3/S4 ; aucune tâche déjà validée n’est renumérotée.

| Sprint | Tâches prévues | Résultat / première clôture des tests | État |
|---|---|---|---|
| P1-S1 — Ingestion et provenance | 8 : revue, fixtures autorisées, environnement, schéma, originaux/accès, extraction native, OCR, tests/revue | Éléments natifs/scannés/mixtes traçables, originaux persistés ; T01/T02/T13 et portions T03/T08/T12 | VALIDÉ par accord de passage CHG-0061 |
| P1-S2 — Index et mises à jour | 7 : revue, collections, embeddings, activation/lecture filtrée, réingestion, redémarrage, tests/revue | Index texte/visuel persistants, mise à jour nominale ; T03/T04/T05/T06/T08/T12 complets | VALIDÉ ; 20 PASS, accord CHG-0064 |
| P1-S3 — Incidents et révocation | 6 : revue, reprise, révocation, concurrence, retour arrière, tests/revue | Cohérence sous panne, droits actuels et absence de doublons ; T07/T09/T11/T14 | VALIDÉ — 6/6 tâches, accord propriétaire CHG-0068 |
| P1-S4 — Reprise et livraison | 6 : revue, sauvegarde, restauration/reconstruction, régression, démonstration, bilan/accords | T10 et régression T01–T14 complète ; validation sprint puis livraison phase 1 | VALIDÉ HUMAINEMENT — CHG-0077 ; livraison phase 1 VALIDÉE — CHG-0090 (6/6 tâches achevées) |

Le terme « mixtes » couvre les PDF combinant pages natives et scannées. Les contrôles d’accès/provenance commencent en S1 ; les tests vectoriels en S2, incidents/changements de droits en S3. S4 réexécute l’ensemble. Le découpage initial n’ouvrait aucun sprint. Depuis la demande « sprints 1 tested et validated », P1-S1 a été réalisé : 29 tests PASS et démonstration, accord humain de clôture en attente ; S2–S4 restent non ouverts. Les 27 tâches détaillées, dépendances, oracles et registre d’accords sont dans le fichier privé `docs/01_vector_storage/sprints.md`, disponible localement seulement.

Chaque sprint : prérequis et revue → tâches → tests et régression → démonstration/bilan → accord humain enregistré → ouverture du suivant. P1-S4 validé ne remplace pas l’accord de livraison phase 1 ; aucun démarrage de phase 2 automatique. Durées/dates intermédiaires à convenir, pas de promesse pour le 5 novembre.

### Phase 2 — Améliorer la recherche

**Rattachement PDF :** §4.2 P.4 ; §5 P.4 ; §8 P.5–6.

Recherche hybride texte/image, fusion, reranker pré-entraîné, exploitation des tableaux/OCR, paquet de preuves, VLM inchangé et vérification des citations.

Critères locaux proposés pour la revue :

- Accès filtrés avant restitution des preuves.
- Recherche textuelle et visuelle démontrée ; limites de fusion documentées.
- Reranking et citations vérifiés sur des cas connus, sans référence inventée.
- Sources insuffisantes ou contradictoires traitées explicitement.

### Phase 3 — Ajouter l’orchestration agentique

**Rattachement PDF :** §6 P.4–5 ; §7 P.5 ; §8 P.5–6.

LangChain et LangGraph : état, transitions, boucles contrôlées, clarification, stratégie outillée, prompts versionnés et sorties structurées.

Critères locaux proposés pour la revue :

- États, transitions et sorties vérifiables.
- Budgets et arrêts contrôlés ; clarification/abstention testées.
- Contrats d’outils préparés ; connexion MCP réalisée en phase 4.

### Phase 4 — Connecter MCP

**Rattachement PDF :** §6 P.4–5 ; §9 P.6–7.

Service de maintenance de démonstration : historique, tickets ouverts, préparation et création de ticket avec approbation humaine exacte.

**Instruction propriétaire — 2026-11-15 :** prévoir en Phase 4 un serveur MCP de démonstration réellement accessible au client MAINTiDOC, exposant les trois outils ci-dessous. La conception du transport, de l’identité et des mécanismes reste à revoir ; cette intention ne valide ni n’ouvre l’implémentation. **OWNER INSTRUCTION / TARGET**, reliée au PDF §6 p4–5 (FR-020–026).

Critères locaux proposés pour la revue :

- get_equipment_history(equipment_id) et get_open_tickets(equipment_id) contrôlés côté serveur.
- create_ticket(equipment_id, title, description, approval_token) après prévisualisation et approbation.
- Approbation liée à utilisateur/contenu ; modification imposant revalidation.
- Idempotence, refus d’accès et absence de création non approuvée vérifiés.

### Phase 5 — Sécurité et gouvernance

**Rattachement PDF :** §9 P.6–7 ; §6 P.4–5.

Authentification, autorisation/RBAC, accès documentaire, secrets, injections, journalisation minimale et budgets. Consolidation des contrôles appliqués dès les premières phases.

**Frontière avec la Phase 7 — CHG-0190 :** l’interface P5-S2 est une démonstration authentifiée nécessaire pour éprouver les contrôles de sécurité. Le frontend final React/TypeScript/Vite/Tauri 2 et son packaging web/desktop/mobile restent en Phase 7. Analyse préparatoire des contraintes de canaux possible ici ; aucun développement Telegram/voix/avatar ajouté au sprint S2 par cette clarification.

Critères locaux proposés pour la revue :

- Contrôles d’accès documentaire et outils vérifiés.
- Tests d’injection et de séparation des groupes exécutés.
- Secrets et données personnelles protégés ; journaux minimaux.
- Aucun pilotage physique ni intervention autonome.

#### Extension Phase 5 — sprints supplémentaires (Backlog)

**Statut courant — CHG-0397 (synthèse) :** P5-S5 VALIDÉ (CHG-0336), P5-S6 VALIDÉ (CHG-0339), P5-S7 VALIDÉ (CHG-0347, après pause CHG-0341 et reprise CHG-0346). Livraison étendue Phase 5 NON DÉCIDÉE. Le libellé « Backlog » et la séquence ci-dessous sont historiques.

| Sprint | Périmètre | Issue |
|---|---|---|
| P5-S5 | Vie privée, RGPD/loi 09-08/CNDP, droits, rétention, incidents, données média | [#28](https://github.com/itsghali/MAINTiDOC/issues/28) |
| P5-S6 | STRIDE, OWASP Web/LLM/Agentic, scans et durcissement applicatif/infrastructure | [#29](https://github.com/itsghali/MAINTiDOC/issues/29) |
| P5-S7 | Régression, preuves, risques résiduels, livraison étendue et garde Phase 7 | [#30](https://github.com/itsghali/MAINTiDOC/issues/30) |

Séquence proposée pour préserver le sprint actif : clôture P6-S4 → ouverture autorisée P5-S5 → S6 → S7 → livraison étendue Phase 5 et requalification P6 ciblée → cadrage Phase 7. Aucun changement des modèles/datasets ou preuve historique.

### Phase 6 — Évaluation et fine-tuning ciblé

**Rattachement PDF :** §5 P.4 ; §10 P.7–8.

**État courant — CHG-0330.** Phase 6 VALIDÉE / LIVRÉE ; P6-S1 (CHG-0214), P6-S2 (CHG-0230), P6-S3 (CHG-0240) et P6-S4 (CHG-0329) clôturés ; reranker original retenu ; limites publiées conservées.

**État historique — CHG-0214.** P6-S1 est validé et clôturé par le propriétaire après les 611 réussites de la régression locale CHG-0213. P6-S2 est autorisé et en cours. La [revue de faisabilité CHG-0207](scripts/phase6/S1_REVIEW.md) couvre trois familles constructeur candidates, trois triplets pilotes et le protocole. Les droits et le volume de triplets restent à établir dans le [plan de travail P6-S2](scripts/phase6/S2_WORKING_PLAN.md).

### Synchronisation GitHub Project — pilote en lecture seule (2026-11-27)

Le mapping vérifié est limité à Project #5 : P6-S1 → issue #2, item `PVTI_lAHOCDUQ8M4BtYu_zhMO-gw` ; P6-S2 → issue #3, item `PVTI_lAHOCDUQ8M4BtYu_zhMO-7w`. Les deux issues sont ouvertes et leurs identifiants stables correspondent aux plans locaux. Le champ Status et ses options live ont été vérifiés. P6-S3/#4 et P6-S4/#5 restent **Backlog** et hors du pilote.

Prévisualisation live sans écriture : P6-S1 **Awaiting Validation → Testing** (CHG-0209 : 610/611 réussites, échec au prérequis local `D:/models/vlm_ollama`) ; P6-S2 **Blocked → Blocked** (aucune autorisation de progression). Le premier état GitHub est donc en désaccord avec l’état technique local. Aucun statut ni issue n’a été modifié. Détails et mapping : `scripts/project_sync/mapping.json`, `scripts/project_sync/reconcile.py`.

**Mise à jour CHG-0212.** Le Project #5 reflète le verdict courant. P6-S1/#2 est **Testing** et P6-S2/#3 reste **Blocked**. La CI `MAINTiDOC Reference Regression` exécute les 31 fichiers de référence et exige 611 réussites. Le run hébergé sur `main` a terminé avec 557 réussites, 12 échecs et 42 erreurs dus aux manuels, catalogues et exports locaux absents. La prévisualisation automatique a confirmé les deux statuts. La promotion vers **Awaiting Validation** dépend d’un run de référence réussi sur la révision `main` exacte. Les preuves brutes restent locales et le synchroniseur utilise le snapshot historique minimisé `scripts/project_sync/state.json`. L’écriture automatique reste désactivée. [CI de référence](https://github.com/itsghali/MAINTiDOC/actions/runs/46013979411) · [Prévisualisation](https://github.com/itsghali/MAINTiDOC/actions/runs/46014595790)

**Mise à jour CHG-0213.** Le propriétaire a exécuté la suite de référence sur son poste. Le rapport XML confirme **611 réussites sur 611**, avec les mêmes cas que CHG-0209. La preuve locale est prête pour la revue de clôture. Sur GitHub, la CI hébergée reste en échec et le dernier statut vérifié de P6-S1 est **Testing**. P6-S2 reste **Blocked** en attente d’autorisation de progression.

**Mise à jour CHG-0214.** Le propriétaire a validé la clôture de P6-S1 et autorisé P6-S2. [#2](https://github.com/itsghali/MAINTiDOC/issues/2) est clôturée et [#3](https://github.com/itsghali/MAINTiDOC/issues/3) est ouverte avec le démarrage documenté. Le passage de #3 à **In Progress** sur le Project reste à vérifier. Les droits d’usage et la couverture du jeu final sont les prérequis des baselines expérimentales.

**Mise à jour CHG-0229.** P6-S2 a réalisé le jeu local de 800 triplets répartis par famille et la comparaison des six baselines sur 224 questions. Les résultats CUDA et le périmètre de mesure sont vérifiés. La [revue propriétaire](scripts/phase6/S2_WORKING_PLAN.md#résultat-cuda-vérifié-et-revue-propriétaire---chg-0229) est en attente. L'autorisation d'entraînement reste à établir avant l'adaptation.

**Mise à jour CHG-0230.** P6-S2 est validé et clôturé sur le périmètre du jeu v2 et des baselines locales. L'[accord propriétaire](data/phase6/s2/closure-approval.json) est lié aux deux empreintes de preuve. P6-S3 reste à ouvrir sur accord explicite. L'autorisation d'entraînement reste à établir.

**Mise à jour CHG-0231.** Le Project #5 a été relu sur GitHub après réauthentification. #2 et #3 sont **Done** et clôturés. #4 et #5 sont **Backlog** et ouverts. Le rapprochement local corrigé reconnaît les deux accords et confirme l'état du tableau. La correction du rapprochement est disponible en [PR brouillon #27](https://github.com/itsghali/MAINTiDOC/pull/27).

**Mise à jour CHG-0232.** P6-S3 est ouvert pour la préparation technique sur [accord du propriétaire](data/phase6/s3/opening-approval.json). L'adaptation attend la confirmation d'usage pour l'entraînement du manuel Honeywell 5400/7600/RU6500. Le [cadrage Phase 6](scripts/phase6/SCOPING_REVIEW.md#p6-s3--préparation-et-conditions-dexécution) précise la comparaison appariée. P6-S4 reste en backlog.

**Mise à jour CHG-0235.** Le propriétaire autorise explicitement l'utilisation du PDF Honeywell 5400/7600/RU6500 pour l'entraînement du reranker en P6-S3. L'autorisation est liée dans [training-authorization.json](data/phase6/s3/training-authorization.json) et la porte d'ouverture passe à confirmé. Cette autorisation ne transforme pas P6-S3 en un sprint clôturé et ne lance aucun entraînement automatique.

**Mise à jour CHG-0236 — REVIEW P6-S3.** L'adaptation head-only a terminé sur les 200 triplets Honeywell uniquement. Trois époques ont été mesurées sur RTX 3070 8 Gio avec FP32, AdamW, lr `2e-5`, batch effectif 8, longueur 512, clipping `1.0` et perte pairwise softplus. Searchline a été utilisé exclusivement pour choisir l'époque 3. Series 3000 n'a été lu qu'après ce choix pour une évaluation indépendante unique. Searchline: R@5 0,9796, nDCG@5 0,9608, MRR 0,9558. Series 3000: 0,3099, 0,1937, 0,1777. Baseline gelé et adapté sont à égalité. Les preuves sont dans [evaluation.json](data/phase6/s3/evaluation-20261203T170924Z/evaluation.json) et [training summary](data/phase6/s3/p6-s3-train-20261203T170036Z/summary.json). P6-S3 reste à revue humaine; aucune clôture P6-S3 ni ouverture P6-S4.

**Mise à jour CHG-0237 — P6-S3 In Progress.** Le propriétaire demande une itération corrective après le résultat head-only. [Audit des candidats et du corpus](data/phase6/s3/corrective-audit-20261203T201045718317Z.json). Le plafond de Recall@5 de l'union des candidats Series 3000 est de 36/71. L'évaluation head-only en récupère 22/71 dans son top 5. L'audit trouve 55 questions pour 200 triplets et onze autres paires de catalogue admissibles à la règle structurelle existante. Porter l'entraînement à 800–1 500 paires diversifiées reste à démontrer par des annotations supplémentaires vérifiées. Le volume de 800 triplets du cahier des charges porte sur le jeu réparti entre les trois partitions.

- **LEARN** — Vérifier le checkpoint historique et les rangs par requête sur Searchline. Les archives agrégées, la baisse de la perte et le rappel des candidats ne permettent pas encore d'attribuer l'égalité des métriques à une cause unique.
- **BUILD** — Miner les négatifs parmi les passages déjà jugés du manuel Honeywell autorisé. Essayer LoRA sur les projections `query` et `value` des deux derniers blocs de l'encodeur avec la tête entièrement entraînable. Contrôler l'architecture effectivement chargée, sauvegarder uniquement les tenseurs d'adaptation, vérifier la recharge et la journaliser. Le lanceur utilise le runtime du projet et consigne les essais dans des répertoires horodatés.
- **TEST** — Lancer `scripts\phase6\Run-P6-S3-Train.cmd --mode sweep` depuis le poste qui voit `D:\models`. Ce lanceur commence par un test de surapprentissage sur huit questions Honeywell puis compare deux configurations LoRA. La sélection utilise Searchline et l'ordre nDCG@5, Recall@5, MRR@10. Passer le `summary.json` choisi à `scripts\phase6\Run-P6-S3-Evaluate.cmd --training-summary <summary.json>` pour comparer les scores et rangs. Sans résumé, l'évaluation compare d'abord l'original et la tête historique. Utiliser `--historical-test` avec le résumé choisi uniquement pour une comparaison rétrospective sur Series 3000. Cette session a reçu `WinError 5` avant CUDA. L'audit hors GPU et les 31 tests ciblés ont réussi.
- **REVIEW** — Conserver l'original comme modèle de référence pendant les essais. Évaluer à part le gain conditionnel parmi les requêtes avec un passage pertinent dans les candidats. Le corpus visible ne contient aucun nouveau manuel confirmé autorisé et indépendant pour ce benchmark. Series 3000 reste un benchmark historique à partir de cette itération. La revue des résultats CUDA et l'accord humain restent requis pour clôturer P6-S3. P6-S4 reste en backlog.

**Mise à jour CHG-0238 — P6-S3 In Progress.** La [comparaison CUDA de la tête](data/phase6/s3/corrective-comparison-20261203T201925516139Z.json) vérifie sa recharge et montre des modifications de classement sur 9 des 98 requêtes Searchline, dont 4 dans le top 5. Le rang des passages pertinents reste identique. Le sanity Honeywell et les deux essais LoRA ont terminé. Les deux essais et le reranker original obtiennent Recall@5 `0,9796`, nDCG@5 `0,9608` et MRR@10 `0,9558` sur Searchline. Le [sweep](data/phase6/s3/corrective-lora-20261203T202738544743Z/sweep.json) sélectionne le rang LoRA 4 à l'époque 1 selon l'ordre prévu en cas d'égalité. L'évaluation appariée du checkpoint rechargé reste à exécuter avec `scripts\phase6\Run-P6-S3-Evaluate.cmd --training-summary data\phase6\s3\corrective-lora-20261203T202738544743Z\summary.json`. Le reranker original reste le modèle de référence.

**Mise à jour CHG-0239 — REVIEW P6-S3.** La [comparaison CUDA appariée sur Searchline](data/phase6/s3/corrective-comparison-20261203T203425016970Z.json) confirme le rechargement du LoRA rang 4, époque 1, et reproduit les métriques sur les 98 pools figés. Les trois rerankers obtiennent Recall@5 `0,9796`, nDCG@5 `0,9608` et MRR@10 `0,9558`. Le LoRA change 7 classements et 2 séquences top 5, avec le même rang pour tous les passages pertinents. Le p95 de scoring de ce run est de `215,9 ms` pour LoRA et `176,0 ms` pour l'original. La revue recommande de conserver le reranker original. La comparaison LoRA porte sur Searchline, le jeu de sélection. Une généralisation indépendante reste à établir. P6-S3 reste **In Progress** en attente de la validation du propriétaire. P6-S4 reste en backlog.

**Mise à jour CHG-0240 — P6-S3 VALIDÉ ET CLÔTURÉ.** Le propriétaire accepte la revue Searchline et confirme le maintien du reranker original `BAAI/bge-reranker-v2-m3`. L'[accord de clôture](data/phase6/s3/closure-approval.json) lie la décision aux empreintes des preuves et conserve la limite de généralisation indépendante. P6-S4 reste en backlog et attend une autorisation explicite.

**Mise à jour CHG-0241 — P6-S4 OUVERT.** Le propriétaire confirme P6-S3 **Done** et autorise le sprint suivant. L'[accord d'ouverture](data/phase6/s4/opening-approval.json) est lié à la clôture précédente. Le [protocole système](scripts/phase6/S4_EVALUATION.md) reprend le PDF §10 p. 7–8 et fixe le pilote sur le reranker original. La livraison de Phase 6 et l'ouverture de Phase 7 attendent leurs approbations respectives.

**Mise à jour CHG-0244 — P6-S4 In Progress.** Les six exécutions du pilote du 8 décembre et la relecture des citations sont documentées dans la [revue système](scripts/phase6/S4_SYSTEM_REVIEW.md). Le 10 décembre, 264 tests ciblés, 18 contrôles HTTP/MCP et quatre refus MCP liés à l’autorisation réussissent. La nouvelle exécution documentaire et le parcours Keycloak sur le runtime courant attendent la restauration du moteur Docker et l’accès à `D:\models`. La qualification sur un lot élargi reste à réaliser.

**Mise à jour CHG-0247 - P6-S4, reprise de l'incrément 01.** La [revue de reprise](scripts/phase6/S4_INCREMENT_01.md#recovery-review--2026-12-10) consigne 6/6 exécutions de référence et 0/10 pour le candidat. Le correctif restaure les API d'inférence de référence et arrête la comparaison au premier échec. Les contrôles CUDA réels attendent l'accès au runtime local et aux trois magasins. Le sprint reste ouvert.

Jeu multi-scénarios, métriques recherche/réponses/citations/sécurité/performance, adaptation exclusive du reranker et publication avant/après.

Critères locaux proposés pour la revue :

- Partitions par document/famille ; données vérifiées.
- Comparaison sans reranker / original / adapté ; résultats publiés même sans gain.
- VLM inchangé ; erreurs et limites analysées.
- Objectifs proposés évalués : citations ≥90 %, p95 <30 s pour demandes simples, accès/HITL contrôlés dans les tests.

### Phase 7 — Déploiement et produit final

**Rattachement PDF :** §11 P.8 ; §13 P.9 ; §14 P.10.

Interface finale, intégration, déploiement reproductible, suivi/observabilité, retour arrière, documentation, limites et soutenance.

**Frontend final explicitement rattaché à cette phase — CHG-0190.** Décision locale déjà retenue, distincte des technologies candidates du PDF : **React + TypeScript + Vite + Tauri 2**. React/TypeScript partagés, construction Vite pour le web, enveloppe Tauri 2 pour desktop et mobile ; adaptations de plateforme isolées. Aucun build ou fonctionnement multiplateforme encore déduit de cette conception.

Périmètre produit à détailler avant implémentation :

- Interface commune : question/photo, fil de conversation, citations et consultation des sources, historique et tickets selon les droits.
- Modes **chat, appel vocal et appel avec avatar** dans la même interface. Telegram est un canal complémentaire (CHG-0189/0190).
- **Appel vidéo interactif en direct obligatoire sur web, desktop et mobile** (CHG-0201, EXT-INT-010, instruction propriétaire locale). L’opérateur montre l’équipement et parle en français. L’agent répond oralement pendant l’appel et affiche les citations vérifiées. Les choix média restent candidats.
- Intégration des contrôles Phase 5 et des composants/limites évalués en Phase 6 ; aucune réimplémentation parallèle du raisonnement documentaire ou des droits côté client.
- Packaging, permissions micro/caméra, identité et reprise par plateforme ; matrice de builds/appareils réellement testés, cas de panne, retour au texte et limites publiées.

**État courant — CHG-0397 (synthèse) :** Phase 7 OUVERTE (CHG-0342) ; P7-S1 VALIDÉ / CLÔTURÉ (CHG-0345) ; P7-S2 OUVERT (CHG-0347), non clôturé ; P7-S3 et suivants NON OUVERTS. Cartographie du travail restant : [plan de complétion Phase 7](scripts/phase7/PHASE7_COMPLETION_PLAN.md), approuvée comme feuille de route (CHG-0399) ; sprints non ouverts par cet accord.

*Historique (avant CHG-0342) :* La Phase 7 reste **NON OUVERTE** : rattachement de planning confirmé, pas autorisation de commencer. Découpage en sprints et périmètres détaillés soumis aux prérequis, tests, démonstrations et validations humaines séquentielles. [Dossier d’intégration et documents concernés](scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md).

**Instruction propriétaire / MANDATORY — CHG-0203.** La Phase 7 commence par une discussion de cadrage avec le propriétaire. L’implémentation exige son accord explicite sur le périmètre convenu. Pour l’appel vidéo, cette discussion couvre notamment l’hébergement local ou externe des médias, la confidentialité, les appareils disponibles et le délai de réponse acceptable.

Critères locaux proposés pour la revue :

- Parcours React/Tauri vérifiés sur les plateformes effectivement disponibles ; web, desktop et mobile distingués des démonstrations locales antérieures.
- Démontrer plusieurs tours avec caméra et voix, réponse orale sourcée, interruption et arrêt de capture. Relever les délais sur les appareils testés. Couvrir aussi les parcours texte, photo et approbation exacte. [Critères d’appel](scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md#8-validation-à-ajouter-sans-résultat-fabriqué).
- Versions et environnement reproductibles ; déploiement et retour arrière vérifiés.
- Surveillance erreurs/latence/GPU et contrôle des secrets.
- Six livrables et sept points officiels de démonstration couverts.
- Limites publiées et matériel réel RTX 3070 Laptop 8 Go / RAM 32 Go documenté.

## 6. Jalon du jeudi 5 novembre 2026

**Échéance demandée par le propriétaire — OWNER INSTRUCTION / TARGET. État : À PRÉPARER / À DÉMONTRER.**

Présenter l’état actuel puis la **phase 1 — Industrialiser le stockage vectoriel**, y compris l’ingestion qui l’alimente.

| Incrément proposé | Préparation | Preuve attendue jeudi | Statut |
|---|---|---|---|
| État actuel | Inventaire du prototype et de ses limites, sans import implicite | Démonstration ou état vérifié, limites clairement présentées | À vérifier |
| P1-S1 | Contrat d’ingestion, schéma de métadonnées, architecture de stockage et revue | PDF natif et scanné → éléments texte/visuels traçables ; originaux conservés | PROPOSED / À réaliser |
| P1-S2 | Après validation S1 : collections et persistance, règles de réingestion/mise à jour et revue | Index texte/visuel, récupération par identifiants, redémarrage, mise à jour sans doublons incontrôlés | PROPOSED / À réaliser |
| P1-S3 | Après validation S2 : pannes, révocation, concurrence et retour arrière | Résultats d’incidents et refus des accès révoqués | PROPOSED / À réaliser ; date non garantie |
| P1-S4 | Après validation S3 : sauvegarde/reprise, régression, démo finale et bilan | T01–T14, restauration/reconstruction et décision humaine de livraison | PROPOSED / À réaliser ; date non garantie |

Ne présenter que les sprints effectivement testés et validés ; le reste est annoncé incomplet. Aucun saut de sprint pour respecter la date. Rassembler les documents, décisions et preuves de tests. Signaler les échecs et le reste à faire. La qualité du moteur de recherche complet est approfondie en phase 2 ; la récupération de vérification des index appartient au jalon 1. Aucune finalisation n’est annoncée avant les essais et la revue humaine.

## 7. Documentation et historique

- `README.md` résume exactement ces phases ; `ARCHITECTURE.md` décrit le système et renvoie ici pour l’ordre de travail.
- Les documents transversaux regroupent exigences, spécifications, cas d’usage, architecture globale, interfaces, diagrammes, tests et planification. Ils alimentent les phases sans créer des portes numérotées supplémentaires.
- Chaque document thématique a une localisation principale ; les phases réutilisent les références par lien, sans dupliquer les exigences ou décisions.
- Correspondance locale complète : `docs/transversal/migration_20261102.md`. Ancien plan : `docs/transversal/history/plan_25_sprints_historique.md`, **HISTORIQUE / NON OPÉRATIONNEL**. L’ancienne image à 20 étapes est archivée au même endroit ; elle ne représente plus l’avancement courant.
- La roadmap du professeur est conservée comme référence visuelle locale sous `docs/transversal/references/roadmap_prof.png`. Les statuts courants se lisent dans ce plan.
- `docs/` reste privé et ignoré par Git. Aucun staging, commit ou push demandé par cette réorganisation. Le journal central reste `CHANGELOG.md` ; les entrées historiques sont append-only.

## Préparation documentaire phase 1 — 2026-11-03

**Dossier préparé pour revue humaine ; implémentation non autorisée par cette préparation, livraison non validée.** Contrats ingestion, métadonnées/ACL, générations et réingestion, persistance/reprise, corpus/gouvernance et plan de tests T01–T14 complétés. Les choix nouveaux restent proposés. Avant implémentation concernée : revue du périmètre et des conventions, confirmation des sources/groupes, versions/volumes et paramètres bornés. Aucun résultat de test P1 acquis. La revue des exigences reste en cours. Le jalon du 5 novembre reste à démontrer.

Dossier détaillé privé : `docs/01_vector_storage/preimplementation_review.md` ; disponible uniquement localement. Le plan partagé conserve les sept phases et les critères publics ; cette note ne crée aucune approbation.

## État de P1-S1 après réalisation/test — 2026-11-03

Ingestion/provenance applicatives réalisées sur demande du propriétaire. PostgreSQL/MinIO réels et persistants, extraction native/OCR CUDA, six métadonnées et accès contrôlés ; 29 tests PASS, démonstration sur trois PDF synthétiques. Identité locale injectée côté service, pas encore authentification HTTP/Keycloak complète ; aucune génération ACTIVE ni Qdrant livré en S1. Sept tâches achevées, T08 attend uniquement l’accord humain de clôture. S2 reste fermé. Bilan privé détaillé : docs/01_vector_storage/s1_execution.md ; guide partagé : scripts/phase1/README.md. Livraison de phase 1 non validée. Les notes de préparation précédentes décrivent l’état avant cette réalisation.

## État courant S2 — 2026-11-03

Accord de passage propriétaire « S2 now » enregistré (CHG-0061) : S1 clôturé dans sa portée présentée, S2 en cours. Essais documentaires S2 et régression S1 uniquement sur le vrai manuel Honeywell de 76 pages ; pas de nouveaux manuels synthétiques. Index persistants séparés texte/visuel avec lecture préfiltrée ; aucune validation de livraison S2, S3 non ouvert, phase 1 non validée. Détail local : docs/01_vector_storage/s2_execution.md ; guide partagé : scripts/phase1/S2_README.md.

## Bilan courant P1-S2 — 2026-11-03

S1 clôturé par accord de passage « S2 now » (CHG-0061). S2 réalisé/testé exclusivement sur le manuel Honeywell réel de 76 pages : 20 tests PASS et démonstration, 1457 points texte/184 visuels, sources intactes, droits/préfiltrage et persistance après redémarrage des trois magasins. Réingestion stable, mises à jour techniques et refus sûrs sous panne vérifiés. Clôture humaine S2 VALIDÉE (CHG-0064) ; S3 NON OUVERT, phase 1 NON VALIDÉE. Pas de RAG/ranking complet, VLM ou MCP livré par cet incrément. Guide partagé : scripts/phase1/S2_README.md ; rapport détaillé privé : docs/01_vector_storage/s2_execution.md, disponible uniquement localement. Les mentions précédentes d’attente S1 ou d’exécution S2 en cours décrivent les états historiques avant ce bilan.

## Clôture P1-S2 — 2026-11-03

Le propriétaire valide explicitement « Valider la clôture de P1-S2 » après présentation du bilan et des preuves. Révision testée recontrôlée : 20 PASS, démonstration Honeywell réelle, 1457 points texte et 184 visuels. P1-S2 VALIDÉ, 7/7 tâches terminées, CHG-0064. Les mentions précédentes d’attente S2 décrivent l’état historique avant cet accord. P1-S3 admissible selon la séquence, mais non démarré par cette clôture ; phase 1 toujours NON VALIDÉE.

## Bilan courant P1-S3 — 2026-11-03

S3 réalisé sur autorisation « go ahead for S3. » (CHG-0065) : **16 tests S3 PASS +20 tests de régression S2 PASS**, zéro échec/erreur/skip ; Honeywell réel 76 pages uniquement, régression native S1 incluse. Deux contrôles complémentaires PASS (verrou GPU entre processus, refus d'écrasement d'un point divergent) ; démonstration révocation/retour arrière/source PASS, 1457 points texte/184 visuels. Révision applicative figée inchangée pendant les suites finales ; résultats dans data/phase1/s3/final-run01/summary.json.

Reprise même run après écritures partielles, blocage durable pendant changement de droits, refus de contexte périmé y compris après retour aux mêmes ACL, verrou documentaire/GPU et retour arrière sous droits actuels vérifiés dans ce périmètre. Les essais de panne stockage réutilisent explicitement une sortie CUDA réelle à octets/paramètres identiques ; la régression S2 exécute ses modèles réels. Pas de nouvelle preuve OCR, corpus final multi-familles ni restauration S4 déduite.

**Code applicatif modifié : OUI. T01–T05 achevées ; T06 attend uniquement l'accord humain de clôture S3. Clôture humaine S3 EN ATTENTE, S4 NON OUVERT ; phase1 NON VALIDÉE.** CHG-0066. Guide partagé : scripts/phase1/S3_README.md ; rapport détaillé privé : docs/01_vector_storage/s3_execution.md (local uniquement). Les états antérieurs décrivent l'historique. Aucun staging/commit/push.


## Clôture P1-S3 — 2026-11-03

Le propriétaire valide explicitement « valider cloture », en réponse à la demande de clôture P1-S3 après présentation du bilan. Accord enregistré CHG-0068 et lié par empreintes aux preuves dans data/phase1/s3/final-run01/human-approval.json. Révision et preuves recontrôlées inchangées : 16 PASS S3 +20 PASS régression S2, deux contrôles complémentaires et démonstration Honeywell PASS. Aucun test relancé ; résultats historiques portant PENDING conservés.

**P1-S3 VALIDÉ, T06 clôturée, 6/6 tâches achevées. P1-S4 admissible, NON DÉMARRÉ ; phase1 NON VALIDÉE.** Les mentions antérieures d'attente S3 sont historiques. Code applicatif modifié dans cette clôture : NON. Staging/commit/push : NON.


## Ouverture P1-S4 — 2026-11-03

Autorisation propriétaire « go ahead S4 », après clôture S3 CHG-0068. S4 EN COURS : sauvegarde indépendante, restauration/reconstruction isolées, régression T01–T14, mesures et démonstration. CHG-0069–0071 ; essai dev01 interrompu conservé, reprise diagnostique réussie, nouvelle validation en cours. Source unique Honeywell réel, vues scan/mixte traçables sans manuel fictif. **Aucune clôture S4 ni livraison phase1 validée ; phase2 non ouverte.** Deux accords humains distincts restent requis après preuves. Guide partagé en préparation : scripts/phase1/S4_README.md ; rapport privé local : docs/01_vector_storage/s4_execution.md.


## Bilan P1-S4 soumis à revue humaine — 2026-11-03

**77 scénarios effectifs validés**, démonstration et deux contrôles auxiliaires PASS : 22 S4 +18 contrats +20 S2 (19 PASS initiaux et le seul scénario de reprise Qdrant corrigé/rejoué PASS) +16 S3 +1 injection de contrôle sur OCR réel. Les JUnit en échec sont conservés ; aucune réussite globale de l'ancienne suite S2 n'est fabriquée. Bilan consolidé : data/phase1/s4/final02/final-summary-complete.json, CHG-0076.

Sauvegarde indépendante métadonnées/objets/snapshots, restauration et reconstruction CUDA réelles vérifiées : mêmes IDs, 1457 points texte/184 visuels, hashes et PDF/page19 identiques. Droits actuels conservés ; ancienne ACL de snapshot, révocation totale, source absente et import incomplet refusés. Garde persistante jusqu'au point de publication final. Révision applicative/configuration inchangée pendant la validation finale ; seuls harnais/tests de disponibilité ont été corrigés et liés par manifestes/AST.

Corpus : seul vrai Honeywell 76 pages et vues de contrôle traçables, aucun nouveau manuel fictif ; pas de certification du corpus final à deux familles. Authentification HTTP complète, RAG/ranking, VLM/MCP et produit final ne sont pas livrés par cet incrément. Mesures observées : RSS Python max échantillonné 3,569 GiB ; GPU total max échantillonné 3372 MiB ; volumes isolés mesurés 1 381 928 960 octets. Ces valeurs ne sont pas des garanties de pics instantanés ni de latence.

**T01–T05 achevées ; T06 attend revue humaine. Clôture S4 EN ATTENTE, puis livraison phase1 EN ATTENTE séparément ; phase2 NON OUVERTE.** Code applicatif modifié : OUI. Aucune approbation déduite des PASS. Guide partagé : scripts/phase1/S4_README.md ; rapport privé local : docs/01_vector_storage/s4_execution.md. Aucun staging/commit/push.

## Clôture humaine P1-S4 — 2026-11-03 — CHG-0077

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire approuve explicitement « valide S4 ». **P1-S4 VALIDÉ** dans le périmètre présenté CHG-0076 : seul Honeywell réel 76 pages et vues traçables, 77 scénarios effectifs validés, deux auxiliaires et démonstration PASS. Révision applicative/configuration, manifestes et preuves recontrôlés par SHA-256 : inchangés. Aucun test ni modèle relancé ; les JUnit en échec et résultats historiques portant PENDING restent intacts.

Accord exact, date, portée et empreintes liés dans `data/phase1/s4/final02/human-approval.json`. T01–T05 achevées ; volet clôture S4 de T06 achevé, **T06 reste partiellement ouverte pour la décision distincte de livraison phase1**. Aucune affirmation de 6/6 tâches achevées. **Phase1 NON VALIDÉE ; phase2 NON OUVERTE.** Les mentions antérieures d'attente S4 décrivent l'historique avant cet accord. Corpus final à deux familles, auth HTTP complète et produit RAG/VLM/MCP non certifiés par ce sprint.

**Code applicatif modifié dans cette clôture : NON. Tests/benchmarks relancés : NON. Staging/commit/push : NON.** Notes privées conservées localement et sauvegardées séparément.


## Exécution Phase 2 — 2026-11-09 — CHG-0092

Instruction propriétaire : poursuivre les travaux restants sprint par sprint et tester avant validation. P2-S1 : moteur intégré, contrôles d’autorité, parité native et mesures retrieval/reranking. P2-S2 : calibration et combinaison multimodale ; P2-S3 : preuves/citations/incertitude ; P2-S4 : performances et livraison. S2–S4 restent NON OUVERTS, leur détail PROPOSED / TARGET. Les exigences et décisions déjà retenues gouvernent S1 ; aucun nouvel arbitrage modèle. Tests et démonstration puis accord humain avant passage. Guide partagé scripts/phase2/README.md ; suivi privé docs/02_retrieval/sprints.md. Aucune clôture ni livraison phase2 acquise.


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


## Clôture humaine P2-S3 — 2026-11-09 — CHG-0101

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Valider S3 et lancer S4 », réponse à la demande explicite de clôture après bilan CHG-0100 et limites. **P2-S3 VALIDÉ dans ce périmètre ; T05 clôturée, 5/5 tâches achevées.** Empreintes des preuves, révision finale et tests recontrôlées inchangées ; 56 empreintes S4 intactes. Pas de test/modèle relancé pour cet accord. Anciens résultats PENDING et échecs conservés. ADR-023 accepté dans la portée locale testée ; aucune garantie sémantique ni p95 global certifié. Accord lié aux empreintes dans data/phase2/s3/human-approval.json. **P2-S4 autorisé ; phase2 NON LIVRÉE. Code applicatif modifié : NON.** Aucun staging/commit/push ; notes privées sauvegardées séparément.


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


## Cadrage propriétaire Phase 3 — CHG-0111 — 2026-11-09

**OWNER INSTRUCTION / MANDATORY locale.** Historique MCP et préparation du ticket obligatoires dans le parcours autorisé avec équipement identifié et preuves suffisantes. Aucun drapeau optionnel ne permet de les contourner. Absence d’identité équipement → clarification ; refus d’accès, risque, photo illisible, sources insuffisantes/contradictoires → arrêt sûr avant brouillon. Échec historique → erreur explicite, jamais réponse nominale avec historique omis. Historique vide valide ≠ outil indisponible.

Le PDF §6 p4 dit « si nécessaire » / « si demandé » : FROM PDF / CONDITIONNEL dans la source. Leur suppression du parcours nominal relève exclusivement de cette instruction propriétaire ; aucune obligation universelle attribuée au PDF. Approbation exacte avant création inchangée (§6 p5). Connexion réelle client/serveur MCP et création restent Phase 4 ; le contrat obligatoire est exercé par doubles explicitement identifiés en S1, sans prétendre à une connexion réelle.

Sprints séquentiels : S1 socle LangGraph + contrats + tests de transitions ; S2 raccordement retrieval/VLM existant et prompts/budgets ; S3 sessions/reprise/interruption et contrôles de droits ; S4 régression/démonstration/dossier de livraison. Critères DERIVED / TARGET (FR-012–018, FR-020, FR-022–029, CON-010). Seul S1 est ouvert. Aucun passage avant tests réussis, démonstration et accord humain explicite (PLAN §4). Livraison Phase 3 distincte. Plafond global60s retiré localement CHG-0110 ; compteurs3MCP/6modèle maintenus. Aucun modèle ni prototype SAN modifié.


## Bilan P3-S1 — 2026-11-09 — CHG-0112

**S1 TESTÉ / DÉMONTRÉ dans sa portée isolée ; clôture humaine EN ATTENTE.** T01–T04 achevées, T05 attend revue ; S2–S4 NON OUVERTS, Phase3 NON LIVRÉE. Historique et brouillon obligatoires sur chemin nominal autorisé identifié, gardes clarification/refus conservées. Graphe LangGraph réel avec ports de service injectés, schémas stricts, validations P2, brouillon déterministe et interruption avant approbation. Aucun nœud de création exposé.

24tests nouveaux +167régressions =191PASS, zéro échec/erreur/skip dans regression01.xml. Démonstration PASS sur preuves/réponse/contrôle Searchline enregistrés P2 ; identité/historique TEST_ONLY, aucun transport MCP, nouvelle inférence ou contrôle des droits actuels du corpus revendiqué. Premier échec de collecte sans PYTHONPATH conservé graph01.xml ; commande corrigée graph02.xml24PASS. Les ports comptent1historique/2modèle sur chemin nominal, sans boucle ; comptage des vrais appels imbriqués/raccordement application prévu S2, sessions durables S3, MCP réel Phase4.

Code applicatif modifié : OUI (nouveau module orchestration isolé) ; UI, backend phase1, prompts et modèles inchangés. Dépendances ajoutées LangGraph1.2.20/langchain-core1.7.6 sans remplacement de paquet existant. Inventaire/empreintes/preuves : data/phase3/s1/review.json ; guide autonome scripts/phase3/S1_README.md. Anciennes preuves et révision P2 recontrôlées par empreinte sans modification. Aucun staging/commit/push ; notes privées sauvegardées séparément.


## Clôture P3-S1 et ouverture P3-S2 — CHG-0113 — 2026-11-09

OWNER INSTRUCTION / MANDATORY : « valide S1. next sprint ». S1 VALIDÉ dans la portée isolée CHG-0112 (191PASS, démonstration par rejeu, historique TEST_ONLY) ; empreintes révision/preuves recontrôlées inchangées, accord data/phase3/s1/human-approval.json. T05 clôturée,5/5 tâches. Aucun test/inférence relancé pour cet accord. S2 AUTORISÉ / EN COURS : raccordement retrieval/VLM existants au graphe, composants LangChain, prompts versionnés, compteur partagé avant chaque appel modèle/outillage, rendu et inférences réelles. Historique réel toujours Phase4 : indisponibilité bloque le chemin nominal ; seul harnais explicitement TEST_ONLY peut fournir un historique fictif pour la démonstration. Aucune création de ticket ni approbation produit. S3/S4 NON OUVERTS, Phase3 NON LIVRÉE.


## Bilan P3-S2 — CHG-0117 — 2026-11-09

**207tests PASS**, zéro échec/erreur/skip :167régressions P2 (fixture UI adaptée),24tests S1,16nouveaux cas S2. **6parcours intégrés PASS sur révision finale figée** : réponse Searchline18–32V/brouillon/pause, référence absente, photo incompatible, commande physique, identité équipement absente, historique indisponible. Cinq réponses réautorisées/rendues Streamlit ; sixième cas = refus attendu HISTORY_UNAVAILABLE. Brouillon modifié refusé ; anciennes réponses sans graphe à régénérer. Comptage réel partagé avant effets : modèle/historique5/1 Searchline,3/1 référence absente,5/1 photo,0/0 risque/identité absente. Bornes6modèle/3MCP testées ; aucune création ni approbation exposée.

Nuances : historique TEST_ONLY et équipement fictif, aucun transport MCP réel (Phase4). Fournisseur absent bloque le parcours nominal. Photo réelle : abstention sans faits/brouillon, clarification vide, photo_status=readable_identified ; pas de question explicite ni certification d’identification. Pas de critique VLM supplémentaire des abstentions. Analyse visuelle dans le prompt answer existant ; visual_analysis_v1.yaml séparé non livré. LangChain RunnableLambda/PromptTemplate/PydanticOutputParser actifs, ticket_draft_v1 déterministe versionné. Checkpoint mémoire, durabilité/reprise S3 non ouverte. Manuel déjà indexé requis ; indexation séparée existante conservée.

Durées finales observées : Searchline150,844s, référence absente192,422s, photo210,297s, risque0,547s, identité absente0,515s. Petit lot de développement connu : aucun p95 global, qualité générale ou diagnostic garanti. Objectif p95<30s non démontré ; plafond global60s retiré localement CHG-0110, aucune conformité à la prescription source revendiquée. Modèles, prompts answer/evidence et backend ingestion inchangés ; catalogue VLM identique avant/après. Corps applicatif et configuration inchangés pendant la suite finale.

Échecs conservés : premier harnais arrêté avant inférence sur champ catalogue incorrect ; workflow01.xml12PASS/1FAILED (code budget) ; guard-red01.xml2FAILED (ancien affichage/photo) ; regression03.xml206PASS/1FAILED (changement de prompt absorbé). Correction finale CONSISTENCY_FAILED bloquante ; regression04.xml207PASS. Première suite réelle5PASS avant ces gardes conservée, seconde6PASS sur révision finale. Aucun résultat ancien transformé en succès.

Préservation :212/213entrées du manifeste de preuves P2 identiques ; la seule différence est tests/test_assistant.py, fixture UI mise au contrat sans retirer d’assertion. Version antérieure conservée exactement dans data/phase3/s2/test_assistant-before-ui-contract.py, SHA conforme au manifeste P2. Audit S4 :55/56empreintes actuelles identiques ; pyproject.toml diffère par dépendances orchestration ajoutées en S1 approuvé. Anciennes approbations et preuves inchangées ; aucune prétention56/56 actuelle. S1 VALIDÉ CHG-0113,5/5tâches, accord data/phase3/s1/human-approval.json.

**T01–T04 achevées ; démonstration/bilan T05 achevés, accord humain T05 EN ATTENTE. S2 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; S3/S4 NON OUVERTS ; Phase3 NON LIVRÉE. Code applicatif modifié : OUI.** Guide partagé scripts/phase3/S2_README.md ; preuves data/phase3/s2/review.json. Aucun staging/commit/push ; notes privées sauvegardées séparément.


## Clôture P3-S2 / ouverture P3-S3 — CHG-0118 — 2026-11-09

OWNER INSTRUCTION / MANDATORY : « s2 valide. next sprint ». S2 VALIDÉ dans la portée CHG-0117,207tests et6parcoursPASS avec historique TEST_ONLY, limites publiées conservées. Empreintes code/preuves recontrôlées inchangées ; accord data/phase3/s2/human-approval.json. T05 clôturée,5/5tâches ; aucun test/modèle relancé pour cet accord. S3 AUTORISÉ / EN COURS : sessions persistantes, reprise au point humain, isolation utilisateur, droits actuels et approbation exacte invalidée par modification. Aucune création MCP avant Phase4 ; S4 NON OUVERT, Phase3 NON LIVRÉE.


## Bilan P3-S3 — CHG-0122 — 2026-11-09

**237tests ciblés PASS**, zéro échec/erreur/skip :30nouveaux cas S3 +207régressions S1/S2/P2. Checkpoints LangGraph SQLite durables, propriétaire vérifié avant lecture, droits/source/index/génération/groupes/code/prompts/versions relus avant reprise, opération et affichage en cache. Nouvelle révision engagée par une autre opération immédiatement rechargée ; ancien propriétaire/version refusé. Budget réservé et commit avant effet, conservé après arrêt brutal ; sessions automatiques incomplètes non rejouées. Verrou interprocessus et révision attendue ; altération, corruption et divergence checkpoint/contrôle après erreur de commit refusées.

**Démonstration finale PASS sur révision applicative figée** : nouveau vrai parcours retrieval/reranker/VLM CUDA Searchline18–32V jusqu’à pause persistante, budget5modèle/1historique TEST_ONLY. Nouveaux processus : chargement, édition UI, approbation locale, nouvelle édition invalidant l’approbation, refus de l’ancienne révision et réapprobation exacte. Aucun appel modèle pendant ces reprises, budget inchangé, rendu Streamlit courant vérifié. L’UI enregistre d’abord les champs modifiés puis exige un second geste explicite. Gestes de validation simulés sur équipement/historique TEST_ONLY : **aucune approbation humaine d’un ticket réel déduite ; aucun ticket créé, aucun jeton MCP émis**. État local approved_pending_mcp, digest de cohérence ≠ signature/approval_token ; format/durée/signature et idempotence serveur restent à livrer Phase4.

**Contrôle ACL réel PASS**, magasins dédiés maintidoc-p3-s3 séparés du corpus UI : vue mixte Honeywell réelle tracée, ingestion/indexation réelles et réutilisation de leurs artefacts disponibles sans falsifier les exécutions. Révocation réelle bloque lecture/édition/approbation ; restauration des mêmes groupes ne réautorise pas l’ancienne politique. Source constructeur inchangée. Génération/critique de ce seul contrôle ACL = doubles TEST_ONLY ; ne pas les présenter comme une nouvelle inférence VLM. Aucun droit du corpus UI modifié.

Échecs conservés : sessions02.xml26PASS/1FAILED et première suite réelle FAILED sur clic de harnais désactivé ; harnais corrigé après traitement de la sélection. Reprise intermédiaire PASS de la pause réelle intacte sans nouvelle inférence (real-20261109T212617Z-a83476ff), avant correction du cache. Trois défauts cache UI reproduits cache-red01.xml3FAILED (propriétaire, prompt, révision), puis correction et regression02.xml237PASS. **Nouvelle demande CUDA complète et reprise/ACL PASS après cette dernière correction**, real-20261109T213101Z-0d657376 ; aucune ancienne session rendue artificiellement compatible ni échec requalifié. Code/catalogue VLM inchangés pendant la suite finale.

Limites : profil propriétaire local, aucune authentification HTTP multi-utilisateur ni protection contre administrateur disque certifiée ; conservation/chiffrement applicatif Phase5/TBD. Reprise uniquement au point humain : panne au milieu d’un appel ou divergence des commits exige régénération, sans promesse de transaction distribuée ni perte zéro sous coupure électrique. Historique MCP réel et création Phase4 non livrés ; VLM/reranker/poids/prompts réponse-contrôle inchangés. Template visual_analysis_v1 séparé toujours non livré. Pas de p95 global/qualité générale/corpus final certifiés ; plafond global60s retiré localement CHG-0110. Sources/proofs S2 et approbations historiques intactes ; audit S4 :55/56empreintes identiques, seul pyproject.toml diffère par les dépendances d’orchestration documentées S1/S3, backend phase1 inchangé.

États générés data/agentic_sessions et dossiers acl-sessions ignorés par Git ; sauvegardes SQLite cohérentes par API backup, notes privées sauvegardées séparément. **T01–T04 achevées ; démonstration/bilan T05 achevés, accord humain T05 EN ATTENTE. P3-S3 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; P3-S4 NON OUVERT ; Phase3 NON LIVRÉE. Code applicatif modifié : OUI.** Guide partagé scripts/phase3/S3_README.md ; preuves data/phase3/s3/review.json. S2 VALIDÉ CHG-0118 (5/5tâches), accord humain conservé. Aucun staging/commit/push.


## Clôture P3-S3 / ouverture P3-S4 — CHG-0123 — 2026-11-09

OWNER INSTRUCTION / MANDATORY : « valide. next sprint », réponse explicite au bilan CHG-0122. S3 VALIDÉ dans la portée237tests/reprise/ACL réelles avec historique/gestes d’approbation TEST_ONLY et limites publiées. Empreintes code, preuves et sauvegardes recontrôlées inchangées ; accord data/phase3/s3/human-approval.json. T05 clôturée,5/5tâches ; aucun test/modèle relancé pour cet accord. S4 AUTORISÉ / EN COURS : régression et démonstration intégrées, erreurs/outils indisponibles et dossier de livraison. Écart connu visual_analysis_v1 séparé à solder dans cette consolidation, sans appel modèle supplémentaire. Phase3 NON LIVRÉE, Phase4 NON OUVERTE ; accords distincts de clôture S4 et livraison Phase3 requis.


## État Phase3 — P3-S4 soumis à revue — CHG-0127

2026-11-09.245tests ciblés et6parcours intégrés +contrôle ACL réel dédiéPASS sur révision finale figée ; reprises sans modèle, budgets et rendu vérifiés. Quatre assets de prompts actifs dans leurs branches, prompt visuel composé sans appel supplémentaire ; sorties terminales ne publient plus d’observations non contrôlées, photo finale non identifiée demande clarification. Modèles/poids et backend ingestion inchangés. Historique/équipements/gestes d’approbation TEST_ONLY, aucun ticket créé ni jeton MCP émis. Pas de qualité/p95/corpus final/HTTP IAM certifiés ; limites S2/S3 conservées, plafond global60s retiré localement CHG-0110. S1–S3 VALIDÉS ; S4 TESTÉ, revue humaine T05 EN ATTENTE puis livraison Phase3 EN ATTENTE séparément, Phase4 NON OUVERTE. T05 S4 partielle, pas5/5global. Code applicatif modifié OUI ; aucun staging/commit/push, notes privées et SQLite sauvegardés. Dossier partagé : scripts/phase3/DELIVERY_REVIEW.md ; guide scripts/phase3/S4_README.md ; preuves data/phase3/s4/review.json.


## Clôture humaine P3-S4 — CHG-0128 — 2026-11-09

**OWNER INSTRUCTION / MANDATORY.** Accord exact « valide », réponse à la demande explicite de clôture P3-S4 après bilan CHG-0127. **P3-S4 VALIDÉ dans cette portée** :245tests ciblés,6parcours intégrés, reprise durable et contrôle ACL réel dédiéPASS ; historique/équipements/gestes d’approbation TEST_ONLY, limites publiées conservées. Empreintes code/preuves/sauvegardes recontrôlées inchangées ; accord lié dans data/phase3/s4/human-approval.json. Aucun test/modèle relancé ; anciens FAILED/PENDING et essais intermédiaires intacts.

Volet revue S4 de T05 achevé ; **T05 reste partiellement ouverte pour la décision distincte de livraison Phase3**, aucun5/5S4 global affirmé. **Phase3 NON LIVRÉE, livraison humaine EN ATTENTE ; Phase4 NON OUVERTE.** L’accord ne crée ni ticket ni jeton MCP et ne certifie pas qualité/p95 global ou IAM HTTP. Code applicatif modifié : NON. Aucun staging/commit/push ; notes privées sauvegardées séparément. Les mentions antérieures d’attente S4 sont historiques.


## État courant — consultation documentaire distincte — CHG-0129 à CHG-0131 — 2026-11-10

**OWNER INSTRUCTION / MANDATORY locale.** Accord explicite « Oui, consultation documentaire seule ». Cet amendement distingue désormais deux parcours ; il remplace l’application universelle du cadrage CHG-0111, sans réécrire ses décisions ou preuves historiques.

- **Consultation documentaire** (mode UI par défaut) : `verifier_acces → recherche_rag → synthese_reponse → verification_references`. Aucun identifiant équipement imposé, aucun appel historique MCP, aucun brouillon ni ticket. LangGraph, contrôle des droits actuels, provenance, citations exactes et contrôle du soutien conservés ; clarification/abstention en cas de preuves insuffisantes ou de risque.
- **Parcours maintenance avec historique et brouillon** : identifiant confirmé requis ; historique et brouillon restent obligatoires selon CHG-0111. Connexion MCP réelle non livrée ; aucun historique fictif de substitution. L’absence d’identifiant produit une clarification spécifique avant recherche, jamais un constat inventé de sources insuffisantes. L’approbation exacte reste nécessaire avant toute future création ; aucun pilotage machine autorisé.
- **Import local** : après import PDF autorisé, ingestion et indexation automatiques ; reprise explicite par « Réessayer la préparation du manuel ». Photo présélectionnée après import, analyse avec la question. Bouton « Poser la question ». Aucun nouveau traitement à chaque rerun.

**DERIVED / TARGET**, parents FR-008–019, SEC-003/004 ; PDF §4.1–4.2 p3–4 et §8 p5–6 pour ancrage, provenance et refus. Les modes UI et leur choix par défaut sont des décisions locales, pas des obligations nouvelles attribuées au PDF. Les plafonds de compteurs et contrôles existants restent applicables.

**Preuves ciblées CHG-0130** :252tests distincts exercés PASS ; question Searchline « plage d'alimentation electrique ?? » sans photo/identifiant →18 à32Vcc, citation S1 page66, contrôle et rendu réels PASS,147,594s. Ancien PDF en échec : index actif vérifié150textes/15visuels. Cause initiale ENCODING_FAILED NON ÉTABLIE ; la reprise réussie ne prouve pas sa suppression définitive. Pas de qualité/p95 globale certifiée.

Les preuves S1–S4 décrivent leur révision historique ; cet amendement ne les réécrit pas et ne vaut pas livraison humaine Phase3. S4 validé CHG-0128 ; livraison Phase3 toujours en attente ; Phase4 non ouverte par ces corrections. Anciennes sessions incompatibles avec l’empreinte courante exigent régénération. Guides actuels : `README.md`, `scripts/phase1/ASSISTANT_README.md`, `scripts/phase1/PRESENTATION_README.md`. Journal central : `CHANGELOG.md`.


## Instruction courante — parcours maintenance différé à Phase4 — CHG-0132 — 2026-11-10

**OWNER INSTRUCTION / MANDATORY locale.** Le propriétaire demande explicitement de laisser « identifiant équipement → historique → réponse → brouillon » jusqu’à la phase adéquate. **Exécution réelle de ce parcours différée à Phase4 — connexion MCP**, après cadrage/autorisation de cette phase ; ce report ne l’ouvre pas.

**Phase3 courante :** consultation documentaire uniquement dans l’interface : question/photo → recherche autorisée → réponse → vérification des références, clarification/abstention selon preuves et risque. Aucun identifiant équipement imposé ni sélecteur de parcours maintenance exposé. L’ancien état de navigateur ne réactive pas le parcours maintenance. Import PDF et préparation photo automatiques inchangés.

Les contrats, nœuds, sessions et tests internes de maintenance préparés en Phase3 restent conservés comme préparation technique / TEST_ONLY, pas comme dépendance de consultation ou fonctionnalité réelle livrée. Pas de suppression du code ou de réécriture des preuves historiques. Phase4 portera le raccordement réel de l’historique, tickets ouverts, brouillon puis approbation exacte avant création ; aucune création ni jeton MCP livré ici. Source PDF §6 p4–5 : historique « si nécessaire », ticket « si demandé » ; toute activation future précise son périmètre à la revue Phase4. Aucun nouveau choix technique obligatoire inventé.

Cette instruction remplace l’exposition des deux modes décrite CHG-0129/0131 : seul le mode documentaire est actuellement proposé. CHG-0111 et les démonstrations S1–S4 restent des faits historiques. S4 validé CHG-0128 ; livraison humaine Phase3 toujours en attente, Phase4 non ouverte. Les résultats252tests et147,594s CHG-0130 concernent la révision précédente ; vérification ciblée de la présente modification consignée séparément au journal.


## Pipelines courants et interface simplifiée — CHG-0134 — 2026-11-10

OWNER INSTRUCTION / MANDATORY locale. Référence partagée : `scripts/phase3/PIPELINES.md` (chemin depuis la racine). Phase3 : question/photo → accès/source active → recherche/reranking autorisés → génération → contrôle des citations/soutien → réponse ou clarification/abstention. Préparation PDF = socle Phase1, recherche = socle Phase2 ; aucune identité équipement imposée à la consultation. Phase4 : identité confirmée/historique si nécessaire, tickets ouverts, réponse vérifiée, brouillon si demandé, prévisualisation/approbation exacte puis création idempotente. Phase5 consolide sécurité/gouvernance sans différer les contrôles actuels ; Phase6 évalue/adapte exclusivement le reranker ; Phase7 produit/déploiement finaux. Conditions PDF §6 p4–5 conservées ; aucune ouverture/validation ultérieure déduite.

Streamlit : imports PDF/photo repliés, manuel actif, question/photo, réponse sourcée ; réglages assistant conservés seuls à gauche. Sessions et exploration repliées, métriques/inventaire/vecteurs absents de la vue par défaut. Imports autorisés et préparation automatique conservés. Les contrôles source/droits/citations, modèles et moteur documentaire ne changent pas. Anciennes captures et preuves décrivent leurs versions historiques ; livraison humaine Phase3 toujours en attente.


## Phase3 — complément requis : recherche globale — CHG-0141 — 2026-11-10

**OWNER INSTRUCTION / MANDATORY locale.** Après constat RTC demandé sur un mauvais manuel, le propriétaire confirme que la recherche globale fait partie de Phase3. **P3-C1 : À RÉALISER / À TESTER avant livraison humaine Phase3.** Le moteur actuel reste mono-document ; aucune recherche globale ou nouvelle validation déclarée livrée. Ce complément ne constitue pas une nouvelle phase numérotée et ne réécrit pas les validations historiques S1–S4.

Périmètre : question/photo → accès aux documents autorisés avec index actif → recherche hybride de chunks sur tout ce corpus → fusion/reranking commun → contexte pertinent éventuellement multi-documents → génération → vérification des références et de leur soutien → réponse ou clarification/abstention. Le choix préalable d’un PDF n’est plus un prérequis de la cible ; aucun routage exclusif fondé seulement sur le titre ou une description. Les sources non indexées/indisponibles ne doivent pas être présentées comme recherchées.

Fiches/descriptions documentaires fondées sur les sources et contexte des chunks font partie du complément à concevoir/évaluer ; champs et méthodes précis restent PROPOSED. Une description sert à retrouver/classer, jamais à prouver à la place d’un passage original. Document/version/page/élément et droits actuels restent attachés à chaque preuve et revérifiés à l’affichage. Ne pas mélanger faits de modèles/équipements différents ; ambiguïté ou contradiction ⇒ clarification. Aucune confiance inventée ni seuil de pertinence non calibré imposé.

**Critères de clôture P3-C1 — DERIVED / TARGET, FR-008–019, SEC-003/004 :**
- Question RTC sans choix manuel → passage Searchline pertinent ; mauvais PDF consulté dans l’explorateur ne doit pas restreindre la recherche globale.
- Installation Failed, alimentation et respirateur retrouvés dans leurs sources propres ; citations réellement soutenues, jamais une description générée utilisée comme extrait original.
- Documents interdits et anciennes versions/index révoqués exclus avant récupération et à l’affichage ; absence de source pertinente maintient clarification/abstention.
- Requêtes ambiguës/multi-documents, absence de document indexé, panne de magasin, troncature de contexte et limites de budget testées explicitement.
- Mesures avant/après sur cas figés, limites publiées, démonstration et revue humaine du complément avant demande de livraison Phase3.

Les exigences de recherche/ancrage/accès viennent du PDF §4.2 p4, §8 p5–6, §9 p6–7 ; rattachement opérationnel à Phase3 et descriptions = instruction/conception locales, pas nouveaux impératifs attribués au PDF. Référence partagée : scripts/phase3/GLOBAL_RETRIEVAL_REVIEW.md. Historique/tickets/MCP restent Phase4, non ouverte ; sécurité de base reste appliquée maintenant.


## P3-C1 — recherche globale implémentée, validation en cours — CHG-0143 — 2026-11-10

OWNER INSTRUCTION / MANDATORY « ok implement it now ». L’interface appelle désormais le graphe documentaire en mode corpus autorisé ; le manuel affiché sert à l’exploration et ne filtre plus la question. Index actifs seulement, refus des sources interdites avant toute lecture descriptive/recherche ; documents non préparés signalés comme non recherchés. Une indisponibilité ou incompatibilité d’un index autorisé bloque explicitement plutôt que prétendre à une recherche complète.

Implémentation DERIVED / TARGET, FR-008–019, SEC-003/004 : un encodage question/photo, recherche hybride dense+BM25/RRF dans chaque index autorisé compatible, regroupement des candidats puis un seul reranking commun. Profils descriptifs extractifs : titre du fichier et extraits originaux des deux premières pages (900caractères maximum, pages/éléments tracés), sans constructeur/modèle/équipement devinés. Descriptions utilisées pour classement seulement, pas comme preuve citée ; pas de ré-embedding/indexation ni fine-tuning. Poids inchangés.

Contexte borné à cinq textes et réglages pages/images existants, éventuellement plusieurs documents. Colonnes voisines autorisées conservent leurs sources séparées. Images reliées aux pages textuelles choisies, photo utilisateur dans son canal. Chaque citation garde source/version/génération/index/page/élément/hash. Les identifiants d’éléments homonymes de deux PDF restent distincts. Descriptions, droits et source de tous les documents recherchés sont relus avant classement, après récupération, après génération/critique et à chaque affichage/reprise ; snapshots liés à la cohérence de réponse. Révocation d’une source du corpus invalide l’ancienne réponse, même si non citée. Sessions globales séparées des sessions mono-document et chargement indépendant de l’explorateur.

Premier essai réel RTC sur trois documents PASS,154,719s,4appels modèle/0MCP ; cette révision intermédiaire précède la dernière garde de révocation. Régression finale266tests PASS, contrôle rouge de révocation conservé puis corrigé ; nouvel essai réel final en cours. Les anciennes preuves mono-document restent historiques. Aucune garantie générale extraction/qualité/p95/échelle de production ; modèle génération/critique identique, corpus de trois documents connus, IAM HTTP final non livré. P3-C1 non clôturé humainement, livraison Phase3 en attente, MCP non ouvert.


## P3-C1 — bilan technique final — CHG-0144 — 2026-11-10

**IMPLÉMENTÉ / TESTÉ / DÉMONTRÉ ; revue humaine du complément et livraison Phase3 EN ATTENTE.**266tests ciblés PASS, zéro échec/erreur/skip ;13cas nouveaux de corpus, contrôle rouge révocation conservé puis corrigé. Nouvelle question exacte RTC sur révision finale :3index autorisés interrogés,60candidats, reranking commun, réponse vérifiée Searchline page65,159,063s,4appels modèle/0MCP. Même réponse/session affichée et rechargée avec respirateur dans l’explorateur, sans nouvelle inférence. Capture navigateur après redémarrage montre « Recherche dans tous les documents autorisés et prêts » et « Manuel à explorer » ; réglages assistant conservés.

Trois recherches/rerankings CUDA réels supplémentaires retrouvent la bonne source : Installation Failed→Searchline63, nettoyage RU6500→respirateur76, alimentation→Searchline66. Ces trois essais sont de récupération uniquement, pas trois nouvelles réponses VLM. Une demande complète supplémentaire sur pièce absente ZXQ-999999 termine en abstention avec claims vides, aucun fait inventé. Révision et modèles inchangés pendant ces contrôles finaux ; cas connus, pas de qualité/p95 général certifié ni OCR régional nouveau livré.

Preuves : scratch/global-implementation/review.json, final-regression.xml, rtc-final.json, real-ui.json, final-code.json ; dossier data/presentation/global_validation/9f2df7300daf4adf86bc0a8ddb78cd8e/summary.json. Guide reproductible scripts/phase3/GLOBAL_IMPLEMENTATION_README.md. Traces runtime corpus/global_validation exclues de Git, notes privées sauvegardées séparément. Aucun staging/commit/push. Aucune livraison humaine Phase3 ni ouverture MCP déduite de ces PASS.

## CHG-0256 - Revue de reprise P6-S4

**P6-S4 reste bloqué pour la qualification réelle.** Le contrôle stockage et le catalogue indexé doivent être vérifiés avant la décision de validation. Le lot de référence et le lot local ciblé réussissent. La série appariée, le lot représentatif et la vérification finale de l'interface attendent le poste propriétaire. [Rapport de reprise et preuves](scripts/phase6/S4_FINAL_RECOVERY.md)

## CHG-0261 - Reprise Series 3000 MkII

DEC02 approuvé et répété sur un catalogue séparé. Le mode `-ResumeValidation` prépare la répétition réelle, la publication conditionnelle et la reprise du FullSuite. Le poste propriétaire signale que D: fonctionne. La session Work ne peut pas vérifier D: ni Docker. Les objectifs de qualité, de latence et de sécurité attendent les preuves réelles. P6-S4 reste ouvert. [Procédure et état des contrôles](scripts/phase6/S4_DEPENDENCY_RESOLUTION.md#resume-after-a-fresh-storage-check)

## CHG-0263 — Reprise R01–R07 de P6-S4

La preuve propriétaire la plus récente confirme la publication autorisée de Series 3000 et cinq étapes de coexistence sur sept. Le plancher de mémoire engagée a bloqué la sixième étape. Le candidat bilingue à profondeur 10 a corrigé le cas du pictogramme et conserve une erreur d’exécution sur le contrôle négatif chaud. Le lanceur isolé, la traçabilité des candidats, la séparation des temps de mesure et le parcours texte/photo disposent de contrôles locaux. La qualification réelle reste bloquée dans cette session par l’accès aux poids et aux magasins. [Suivi et dossier technique](scripts/phase6/S4_MASTER_RECOVERY.md)


## CHG-0265 — R05A latency optimization candidate

2026-12-13 23:57 UTC. R03 reviewed development evidence: rt08-application-20261213T223730143009Z, rt08-application-20261213T230907998037Z, rt08-application-20261213T231300965747Z. Six expected decisions, four expected cited-page answer runs and two safe clarifications; icon passage reaches reranker rank 1; reranking depth is conditional (20/10), not a quality gate. Independent semantic qualification remains pending. Warm times 74.05/54.94/36.38 s. R05A opt-in MAINTIDOC_REQUEST_SERVICE_REUSE=1 scopes default ScopedApp client construction to one question/context, one subject and configuration, never caching authority, reports, PDF bytes, evidence, or decisions. Current guard, authority, source, vector and citation checks remain. Alternate factories and contexts without a bound scope retain fresh construction. Changed configuration, failed construction or stale scope refuses reuse. Separate content-free guard/configuration/construction and integrity spans support measurement. Default remains off; full local regression, actual cache propagation, backend behavior and latency improvement are pending. PROPOSED / BENCHMARK_HYPOTHESIS. P6-S4 remains open.


## CHG-0288 — P6-S4 Reactive RAG (<10 s)

Checkpoint V4 72d712e: 664 reference tests and two targeted text fixtures PASS locally, human acceptance withheld due to latency. Owner now requires a complete verified warm answer strictly under 10 s. Candidate branch implements corpus startup readiness, reactive display, removal of redundant immediate source read, and isolated adaptive/shortlist ranking trials. I01/I02/I03 implementation candidates and partial UI optimization are awaiting technical verification; I04 integrity/retrieval refinement, verified streaming, expanded tests, end-to-end latency and owner review remain open. No Phase 6 closure, Phase 7 opening or ranking promotion. [Execution and review](scripts/phase6/S4_REACTIVE_RAG.md).

## CHG-0320 — P6-S4 I10-S5

P6-S4 reste ouvert pour revue technique. Le point de retour I10-S3B, les jeux historiques et les résultats rejetés sont conservés. La qualification porte sur l’exactitude stricte, le soutien des citations, la complétude, les contrôles négatifs, le cycle de vie et la latence à chaud. [Dossier I10-S5](scripts/phase6/S4_MASTER_RECOVERY.md#i10-s5--chg-0320)

## CHG-0322 — P6-S4 qualification finale Gate G1 (`Awaiting Validation`) — 2026-12-16

Exécution consolidée sur la révision finale figée (`HEAD` `472042ffab5eebd6508ee6e1e167df6ab73f6353`, diff applicatif `d76a285480170f292510644bfcee6932c02d3495a4fce1ab626276e89f2c861c`, dossier `data/phase6/s4/delivery-p6s4-final/`).
- **Tests logiciels et sécurité** : `local-regression.xml` **1 295 PASS, 1 skip** (`test_worker_inventory_refuses_escaped_link`), 0 échec ; `legacy-live` **76/76 PASS** ; `stdio-mcp` **PASS** (1 ticket fictif `TEST_ONLY`, 0 réel) ; `http-mcp` **18/18 PASS** ; 7/7 audits d’index & refus croisés `PASS`.
- **Qualification sémantique et latence** : `holdout` **11/12 (91,7 %, 10/12 < 10 s chaud, p50=8,29 s)**, `cross-document` 3/6 (**5/5 < 10 s chaud, p50=7,88 s**), `fresh-24` 17/24 (`Q19` `STORAGE_UNAVAILABLE`, 13/22 < 10 s chaud, `p50=8,59 s`), `candidate` 30/50 strict (`Q01` timeout froid, `Q22` Ollama `HTTP 500`, 5/45 < 10 s chaud, `p50=13,85 s`, `p95=20,18 s`), `multimodal-warm` (`Q22-normal` & `Q36-normal` PASS, 7/8 dégradés par `resource_limit` reranker), `photo-control-warm` (`PHOTO01-uploaded_photo` PASS), `residency` 6/6 (`0` rechargement répété).
- **Statut Gate G1 : `Awaiting Validation`.** Décisions humaines requises séparément pour la clôture P6-S4 et la livraison Phase 6 avant toute fusion, P5-S5..S7 ou Phase 7. [Dossier de livraison](scripts/phase6/DELIVERY_REVIEW.md#suivi-de-livraison-du-16-décembre---gate-g1-delivery-p6s4-final) · [Reprise technique](scripts/phase6/S4_MASTER_RECOVERY.md#gate-g1--exécution-finale-delivery-p6s4-final)

## CHG-0323 — P6-S4 qualification consolidée `v6` Gate G1 (`Awaiting Validation`) — 2026-12-17

Exécution complète et homogène sur la révision applicative figée `v6` (`HEAD` `472042ffab5eebd6508ee6e1e167df6ab73f6353`, `application_diff_sha256` `5c22c464b48e0d3dc25b2f0a721e44ea8f801e5f8fc535c20f219c83595ba778`, dossier `data/phase6/s4/delivery-p6s4-v6/`).
- **Tests logiciels, sécurité et ingestion live** : `local-regression.xml` **1 298 PASS, 1 skip**, 0 échec ; `legacy-live` **76/76 PASS** (`s4` 22, `contracts` 18, `s2` 20, `s3` 16) ; `stdio-mcp` **PASS** (1 ticket fictif `TEST_ONLY`, 0 réel) ; `http-mcp` **18/18 PASS** ; `7/7` audits d'index `PASS` ; `reranker-replay` (original 5/5, corrective 5/5, sans rerank 4/5+1 FAILED).
- **Qualification sémantique et latence (`0/108` panne, `0/108` dégradé, `Recall@5=1,0` sur toutes les cohortes notées)** : `candidate` **34/50 strict (68,0 %, 38/50 déc. = 76,0 %, `p50=9,23 s`, `p95=13,57 s`, 31/50 < 10 s)**, `cross-document` **4/6 (66,7 %, 5/6 déc. = 83,3 %, 6/6 < 10 s chaud, `p50=6,84 s`, `p95=8,55 s`)**, `fresh-24` **16/24 (66,7 %, 19/24 déc. = 79,2 %, 14/23 < 10 s chaud, `p50=9,44 s`, `p95=16,90 s`)**, `holdout` **9/12 (75,0 %, 10/12 déc. = 83,3 %, 9/11 < 10 s chaud, `p50=8,43 s`, `p95=11,81 s`)**, `multimodal` **6/8 (75,0 %, 0/8 dégradé, `p50=11,06 s`)**, `photo-control` **2/2 (100 %)**, `residency` **6/6 (0 miss, 0 unload)**.
- **Statut Gate G1 : `Awaiting Validation`.** Les cibles strictes `≥ 90 %` et `p95 < 10 s` restent non atteintes uniformément sous contrainte locale 4B/8 Gio VRAM ; décision explicite du propriétaire requise pour clôture P6-S4 et livraison Phase 6 avant toute fusion, P5-S5..S7 ou Phase 7. [Dossier `v6`](scripts/phase6/DELIVERY_REVIEW.md#suivi-de-livraison-du-17-décembre--gate-g1-delivery-p6s4-v6-chg-0323) · [Reprise `v6`](scripts/phase6/S4_MASTER_RECOVERY.md#gate-g1--qualification-consolidée-v6-delivery-p6s4-v6-chg-0323--2026-12-17)


## CHG-0324 — P6-S4 I12, Mission 5 — 2026-12-17

Candidat I12 figé et qualification reprise depuis les preuves du test de liaison et du smoke live. Les 50 cas connus donnent 39/50 stricts, 50/55 citations soutenues et un p95 chaud de 14,90 s. Les objectifs locaux restent ≥ 90 % d’exactitude stricte et p95 chaud < 10 s. Le lot indépendant de 40 cas reste distinct des cas de développement. L’acceptation P6-S4 et la livraison Phase 6 attendent deux décisions humaines distinctes. [Dossier Gate G1 I12](scripts/phase6/DELIVERY_REVIEW.md#gate-g1--i12-mission-5)

## CHG-0325 — P6-S4 I12, Gate G1 Awaiting Validation — 2026-12-18

Mission 5 terminée sur la révision figée. 148/148 parcours documentaires terminés sans dégradation de classement. 76/76 contrôles hérités distincts validés sur deux tentatives, dont 13 reprises ciblées après erreur de préparation S3. Sécurité ciblée, MCP et refus intergroupes vérifiés dans leurs lots. Les résultats stricts, le p95 chaud et le refus explicite de commande physique en I40 restent sous les critères de G1. P6-S4 et la livraison de Phase 6 attendent leurs décisions humaines distinctes. [Verdicts, limites et preuves](scripts/phase6/DELIVERY_REVIEW.md#gate-g1--i12-mission-5)

## CHG-0328 — P6-S4 I13, Gate G1 Awaiting Validation — 2026-12-18

Qualification I13 complète sur le gel inchangé : candidate 39/50, fresh-24 19/24, holdout 10/12, interdocumentaire 3/6, multimodal 7/8, photo 2/2, résidence 6/6 sans rechargement. Photo déposée froide 272 s (worker CUDA non préchauffé). Exactitude ≥ 90 % et p95 chaud < 10 s non atteints. P6-S4 et livraison Phase 6 attendent deux décisions humaines distinctes ; Phase 7 non ouverte. [Dossier I13](scripts/phase6/DELIVERY_REVIEW.md#gate-g1--dossier-consolidé-i13)

## CHG-0329 — Clôture humaine P6-S4 — 2026-12-18

Accord propriétaire « Accepter P6-S4 ». P6-S4 VALIDÉ avec limites enregistrées (CHG-0328) ; P6-S1..S4 clôturés. Livraison Phase 6 en attente d'une décision distincte ; Phase 7 non ouverte. [Accord](data/phase6/s4/closure-approval.json)

## CHG-0330 — Livraison humaine Phase 6 — 2026-12-18

Accord propriétaire « Livrer Phase 6 ». Phase 6 VALIDÉE / LIVRÉE avec limites enregistrées ; P6-S1..S4 clôturés. Phase 7 admissible pour discussion de cadrage seulement (CHG-0203) ; implémentation non démarrée. [Décision](data/phase6/phase6-delivery-approval.json)
