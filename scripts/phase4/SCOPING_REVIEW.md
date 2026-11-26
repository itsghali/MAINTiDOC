# Phase4 MCP — cadrage préparatoire à revoir

## Clôture humaine P4-S4 — CHG-0179 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « approuve », réponse à la demande de clôture P4-S4 après CHG-0178. **P4-S4 VALIDÉ dans la portée présentée** :412tests PASS et parcours réel final achevé par reprise de sa pause, données/ticket fictifs et gestes AppTest TEST_ONLY ; toutes limites publiées conservées. Empreintes du code, du manifeste final et des preuves recontrôlées identiques, accord data/phase4/s4/human-approval.json ; aucun test/modèle relancé, aucun résultat historique FAILED/PENDING réécrit. Volet revue humaine S4 de T05 achevé ; **T05 reste partielle pour la décision distincte de livraison Phase4**, pas de5/5global affirmé. **Phase4 NON LIVRÉE, livraison humaine EN ATTENTE ; Phase5 NON OUVERTE.** Cet accord de sprint n'approuve aucun ticket réel. [Dossier de livraison](DELIVERY_REVIEW.md). Code applicatif modifié dans cette clôture : NON ; staging/commit/push : NON. Les anciennes attentes de clôture S4 décrivent l'historique.

## P4-S4 prêt pour revue humaine — CHG-0178 — 2026-11-16

**S1–S3 VALIDÉS. S4 :18 nouveaux tests, régression finale412PASS**, zéro échec/erreur/skip. Coupures de processus avant/après commit, concurrence, révocation, stockage et injections MCP contrôlés dans la portée publiée. Correction unique : refus connus du SDK conservés malgré leurs enveloppes d'erreurs, sans exposer les détails inconnus. Démonstration finale sur code figé achevée par reprise de sa pause : réponse Searchline sourcée, injection MCP isolée des prompts, accord AppTest TEST_ONLY puis un seul ticket FICTIF, reçu relu dans nouveau processus ;4appels modèle enregistrés dans le parcours initial,0nouveau lors de la reprise,3MCP au total. FAILED/anciens résultats intacts ; D: restauré par le propriétaire avant revalidation des sources/droits. [Dossier de livraison](DELIVERY_REVIEW.md), preuves data/phase4/s4/review.json. T01–T04 achevées ; T05 partielle, attend **clôture humaine S4 puis décision distincte de livraison Phase4**. Phase4 NON LIVRÉE, Phase5 NON OUVERTE. Code applicatif modifié : OUI, workflow.py seulement ; aucun modèle/poids/source/index modifié ni nouvelle dépendance. Limites locales et absence de qualification qualité/p95/photographique globale conservées.

## Validation P4-S3 et ouverture P4-S4 — CHG-0175 — 2026-11-16

OWNER INSTRUCTION / MANDATORY : « go ahead », réponse à « Valider P4-S3 ? ». S3 VALIDÉ dans la portée CHG-0174 :394tests, nominal réel avant la dernière garde d'affichage et refus UI réel final, gestes TEST_ONLY et limites conservées. Empreintes code/preuves recontrôlées inchangées ; accord data/phase4/s3/human-approval.json et snapshot approuvé conservé. T05 clôturée,5/5 tâches S3 ; aucun test/modèle relancé pour cet accord. S4 autorisé : consolidation intégrée, pannes/reprise, révocation/injections et dossier de livraison. Deux décisions distinctes après preuves : clôture S4 puis livraison Phase4. Phase4 NON LIVRÉE ; aucune ouverture Phase5 ni approbation d'un ticket réel.

## P4-S3 testé et démontré — CHG-0174 — 2026-11-16

**S1/S2 VALIDÉS CHG-0169/0172. S3 :18 nouveaux tests, régression finale394PASS**, zéro échec/erreur/skip. Parcours maintenance explicite raccordé au graphe et au vrai MCP : recherche globale, historique/tickets séparés des preuves, brouillon si demandé, pause, édition puis clic exact et création idempotente. Démonstration réelle modèles/magasins/Streamlit PASS : réponse Searchline citée, un ticket FICTIF créé par gestes AppTest TEST_ONLY, reprise depuis nouveau processus sans nouvel effet. Dernier changement limité à l'affichage des demandes arrêtées avant lecture :394tests et refus UI réel final0modèle/0MCP PASS ; nominal neuronal conservé sur sa révision précédente, pas réexécuté après ce changement d'affichage. Aucun accord humain d'un ticket réel prétendu. [Guide S3](S3_README.md), preuves data/phase4/s3/review.json. Base UI locale fictive prête, aucun ticket nouvellement créé dans cette base utilisateur. T01–T04 achevées ; T05 attend validation humaine. **S4 NON OUVERT, Phase4 NON LIVRÉE.** Code applicatif modifié : OUI ; modèles/poids/sources/index et backend stockage inchangés, aucune nouvelle dépendance.

## Validation P4-S2 et ouverture P4-S3 — CHG-0172 — 2026-11-16

OWNER INSTRUCTION / MANDATORY : « go ahead », réponse à « Valider P4-S2 ? », suivie de « continue ». S2 VALIDÉ dans la portée CHG-0171 :376tests, démonstration MCP réelle avec gestes TEST_ONLY/ticket fictif, limites conservées. Empreintes code/preuves recontrôlées inchangées, accord data/phase4/s2/human-approval.json et snapshot approuvé séparé. T05 clôturée,5/5 tâches S2 ; aucun test/modèle relancé pour cet accord. P4-S3 autorisé : parcours maintenance, MCP réel, prévisualisation/édition/geste humain/création via UI ; tests et démonstration puis validation humaine avant S4. S4 NON OUVERT, Phase4 NON LIVRÉE. Aucun ticket approuvé par cet accord de sprint.

## P4-S2 testé et démontré — CHG-0171 — 2026-11-15

**S1 VALIDÉ CHG-0169, 5/5 tâches. S2 : 30 nouveaux tests, 53 ciblés avec S1, régression consolidée376PASS**, zéro échec/erreur/skip. Trois outils MCP exacts en mode création opt-in ; approbation interne de confiance liée au contenu/utilisateur/révision/droits, jeton opaque et idempotence transactionnelle. Démonstration réelle stdio : deux processus concurrents créent un seul ticket FICTIF TEST_ONLY, reconnexion retrouve le même ; altération/édition-retour/révocation-restauration refusées. Gestes d'approbation simulés, aucun accord humain d'un ticket réel déduit ; UI/graphe maintenance restent S3. Durée locale candidate300s, pas prescription PDF. [Guide S2](S2_README.md), preuves data/phase4/s2/review.json. T01–T04 achevées ; T05 validation humaine EN ATTENTE. **S3/S4 NON OUVERTS, Phase4 NON LIVRÉE.** Code applicatif modifié : OUI, module maintenance isolé ; socle documentaire/modèles/sources/index inchangés, aucune nouvelle dépendance.

## Validation P4-S1 et ouverture P4-S2 — CHG-0169 — 2026-11-15

OWNER INSTRUCTION / MANDATORY : « ok », réponse à « Valider P4-S1 ? ». S1 VALIDÉ dans la portée CHG-0168 (346 tests dont 23 S1, démonstration réelle, limites conservées). Empreintes du code et des preuves recontrôlées identiques ; accord data/phase4/s1/human-approval.json, snapshot approuvé conservé. T05 clôturée, 5/5 tâches S1. Aucun test/modèle relancé pour cet accord. Selon l'autorisation séquentielle CHG-0167, S2 autorisé : approbation serveur, création/idempotence ; tests/démonstration puis accord humain avant S3. S3/S4 NON OUVERTS, Phase4 NON LIVRÉE. Aucun ticket approuvé par cet accord de sprint.

## P4-S1 testé et démontré — CHG-0168 — 2026-11-15

**P4-S1 : 23 tests dédiés PASS ; régression consolidée 346 PASS, zéro échec/erreur/skip.** Démonstration réelle client/serveur MCP stdio PASS : catalogue exact de deux lectures, historique/tickets fictifs, vide, refus, révocation à chaud, panne et création refusée. Identité de lancement locale de confiance ; pas d'authentification HTTP ni de création/jeton livré. 131/132 empreintes du socle Phase3 inchangées, seule pyproject.toml ajoute la dépendance MCP ; dix preuves antérieures intactes. Premier échec de lancement du processus conservé puis corrigé ; sept dépendances ajoutées, aucune remplacée. [Guide autonome](S1_README.md), preuves data/phase4/s1/review.json. T01–T04 achevées ; T05 attend validation humaine. **S2–S4 NON OUVERTS ; phase4 NON LIVRÉE.** Code applicatif modifié : OUI, nouveau module MCP isolé ; aucun modèle/source/index ni parcours UI existant modifié.

## Ouverture P4-S1 — CHG-0167 — 2026-11-15

**OWNER INSTRUCTION / MANDATORY.** Le propriétaire autorise Phase4 sprint par sprint, sans démarrer le suivant avant tests et validation humaine du courant. Phase3 livrée CHG-0166. **P4-S1 seul autorisé** : vrai serveur/client MCP et lectures historique/tickets ouverts ; décisions locales stdio/SDK2.3.0/SQLite démo dans scripts/phase4/S1_DESIGN.md et ADR-026. S2 création/approbation/idempotence, S3 graphe/UI et S4 consolidation restent NON OUVERTS. La consultation documentaire reste indépendante. Aucun accord de clôture S1 ni livraison Phase4 déduit.

## Livraison humaine Phase 3 — CHG-0166 — 2026-11-15

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « phase 3 validé ». **Phase 3 VALIDÉE / LIVRÉE dans le périmètre documenté et testé**, S1–S4 et compléments documentaires/recherche globale, LangSmith et simplification UI, avec les limites publiées. L’accord de phase couvre la revue du complément P3-C1 présentée comme encore attendue ; T05 de P3-S4 intégralement clôturée, 5/5 tâches. Les tests historiques portent sur leurs révisions ; les 31 tests ciblés CHG-0164 ne constituent pas une nouvelle régression complète ni une nouvelle inférence réelle. Aucun résultat qualité/p95/corpus final/IAM HTTP ou qualification globale LangSmith supplémentaire déduit. Historique/équipements/gestes maintenance Phase 3 restent TEST_ONLY ; aucun ticket ni jeton MCP créé.

Décision liée aux empreintes des preuves existantes et à un instantané du code courant : `data/phase3/phase3-delivery-approval.json`. Historiques FAILED/PENDING et accords précédents intacts ; aucune égalité de toutes les révisions historiques affirmée. **Phase 4 admissible pour cadrage/revue des décisions ; implémentation non démarrée par cet accord.** Intention de serveur MCP conservée CHG-0165. Les anciennes mentions d’attente de livraison Phase 3 sont historiques. Code applicatif modifié : NON ; tests/modèles relancés : NON ; staging/commit/push : NON.

2026-11-10. PROPOSED / OPTIONAL-CANDIDATE pour le découpage ci-dessous.
Demande propriétaire de commencer la phase reçue ; livraison distincte Phase3
reste à confirmer. Ce document n’ouvre aucun sprint d’implémentation et ne
vaut ni accord de livraison ni décision de technologie.

## Intention propriétaire — serveur MCP — 2026-11-15

**OWNER INSTRUCTION / TARGET :** inclure un serveur MCP de maintenance de démonstration réel, accessible au client MAINTiDOC et exposant les trois outils de la section suivante. Cette demande confirme une intention de Phase 4 ; elle ne choisit pas le transport, le SDK, les autres outils ou le stockage, et ne constitue pas une approbation d’implémentation. Les trois signatures et contrôles serveur proviennent du PDF §6 p4–5 ; rattachement local FR-020–026. Des outils supplémentaires restent **TBD / OPEN QUESTION**, sans capacité supplémentaire présumée.

Avant réalisation : revue humaine du complément Phase 3 et décision distincte de livraison Phase 3 ; revue du périmètre et des décisions Phase 4 avant le développement concerné. Les validations S1–S4 Phase 3 et les essais historiques ne remplacent pas ces revues.

## Exigences de source

FROM PDF / MANDATORY — §6 p4–5, §9 p6–7 : trois signatures exposées :
- `get_equipment_history(equipment_id)`
- `get_open_tickets(equipment_id)`
- `create_ticket(equipment_id, title, description, approval_token)`

Autorisation vérifiée serveur à chaque appel, contenu exact prévisualisé et
approuvé par l’utilisateur ; modification exige une nouvelle approbation.
Approbation liée à utilisateur/contenu ; idempotence empêche une double création.
Service/données de démonstration, pas de pilotage ou intervention autonome
(PDF §1–2 p1–2). Historique si nécessaire, ticket si demandé (§6 p4).
La consultation documentaire indépendante reste disponible.

## Sprints proposés — DERIVED / TARGET, parents FR-020/022–026, SEC-003/004

| Sprint candidat | Travail concret soumis à revue | Démonstration attendue |
|---|---|---|
| P4-S1 | Contrats de données, transport à évaluer, identité/permissions, service démo et deux lectures MCP | Vrai client/serveur, historique vide distinct d’erreur, équipement inconnu et accès refusé |
| P4-S2 | Approbation exacte côté serveur, création et idempotence persistante | Altération/refus/expiration selon politique approuvée, concurrence et doublons |
| P4-S3 | Branchement LangGraph/UI du parcours maintenance avec identification explicite et brouillon demandé | Question → historique si nécessaire → réponse vérifiée → brouillon → geste explicite → création ; consultation seule conservée |
| P4-S4 | Régression intégrée, arrêts/reprise, démonstration et dossier de livraison | Pannes, droits révoqués, injections outil traitées comme données, preuves réelles et limites |

## Décisions encore ouvertes — TBD / OPEN QUESTION

Transport MCP (stdio/HTTP à comparer), versions/licences du SDK, schémas de
retour et données fictives autorisées, lien de l’équipement au document,
authentification/identité de démonstration, format/signature/durée/révocation
du jeton et transmission de la clé d’idempotence sans modifier la signature PDF.
L’émission du jeton devra relever d’un composant de confiance après le geste
humain ; aucun jeton émis par le modèle, aucune approbation simulée en production.
Les mécanismes sont à arrêter par ADR et revue avant implémentation concernée.
Aucun MCP installé ou lancé pour ce cadrage.
