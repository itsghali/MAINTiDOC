# AGENTS.md — Global AI & Contributor Governance

## Clôture humaine P7-S3 — CHG-0504 — 2026-12-23

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Accepter P7-S3 », en réponse à « Accepter P7-S3 (backend + UI) ? » après le rapport P04 (CHG-0501..0503). **P7-S3 CLÔTURÉ avec limites enregistrées** : création de tickets de bout en bout dans l'application, backend HTTP et écrans React (équipement, historique, tickets). Preuves : parcours navigateur réel 11/11 avec Keycloak réel, tickets FICTIFS uniquement ; régression 1940 PASS, 0 échec. Limites : photo → ticket en un seul tour **non démontré** (la question avec photo a abouti à une clarification) ; brouillon refusé avant 1 h si sa conversation source expire ; panne d'un processus MCP couverte par tests simulés seulement ; rôles d'approbation à décider en P07. Accord lié aux preuves : `data/phase7/s3/closure-approval.json`. Non impliqué : aucun sprint suivant ouvert, Phase 7 non livrée, aucun merge/push/PR, aucune modification du GitHub Project. Code applicatif modifié dans cette clôture : NON.

## Clôture P7-S2 avec limites et ouverture P7-S3 — CHG-0479 — 2026-12-23

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Clore P7-S2 avec limites : R8 NOT_QUALIFIED (exactitude 66 % sur 17 documents, P50 chaud 10,6 s corpus B, 0 réponse mélangée), cause dominante côté modèle ; revue humaine non faite (limite) ; corrections de la vérification des citations (Q49/Q35, Q32) reportées à P10. Ouvrir P7-S3. » **P7-S2 CLÔTURÉ avec limites** (R8 `NOT_QUALIFIED`) ; revue humaine **non faite (limite)** ; corrections de la vérification des citations (q50-Q49/Q35, q50-Q32) **reportées à P10**. **P7-S3 OUVERT** ; périmètre non précisé dans cette décision, à arrêter avec le propriétaire avant implémentation. Complète et précise CHG-0478 sur la revue humaine et les corrections de citation, et remplace son « P7-S3 non ouvert ». Accord : `data/phase7/s3/opening-approval.json`. Non impliqué : Phase 7 non livrée, aucun merge/push/PR, aucune modification du GitHub Project. Code applicatif modifié : NON.

## Clôture humaine P7-S2 — CHG-0478 — 2026-12-23

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Close P7-S2 », en réponse à « Clore P7-S2 ou garder P7-S2 ouvert ? » après le rapport P02c (CHG-0470..0477). **P7-S2 CLÔTURÉ avec limites enregistrées** ; R8 reste `NOT_QUALIFIED` : exactitude 66,0 % (70/106) sur les cohortes du magasin de 17 documents contre 90 %, P50 chaud de la réponse complète 10,63 s (corpus B) et 17,27 s (17 documents) contre 7 s (cible P08 redéfinie : premier contenu visible ≤ 7 s avec SSE, CHG-0471), revue humaine en attente, correctifs P02c non retenus (désactivés). Accord lié aux preuves : `data/phase7/s2/closure-approval.json`. Non impliqué : **P7-S3 NON OUVERT**, Phase 7 non livrée, aucun merge/push/PR, aucune modification du GitHub Project. P5-S7 et la requalification live P5-S6 restent des limites ouvertes (CHG-0341). Code applicatif modifié dans cette clôture : NON.

## Décision de cadrage Phase 7 et ouverture P7-S1 — CHG-0342 — 2026-12-19

**OWNER INSTRUCTION / MANDATORY (CHG-0203).** Le propriétaire dispense la note de cadrage séparée (Prompt 7.0) et arrête le périmètre Phase 7 avec l'accord exact : « J'ouvre la Phase 7 avec ce périmètre » (`data/phase7/scoping-approval.json`). **Phase 7 OUVERTE — sprint P7-S1 ouvert sur la branche `feat/p7-s1-app` depuis `main` (`b0c77c0`).**
- **Plateformes P7-S1 :** Web + Desktop Windows (Tauri 2). Android, iOS et macOS : travaux futurs.
- **Canaux P7-S1 :** Texte + photo dans l'application partagée. Telegram, voix, avatar et appel vidéo en direct (`EXT-INT-010`) : différés aux sprints suivants ; `EXT-INT-010` reste une exigence enregistrée (`CHG-0201`), **non livrée par P7-S1**.
- **Choix non arrêtés / non requis pour P7-S1 :** hébergement média, ASR/TTS et avatar.
- **Sécurité :** suivre `scripts/phase5/S7_P7_SECURITY_CONTRACT.md` (actuellement sur la branche en pause `feat/p5-s7-qualification`). **P5-S7 est en pause (`CHG-0341`) ; la requalification live des correctifs P5-S6 reste une limite ouverte.**

## Livraison humaine Phase 6 — CHG-0330 — 2026-12-18

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Livrer Phase 6 ». **Phase 6 VALIDÉE / LIVRÉE** dans le périmètre documenté et testé, P6-S1..S4 clôturés, reranker original retenu, limites publiées conservées. Décision liée aux accords de sprint et preuves : `data/phase6/phase6-delivery-approval.json`. **Phase 7 admissible pour discussion de cadrage uniquement ; implémentation non démarrée** (CHG-0203). Code applicatif modifié : NON ; tests/modèles relancés : NON ; staging/commit/push : NON.

## Clôture humaine P6-S4 — CHG-0329 — 2026-12-18

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Accepter P6-S4 ». P6-S4 VALIDÉ dans la portée I13 CHG-0327/0328, limites enregistrées (exactitude stricte et p95 chaud sous objectifs propriétaire, photo froide 272 s, p95 PDF non qualifié sur population représentative). Accord lié aux preuves : `data/phase6/s4/closure-approval.json`. **Livraison Phase 6 EN ATTENTE de décision distincte ; Phase 7 NON OUVERTE.** Code applicatif modifié : NON ; staging/commit/push : NON.

## Extension sécurité, confidentialité et conformité — décision propriétaire du 2026-12-08

**OWNER INSTRUCTION / MANDATORY (périmètre):** « add all of security suggestions in phase 5 ». Les validations historiques P5-S1–S4 et la livraison CHG-0199 restent valides uniquement dans leur portée initiale. **P5-S5 (`#28`) VALIDÉ (`CHG-0336`, `data/phase5/s5/closure-approval.json`) ; P5-S6 (`#29`) VALIDÉ (`CHG-0339`, `data/phase5/s6/closure-approval.json`) ; P5-S7 (`#30`) EN PAUSE (`CHG-0341`, différé après Phase 7 ; draft PR `"P5-S7 (paused)"`).** **Décision propriétaire du `2026-12-19` (`CHG-0341`) :** la règle de séquence `P5-S7 -> extended Phase 5 delivery -> Phase 7 scoping` est modifiée : **le cadrage Phase 7 peut démarrer dès maintenant** (Phase 7 non ouverte) ; **P5-S7 et la livraison étendue Phase 5 sont différés après la Phase 7**. La **requalification live des correctifs P5-S6** reste une limite ouverte enregistrée. Voir [périmètre détaillé](scripts/phase5/SECURITY_EXTENSION.md) et [état P5-S7](scripts/phase5/S7_README.md). Règle `CHANGELOG.md` (`CHG-0339`) : `CHANGELOG.md` est commité dans chaque PR de sprint (remplace la note locale `CHG-0334`).

## Discussion et accord avant l’implémentation de la Phase 7 — CHG-0203 — 2026-11-21

**Instruction propriétaire / MANDATORY.** La Phase 7 commence par une discussion de cadrage avec le propriétaire. L’implémentation exige son accord explicite sur le périmètre convenu.

## Appel vidéo temps réel obligatoire en Phase 7 — CHG-0201 — 2026-11-21

**OWNER INSTRUCTION / MANDATORY.** Instruction propriétaire exacte : « non appel video is a must ». L'appel vidéo interactif en direct avec l'agent (`EXT-INT-010`) est acté comme une exigence obligatoire pour l'interface finale en Phase 7 (Web, Desktop, Mobile). L’agent associe des images de la caméra de l’opérateur à chaque tour oral et répond avec des citations vérifiées. L’approbation explicite reste obligatoire pour un ticket de démonstration. WebRTC et les réglages d’échantillonnage restent candidats (CHG-0202). Cadrage documentaire mis à jour dans `scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md`, `frontend_architecture.md` et `screens.md`. Phases 6 et 7 non ouvertes pour l'implémentation. Code applicatif modifié : NON.

## Livraison humaine Phase 5 — CHG-0199 — 2026-11-21

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Phase 5 validaated ». **Phase 5 VALIDÉE / LIVRÉE dans le périmètre documenté et testé**, S1–S4 et compléments réseau/sécurité/consolidation/pannes/reprise/annulation/frontière sensible, avec les limites publiées. L'accord de phase couvre la revue du dossier de livraison S4 (CHG-0197/0198) ; T05 intégralement clôturée, 5/5 tâches pour chaque sprint. Les tests historiques (608 PASS) portent sur leurs révisions ; aucun test/modèle relancé pour cet accord. 19 contrôles web/Keycloak/MCP réels consolidés. Aucun résultat qualité/p95/photographique/PII global supplémentaire déduit. Historiques/gestes/comptes TEST_ONLY ; aucun ticket réel approuvé.

Décision liée aux empreintes des preuves existantes et à un instantané du code courant : `data/phase5/phase5-delivery-approval.json`. Historiques FAILED/PENDING et accords précédents intacts ; aucune égalité de toutes les révisions historiques affirmée. **Phase 6 admissible pour cadrage/revue des décisions ; implémentation non démarrée par cet accord.** Les anciennes mentions d'attente de livraison Phase 5 sont historiques. Code applicatif modifié : NON ; tests/modèles relancés : NON ; staging/commit/push : NON.

## Clôture humaine P5-S4 — CHG-0198 — 2026-11-20

**S1–S4 validés.** Accord propriétaire « j valide » pour la clôture S4 dans la portée CHG-0197. La régression compte 608 tests réussis et les preuves réunissent 19 contrôles web distincts. Le nominal a duré 307,844 s. Le p95 reste non qualifié. L'annulation est coopérative et 16 fichiers techniques subsistent après les coupures testées. L'accord est lié au dossier vérifié dans `data/phase5/s4/human-approval.json`.

Le volet clôture S4 de T05 est achevé. T05 reste ouverte pour la **décision distincte de livraison Phase 5**, conformément à la règle 9. Phase 5 non livrée. Phases 6 et 7 non ouvertes. Les mentions d'attente de clôture S4 dans les entrées précédentes décrivent leur état historique. **Phase 5 livrée par CHG-0199.**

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

## Extension d’interaction demandée — CHG-0189 — 2026-11-16

Demande propriétaire enregistrée : Telegram et modes chat/appel vocal/appel avec avatar **dans l’interface commune web, desktop et mobile**. Origine locale, `PROPOSED / TARGET` ; aucune attribution au PDF. React + TypeScript + Vite + Tauri 2 déjà retenus dans la conception ; fonctionnalités non implémentées. [Revue d’intégration](scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md) : analyse du socle, besoins EXT-INT-001–009, sécurité, options, tests et documents concernés. Choix médias `PROPOSED / OPTIONAL-CANDIDATE`, ADR-031 non accepté. Cadrage préparatoire seulement : P5-S2 seul ouvert, aucun sprint supplémentaire ouvert ; aucun accord de phase/ticket induit. Code applicatif modifié : NON.


## Validation P5-S1 et ouverture P5-S2 — CHG-0187 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide P5-S1 ; ouvrir S2. » S1 VALIDÉ dans la portée CHG-0186 :484tests,18contrôles HTTP/MCP réels, émetteur RSA fictif et limites conservées. Empreintes code/preuves recontrôlées identiques ; accord `data/phase5/s1/human-approval.json`. T05 clôturée,5/5 tâches S1 ; aucun test/modèle relancé pour cet accord, aucun ticket réel approuvé.

**P5-S2 seul OUVERT** : Keycloak réel, identité documentaire/recherche/affichage/sessions et interface. Tests/démonstration puis validation humaine avant S3. S3/S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. États antérieurs d'attente S1 historiques.

## P5-S1 testé — CHG-0186 — 2026-11-16

**59nouveaux tests PASS ; régression consolidée484PASS**, zéro échec/erreur/skip. Démonstration vrai HTTP → vrai MCP :18contrôles PASS (identités, signatures, refus, révocations, panne),0modèle/0création. Frontière FastAPI en lecture seule, droits courants et liaison MCP individuelle ; émetteur RSA de test FICTIF, pas de connexion Keycloak réelle. Interface Streamlit existante toujours propriétaire local de confiance ; raccordement identité/documentaire/UI en S2. Deux dépendances ajoutées, aucune remplacée ; anciens fichiers applicatifs/tests/prompts et trois PDF sources recontrôlés inchangés. [Guide et limites](scripts/phase5/S1_README.md), preuves `data/phase5/s1/review.json`.

T01–T04 achevées ; **T05 validation humaine EN ATTENTE**. S2–S4 NON OUVERTS ; Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Échec d'import initial et régression interrompue conservés, aucun verdict global fabriqué. Code applicatif modifié : OUI, nouveau module sécurité isolé ; aucun modèle/poids/source/index ni parcours UI existant modifié. Aucun staging/commit/push.

## Livraison Phase4 et ouverture P5-S1 — CHG-0184/0185 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide la livraison Phase 4 ; ouvrir P5-S1. » Phase4 VALIDÉE/LIVRÉE dans la portée du dossier partagé, S1–S4 et compléments CHG-0181/0183, limites publiées conservées. Empreintes des preuves historiques et du complément applicatif recontrôlées ; accord `data/phase4/phase4-delivery-approval.json`, snapshot courant séparé. Les412/425tests restent historiques sur leurs révisions ; aucun test/modèle relancé pour l'accord. T05 P4-S4 intégralement clôturée,5/5 tâches. Aucun ticket réel approuvé.

Instruction exacte : « Phase 5 sprint by sprint. don t go next sprint until tested and I validated ». **P5-S1 seul OUVERT**, frontière FastAPI authentifiée, identité et droits serveur, lectures MCP. [Cadrage partagé](scripts/phase5/SCOPING_REVIEW.md), [décisions S1](scripts/phase5/S1_DESIGN.md). Tests/démonstration puis validation explicite avant S2. P5-S2–S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Streamlit existant reste démonstration locale de confiance ; aucune sécurisation globale déduite de la nouvelle API. Anciens états d'attente Phase4 historiques.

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

> **Project:** MAINTiDOC  
> **Scope:** AI Coding Agents, Assistant Models, and Human Engineering Contributors  
> **Authority:** Project Governance Lead & Technical Architecture Lead  
> **Source of Truth:** `Projet IA Générative Multi Modale V2.pdf` (SHA-256: `961370e018fa7b9a1e8193e843522128e564de602e3fbec3c006d0fc6071c496`)

---

## 1. Purpose & Scope

This document defines the mandatory operating policies, governance standards, and execution workflows for any AI coding agent or contributor interacting with the **MAINTiDOC** repository.

Every contributor and automated agent must operate under a strict **documentation-first, evidence-based methodology**.

---

## 2. Core Governance Rules

### Rule 1: Official PDF is the Primary Source of Truth
The official project specification is:
**`Projet IA Générative Multi Modale V2.pdf`** *(10 pages, Integrative Project Cahier des charges)*.

- Never invent business requirements, capabilities, or user roles.
- Never extrapolate features beyond what is documented in the PDF.
- Preserve the exact nuances of the PDF: distinguish between a proposed scope (*périmètre proposé*), a possible choice (*choix possible*), an illustrative example (*exemple illustratif*), a proposed objective (*objectif proposé*), and a hypothesis to benchmark (*hypothèse à benchmarker*).

### Rule 2: Two-Dimensional Traceability & Normative Framework
Every statement, requirement, and architectural note must be categorized across **two independent dimensions**:

1. **Provenance & Authority Dimension (Origine & Autorité) :**
   - `FROM PDF`: Explicit information directly stated in the official PDF specification (must cite section and page).
   - `DERIVED`: Reasonable engineering deduction directly derived from PDF requirements (must cite rationale and parent requirement IDs).
   - `PROPOSED`: Local option, candidate architecture, or design alternative not yet formally approved.
   - `TBD / OPEN QUESTION`: Genuinely undefined information requiring future clarification or benchmarking.

2. **Normative Force Dimension (Force normative) :**
   - `MANDATORY`: Strict, non-negotiable requirement or system invariant.
   - `TARGET`: Explicit quantitative or qualitative objective to achieve.
   - `INDICATIVE`: Informative value, scale estimate, or project guideline.
   - `OPTIONAL / CANDIDATE`: Candidate architectural or technological choice explicitly proposed as a non-binding option.
   - `BENCHMARK_HYPOTHESIS`: Hypothesis to benchmark and validate empirically before final commitment.

> **Critical Rule:** Being mentioned in the PDF does **NOT** automatically make an item mandatory. The exact wording and nuance of the PDF must be preserved:
> - LangGraph → `FROM PDF` + `MANDATORY`
> - Qdrant / BGE-M3 / MinIO → `FROM PDF` + `OPTIONAL / CANDIDATE`
> - GPU 24 Go (PDF §11) → `FROM PDF` + `REFERENCE / INITIAL PLAUSIBILITY HYPOTHESIS` (Not available on current project hardware; not the MAINTiDOC local deployment target; actual prototype hardware is RTX 3070 Laptop GPU 8 GB VRAM, 32 GB RAM)
> - p95 < 30 s / citations ≥ 90 % → `FROM PDF` + `TARGET`
> - planning 6 semaines → `FROM PDF` + `INDICATIVE`

### Rule 3: Strict Scope Definition & Absolute Exclusion of Machine Piloting
- **Target Users:** Maintenance technicians and maintenance managers (*FROM PDF §2, P.1*).
- **Inputs:** Questions in French, photographs, and PDF technical manuals (*FROM PDF §2, P.1*).
- **Outputs:** Sourced answers, clarifications, and ticket drafts (*FROM PDF §2, P.2*).
- **External Tool:** Demonstration maintenance service accessible via MCP (*FROM PDF §2, P.2*).
- **Sensitive Action:** Ticket creation via MCP only after explicit human approval (*FROM PDF §2, P.2*).
- **Data Nature:** Synthetic or authorized documents; fictional users and tickets; personal data anonymized/removed (*FROM PDF §2, P.2*).
- **Explicit Exclusions:**
  - **NO machine piloting or equipment control** (*FROM PDF §1, §2, P.1-2*).
  - **NO autonomous interventions** (*FROM PDF §2, P.2*).
  - **NO guaranteed diagnostics** (*FROM PDF §1, §2, P.1-2*).
- **Ungrounded Additions Removed:** Real-time industrial telemetry, automated physical inventory, direct ERP integration, and external physical diagnostic tools are strictly **OUT OF INITIAL SCOPE**. If mentioned, they must only be labeled as `PROPOSED — Out of Scope Future Extensions`.
- **Absolute Safety Boundary:** Human approval **NEVER** authorizes physical machine control or autonomous execution (*FROM PDF §1, §2, P.1-2*).

### Rule 4: Documentary Grounding vs. "Zero Hallucination"
- Absolute promises of "zero hallucination" are forbidden as unprovable. They are replaced by obligations of **documentary grounding**, **systematic reference verification**, and **mandatory clarification or abstention** (*FROM PDF §1, §4.2, §8, P.1, P.4, P.5*).
- The system must explicitly distinguish:
  1. Information established by source documents.
  2. Visual observations from images.
  3. Unconfirmed hypotheses (*FROM PDF §8, P.5*).
- **Mandatory Clarification or Abstention Gates:**
  1. Photograph is unreadable or equipment is non-identifiable (*FROM PDF §8, P.5*).
  2. No relevant source is accessible or sources are insufficient (*FROM PDF §8, P.5-6*).
  3. Documents contradict each other (*FROM PDF §8, P.6*).
  4. Request presents a risk exceeding the documentary assistance role (*FROM PDF §8, P.6*).
- Never display invented confidence percentages (*FROM PDF §8, P.6*).
- Citations must point to actually retrieved pages and figures and must genuinely support the associated claims (*FROM PDF §4.2, P.4*).

### Rule 5: Reference Architecture & Candidate Technologies Alignment
The reference architecture is defined by the PDF flow (*FROM PDF §3, P.2*):
`Web UI (Question + Photo) → FastAPI (Auth) → LangGraph (Workflow) → LangChain (RAG/Prompting/Validation) → Open-weights VLM + Multimodal RAG (Text/Visual Search, Adapted Reranker) + MCP Server (History, Ticket with approval) → Reference Verification → Sourced Answer / Clarification / Human Validation`.
- Candidate technologies listed in PDF Section 3 (Qwen2.5-VL-7B-Instruct, Transformers/vLLM, Qdrant, BGE-M3, CLIP-compatible visual encoder, PyMuPDF, local OCR, PostgreSQL, MinIO, Streamlit, MLflow, Docker Compose) are **possible choices** (*choix possibles*), not definitive locks. They are verified, benchmarked and recorded in ADRs for the phase that uses them, before the relevant implementation scope is approved.
- Do NOT impose microservices, gRPC, WebSocket, Kubernetes, mobile native apps, air-gap, or ReAct/Plan-and-Solve as PDF requirements.

### Rule 6: Targeted Adaptation (Fine-Tuning) Policy
- In the initial scope, the component to be adapted is **exclusively a small multilingual reranker** (*FROM PDF §5, P.4*).
- The Vision-Language Model (VLM) **remains strictly unchanged** (*FROM PDF §5, P.4*).
- Dataset: 800 to 1,500 verified examples (question, relevant passage, hard negative), split by document or equipment family (*FROM PDF §5, P.4*).
- Comparison: without reranker, original reranker, adapted reranker. All observed results must be published, even if adaptation shows no improvement (*FROM PDF §5, P.4*).

### Rule 7: Model Context Protocol (MCP) & Human Validation Protocol
- Exact tool signatures exposed by the demonstration maintenance MCP server (*FROM PDF §6, P.4-5*):
  - `get_equipment_history(equipment_id)`
  - `get_open_tickets(equipment_id)`
  - `create_ticket(equipment_id, title, description, approval_token)`
- Authorization checked server-side on every call (*FROM PDF §6, §9, P.5, P.6*).
- User must view and explicitly approve the exact ticket content prior to creation (*FROM PDF §6, P.5*).
- Approval is strictly bound to the user and exact content; any modification forces re-validation (*FROM PDF §6, P.5*).
- Idempotency key required to prevent duplicate ticket creation (*FROM PDF §6, P.5*).
- Token format, cryptographic signature, and validity lifetime remain `TBD / PROPOSED` (never invented).

### Rule 8: Mandatory AI Change Logging (`CHANGELOG.md`)
- A single, centralized project change log is maintained directly inside the MAINTiDOC project root: [`CHANGELOG.md`](CHANGELOG.md).
- Every significant change performed with AI assistance must append an entry to `CHANGELOG.md`.
- Use sequential change identifiers: `CHG-0001`, `CHG-0002`, `CHG-0003`, etc.
- Entries are append-only. Never rewrite historical entries. Past overstatements must be rectified by appending a new entry.

### Rule 9: Single Professor Roadmap & Phase Validation

- **Owner instruction — 2026-11-02 / MANDATORY local organization:** Use the professor's seven phases as the single operational roadmap in `PLAN.md`: (1) vector storage including ingestion, (2) retrieval, (3) agentic orchestration, (4) MCP, (5) security/governance, (6) evaluation/reranker adaptation, (7) deployment/final product. “Current state” is the baseline, not an extra numbered phase.
- `docs/` has seven phase folders plus transversal references and ADRs. Requirements, architecture, diagrams and tests support phases rather than creating additional numbered lifecycle gates.
- The former 20-step / 25-sprint framework is historical, superseded as operating order by the owner's explicit alignment instruction. PDF section numbers and the indicative six-week schedule remain unchanged; the professor's image does not create new PDF requirements or mandatory technologies.
- **Active phase:** Phases 1-6 VALIDÉES/LIVRÉES dans leurs portées documentées (CHG-0090/0110/0166/0184, accord Phase 5 du 21 novembre, CHG-0330). P6-S1 est clôturé par CHG-0214, P6-S2 par CHG-0230 et P6-S3 par CHG-0240. Le propriétaire retient le reranker original après la comparaison Searchline. P6-S4 est ouvert par CHG-0241 et clôturé par CHG-0329 avec limites enregistrées. **Phase 6 VALIDÉE/LIVRÉE par CHG-0330.** Phase 7 admissible pour cadrage avec le propriétaire, non démarrée (CHG-0203). La CI hébergée reste limitée par l'absence des données de test locales. OWNER OVERRIDE CHG-0110 : plafond global60s retiré localement ; prescription PDF conservée sans conformité globale/p95/qualité inventée.
- For each phase: required documents/decisions and human scope review before implementation; internal sprints, tests, demonstration, explicit human delivery review. Delivery approvals remain sequential 1→7; preparatory research in later phases does not approve them.
- Security, documentary access, provenance and testing apply from the first increment. Phase 5 consolidates controls; it does not postpone them.
- Immediate owner target: Thursday 2026-11-05, baseline + phase 1 demonstration. Completion must be evidenced, never assumed.

### Rule 10: Non-Destructive Operations & Prototype Preservation
- Do not perform destructive deletions or modifications without explicit, recorded justification.
- **Notice on Existing Implementation:** An exploratory prototype exists in `../lab2/MaintiDoc_SAN/`. This code must not be deleted, modified, or silently imported. Its compatibility must be reviewed before reuse in the relevant phase; the professor roadmap does not authorize silent import.

---

## Local Model Storage Policy

- **Owner instruction — 2026-12-22 / MANDATORY (CHG-0401, CHG-0402):** « Models are in C disk. » All model weights and caches are under `C:\models`. Code, tests and launchers resolve the root through `maintidoc.config` (`MAINTIDOC_MODEL_ROOT`, default `DEFAULT_MODEL_ROOT`); PowerShell uses `scripts/ops/Resolve-ModelRoot.ps1`. Never hardcode a drive letter outside `maintidoc.config`. No model download, duplicate cache or fallback outside the configured root. Hugging Face cache: `<model root>\huggingface\hub`. Python code-dependency caches for the model worker: `<model root>\cache` (`uv-maintidoc`, `e2e-python312`; copied from `D:` by CHG-0403, `D:` copy kept). This supersedes the `D:\models` instructions below, which stay as history.

- **Owner exception — 2026-11-02 / USER INSTRUCTION:** VLM weights may reside outside `D:\models`. This exception applies only to VLMs; embedding, visual-encoder and reranker storage/execution policies remain unchanged. Existing VLM locations need not be moved.

- **Historical (superseded 2026-12-22) — User instruction / MANDATORY local execution policy:** All non-VLM model weights and model caches must reside under `D:\models` now. This is an owner instruction, not a requirement attributed to the PDF.
- *(Historical, superseded 2026-12-22.)* Address local models through explicit `D:\models` paths; no model download, duplicate cache or fallback on `C:`. Hugging Face cache: `D:\models\huggingface\hub`.
- Reranker benchmark tools reject model paths outside the configured model root (formerly `D:\models`) and use local files only. Preserve historical execution metadata as evidence; record relocations separately rather than rewriting past paths/results.

## Local-Only Planning Policy

- `docs/` is the owner's private organizational workspace, excluded by root `.gitignore`. Never stage, force-add, commit, or push it.
- Changes confined to private notes require local review and a local change-log entry, not a GitHub issue, branch, commit, PR, or merge.
- Runtime prompt templates under `prompts/` remain versioned application assets. Shared source, tests, scripts, configuration, README, and architecture information remain eligible for repository review.
- Root documents must be useful without private notes. If `docs/` is absent in a fresh clone, do not claim it was read, recreate private notes automatically, or invent approval. Use available shared context and request the owner's relevant requirements or review context when necessary.
- Private review gates still apply. The official PDF remains primary; local-only storage does not remove required project deliverables.
- Keep a separate local backup of private notes; they are not backed up by GitHub.

## GitHub Project Setup and Synchronization

Maintain one dedicated GitHub Project for this repository. Link it to this repository and keep its items scoped to this repository. Reuse the shared automation across repositories, with a separate project ID and configuration for each repository.

### Source of truth

Read the active roadmap, sprint plans, project status, and decision records before preparing a sync. Use the repository’s documented phase and sprint IDs. Flag missing IDs, conflicting statuses, and unclear dependencies for owner review. Preserve deferred and unauthorized work as documented.

### First setup

1. Identify the GitHub repository and find its existing dedicated Project. If no match is found, include project creation in the proposal. If multiple Projects match, ask the owner to select one.
2. Inspect existing views, fields, milestones, labels, issues, dependencies, and workflows. Prepare a proposal showing what will be created, updated, linked, or closed.
3. Obtain explicit owner approval before creating a Project or applying the first bulk import.
4. After approval, create or reuse one milestone per documented phase and one issue per documented sprint. Use checklists for sprint tasks. Include the objective, acceptance criteria, dependencies, and links to evidence appropriate for the repository’s visibility.
5. Configure three views: Board grouped by Status, Table for the full inventory, and Roadmap using documented dates. Leave unscheduled items undated. Add phase and sprint filters and track technical verification separately from human acceptance.

### Ongoing automation

- Run a read-only reconciliation whenever an active roadmap or sprint record changes. Report the proposed GitHub changes. Apply them after owner approval or under an explicitly approved recurring sync policy.
- Match issues by a stable sprint ID within this repository. Reuse existing issues, milestones, fields, and views. A repeat run with the same inputs should produce no changes.
- Map technically verified work awaiting owner acceptance to **Awaiting Validation**. Use **Blocked** for explicitly blocked work and record the prerequisite. Use **Backlog** for work that has yet to be authorized.
- Move a sprint to **Done** and close its issue only when explicit owner acceptance is recorded. Open the next sprint only when progression is explicitly authorized. Passing tests, merging a PR, or changing a Project field cannot grant acceptance or authorize progression.
- Keep repository-scoped auto-add enabled where available. Disable workflows that close issues from a status change or mark a sprint Done when a PR merges.
- Verify every applied change in GitHub. Report the Project link, created and updated items, closures, and any permission or tooling blockers. Keep private files, credentials, and sensitive evidence out of GitHub.

### Verified MAINTiDOC pilot and activation

- The verified read-only pilot is limited to P6-S1/#2 and P6-S2/#3 on [MAINTiDOC Project #5](https://github.com/users/itsghali/projects/5). Stable IDs and item IDs are pinned in `scripts/project_sync/mapping.json`. P6-S3/#4 and P6-S4/#5 are outside this workflow's scope.
- CHG-0209 records the historical local result of 610/611. CHG-0212 records the current **Testing** status on #2 and **Blocked** on #3. The Project update was applied manually. The [automatic preview](https://github.com/itsghali/MAINTiDOC/actions/runs/46014595790) confirmed both statuses match.
- `MAINTiDOC Reference Regression` runs the versioned 31-file reference suite and requires all 611 tests to pass. The sync checks the required workflow on the exact `main` revision before proposing **Awaiting Validation**. The [first run on the integrated revision](https://github.com/itsghali/MAINTiDOC/actions/runs/46013979411) failed because local manuals, catalogues and exports are unavailable on the public hosted runner.
- CHG-0213 records the owner's successful local reference run and its verified XML hash. This result supplies local technical evidence for P6-S1 closure review. The hosted CI gate remains unsatisfied.
- CHG-0214 records the owner's explicit P6-S1 closure and P6-S2 opening. The sync validates the transition projection and preserves the manual closure. The hosted run history remains separate from the owner's local regression and approval.
- Raw Phase 6 evidence remains local and is not included in GitHub; `scripts/project_sync/state.json` is the minimized versioned status projection. Local previews verify its SHA-256 values against available source records; Actions reports explicitly when it must use the projection without raw artifacts.
- The deployed workflow uses `MaintiDocSync`, `PROJECT_SYNC_ENABLED=true` and `PROJECT_SYNC_WRITE=false`. The owner must authorize the recurring write policy and provision a Project-write credential before setting `PROJECT_SYNC_WRITE=true`. The workflow never sets **Done** or closes issues.

---

## 3. Standard Reading & Operational Order

### Mandatory Reading Order (private docs only when present locally):
1. `AGENTS.md` (Global governance and constraints)
2. `README.md` (Project overview and navigation)
3. `ARCHITECTURE.md` (System context and candidate technologies)
4. `Plan.md` (Engineering planning and sprint structure)
5. `CHANGELOG.md` (Single centralized audit trail of modifications)
6. Active Phase Documentation and relevant transversal requirements under `docs/`
7. Official Specification PDF (`Projet IA Générative Multi Modale V2.pdf`)

### Standard Agent Workflow:
```text
Read task
   ↓
Read relevant documentation (following order above)
   ↓
Identify current professor phase (from PLAN.md & phase README.md)
   ↓
Check source requirements in official PDF (Page & Section)
   ↓
Make the smallest justified change (distinguishing FROM PDF / DERIVED / PROPOSED / TBD)
   ↓
Update relevant documentation
   ↓
Update single project CHANGELOG (CHANGELOG.md)
   ↓
Run appropriate validation
   ↓
Report exactly what changed (Application code modified: NO)
```

---

## 4. Enforcement & Compliance

Any contribution violating these rules (e.g., speculative coding, unsourced requirements, machine control assumptions, unverified confidence scores, missing changelog entries) must be rejected and reverted.

## État courant S2 — 2026-11-03

Accord de passage propriétaire « S2 now » enregistré (CHG-0061) : S1 clôturé dans sa portée présentée, S2 en cours. Essais documentaires S2 et régression S1 uniquement sur le vrai manuel Honeywell de 76 pages ; pas de nouveaux manuels synthétiques. Index persistants séparés texte/visuel avec lecture préfiltrée ; aucune validation de livraison S2, S3 non ouvert, phase 1 non validée. Détail local : docs/01_vector_storage/s2_execution.md ; guide partagé : scripts/phase1/S2_README.md.

## Bilan courant P1-S2 — 2026-11-03

S1 clôturé par accord de passage « S2 now » (CHG-0061). S2 réalisé/testé exclusivement sur le manuel Honeywell réel de 76 pages : 20 tests PASS et démonstration, 1457 points texte/184 visuels, sources intactes, droits/préfiltrage et persistance après redémarrage des trois magasins. Réingestion stable, mises à jour techniques et refus sûrs sous panne vérifiés. Clôture humaine S2 VALIDÉE (CHG-0064) ; S3 NON OUVERT, phase 1 NON VALIDÉE. Pas de RAG/ranking complet, VLM ou MCP livré par cet incrément. Guide partagé : scripts/phase1/S2_README.md ; rapport détaillé privé : docs/01_vector_storage/s2_execution.md, disponible uniquement localement. Les mentions précédentes d’attente S1 ou d’exécution S2 en cours décrivent les états historiques avant ce bilan.

## Clôture P1-S2 — 2026-11-03

Le propriétaire valide explicitement « Valider la clôture de P1-S2 » après présentation du bilan et des preuves. Révision testée recontrôlée : 20 PASS, démonstration Honeywell réelle, 1457 points texte et 184 visuels. P1-S2 VALIDÉ, 7/7 tâches terminées, CHG-0064. Les mentions précédentes d’attente S2 décrivent l’état historique avant cet accord. P1-S3 admissible selon la séquence, mais non démarré par cette clôture ; phase 1 toujours NON VALIDÉE.


## Ouverture P1-S3 — 2026-11-03

Autorisation propriétaire « go ahead for S3. » enregistrée CHG-0065, après clôture S2 CHG-0064. S3 en cours de réalisation/tests : reprise, révocation, concurrence et retour arrière sous droits actuels. Source documentaire unique Honeywell réel, aucun nouveau manuel synthétique. Clôture humaine S3 EN ATTENTE ; S4 NON OUVERT ; phase 1 NON VALIDÉE. Les mentions antérieures « S3 non ouvert » décrivent l'état historique. Guide partagé : scripts/phase1/S3_README.md ; rapport privé local : docs/01_vector_storage/s3_execution.md.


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

## Validation humaine de livraison Phase 1 — 2026-11-05 — CHG-0090

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire approuve explicitement « phase 1 terminé ». **PHASE 1 (Industrialiser le stockage vectoriel) EST FORMELLEMENT VALIDÉE ET LIVRÉE** dans son périmètre documenté.

- **Sprints P1-S1 à P1-S4 validés :** 77 scénarios effectifs consolidés (CHG-0076), accord S4 (CHG-0077), et décision distincte de livraison de la Phase 1 validée. La tâche T06 de P1-S4 est intégralement clôturée (6/6 tâches achevées).
- **Socle validé :** Ingestion native et scannée (PyMuPDF, docTR GPU), métadonnées/droits PostgreSQL, objets MinIO, index texte/visuel Qdrant (BGE-M3 / CLIP), persistance, reprise, sauvegarde et restauration vérifiées.
- **Ouverture de la Phase 2 :** La **Phase 2 — Améliorer la recherche** est désormais **OUVERTE / ADMISSIBLE** pour le cadrage des exigences, la rédaction des ADRs et le démarrage des sprints P2-S1+.
- **Décision consignée dans :** `data/phase1/s4/final02/phase1-delivery-approval.json`.

**Code applicatif modifié dans cette validation : NON. Tests/benchmarks relancés : NON. Staging/commit/push : NON.**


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
