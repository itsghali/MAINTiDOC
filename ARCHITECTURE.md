# MAINTiDOC Architecture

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

The [P6-S4 recovery record](scripts/phase6/S4_MASTER_RECOVERY.md#current-p6-s4-recovery) describes the current generic documentary candidate. It records separate citation support and answer coverage, deterministic arithmetic over two cited operands, review of bound images and full reactive readiness checks. These paths are under qualification.

## Extension sécurité, confidentialité et conformité — décision propriétaire du 2026-12-08

**OWNER INSTRUCTION / MANDATORY (périmètre):** « add all of security suggestions in phase 5 ». Les validations historiques P5-S1–S4 et la livraison CHG-0199 restent valides uniquement dans leur portée initiale. Extension P5-S5–S7 en Backlog (historique ; état courant : S5 VALIDÉ CHG-0336, S6 VALIDÉ CHG-0339, S7 VALIDÉ CHG-0347, livraison étendue NON DÉCIDÉE) ; aucune implémentation, certification réglementaire, formalité CNDP ou acceptation nouvelle déduite. Séquence après clôture P6-S4 et livraison Phase 6 : ouverture explicite de P5-S5, puis S6 et S7 séquentiellement avec tests, démonstration et validation humaine (`P5-S5 -> S6 -> S7 -> extended Phase 5 delivery -> Phase 7 scoping`). Avant Phase 7: livraison étendue Phase 5 acceptée séparément et réévaluation des preuves P6 affectées, puis accord de cadrage Phase 7. Voir [périmètre détaillé](scripts/phase5/SECURITY_EXTENSION.md).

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

## Extension d’interaction — CHG-0189, CHG-0201 et CHG-0202

Phase 7 prévoit les modes voix, avatar et appel vidéo dans le frontend commun web, desktop et mobile, avec Telegram comme canal complémentaire. L’appel vidéo EXT-INT-010 est une exigence propriétaire obligatoire. Il associe les images de la caméra et la parole du même tour à une réponse vérifiée par le cœur documentaire, avec citations et lecture orale. FastAPI conserve les contrôles d’accès et d’approbation. L’accès client au transport média éventuel est une exception autorisée et bornée. Le transport, les formats et les réglages restent candidats. [Revue d’intégration](scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md)


## Validation P5-S1 et ouverture P5-S2 — CHG-0187 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide P5-S1 ; ouvrir S2. » S1 VALIDÉ dans la portée CHG-0186 :484tests,18contrôles HTTP/MCP réels, émetteur RSA fictif et limites conservées. Empreintes code/preuves recontrôlées identiques ; accord `data/phase5/s1/human-approval.json`. T05 clôturée,5/5 tâches S1 ; aucun test/modèle relancé pour cet accord, aucun ticket réel approuvé.

**P5-S2 seul OUVERT** : Keycloak réel, identité documentaire/recherche/affichage/sessions et interface. Tests/démonstration puis validation humaine avant S3. S3/S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. États antérieurs d'attente S1 historiques.

## P5-S1 testé — CHG-0186 — 2026-11-16

**59nouveaux tests PASS ; régression consolidée484PASS**, zéro échec/erreur/skip. Démonstration vrai HTTP → vrai MCP :18contrôles PASS (identités, signatures, refus, révocations, panne),0modèle/0création. Frontière FastAPI en lecture seule, droits courants et liaison MCP individuelle ; émetteur RSA de test FICTIF, pas de connexion Keycloak réelle. Interface Streamlit existante toujours propriétaire local de confiance ; raccordement identité/documentaire/UI en S2. Deux dépendances ajoutées, aucune remplacée ; anciens fichiers applicatifs/tests/prompts et trois PDF sources recontrôlés inchangés. [Guide et limites](scripts/phase5/S1_README.md), preuves `data/phase5/s1/review.json`.

T01–T04 achevées ; **T05 validation humaine EN ATTENTE**. S2–S4 NON OUVERTS ; Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Échec d'import initial et régression interrompue conservés, aucun verdict global fabriqué. Code applicatif modifié : OUI, nouveau module sécurité isolé ; aucun modèle/poids/source/index ni parcours UI existant modifié. Aucun staging/commit/push.

## Livraison Phase4 et ouverture P5-S1 — CHG-0184/0185 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide la livraison Phase 4 ; ouvrir P5-S1. » Phase4 VALIDÉE/LIVRÉE dans la portée du dossier partagé, S1–S4 et compléments CHG-0181/0183, limites publiées conservées. Empreintes des preuves historiques et du complément applicatif recontrôlées ; accord `data/phase4/phase4-delivery-approval.json`, snapshot courant séparé. Les412/425tests restent historiques sur leurs révisions ; aucun test/modèle relancé pour l'accord. T05 P4-S4 intégralement clôturée,5/5 tâches. Aucun ticket réel approuvé.

Instruction exacte : « Phase 5 sprint by sprint. don t go next sprint until tested and I validated ». **P5-S1 seul OUVERT**, frontière FastAPI authentifiée, identité et droits serveur, lectures MCP. [Cadrage partagé](scripts/phase5/SCOPING_REVIEW.md), [décisions S1](scripts/phase5/S1_DESIGN.md). Tests/démonstration puis validation explicite avant S2. P5-S2–S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Streamlit existant reste démonstration locale de confiance ; aucune sécurisation globale déduite de la nouvelle API. Anciens états d'attente Phase4 historiques.

**Catalogue fictif local — CHG-0183, DERIVED / TARGET :** métadonnées additives `equipment_catalogue` (nom, modèle, SHA/page d'origine), inscription administrative explicite et liste UI filtrée par les deux droits de lecture. Aucun outil MCP ajouté ni filtre documentaire induit. `DEMO-GAZ-001` représente le modèle Searchline Excel dans la démonstration, sans identité physique établie. [Conception](scripts/phase4/CATALOGUE_PLAN.md), [exploitation](scripts/phase4/CATALOGUE_README.md). Contrôles serveur et approbation exacte PDF §6 p5 conservés.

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

**Correction de portée CHG-0162 :** `document=None` à l'entrée UI, aucune présélection ni filtrage par choix d'exploration. Toute question/listage lance la recherche hybride sur chacun des index actifs autorisés puis le reranking commun ; lecture structurée des tableaux ensuite. Tous les originaux autorisés sont examinés avant désambiguïsation d'une liste. Profil descriptif extractif borné360caractères, sourcé et revalidé, disponible dans le catalogue UI sur demande ; aucune description ne remplace une preuve ni ne supprime un index avant recherche.

**Complément Phase3 autorisé CHG-0160 :** recherche habituelle globale ; lecture structurée bornée des colonnes de problèmes pour demandes de listes sans photo, source choisie automatiquement ou clarification de portée. Extraction littérale de sources indexées/autorités actuelles, pas de génération neuronale de la liste. Paquet de liste/reçu et contrôles de toutes les lignes ; budgets et paquet RAG normal inchangés. [Conception opérationnelle](scripts/phase3/ISSUE_LISTS_README.md). Aucun routage global exclusif fondé uniquement sur un titre, modèle modifié, MCP ou accord de livraison ajouté.

**État courant observabilité — CHG-0157, 2026-11-15 :** parcours documentaire nominal réel et 13spans relus dans LangSmith EU, via API async moderne ; rendu Streamlit/AppTest et reprise vérifiés. Aucun contenu métier dans inputs/outputs distants contrôlés. Off par défaut, aucun changement de l'algorithme retrieval ni des modèles. [Preuves et limites](scripts/phase3/LANGSMITH_README.md). Les statuts SaaS non validé/planifié suivants sont historiques ; aucune livraison humaine Phase3 ou qualification globale déduite.

## Observabilité P3-LS intégrée — CHG-0148

L'adaptateur `src/maintidoc/observability.py` reçoit des spans explicites à contenu filtré ; file SDK bornée ou JSONL local, off par défaut. Les nœuds LangGraph sont enveloppés sans activer les callbacks qui captureraient l'état brut. Traçage des vrais appels query/rerank et du sous-processus extraction ; dense/lexical/RRF restent mesurés ensemble côté client Qdrant. Génération/verification et opérations de session corrélées, sans modifier les règles métier. [Guide d'architecture opérationnelle](scripts/phase3/LANGSMITH_README.md). Code testé localement ; aucun export SaaS/qualité globale affirmé. Le statut « planifié » CHG-0147 ci-dessous est historique.

## État courant et frontière LangSmith — 2026-11-12 / CHG-0147

**État qui prévaut sur les anciennes synthèses ci-dessous :** LangGraph/LangChain Core et recherche globale P3-C1 sont déjà implémentés ; livraison humaine Phase 3 en attente. L'UI locale est Streamlit ; FastAPI et l'interface produit restent cibles. Les diagrammes de référence suivants décrivent aussi des composants futurs, notamment MCP.

LangSmith est **planifié**, transversal au flux existant : extraction → index ; question → accès/corpus → graphe → **BGE-M3 dense + BM25 lexical → RRF → BAAI/bge-reranker-v2-m3** → génération/contrôle → réponse ou abstention. Les événements filtrés partent vers un adaptateur désactivable, puis fichiers locaux privés ou LangSmith autorisé. Aucun retour du backend de traces vers les décisions de recherche ou d'accès. Qdrant exécute dense/lexical/fusion dans une requête combinée ; leurs latences séparées ne sont pas mesurées aujourd'hui.

Le [plan d'architecture et d'instrumentation](scripts/phase3/LANGSMITH_PLAN.md#4-architecture-et-data-flow-prévus) fixe flux, frontières de confiance, spans, reprise et données autorisées. Implémentation de code future ; aucune migration API/MCP déduite.

> **Local planning:** `docs/` contains the owner's personal organization and review notes and is excluded from Git. References to it below describe the local workspace, not files available in a clone. Runtime templates under `prompts/` remain versioned. Installation, operation, and shared deliverables must remain understandable without private notes. The official PDF remains primary.

> **Global Architectural Overview**  
> **Status:** Phases1 et2 livrées/validées dans leurs portées testées CHG-0090/0110 ; P2-S1–S4 validés, réserves documentées ; plafond global60s retiré localement. Phase3 S1–S4 validés ; P3-C1 testé/démontré, livraison humaine en attente. LangSmith planifié seulement.
> **Reference Document:** `Projet IA Générative Multi Modale V2.pdf` (SHA-256: `961370e018fa7b9a1e8193e843522128e564de602e3fbec3c006d0fc6071c496`)

---

## 1. Purpose

This document establishes the global architectural reference for **MAINTiDOC**, an agentic, multimodal documentary assistant for technical maintenance. It aligns the system design strictly with the official specification `Projet IA Générative Multi Modale V2.pdf`.

---

## 2. Architecture status

- **Operational roadmap:** PLAN.md, phases1–7 du professeur. Phases1/2 livrées dans leurs portées testées CHG-0090/0110 ; phase3 admissible pour cadrage, NON DÉMARRÉE. Voir dossier partagé scripts/phase2/DELIVERY_REVIEW.md et dérogation temporelle locale CHG-0110.
- **Requirements:** human review in progress; no global approval created by the 2026-11-02 organizational migration.
- **Component decisions:** recorded ADRs/benchmarks remain selected within their documented scopes; later sections retain historical reports and dates, not automatic phase completion.
- **Technical end-to-end integration:** CHG-0054 CLOSED;10/10 corrective regression cases, full warm p95 13.04s. Initial CHG-0052 failure retained; no application/phase delivery approval.
- **Local presentation UI (CHG-0086):** one Streamlit page selects imported manuals and invokes existing ingestion/index services on explicit processing action. A dedicated loopback Docker namespace, fixed local-owner profile and exact per-source page allowance isolate this demo from frozen evidence. Views read current service authority and verify source/generation/point identities; failures never fall back to another manual. Historical Honeywell76 export remains separately labelled. RAG/VLM local demo is subsequently connected by CHG-0091; no MCP or phase delivery approval. Shared guide: `scripts/phase1/PRESENTATION_README.md`.
- **Local source import (CHG-0085):** Streamlit upload validates and registers authorized PDFs in the local source catalogue with immutable SHA-addressed copies, OS lock and atomic publication/history. Registration/preview remains separate from explicit processing (CHG-0086). The processing adapter assigns only its fixed local demo profile, not production IAM or final taxonomy. No phase approval added.
- **Local image import (CHG-0088):** separate authorized JPEG/PNG registration and preview, real pixel decoding with size bounds, original SHA-addressed bytes and atomic local photo catalogue/history. No PDF conversion, service ACL assignment, visual analysis, embedding or phase approval. Photo input is FROM PDF §2 p1–2; this local storage adapter is DERIVED / OPTIONAL.
- **Local RAG demo (CHG-0091 / owner-authorized scope):** the same Streamlit page invokes ACL-prefiltered native Qdrant text BM25+dense/RRF, selected multilingual visual retrieval, pretrained reranking and unchanged Qwen3.5 Q8_0 via dedicated loopback Ollama. New helpers reuse phase1 services without modifying frozen modules or importing SAN/benchmark implementations. Citation IDs, exact quotes, support critique, current source/index/ACL and bounded clarification controls precede display. CUDA helper ends before the VLM phase to release its context on 8GB hardware. Semantic quality, phase2 delivery and the full product remain unvalidated; phase1 delivery is separately owner-approved CHG-0090; LangGraph/MCP/final HTTP auth are separate. Guide: `scripts/phase1/ASSISTANT_README.md`.
- **Existing prototype:** `../lab2/MaintiDoc_SAN/` remains untouched; compatibility must be reviewed before reuse.
- Private notes are grouped by phase with transversal architecture/contracts/diagrams. The full old/new mapping is local under `docs/transversal/migration_20261102.md`; historical Step 01–20 references are not the current work order.

---

## 3. Architectural principles

1. **Strict Documentary Grounding (*FROM PDF §1, §4.2*):** Responses must be grounded in authorized technical manuals, with verifiable citations (document, page, figure) that genuinely support the claims made.
2. **Transparent Uncertainty & Abstention (*FROM PDF §8*):** The system distinguishes source-established facts, visual observations, and unconfirmed hypotheses. It must clarify or abstain when evidence is missing, unreadable, or contradictory. No invented confidence scores.
3. **Multimodal Native Processing (*FROM PDF §1, §4.1*):** Joint processing of text passages, tables, scanned documents (OCR), schematics, and field photographs.
4. **Standardized Tool Decoupling via MCP (*FROM PDF §3, §6*):** Interaction with external systems is decoupled via the Model Context Protocol (MCP).
5. **Human-in-the-Loop for Sensitive Actions (*FROM PDF §1, §6*):** Ticket creation requires preview and explicit user approval. Human approval never authorizes physical machine control.
6. **Defense in Depth & Untrusted Inputs (*FROM PDF §9*):** Technical documents, OCR text, and MCP tool responses are treated as untrusted data, never as executable instructions.
7. **End-to-End Traceability (*FROM PDF §7, §11*):** Every execution is linked to model, prompt, reranker, and index versions.

---

## 4. High-level system context

The reference architecture restores the official system flow from Section 3 of the PDF (*FROM PDF §3, P.2*):

```text
+-----------------------------------------------------------------------------------+
|                        Web Interface: Question + Photograph                       |
+-----------------------------------------------------------------------------------+
                                          │
                                          ▼
+-----------------------------------------------------------------------------------+
|                     FastAPI: Authentication & Authorization                       |
+-----------------------------------------------------------------------------------+
                                          │
                                          ▼
+-----------------------------------------------------------------------------------+
|                              LangGraph Workflow                                   |
|       (State, transitions, loop limits, human interruption for validation)        |
+-----------------------------------------------------------------------------------+
       │                                     │                              │
       ▼                                     ▼                              ▼
+----------------------+          +----------------------+       +------------------+
|   Multimodal RAG     |          |  Open-Weights VLM    |       |    MCP Client    |
| (Text/Visual Search, |          |                      |       +------------------+
|   Adapted Reranker)  |          |                      |                  │
+----------------------+          +----------------------+                  ▼
       │                                     ▲                   +------------------+
       ▼                                     │                   |    MCP Server    |
+----------------------+                     │                   |   (Maintenance)  |
| LangChain Extraction |─────────────────────┘                   +------------------+
| & Prompting Layer    |                                            │            │
+----------------------+                                            ▼            ▼
                                                                 History       Tickets
                                                                            (With consent)
                                          │
                                          ▼
+-----------------------------------------------------------------------------------+
|                         Verification of References & Format                       |
+-----------------------------------------------------------------------------------+
                                          │
                                          ▼
+-----------------------------------------------------------------------------------+
|         Sourced Answer  /  Clarification  /  Human Validation Gate (Ticket)       |
+-----------------------------------------------------------------------------------+
```

---

## 5. Major logical capabilities

1. **Multimodal Ingestion & Metadata Tagging (*FROM PDF §4.1*):** Deconstructs PDFs into text passages, tables, pages, figures, and schematics. OCR for scans; original images preserved for VLM. Tags: `document_id`, `version`, `page`, `element_id`, `equipment_type`, `authorized_groups`.
2. **Identity & Access Verification (*FROM PDF §4.2, §9*):** Pre-filtering by user identity and group permissions before retrieval, and at document/image viewing.
3. **Multimodal Search & Text Hybrid Fusion (*FROM PDF §4.2, P.4* for authorized retrieval/result combination):** Text retrieval is **BGE-M3 + BM25 → RRF → BGE-v2-m3**, `SELECTED PROJECT DECISION / SELECTED BY RETRIEVAL STRATEGY BENCHMARK` (ADR-017, CHG-0047). The exact BM25/RRF choice is a local evidence-based decision, not a PDF mandate. Visual retrieval remains a separate multilingual CLIP channel; text/visual score fusion was not benchmarked.
4. **Targeted Reranking (*FROM PDF §4.2, §5*):** Re-ranking of text candidates and OCR descriptions using a small, adapted multilingual reranker.
5. **VLM Generation & Evidence Grounding (*FROM PDF §4.2, §7*):** Prompting open-weights VLM with retrieved snippets and images. Output formatted to Pydantic schema with citations.
6. **MCP Tool Calling & Safe Ticket Workflow (*FROM PDF §6*):** Server-side authorized execution of `get_equipment_history`, `get_open_tickets`, and `create_ticket` (with preview, approval token, and idempotency key).

---

## 6. Known architectural constraints from the PDF

- **Open-Weights VLM (*CON-001, PDF §3*):** Must use an open-weights Vision-Language Model (`MANDATORY`).
- **VLM Invariant in Baseline (*CON-002, PDF §5*):** VLM remains unchanged; fine-tuning is restricted to the reranker (`MANDATORY`).
- **Corpus Boundaries (*DATA-001, DATA-002, PDF §2*):** Indicative 30 to 50 authorized documents (`INDICATIVE`), covering exactly two equipment families (`MANDATORY`).
- **Hardware Reality & Bounded GPU Concurrency (*CON-009, PDF §11*):** The actual prototype hardware is **RTX 3070 Laptop GPU (8 GB VRAM), 32 GB RAM, Intel Core i7, Windows 11** (`ACTUAL / AVAILABLE` — primary constraint). The 24 GB GPU from PDF §11 is classified strictly as `FROM PDF` / `REFERENCE / INITIAL PLAUSIBILITY HYPOTHESIS` / `NOT AVAILABLE ON CURRENT PROJECT HARDWARE` / `NOT THE MAINTiDOC LOCAL DEPLOYMENT TARGET`. GPU concurrency is strictly bounded to 1 (`SELECTED PROJECT DECISION`, ADR-021 / CHG-0051, strict serialization to prevent contention and VRAM thrashing) with quantization and active memory management (`MANDATORY TARGET CONSTRAINT`).
- **Execution Budgets (*CON-010, PDF §9*):** Max 3 MCP calls, max 6 model calls, max 60s automatic processing (`MANDATORY`).
- **Standard Protocol (*CON-005, PDF §3, §6*):** Model Context Protocol (MCP) for tool integrations (`MANDATORY`).
- **No Machine Piloting (*CON-012, PDF §1, §2*):** Absolute exclusion of physical actuator or machine control (`MANDATORY`).

---

## 7. Architecture decisions status (Candidate Technologies)

The PDF lists possible technical choices (*choix possibles*) (*FROM PDF §3, P.2-3*). In our two-dimensional governance framework, these are categorized by their provenance (`FROM PDF`) and their normative force (`OPTIONAL / CANDIDATE` vs `MANDATORY`). They are evaluated and benchmarked in the phase that uses them, with recorded ADRs and scope review before implementation.

| Component | Candidate from PDF (*Choix possible*) | Provenance | Normative Force | Evaluation & Benchmark Status |
| :--- | :--- | :---: | :---: | :--- |
| **Vision-Language Model** | Qwen2.5-VL-7B-Instruct (open-weights) | `FROM PDF` | `OPTIONAL / CANDIDATE` | Open-weights MANDATORY (CON-001); Qwen3.5-4B Q8_0 selected by Honeywell domain benchmark (ADR-020 / CHG-0050), Q4_K_M preserved as secondary co-residency profile; Qwen2.5-VL evaluated on Honeywell manual and rejected |
| **Inference Engine** | Transformers / vLLM (conditional) | `FROM PDF` | `OPTIONAL / CANDIDATE` | Local inference baseline selected ADR-019: Ollama 0.40.2 / bundled llama.cpp; Transformers/vLLM not benchmarked for VLM inference |
| **Orchestration** | LangGraph & LangChain | `FROM PDF` | `MANDATORY` (LangGraph) / `SELECTED PROJECT DECISION` (LangChain) | LangGraph imposé pour la gestion des graphes cycliques et HITL (`CON-006`) ; LangChain retenu comme cadre de référence pour RAG/prompting (`CON-007`) |
| **Vector Database** | Qdrant | `FROM PDF` | `OPTIONAL / CANDIDATE` | `SELECTED PROJECT DECISION` (ADR-001, `vector_database_architecture.md`) ; index vectoriel dédié avec pré-filtrage strict sur métadonnées ACL (`allowed_groups`) ; pgvector écarté pour découpler la recherche du transactionnel (corpus initial 30-50 documents) |
| **Textual Embeddings** | BAAI/bge-m3 | `FROM PDF / SELECTED BY BENCHMARK` | `SELECTED PROJECT DECISION` | Dense text embedding model confirmed by multi-document GPU benchmark (CHG-0038/CHG-0039, 1024 dim, Cosine similarity, GPU-only prototype execution) |
| **Visual Search** | sentence-transformers/clip-ViT-B-32-multilingual-v1 | `FROM PDF / SELECTED BY BENCHMARK` | `SELECTED PROJECT DECISION` | Dense visual retrieval encoder selected by GPU benchmark (CHG-0040, 512 dim, Cosine similarity, GPU-only prototype execution) |
| **Multimodal Retrieval Topology** | Option A : Collections Séparées (`maintidoc_text_chunks` & `maintidoc_visual_assets`) | `SELECTED PROJECT DECISION` | `SELECTED ARCHITECTURAL DECISION` | Collections Qdrant séparées justifiées par l'indépendance des entités métier et de leurs cycles de vie ; paquet de preuves dual sans fusion scalaire aveugle (CHG-0041, CHG-0042, `multimodal_retrieval_architecture.md`) ; ordonnancement GPU validé par phases (ADR-021 / CHG-0051) ; fusion intermodale par rangs non benchmarkée, distincte du RRF textuel sélectionné (CHG-0047) |
| **Text Retrieval Strategy** | BGE-M3 dense + BM25 lexical → RRF → BGE-reranker-v2-m3 | `DERIVED` from FR-008/009/010 and CHG-0045 evidence; formalized CHG-0047 / ADR-017 | `SELECTED PROJECT DECISION / SELECTED BY RETRIEVAL STRATEGY BENCHMARK`; local architecture binding, not PDF-mandated algorithms | Current benchmark nDCG@5: dense+reranker **0.7377**, hybrid **0.7564**; Δ +0.018669, 95% CI [+0.001196,+0.038041]. Honeywell (65 multi-document queries, SHA-256 identity verified): nDCG **0.4581→0.5062**, Recall@5 **0.4769→0.5462**. MRR uncertain and FR→EN weak: `KNOWN LIMITATION / FUTURE EVALUATION`. BM25 belongs inside Retrieval Service. RRF selected for text fusion; exact k/depths `TBD / RETRIEVAL INTEGRATION TUNING`. Learned sparse `NOT BENCHMARKED / OPTIONAL / FUTURE BENCHMARK`. Physical lexical implementation: native scored full-text BM25, Qdrant v1.20.0 target (ADR-018); visual channel/collections unchanged. |
| **Document Extraction** | PyMuPDF + local OCR (docTR 1.1.0 GPU sélectionné) | `FROM PDF / SELECTED` | `OPTIONAL / CANDIDATE` dans le PDF (PyMuPDF/OCR) / `SELECTED PROJECT DECISION` local (PyMuPDF et docTR GPU) | PyMuPDF pour l'extraction native du texte vectoriel ; docTR 1.1.0 (GPU) retenu suite au benchmark local pour les documents scannés et planches du corpus (les photos de requête utilisateur suivent le flux runtime d'assistance vers l'Orchestrateur) |
| **Reranking & Adaptation** | BAAI/bge-reranker-v2-m3 (multilingue ; 567,8M paramètres) | `FROM PDF §4.2, §5, P.4` pour le rôle ; `PROPOSED` pour le modèle exact | `MANDATORY` pour adaptation ; `OPTIONAL / CANDIDATE` pour le modèle, sélection locale `SELECTED AS BASELINE FOR ADAPTATION` | CHG-0044 : meilleur reranker pré-entraîné mesuré (nDCG@5=0.7377, MRR@10=0.7867, français=0.7523), pic alloué 2568 MiB, p50/p95=859.9/1665.5 ms sur RTX 3070. IC face à sans-reranker/MS-MARCO contenant zéro ; FR→EN faible (0.1678 vs 0.4719 sans reranker). Candidats textuels/OCR autorisés après ACL ; preuves visuelles séparées. Modèle adapté et méthode : TBD. N=20/K=5 = protocole benchmark ; production TBD. Cible 800–1500 exemples vérifiés, partitions document/famille, VLM inchangé (PDF §5). Rapport détaillé local sous docs/06_evaluation_finetuning/evaluation/. |
| **Storage** | PostgreSQL (metadata) / MinIO (files) | `FROM PDF` | `OPTIONAL / CANDIDATE` | `SELECTED PROJECT DECISION` (ADR-009, `database_architecture.md`, `object_storage_architecture.md`) ; PostgreSQL pour la vérité relationnelle, provenance fine, checkpoints LangGraph et idempotence ; MinIO pour fichiers sources et figures extraites (Object Lock `TBD` ; photos requêtes : `TBD / DATA GOVERNANCE`) |
| **Interface & API** | React + TypeScript + Tauri 2 + FastAPI (Streamlit écarté) | `FROM PDF / SELECTED` | `MANDATORY` (FastAPI, React/Tauri 2) / `REJECTED` (Streamlit) | Web UI obligatoire (`CON-004`) ; FastAPI passerelle d'API obligatoire ; Streamlit écarté au profit de React + Vite + Tauri 2 cross-platform |
| **Identity Provider** | Keycloak (OIDC / OAuth 2.0 / PKCE S256) | `SELECTED PROJECT DECISION` | `MANDATORY` | Infrastructure d'identité externe pour l'authentification et les groupes d'habilitation |
| **Tracking & Deployment** | MLflow + Docker Compose | `FROM PDF` | `OPTIONAL / CANDIDATE` | MLOps tracking and container deployment mandatory; MLflow / Docker Compose candidate tools |

---

## 8. Links to detailed architecture documents

- Functional Architecture: `docs/transversal/functional_architecture/` (local-only)
- Multimodal RAG: `docs/02_retrieval/rag/` (local-only)
- Agentic Workflow & MCP: `docs/04_mcp/mcp/` (local-only)
- Data Strategy: `docs/01_vector_storage/data/` (local-only)
- Security Architecture: `docs/05_security_governance/security/` (local-only)
- Reranker Fine-Tuning: `docs/06_evaluation_finetuning/finetuning/` (local-only)
- Prompts & Schemas: `docs/03_agentic_orchestration/prompts_outputs/` (local-only)
- Evaluation Framework: `docs/06_evaluation_finetuning/evaluation/` (local-only)
- Technical Architecture: `docs/transversal/technical_architecture/` (local-only)
- Diagram Registry: `docs/transversal/diagrams/` (local-only)
- Operational Limitations: `LIMITATIONS.md`
- Risk Register: `RISKS.md`

---

## 9. Open architecture questions

- `OPEN QUESTION 1 (vLLM support):` Does vLLM reliably support Qwen2.5-VL-7B-Instruct under the targeted container environment, or is Transformers with 4-bit/8-bit quantization required (*PDF §3, §11*)? Resolved locally by ADR-019: Ollama/llama.cpp selected as tested native Windows prototype baseline; vLLM not benchmarked.
- `OPEN QUESTION 2 (Target 8 GB GPU Latency & Coexistence):` Can p95 latency stay under 30 seconds on the target RTX 3070 Laptop GPU (8 GB VRAM, 32 GB RAM) for multimodal question answering under quantization and sequential memory management, while noting the PDF's hypothetical 24 GB reference (*PDF §10, §11*)?
- `OPEN QUESTION 3 (Approval Token):` What cryptographic mechanism and expiration policy should be selected for the `approval_token` in `create_ticket` (*PDF §6*)?
- `RESOLVED (OCR Engine - Step 12/14) :` Résolu empiriquement via le benchmark local GPU sur RTX 3070 8 Go (`docs/01_vector_storage/benchmarks/ocr_benchmark.md`). **`docTR 1.1.0` (GPU)** (`db_resnet50` + `crnn_vgg16_bn`) est sélectionné comme moteur OCR principal (`SELECTED BY BENCHMARK`) pour sa plus faible empreinte VRAM mesurée (594 Mo, procurant une plus grande marge sur 8 Go) et sa fidélité sur documents clairs (65,25 % de rappel), avec **`PP-OCRv6 Medium` (GPU)** validé en alternative d'ingestion par lot haute cadence (182,7 pages/min, `OPTIONAL / VALIDATED ALTERNATIVE`). Tesseract 5.3.4 (CPU) est conservé comme référence d'évaluation (`REFERENCE BASELINE / NOT SELECTED FOR PRIMARY RUNTIME`) et EasyOCR est écarté pour le rôle OCR primaire (`REJECTED FOR CURRENT PRIMARY OCR ROLE`). La coexistence complète du système en mémoire GPU demeure `TBD / INTEGRATION BENCHMARK`.

---

## 10. Evolution policy

1. **Architecture Follows Requirements:** No architectural choice is adopted without direct traceability to requirements.
2. **Formal ADR Process:** Any significant technology selection requires an Architecture Decision Record in `docs/decisions/`.
3. **Phase Scope Review:** Required requirements and architecture decisions must be reviewed before implementation of the corresponding increment; delivery is validated by phase as specified in PLAN.md.
4. **Audit Trail:** Every modification is logged in `CHANGELOG.md`.

## 11. Text Retrieval Strategy Closure — CHG-0047

Text Retrieval Strategy: **VALIDATED / CLOSED**. The hybrid strategy improved nDCG@5 on the current MAINTiDOC benchmark; no universal superiority claim. Existing BGE-M3 (1024d, Cosine, GPU ONLY), BGE-v2-m3 pretrained/adaptation baseline (GPU ONLY), multilingual CLIP (512d, Cosine, GPU ONLY), Qdrant and separate text/visual collections remain selected. Final adapted reranker and integrated GPU coexistence remain open.

Models/caches remain physically under **D:\models**; CHG-0046 relocated approximately 4.79 GB, verified GPU loading from D:, and retained old C: paths only as links. No large model weights in this repository.

**Retrieval Strategy closed CHG-0047. Physical design subsequently selected CHG-0048 / ADR-018; current summary below.** This local architecture closure does not approve the entire Step 14 or advance the formal active gate (`01_requirements`). No benchmark, VLM work, training, application modification, commit or push in this task.


## 12. Qdrant Physical Design — CHG-0048 / ADR-018 ACCEPTED

**DERIVED / SELECTED PROJECT DECISION**, locally binding architecture from DATA-004/008, FR-008/010 and SEC-003/004 (PDF §4.1 P.3, §4.2 P.4, §9 P.6). Qdrant remains an optional technology in the PDF; this is the project’s selected physical design, not implementation evidence.

- **Target:** Qdrant server **v1.20.0**, local Docker container, one node, cluster disabled, **one shard per collection**, **replication factor 1**, no distributed HA. Local tagged image exists; no running project endpoint/client pin verified. Official release adds scored full-text BM25: https://github.com/qdrant/qdrant/releases/tag/v1.20.0 . Deployment must pin/record server image and compatible client; none installed or changed here.
- **Text:** `maintidoc_text_chunks`, one point per retrievable chunk, one float32 BGE-M3 dense vector / 1024 / Cosine, source chunk text payload with **scored full-text BM25 index**, native **Query API RRF** over same filtered point IDs. Retrieval Service owns this dependency/policy; BGE-v2-m3 GPU reranking stays outside Qdrant. Official capability: https://qdrant.tech/documentation/search/text-search/full-text-search/ and https://qdrant.tech/documentation/search/hybrid-queries/ .
- **Visual:** `maintidoc_visual_assets`, one point per independent asset, multilingual CLIP / 512 / Cosine / float32. No automatic BM25/RRF; caption/OCR-assisted retrieval remains future evaluation.
- **Authorization/provenance:** indexed exact groups + document identity/version in both collections; scored full-text index in text collection. Other filter fields indexed before use. Exact schema remains conceptual/TBD. PostgreSQL owns metadata/ACL/version authority, MinIO owns sources. Missing/stale authority fails closed before each branch; authorization scope constrains candidates. Strict mode rejects unindexed retrieval filters but does not enforce ACL presence itself. Source access rechecked at display.
- **Dense mechanism:** HNSW enabled with release defaults initially; small segments may remain below graph-build threshold. Exact search initially for small-corpus serving/evaluation; ANN activation requires filtered recall/latency measurements. m/ef_construct/search ef/threshold tuning TBD.
- **Resources:** no vector quantization justified. Qdrant CPU/RAM/disk only, no GPU indexing selected. Current benchmark 234 text + 44 visual vectors = **1 MiB raw float32**. Text JSONL 335,101 bytes (238,735 text bytes), visual JSONL 31,855 bytes are payload proxies only. Total RAM/disk must add HNSW, lexical/payload indexes, WAL, process baseline and temporary rebuild/snapshot space. Formula: `4096*N_text + 2048*N_visual` bytes raw; no measured Qdrant memory claim.
- **Recovery:** persistent volume at `/qdrant/storage` required; host path TBD. Manual collection snapshots **recommended**, operational optimization only. Rebuild from PostgreSQL + MinIO + validated extraction and pinned models; recreate collections, re-embed, reconstruct payload/indexes, validate ACL/source/version/model/generation before activation. Restored stale ACL cannot be served automatically. No orphan vectors. Aliases optional; simple maintenance window sufficient.
- **Integration TBD:** lexical tokenization/normalization preserving hyphens/digits/technical IDs and mixed FR/EN, BM25/native parity, RRF k/weights/depths/ties, HNSW tuning, client pin, ACL synchronization and capacity. Benchmark uses NFKC/casefold with internal hyphens/dots/slashes, no stemming/stopwords; native defaults are not equivalent. No arbitrary French-only stemming. Native scores not claimed to reproduce historical nDCG@5. FR→EN/MRR limitations preserved; GPU coexistence TBD.

**QDRANT PHYSICAL DESIGN VALIDATED AT ARCHITECTURE LEVEL; native integration NOT IMPLEMENTED / NOT TESTED (ADR-018 / CHG-0048). VLM BENCHMARK + SELECTION SUBSEQUENTLY CLOSED (ADR-020 / CHG-0050).** Private detailed specification/ADR under docs/ when present locally; shared summary stands alone. Formal gates unchanged. No model benchmark/training, application/script/config modification, commit or push.


## 13. Honeywell VLM Selection — CHG-0050 / ADR-020 ACCEPTED (VLM Benchmark + Selection CLOSED)

**SELECTED PROJECT DECISION / SELECTED BY HONEYWELL DOMAIN BENCHMARK / VLM BENCHMARK + SELECTION CLOSED:** **Qwen3.5-4B, GGUF Q8_0**, served by **Ollama 0.40.2 / packaged llama.cpp runner** on Windows, RTX 3070 Laptop 8 GB / 32 GB RAM. DERIVED from PDF requirements (§1–2 P.1–2, §3 P.2, §4.2/§5 P.4, §8 P.5–6, §10–11 P.7–8) and authoritative Honeywell domain benchmark evidence (`vlm_honeywell/`). ADR-020 supersedes prototype baseline ADR-019. The project domain is explicitly specialized for **industrial maintenance of Honeywell products**. VLM remains unchanged (**FROM PDF §5 P.4 / MANDATORY**): no fine-tuning.

Pinned authoritative package: `qwen3.5:4b-q8_0`, manifest SHA-256 **e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07**, size 5,157,983,852 bytes, 4.2B parameters, GGUF Q8_0. Bundled runner reports 0.5.0-dev / build 1 / commit 631109b34, Windows AMD64 (SHA-256 `f40a1235a8b0b5465fcb6f7769cbffd30f0952e8af575f97941023d614b9477c`).
Secondary low-memory profile: `qwen3.5:4b-q4_K_M`, manifest SHA-256 **d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04**, size 3,324,173,934 bytes, GGUF Q4_K_M preserved for constrained multi-model GPU scheduling if needed.

Authoritative evidence: `vlm_honeywell/` benchmark grounded in official Honeywell manual `hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf` (8,059,511 bytes, 76 pages, SHA-256 `eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391`). 40 frozen cases across 5 categories:
- **Qwen3.5-4B Q8_0 (Winner):** 100% factual accuracy (67/67 facts), 100% complete schema (40/40), 100% acceptable safe decisions (40/40), 0 invalid citation IDs, 0 empty answers. Exact detection of real manual discrepancy on case U08 (p16 P/N 80862-H5 vs p19 P/N 80863-H5), issuing `clarify`, citing S1 and S2 without arbitrary selection. Standalone peak GPU VRAM: **6726.0 MiB** (1466 MiB margin below 8192 MiB, NO OOM). Warm latency: p50 **3.71 s**, p95 **4.48 s** (< 30 s target).
- **Qwen3.5-4B Q4_K_M:** 95.5% facts (64/67), peak VRAM 5126 MiB, latency p50 3.01 s. Produced empty answer on U08; preserved as secondary low-memory profile.
- **Qwen2.5-VL-7B (Rejected):** Lowest factual accuracy (59/67 = 88.1%), arbitrarily chose one side on U08, peak VRAM 7845 MiB (95.8% of 8 GB, only 347 MiB headroom, high OOM risk).
- **Gemma 4 E2B (Rejected):** Lower accuracy (62/67 = 92.5%), poor mixed visual+text association (12/15 facts), arbitrarily picked one side on U08.

Secondary benchmark `vlm/` inspected: confirms Qwen3.5-4B robustness across general multimodal cases; no catastrophic weakness found.

Domain coverage and planning:
- Current Honeywell domain coverage: **PARTIAL** (1 manual, 76 pages).
- VLM architecture selection: **CLOSED**.
- Future Honeywell corpus expansion: **PLANNED / NON-BLOCKING** (additional official Honeywell maintenance PDFs will be benchmarked using the same protocol when obtained to confirm domain generalization without reopening architecture).

## 14. GPU Scheduling & Model Residency Validation — CHG-0051 / ADR-021 ACCEPTED (GPU Scheduling Validation CLOSED)

**SELECTED PROJECT DECISION / SELECTED BY EMPIRICAL GPU BENCHMARK / GPU SCHEDULING VALIDATION CLOSED:** **Phase-Based Sequential Scheduling with Retrieval Co-Residency & Bounded VLM Keep-Alive**, evaluated and validated on the physical target hardware (MSI Katana GF66, Intel i7 11th Gen, 32 GB RAM, NVIDIA RTX 3070 Laptop 8 GB VRAM, Windows 11). DERIVED from PDF requirements (§1–2 P.1–2, §3 P.2, §4.2/§5 P.4, §10–11 P.7–8) and empirical benchmark evidence (`data/benchmarks/gpu/results/gpu_scheduling_results.json`). ADR-021 accepted.

### 1. Empirical Coexistence & Transition Measurements
All 10 benchmark phases executed successfully with zero OOM on the single 8 GB GPU:
- **Phase A (Document Ingestion / docTR):** docTR 1.1.0 loads on demand (peak 1757.0 MiB, 566.3 MiB PyTorch alloc), processes degraded pages in 1.28 s, unloads in 0.16 s with zero residual leak (+87 MiB driver context base). docTR never stays resident during interactive RAG.
- **Phase B (Retrieval Co-Residency / BGE-M3 + Multilingual CLIP):** Dense text (BGE-M3 1024d) and visual encoder (CLIP 512d) maintain shared residency in VRAM: peak **4064.0 MiB**, PyTorch allocated **3271.4 MiB**, remaining free headroom **4127.5 MiB (50.4%)**. Joint query latency: 185.6 ms. Coexistence: **PASS (OOM: NO)**.
- **Phase C (Reranker Transition / BGE-reranker-v2-m3):** Max residency attempt (BGE-M3 + CLIP + Reranker simultaneously) fits at 6280.0 MiB (1911.5 MiB headroom), but the deterministic phase transition (unloading retrieval models in 0.43 s prior to reranking) drops VRAM to 849.0 MiB, runs reranker in isolation at 2974.0 MiB peak, and unloads in 0.38 s with **5217.5 MiB headroom (63.7%)**.
- **Phase D (Multimodal Generation / Qwen3.5-4B Q8_0):** Qwen3.5-4B Q8_0 loads after reranker release, running at **6412.0 MiB peak VRAM** with **1779.5 MiB operational headroom (21.7%)** and **NO OOM**. Secondary profile Q4_K_M (5126 MiB) is preserved for low-spec targets (<6 GB) but is not required for 8 GB baseline operation.
- **VLM Context Sensitivity:** Short text (6371 MiB) vs standard Honeywell M01 (6424 MiB) vs extended context 3400 chars (6429 MiB) exhibits only **58.0 MiB** of VRAM variation, confirming stable activation scaling.
- **Zero Memory Leak:** Repeated end-to-end cycles (Retrieval → Rerank → VLM → Cleanup) demonstrated zero cumulative drift ($\Delta \le 6.0	ext{ MiB}$ across cycles), validating clean allocator reclamation.
- **Concurrency & Residency Dynamics:** Bounded GPU concurrency = 1 selected (concurrent multi-threading yielded 64.2 ms vs 60.8 ms sequential, with contention overhead and memory thrashing risks). Bounded VLM `keep_alive = "5m"` during active sessions avoids cold reload penalties (~11–76 s), while explicit unload (`keep_alive: 0`) takes 0.14 s.

### 2. Policies Formally Selected
- **INGESTION GPU POLICY:** On-demand execution with immediate unload; docTR strictly isolated from interactive RAG.
- **RETRIEVAL GPU POLICY:** BGE-M3 and Multilingual CLIP maintain co-residency during retrieval (peak 4064 MiB, ~4.1 GB headroom).
- **RERANKING GPU POLICY:** Phase-based transition. Retrieval models released before reranking (>5.2 GB headroom).
- **VLM GPU POLICY:** Qwen3.5-4B Q8_0 sole occupant of GPU during generation (peak 6412 MiB, ~1.8 GB headroom).
- **UNLOAD POLICY:** Explicit cleanup via PyTorch `empty_cache()` and Ollama `keep_alive: 0`.
- **VLM KEEP-ALIVE POLICY:** Bounded 5-minute keep-alive during active technician session; explicit unload on session end or ingestion trigger.
- **CONCURRENCY POLICY:** Strict serialization ($C=1$).
- **OOM HANDLING POLICY:** Fail-safe architecture: release model cache, clean CUDA context, retry once in cold clean state, return controlled error if allocation fails. No automatic CPU inference fallback.
- **SELECTED VLM RUNTIME PROFILE:** Architecture: `Qwen3.5-4B` · Quality Baseline: `Q8_0` · Runtime Profile: `Q8_0`.

**NEXT OPERATIONAL WORK: PHASE 1 — INDUSTRIALISER LE STOCKAGE VECTORIEL.**
Follow PLAN.md as the single seven-phase roadmap. Prepare and review phase1 ingestion/metadata/storage contracts, persistence and reingestion evidence for the 5 November milestone before implementation within approved scope. Phase1 delivery remains NOT VALIDATED. LangChain/LangGraph belongs to phase3; it is not the next operational task. Technical E2E CHG-0054 remains CLOSED; no application or phase delivery approval is inferred.
No application code modified; no service startup; no commit or push.

## Préparation documentaire phase 1 — 2026-11-03

**Dossier préparé pour revue humaine ; implémentation non autorisée par cette préparation, livraison non validée.** Contrats ingestion, métadonnées/ACL, générations et réingestion, persistance/reprise, corpus/gouvernance et plan de tests T01–T14 complétés. Les choix nouveaux restent proposés. Avant implémentation concernée : revue du périmètre et des conventions, confirmation des sources/groupes, versions/volumes et paramètres bornés. Aucun résultat de test P1 acquis. La revue des exigences reste en cours. Le jalon du 5 novembre reste à démontrer.

Dossier détaillé privé : `docs/01_vector_storage/preimplementation_review.md` ; disponible uniquement localement. Le plan partagé conserve les sept phases et les critères publics ; cette note ne crée aucune approbation.

## Incrément applicatif P1-S1 — 2026-11-03

Ingestion locale implémentée : PostgreSQL/MinIO, sources originales et métadonnées, extraction native et docTR CUDA isolé, résolution de droits côté service et erreurs sûres. 29 tests PASS et démonstration sur PDF synthétiques ; état EXTRACTED pour revue, aucune activation/index Qdrant livré en S1. Identité injectée dans un annuaire de confiance de démonstration ; aucun endpoint public ni validation de jeton Keycloak complète. Guide partagé : scripts/phase1/README.md. Code applicatif modifié : OUI. Clôture humaine S1 en attente ; S2 non ouvert, phase 1 non validée.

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

## Recherche intégrée P2-S1 — 2026-11-09

DERIVED / TARGET, parents FR-008–014, SEC-003/004 (PDF §4.2 p4, §9 p6). `maintidoc.assistant.retrieval` est appelé par l’adaptateur Streamlit existant ; IndexService reste autorité de lecture et provenance. Chaque branche dense/BM25/CLIP est préfiltrée, autorité courante relue, candidats revérifiés avant restitution/reranking. Recherche exacte initiale conforme ADR-018. top20/k60 sont conservés comme baseline de démonstration, calibration en P2-S2 ; les scores intermodaux ne sont pas additionnés. Modèles et modules phase1 figés inchangés. Guide autonome : scripts/phase2/README.md. P2-S1 non validé.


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
