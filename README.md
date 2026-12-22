# MAINTiDOC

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

## Extension sécurité, confidentialité et conformité — décision propriétaire du 2026-12-08

**OWNER INSTRUCTION / MANDATORY (périmètre):** « add all of security suggestions in phase 5 ». Les validations historiques P5-S1–S4 et la livraison CHG-0199 restent valides uniquement dans leur portée initiale. **P5-S5 (`#28`) VALIDÉ (`CHG-0336`) ; P5-S6 (`#29`) VALIDÉ (`CHG-0339`) ; P5-S7 (`#30`) EN PAUSE (`CHG-0341`, différé après Phase 7) — repris (`CHG-0346`) puis VALIDÉ (`CHG-0347`) ; livraison étendue Phase 5 NON DÉCIDÉE.** **Décision propriétaire (`2026-12-19`, `CHG-0341`) :** le cadrage de la Phase 7 peut démarrer dès maintenant (Phase 7 non ouverte) ; P5-S7 et la livraison étendue Phase 5 sont différés après la Phase 7. La requalification live des correctifs P5-S6 reste une limite ouverte enregistrée. Voir [périmètre détaillé](scripts/phase5/SECURITY_EXTENSION.md) et [état S7](scripts/phase5/S7_README.md).


## Appel vidéo temps réel obligatoire en Phase 7 — CHG-0201 — 2026-11-21

**OWNER INSTRUCTION / MANDATORY.** Instruction propriétaire exacte : « non appel video is a must ». L'appel vidéo interactif en direct (`EXT-INT-010`) est acté comme une exigence obligatoire pour l'interface finale en Phase 7 (Web, Desktop, Mobile). L’opérateur montre l’équipement à la caméra et pose sa question à voix haute. L’agent répond oralement avec des citations et des schémas consultables selon les droits. L’interface présente l’aperçu du ticket de démonstration si sa préparation est demandée. Cadrage documentaire mis à jour dans `scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md`. Phases 6 et 7 non ouvertes.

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

## Telegram, voix et avatar — cadrage CHG-0189

Cible demandée par le propriétaire : chat, appel vocal et avatar parlant directement dans l’interface MAINTiDOC commune **web/desktop/mobile** ; Telegram en canal complémentaire. Pile frontend déjà prévue : React + TypeScript + Vite + Tauri 2 ; frontend final et nouvelles fonctions non livrés. [Revue d’intégration](scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md) : état réel du code, intégration recommandée, sécurité, critères et matrice des documents à compléter. Demande locale `PROPOSED / TARGET`, technologies média candidates ; P5-S2 seul ouvert, aucune ouverture de Phase 6/7. Documentation seule.


## Validation P5-S1 et ouverture P5-S2 — CHG-0187 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide P5-S1 ; ouvrir S2. » S1 VALIDÉ dans la portée CHG-0186 :484tests,18contrôles HTTP/MCP réels, émetteur RSA fictif et limites conservées. Empreintes code/preuves recontrôlées identiques ; accord `data/phase5/s1/human-approval.json`. T05 clôturée,5/5 tâches S1 ; aucun test/modèle relancé pour cet accord, aucun ticket réel approuvé.

**P5-S2 seul OUVERT** : Keycloak réel, identité documentaire/recherche/affichage/sessions et interface. Tests/démonstration puis validation humaine avant S3. S3/S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. États antérieurs d'attente S1 historiques.

## P5-S1 testé — CHG-0186 — 2026-11-16

**59nouveaux tests PASS ; régression consolidée484PASS**, zéro échec/erreur/skip. Démonstration vrai HTTP → vrai MCP :18contrôles PASS (identités, signatures, refus, révocations, panne),0modèle/0création. Frontière FastAPI en lecture seule, droits courants et liaison MCP individuelle ; émetteur RSA de test FICTIF, pas de connexion Keycloak réelle. Interface Streamlit existante toujours propriétaire local de confiance ; raccordement identité/documentaire/UI en S2. Deux dépendances ajoutées, aucune remplacée ; anciens fichiers applicatifs/tests/prompts et trois PDF sources recontrôlés inchangés. [Guide et limites](scripts/phase5/S1_README.md), preuves `data/phase5/s1/review.json`.

T01–T04 achevées ; **T05 validation humaine EN ATTENTE**. S2–S4 NON OUVERTS ; Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Échec d'import initial et régression interrompue conservés, aucun verdict global fabriqué. Code applicatif modifié : OUI, nouveau module sécurité isolé ; aucun modèle/poids/source/index ni parcours UI existant modifié. Aucun staging/commit/push.

## Livraison Phase4 et ouverture P5-S1 — CHG-0184/0185 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide la livraison Phase 4 ; ouvrir P5-S1. » Phase4 VALIDÉE/LIVRÉE dans la portée du dossier partagé, S1–S4 et compléments CHG-0181/0183, limites publiées conservées. Empreintes des preuves historiques et du complément applicatif recontrôlées ; accord `data/phase4/phase4-delivery-approval.json`, snapshot courant séparé. Les412/425tests restent historiques sur leurs révisions ; aucun test/modèle relancé pour l'accord. T05 P4-S4 intégralement clôturée,5/5 tâches. Aucun ticket réel approuvé.

Instruction exacte : « Phase 5 sprint by sprint. don t go next sprint until tested and I validated ». **P5-S1 seul OUVERT**, frontière FastAPI authentifiée, identité et droits serveur, lectures MCP. [Cadrage partagé](scripts/phase5/SCOPING_REVIEW.md), [décisions S1](scripts/phase5/S1_DESIGN.md). Tests/démonstration puis validation explicite avant S2. P5-S2–S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Streamlit existant reste démonstration locale de confiance ; aucune sécurisation globale déduite de la nouvelle API. Anciens états d'attente Phase4 historiques.

**Catalogue maintenance nommé — CHG-0183 :** cinq fiches fictives liées aux références des manuels, sélection par nom et identifiant rempli automatiquement. Searchline Excel utilise `DEMO-GAZ-001`. [Correspondances et utilisation](scripts/phase4/CATALOGUE_README.md). Anciennes fiches/tickets conservés ; recherche documentaire globale et approbation exacte inchangées. Livraison humaine Phase4 toujours en attente.

## Clôture humaine P4-S4 — CHG-0179 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « approuve », réponse à la demande de clôture P4-S4 après CHG-0178. **P4-S4 VALIDÉ dans la portée présentée** :412tests PASS et parcours réel final achevé par reprise de sa pause, données/ticket fictifs et gestes AppTest TEST_ONLY ; toutes limites publiées conservées. Empreintes du code, du manifeste final et des preuves recontrôlées identiques, accord data/phase4/s4/human-approval.json ; aucun test/modèle relancé, aucun résultat historique FAILED/PENDING réécrit. Volet revue humaine S4 de T05 achevé ; **T05 reste partielle pour la décision distincte de livraison Phase4**, pas de5/5global affirmé. **Phase4 NON LIVRÉE, livraison humaine EN ATTENTE ; Phase5 NON OUVERTE.** Cet accord de sprint n'approuve aucun ticket réel. [Dossier de livraison](scripts/phase4/DELIVERY_REVIEW.md). Code applicatif modifié dans cette clôture : NON ; staging/commit/push : NON. Les anciennes attentes de clôture S4 décrivent l'historique.

## P4-S4 prêt pour revue humaine — CHG-0178 — 2026-11-16

**S1–S3 VALIDÉS. S4 :18 nouveaux tests, régression finale412PASS**, zéro échec/erreur/skip. Coupures de processus avant/après commit, concurrence, révocation, stockage et injections MCP contrôlés dans la portée publiée. Correction unique : refus connus du SDK conservés malgré leurs enveloppes d'erreurs, sans exposer les détails inconnus. Démonstration finale sur code figé achevée par reprise de sa pause : réponse Searchline sourcée, injection MCP isolée des prompts, accord AppTest TEST_ONLY puis un seul ticket FICTIF, reçu relu dans nouveau processus ;4appels modèle enregistrés dans le parcours initial,0nouveau lors de la reprise,3MCP au total. FAILED/anciens résultats intacts ; D: restauré par le propriétaire avant revalidation des sources/droits. [Dossier de livraison](scripts/phase4/DELIVERY_REVIEW.md), preuves data/phase4/s4/review.json. T01–T04 achevées ; T05 partielle, attend **clôture humaine S4 puis décision distincte de livraison Phase4**. Phase4 NON LIVRÉE, Phase5 NON OUVERTE. Code applicatif modifié : OUI, workflow.py seulement ; aucun modèle/poids/source/index modifié ni nouvelle dépendance. Limites locales et absence de qualification qualité/p95/photographique globale conservées.

## P4-S3 testé et démontré — CHG-0174 — 2026-11-16

**S1/S2 VALIDÉS CHG-0169/0172. S3 :18 nouveaux tests, régression finale394PASS**, zéro échec/erreur/skip. Parcours maintenance explicite raccordé au graphe et au vrai MCP : recherche globale, historique/tickets séparés des preuves, brouillon si demandé, pause, édition puis clic exact et création idempotente. Démonstration réelle modèles/magasins/Streamlit PASS : réponse Searchline citée, un ticket FICTIF créé par gestes AppTest TEST_ONLY, reprise depuis nouveau processus sans nouvel effet. Dernier changement limité à l'affichage des demandes arrêtées avant lecture :394tests et refus UI réel final0modèle/0MCP PASS ; nominal neuronal conservé sur sa révision précédente, pas réexécuté après ce changement d'affichage. Aucun accord humain d'un ticket réel prétendu. [Guide S3](scripts/phase4/S3_README.md), preuves data/phase4/s3/review.json. Base UI locale fictive prête, aucun ticket nouvellement créé dans cette base utilisateur. T01–T04 achevées ; T05 attend validation humaine. **S4 NON OUVERT, Phase4 NON LIVRÉE.** Code applicatif modifié : OUI ; modèles/poids/sources/index et backend stockage inchangés, aucune nouvelle dépendance.

## P4-S2 testé et démontré — CHG-0171 — 2026-11-15

**S1 VALIDÉ CHG-0169, 5/5 tâches. S2 : 30 nouveaux tests, 53 ciblés avec S1, régression consolidée376PASS**, zéro échec/erreur/skip. Trois outils MCP exacts en mode création opt-in ; approbation interne de confiance liée au contenu/utilisateur/révision/droits, jeton opaque et idempotence transactionnelle. Démonstration réelle stdio : deux processus concurrents créent un seul ticket FICTIF TEST_ONLY, reconnexion retrouve le même ; altération/édition-retour/révocation-restauration refusées. Gestes d'approbation simulés, aucun accord humain d'un ticket réel déduit ; UI/graphe maintenance restent S3. Durée locale candidate300s, pas prescription PDF. [Guide S2](scripts/phase4/S2_README.md), preuves data/phase4/s2/review.json. T01–T04 achevées ; T05 validation humaine EN ATTENTE. **S3/S4 NON OUVERTS, Phase4 NON LIVRÉE.** Code applicatif modifié : OUI, module maintenance isolé ; socle documentaire/modèles/sources/index inchangés, aucune nouvelle dépendance.

## P4-S1 testé et démontré — CHG-0168 — 2026-11-15

**P4-S1 : 23 tests dédiés PASS ; régression consolidée 346 PASS, zéro échec/erreur/skip.** Démonstration réelle client/serveur MCP stdio PASS : catalogue exact de deux lectures, historique/tickets fictifs, vide, refus, révocation à chaud, panne et création refusée. Identité de lancement locale de confiance ; pas d'authentification HTTP ni de création/jeton livré. 131/132 empreintes du socle Phase3 inchangées, seule pyproject.toml ajoute la dépendance MCP ; dix preuves antérieures intactes. Premier échec de lancement du processus conservé puis corrigé ; sept dépendances ajoutées, aucune remplacée. [Guide autonome](scripts/phase4/S1_README.md), preuves data/phase4/s1/review.json. T01–T04 achevées ; T05 attend validation humaine. **S2–S4 NON OUVERTS ; phase4 NON LIVRÉE.** Code applicatif modifié : OUI, nouveau module MCP isolé ; aucun modèle/source/index ni parcours UI existant modifié.

## Livraison humaine Phase 3 — CHG-0166 — 2026-11-15

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « phase 3 validé ». **Phase 3 VALIDÉE / LIVRÉE dans le périmètre documenté et testé**, S1–S4 et compléments documentaires/recherche globale, LangSmith et simplification UI, avec les limites publiées. L’accord de phase couvre la revue du complément P3-C1 présentée comme encore attendue ; T05 de P3-S4 intégralement clôturée, 5/5 tâches. Les tests historiques portent sur leurs révisions ; les 31 tests ciblés CHG-0164 ne constituent pas une nouvelle régression complète ni une nouvelle inférence réelle. Aucun résultat qualité/p95/corpus final/IAM HTTP ou qualification globale LangSmith supplémentaire déduit. Historique/équipements/gestes maintenance Phase 3 restent TEST_ONLY ; aucun ticket ni jeton MCP créé.

Décision liée aux empreintes des preuves existantes et à un instantané du code courant : `data/phase3/phase3-delivery-approval.json`. Historiques FAILED/PENDING et accords précédents intacts ; aucune égalité de toutes les révisions historiques affirmée. **Phase 4 admissible pour cadrage/revue des décisions ; implémentation non démarrée par cet accord.** Intention de serveur MCP conservée CHG-0165. Les anciennes mentions d’attente de livraison Phase 3 sont historiques. Code applicatif modifié : NON ; tests/modèles relancés : NON ; staging/commit/push : NON.

**Interface simplifiée — CHG-0164 :** panneau « Réglages de l’assistant » retiré. Profil de ressources et recherche visuelle déterminés automatiquement côté application ; seules la question et la photo éventuelle sont demandées. Les anciens paramètres du navigateur ne modifient pas ce profil.

**Portée globale — CHG-0162 :** aucun PDF présélectionné ; les questions, y compris les listes, interrogent tous les index actifs autorisés avant sélection des sources. Explorateur vide par défaut et sans effet sur la question. Descriptions PDF extractives courtes consultables sur demande, sans routage exclusif ni nouveau modèle/index. [Détails](scripts/phase3/ISSUE_LISTS_README.md).

**Choix documentaire automatique et listes de problèmes — CHG-0160 :** aucune sélection de PDF avant une question ; exploration conservée repliée. Les listes structurées reconnues ont un parcours extractif cité, avec portée et limites explicites. [Fonctionnement, preuves et exemples](scripts/phase3/ISSUE_LISTS_README.md). Le parcours RAG/VLM reste celui des questions précises et des photos.

**LangSmith — résultat courant CHG-0157 (2026-11-15) : parcours documentaire réel vérifié avec export EU et relecture de 13spans.** Formulaire Streamlit/AppTest, réponse citée, rendu et reprise PASS ; 4appels modèle/0MCP. Modes et limites : [guide courant](scripts/phase3/LANGSMITH_README.md). Off par défaut ; activation dans le processus qui lance l'application. Les mentions de connexion SaaS non validée ci-dessous sont historiques. Ce test nominal ne vaut pas livraison humaine Phase3 ni qualité/performance globales.

## LangSmith disponible — CHG-0148

**Code observabilité intégré et testé, désactivé par défaut ; connexion SaaS non validée.** Modes off/local/langsmith, spans filtrés sur graphe/retrieval/worker/extraction, corrélation et évaluation offline livrés par CHG-0148. [Activation, tests et limites](scripts/phase3/LANGSMITH_README.md). BGE-M3 dense + BM25 → RRF → BAAI/bge-reranker-v2-m3 conservé. Les sections CHG-0147 ci-dessous décrivent le cadrage initial, désormais suivi de cette implémentation. Aucun accord de livraison humaine Phase3 déduit.

## LangSmith — complément Phase 3 planifié (CHG-0147)

**Documentation seule ; LangSmith non intégré.** Phase 2 porte la recherche ; Phase 3 porte l'orchestration et accueille ce complément d'observabilité/évaluation. Le pipeline courant reste **BGE-M3 dense + BM25 lexical → RRF → BAAI/bge-reranker-v2-m3**, exécuté sur le corpus autorisé via le graphe existant. Le SDK transitif installé ne signifie pas que le traçage fonctionne : l'adaptateur applicatif le désactive explicitement.

Le [plan P3-LS](scripts/phase3/LANGSMITH_PLAN.md) centralise versions officielles, configuration sans secret, redaction, spans/IDs, datasets FR/EN, métriques, baseline, mode local offline, tests, rollback et prompt d'implémentation. UI actuelle Streamlit ; FastAPI reste cible. S1–S4 validés et P3-C1 testé/démontré ; livraison humaine Phase 3 en attente. Les capacités générales décrites plus bas restent une architecture produit, pas une certification de livraison.

> **Local planning:** `docs/` contains the owner's personal organization and review notes and is excluded from Git. References to it below describe the local workspace, not files available in a clone. Runtime templates under `prompts/` remain versioned. Installation, operation, and shared deliverables must remain understandable without private notes. The official PDF remains primary.

> **Assistant documentaire multimodal et agentique pour la maintenance industrielle et technique**
> *Multimodal & Agentic Maintenance Documentation Assistant*

---

## 1. Project Overview

**MAINTiDOC** is an AI assistant engineered to assist maintenance technicians and managers in querying technical manuals, analyzing equipment photos, consulting intervention history, and preparing maintenance tickets with verifiable citations (*FROM PDF §1, P.1*).

### Core Capabilities (*FROM PDF §1, P.1*):
- **Multimodal Document Understanding:** Exploitation of maintenance manuals, procedures, tables, figures, and electrical/mechanical schematics.
- **Visual Anomaly Analysis:** Inspection of field photographs (e.g., control panel lights, nameplates, physical wear).
- **Agentic Workflows via Model Context Protocol (MCP):** Demonstration maintenance service providing equipment history, open tickets, and ticket creation.
- **Strictly Grounded & Cited Answers:** Responses citing exact pages and figures from authorized manuals, with reference verification.
- **Human-in-the-Loop Safeguards:** Mandatory explicit user approval before any ticket creation.

### Explicit Scope Boundaries (*FROM PDF §1, §2, P.1-2*):
- **Documentary Aid Only:** The system is an aid to maintenance technicians. It does not replace certified personnel or official safety protocols.
- **NO Machine Control:** The system does NOT operate or pilot any physical equipment.
- **NO Guaranteed Diagnostic:** The system does NOT guarantee diagnostics; visual similarity is insufficient to confirm a fault.
- **NO Autonomous Interventions:** No physical or state-changing action is triggered autonomously.
- **Ungrounded Additions Excluded:** Real-time industrial telemetry, automated physical inventory, and direct ERP integrations are outside the initial scope.

---

## 2. Official Source of Requirements

The sole primary source of truth for all business, functional, and architectural requirements is:

**`Projet IA Générative Multi Modale V2.pdf`**  
*(Integrative Project Specification / Cahier des charges — 10 pages)*
**SHA-256:** `961370e018fa7b9a1e8193e843522128e564de602e3fbec3c006d0fc6071c496`

### Core Principles of Truth & Traceability:
- **`FROM PDF`**: Explicit statements directly extracted from the PDF (with Section and Page citation).
- **`DERIVED`**: Rigorous engineering deductions supported by explicit rationale and parent requirements.
- **`PROPOSED`**: Candidate choices, architecture alternatives, or local options pending formal evaluation.
- **`TBD / OPEN QUESTION`**: Genuinely undefined parameters requiring benchmarking or committee clarification.

> [!NOTE]
> **Existing Prototype Notice:**  
> An early exploratory prototype exists in `../lab2/MaintiDoc_SAN/`. Compatibility with the validated architecture has not yet been reviewed. In accordance with project governance, no existing code is modified, deleted, or assumed as baseline until formally evaluated in the appropriate step.

---

## 3. Roadmap unique — phases du professeur

**Organisation locale adoptée par le propriétaire le 2026-11-02 (OWNER INSTRUCTION / MANDATORY).** Le [PLAN.md](PLAN.md) définit l’ordre, les critères, les sprints internes et les preuves. Les sections du PDF restent la référence des exigences ; le calendrier de six semaines reste indicatif.

**État actuel** : point de départ à vérifier sur le prototype exploratoire, puis :

1. **Industrialiser le stockage vectoriel.** Ingestion PDF native/scannée, extraction texte/tableaux/figures, OCR local, métadonnées et provenance, index textuel et visuel distincts, persistance et mise à jour.
2. **Améliorer la recherche.** Recherche hybride texte/image, fusion, reranker pré-entraîné, exploitation des tableaux/OCR, paquet de preuves, VLM inchangé et vérification des citations.
3. **Ajouter l’orchestration agentique.** LangChain et LangGraph : état, transitions, boucles contrôlées, clarification, stratégie outillée, prompts versionnés et sorties structurées.
4. **Connecter MCP.** Service de maintenance de démonstration : historique, tickets ouverts, préparation et création de ticket avec approbation humaine exacte.
5. **Sécurité, confidentialité et gouvernance.** Socle S1–S4 livré; extension S5–S7 prévue : RGPD/CNDP, durcissement OWASP et vérification intégrée. Voir [extension sécurité](scripts/phase5/SECURITY_EXTENSION.md).
6. **Évaluation et fine-tuning ciblé.** Jeu multi-scénarios, métriques recherche/réponses/citations/sécurité/performance, adaptation exclusive du reranker et publication avant/après.
7. **Déploiement et produit final.** Interface finale, intégration, déploiement reproductible, suivi/observabilité, retour arrière, documentation, limites et soutenance.

Chaque phase suit : documents et décisions nécessaires → revue humaine → développement par sprints → tests → démonstration → validation. Les contrôles de sécurité commencent dès le premier incrément.

## 4. Navigation documentaire

- [PLAN.md](PLAN.md) : référence opérationnelle unique, lisible sans notes privées.
- [AGENTS.md](AGENTS.md) : gouvernance et règles d’exécution.
- [ARCHITECTURE.md](ARCHITECTURE.md) : synthèse technique et décisions existantes.
- [CHANGELOG.md](CHANGELOG.md) : historique central append-only.
- [RISKS.md](RISKS.md) et [LIMITATIONS.md](LIMITATIONS.md) : risques et limites.
- `docs/` (local-only, ignoré par Git) : sept dossiers de phases, supports `transversal/`, registre `decisions/`, état actuel et index local. Disponible uniquement dans le workspace du propriétaire ; non requis pour comprendre cette roadmap partagée.

Les anciens 20 dossiers thématiques sont regroupés par phase ou conservés comme supports transversaux. Les anciens 25 sprints et l’image à 20 étapes sont archivés localement ; ils ne constituent plus des roadmaps actives. Les identifiants d’exigences, références PDF, décisions et mesures restent conservés.

---

## 5. Official Deliverables & Demonstration

### The 6 Mandated Deliverables (*FROM PDF §13, P.9*):
1. **Cadrage et architecture:** Objectives, perimeter, diagrams, data flows, and risk analysis ([`RISKS.md`](RISKS.md)).
2. **Dépôt documenté:** Source code, README, reproducible environment, prompts, scripts, and tests.
3. **Prototype:** Question + photo, sourced answer, MCP history, and approved ticket.
4. **Évaluation:** Test suite (~150 scenarios), annotations, metrics, and before/after adaptation comparison.
5. **Fiche de limites:** Authorized usages, risks, covered equipment, operational constraints ([`LIMITATIONS.md`](LIMITATIONS.md)).
6. **Démonstration:** Nominal scenario, ambiguity, prompt injection, access denial, and human approval.

### The 7 Demonstration Points (*FROM PDF §14, P.10*):
1. Ask a question accompanied by a photograph.
2. Display a grounded answer citing exact manual page and figure.
3. Consult equipment intervention history via MCP.
4. Prepare, preview, approve, and create a maintenance ticket via MCP.
5. Demonstrate clarification request when faced with an ambiguous or unreadable image.
6. Demonstrate automated blocking of forbidden access and prompt injection attempts.
7. Present system performance, reranker fine-tuning effect, and operational limitations.

---

## 6. Current Project Status

- **Phase active :** Phases1–4 livrées dans leurs portées publiées. P5-S1 validé, P5-S2 testé CHG-0191 ; validation humaine S2 attendue, S3/S4 non ouverts. Interface S2 de démonstration sécurité ; frontend final multiplateforme en Phase7. [Guide S2](scripts/phase5/S2_README.md).
- **Jalon demandé :** jeudi 5 novembre 2026, état actuel + ingestion et stockage vectoriel ; démonstration à préparer.
- **Exigences :** revue humaine en cours ; aucune approbation globale créée.
- **Phases 2–7 :** livraison non validée ; les décisions et benchmarks partiels restent conservés.
- **Intégration E2E technique :** CHG-0054 CLOSED ; revalidation corrective10/10, p95 chaud complet13,04s. Échec initial CHG-0052 conservé ; aucune livraison de phase/application approuvée.
- **Cette réorganisation :** code applicatif inchangé, aucun commit/push.

## Préparation documentaire phase 1 — 2026-11-03

**Dossier préparé pour revue humaine ; implémentation non autorisée par cette préparation, livraison non validée.** Contrats ingestion, métadonnées/ACL, générations et réingestion, persistance/reprise, corpus/gouvernance et plan de tests T01–T14 complétés. Les choix nouveaux restent proposés. Avant implémentation concernée : revue du périmètre et des conventions, confirmation des sources/groupes, versions/volumes et paramètres bornés. Aucun résultat de test P1 acquis. La revue des exigences reste en cours. Le jalon du 5 novembre reste à démontrer.

Dossier détaillé privé : `docs/01_vector_storage/preimplementation_review.md` ; disponible uniquement localement. Le plan partagé conserve les sept phases et les critères publics ; cette note ne crée aucune approbation.

## Ingestion applicative — sprint P1-S1

L’incrément local d’ingestion est disponible sous `src/maintidoc/ingestion/` : extraction native/OCR GPU, six métadonnées de provenance, conservation des sources PostgreSQL/MinIO et contrôle d’accès serveur. Générations EXTRACTED uniquement, aucun index/retrieval actif livré par S1. Démonstration sur fixtures synthétiques ; tests techniques et état courant dans le [guide S1](scripts/phase1/README.md). L’identité de démonstration est injectée côté service ; ce n’est pas encore une authentification HTTP/Keycloak intégrée. La validation humaine finale du sprint reste à enregistrer ; S2 non ouvert.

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


## Page de démonstration ingestion et indexation — 2026-11-04

Une seule page Streamlit locale permet d’importer et sélectionner un manuel,
puis de lancer son ingestion et son indexation réelles (CHG-0086, 2026-11-05).
Les éléments et points affichés correspondent à la source sélectionnée, lus via
les services sous droits actuels. Le premier Honeywell reste aussi consultable
avec son export historique explicitement daté du 3 novembre 2026.

Préparation et lancement depuis la racine :

```powershell
uv pip install --python .venv/Scripts/python.exe -r scripts/phase1/requirements-presentation.txt
.venv/Scripts/python.exe scripts/phase1/prepare_presentation.py
.venv/Scripts/python.exe -m streamlit run streamlit_app.py
```

Si l’export existe déjà, ne pas relancer sa préparation : l’exporteur refuse de
l’écraser. Ouvrir ensuite [la page locale](http://127.0.0.1:8501). Les données et la
sauvegarde privée nécessaires ne font pas partie d’une installation vierge ; les
conditions sont détaillées dans le [guide partagé](scripts/phase1/PRESENTATION_README.md).

La page est liée à `127.0.0.1`, sans publication publique. Le traitement demandé
démarre les magasins dédiés `maintidoc-ui-local` et réutilise les modèles CUDA
locaux sous D:/models. Profil fixe du propriétaire, sans authentification HTTP
finale. Le guide décrit les prérequis de phase1 et les limites de cette démonstration. S1–S4 validés ;
livraison globale phase1 toujours en attente, phase2 non ouverte. CHG-0082.


Évolution visuelle du 2026-11-05 (CHG-0083) : la même page reprend la structure de
l’exemple Streamlit fourni, avec configuration matérielle/modèles du projet en
barre latérale, inventaire filtrable, source et extraction côte à côte, puis points
d’index associés. Les figures sont les images embarquées d’origine, vérifiées par
empreinte. Le filtre d’inventaire est lexical ; les résultats restent enregistrés.


## Sources de maintenance — ajout du 2026-11-05

Le [catalogue local des manuels](data/benchmarks/maintenance/README.md) inclut désormais
le manuel Searchline Excel MAN0530 version 12, français (110 pages), ajouté à
l’identique sur instruction propriétaire. Ingéré et indexé le 2026-11-05 :110pages,
2440éléments,2270points texte et170visuels. Les preuves du premier Honeywell restent
inchangées. Aucun corpus final à deux familles ni livraison de phase déduit.


Import PDF disponible depuis le formulaire de la page (CHG-0085, 2026-11-05) :
choisir le fichier, confirmer l’usage autorisé, cliquer **Importer le PDF**.
Vérification, copie locale sans écrasement, catalogue et aperçu ; un doublon est
reconnu par son empreinte. Statut des nouvelles sources : importées, pas encore
ingérées ni indexées. Les résultats de démonstration existants restent séparés.
Après import, cliquer **Ingérer et indexer le manuel** dans **Manuel actif** pour
traiter la source sélectionnée. Searchline est déjà traité. Voir le
[guide](scripts/phase1/PRESENTATION_README.md) pour limites et stockage.


Import JPG/PNG disponible (CHG-0088) : panneau **Importer une image JPG/PNG**,
confirmation d’usage autorisé et aperçu. Copie locale vérifiée, limite20Mo/25millions
de pixels, doublons reconnus et registre distinct des PDF. **Import seulement :
analyse visuelle et indexation de cette image non exécutées.** Détails dans le
[guide](scripts/phase1/PRESENTATION_README.md).


## Assistant documentaire local — CHG-0091

La même page comporte **Question du technicien**, **Recherche visuelle CLIP**
facultative, photo jointe et **Indexer et rechercher**. Le parcours utilise les
choix du projet : BGE-M3 + BM25/RRF Qdrant, BGE-reranker-v2-m3 préentraîné, CLIP
séparé et Qwen3.5-4B Q8_0/Ollama. Réponse avec extraits/pages, observations et
clarification si les contrôles échouent. Le panneau de réglages historique a été
retiré par CHG-0164 ; profil désormais automatique. Guide : [assistant local](scripts/phase1/ASSISTANT_README.md).
Premier chargement parfois de plusieurs minutes ; aucun p95 produit validé par
les anciens benchmarks. Périmètre de démonstration demandé explicitement ; Phase1 validée séparément CHG-0090, phase2 ouverte ; aucune livraison phase2,
orchestration LangGraph ou MCP déduite.


## Validation de livraison Phase 1 — 2026-11-05 — CHG-0090

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire approuve explicitement « phase 1 terminé ».
**La Phase 1 — Industrialiser le stockage vectoriel est formellement validée et livrée** dans son périmètre documenté.

- **4 sprints internes validés :** P1-S1 (ingestion & traçabilité), P1-S2 (index Qdrant texte & visuel), P1-S3 (résilience & révocation), P1-S4 (sauvegarde & reprise isolée).
- **Preuves consolidées :** 77 scénarios effectifs vérifiés sous CHG-0076 sur le manuel Honeywell 76 pages réel et fixtures de contrôle ; réingestion du manuel Searchline 110 pages validée (CHG-0086).
- **Tâche T06 intégrale :** 6/6 tâches achevées.
- **Phase 2 — Améliorer la recherche :** Désormais **OUVERTE / ADMISSIBLE** pour définition des exigences, ADRs et démarrage des sprints P2-S1+.
- Décision et métadonnées d'accord consignées dans `data/phase1/s4/final02/phase1-delivery-approval.json`.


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


## Parcours local corrigé — 2026-11-10 / CHG-0129

Après import autorisé d’un PDF, ingestion et indexation démarrent automatiquement.
Le bouton **Poser la question** lance la demande ; **Consultation documentaire**
est le mode par défaut, sans identifiant équipement, historique ni brouillon.
La photo importée est présélectionnée ; son analyse attend la question.
En cas d’échec, **Réessayer la préparation du manuel** relance explicitement la préparation.
Le mode maintenance conserve ses exigences d’identité/historique ; MCP non livré.
Ces choix sont des instructions locales du propriétaire, pas de nouvelles exigences PDF.
Voir scripts/phase1/ASSISTANT_README.md. Statuts de livraison des phases inchangés.


## Instruction courante — parcours maintenance différé à Phase4 — CHG-0132 — 2026-11-10

**OWNER INSTRUCTION / MANDATORY locale.** Le propriétaire demande explicitement de laisser « identifiant équipement → historique → réponse → brouillon » jusqu’à la phase adéquate. **Exécution réelle de ce parcours différée à Phase4 — connexion MCP**, après cadrage/autorisation de cette phase ; ce report ne l’ouvre pas.

**Phase3 courante :** consultation documentaire uniquement dans l’interface : question/photo → recherche autorisée → réponse → vérification des références, clarification/abstention selon preuves et risque. Aucun identifiant équipement imposé ni sélecteur de parcours maintenance exposé. L’ancien état de navigateur ne réactive pas le parcours maintenance. Import PDF et préparation photo automatiques inchangés.

Les contrats, nœuds, sessions et tests internes de maintenance préparés en Phase3 restent conservés comme préparation technique / TEST_ONLY, pas comme dépendance de consultation ou fonctionnalité réelle livrée. Pas de suppression du code ou de réécriture des preuves historiques. Phase4 portera le raccordement réel de l’historique, tickets ouverts, brouillon puis approbation exacte avant création ; aucune création ni jeton MCP livré ici. Source PDF §6 p4–5 : historique « si nécessaire », ticket « si demandé » ; toute activation future précise son périmètre à la revue Phase4. Aucun nouveau choix technique obligatoire inventé.

Cette instruction remplace l’exposition des deux modes décrite CHG-0129/0131 : seul le mode documentaire est actuellement proposé. CHG-0111 et les démonstrations S1–S4 restent des faits historiques. S4 validé CHG-0128 ; livraison humaine Phase3 toujours en attente, Phase4 non ouverte. Les résultats252tests et147,594s CHG-0130 concernent la révision précédente ; vérification ciblée de la présente modification consignée séparément au journal.


## Pipelines courants et interface simplifiée — CHG-0134 — 2026-11-10

OWNER INSTRUCTION / MANDATORY locale. Référence partagée : `scripts/phase3/PIPELINES.md` (chemin depuis la racine). Phase3 : question/photo → accès/source active → recherche/reranking autorisés → génération → contrôle des citations/soutien → réponse ou clarification/abstention. Préparation PDF = socle Phase1, recherche = socle Phase2 ; aucune identité équipement imposée à la consultation. Phase4 : identité confirmée/historique si nécessaire, tickets ouverts, réponse vérifiée, brouillon si demandé, prévisualisation/approbation exacte puis création idempotente. Phase5 consolide sécurité/gouvernance sans différer les contrôles actuels ; Phase6 évalue/adapte exclusivement le reranker ; Phase7 produit/déploiement finaux. Conditions PDF §6 p4–5 conservées ; aucune ouverture/validation ultérieure déduite.

Streamlit : imports PDF/photo repliés, manuel actif, question/photo, réponse sourcée ; réglages assistant conservés seuls à gauche. Sessions et exploration repliées, métriques/inventaire/vecteurs absents de la vue par défaut. Imports autorisés et préparation automatique conservés. Les contrôles source/droits/citations, modèles et moteur documentaire ne changent pas. Anciennes captures et preuves décrivent leurs versions historiques ; livraison humaine Phase3 toujours en attente.


## Import unifié — CHG-0136 — 2026-11-10

OWNER INSTRUCTION / MANDATORY locale : un seul bouton « Ajouter un fichier », sans les deux phrases explicatives d’import. Le sélecteur accepte PDF/JPG/PNG ; détection par signature du contenu, puis validation complète existante du format/extension. Après sélection et confirmation d’usage autorisé : PDF enregistré/sélectionné et préparé automatiquement ; photo enregistrée/présélectionnée pour la question. Limites PDF50Mo/photo20Mo conservées. Empreinte/nom mémorisés par session pour éviter un rejeu au rerun ; changement de fichier ou nouvelle sélection explicite permet un nouvel essai. Aucun traitement sans autorisation, aucune analyse photo avant question.

« Consulter le document » donne accès à l’explorateur technique optionnel de pages/extraction/index ; il n’est pas nécessaire pour poser une question. Il reste replié, sans changement demandé de cette fonction. Réglages assistant conservés. Pipeline et états de phase inchangés.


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
