# Recherche globale et contexte documentaire — revue de conception

## Livraison humaine Phase 3 — CHG-0166 — 2026-11-15

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « phase 3 validé ». **Phase 3 VALIDÉE / LIVRÉE dans le périmètre documenté et testé**, S1–S4 et compléments documentaires/recherche globale, LangSmith et simplification UI, avec les limites publiées. L’accord de phase couvre la revue du complément P3-C1 présentée comme encore attendue ; T05 de P3-S4 intégralement clôturée, 5/5 tâches. Les tests historiques portent sur leurs révisions ; les 31 tests ciblés CHG-0164 ne constituent pas une nouvelle régression complète ni une nouvelle inférence réelle. Aucun résultat qualité/p95/corpus final/IAM HTTP ou qualification globale LangSmith supplémentaire déduit. Historique/équipements/gestes maintenance Phase 3 restent TEST_ONLY ; aucun ticket ni jeton MCP créé.

Décision liée aux empreintes des preuves existantes et à un instantané du code courant : `data/phase3/phase3-delivery-approval.json`. Historiques FAILED/PENDING et accords précédents intacts ; aucune égalité de toutes les révisions historiques affirmée. **Phase 4 admissible pour cadrage/revue des décisions ; implémentation non démarrée par cet accord.** Intention de serveur MCP conservée CHG-0165. Les anciennes mentions d’attente de livraison Phase 3 sont historiques. Code applicatif modifié : NON ; tests/modèles relancés : NON ; staging/commit/push : NON.

2026-11-10. OWNER INSTRUCTION / MANDATORY : rechercher tous les documents autorisés.
Ce périmètre est autorisé ; l’implémentation actuelle reste mono-document.
CHG-0141 : rattachement Phase3 confirmé par le propriétaire. P3-C1 À RÉALISER / À TESTER avant livraison Phase3 ; aucune recherche globale livrée affirmée.

## Constats vérifiés

- RTC fault a été demandé sur le manuel Honeywell de respirateur, sans occurrence RTC dans son texte natif/indexé. Refus UNSUPPORTED_CITATION après génération, pas panne d’extraction de Searchline.
- RTC Fault est extrait/indexé dans Searchline pages65/96 ; nouvelle question exacte sur Searchline donne réponse sourcée S3 page65, vérification de soutien PASS,130,172s. Trace17142bec32784da085d977d0ec6f911d.
- Audit natif sur les3sources actuelles :3971/5849/264spans natifs contrôlés ; zéro span natif de longueur>=3 absent d’un élément textuel unique selon comparaison normalisée. Ce contrôle ne certifie ni texte raster ni structure sémantique ni toutes les polices/encodages.
-17/41/6pages combinent texte natif et images embarquées ; candidates à audit OCR régional, pas preuve que leur texte manque. Aucun élément OCR dans ces3index natifs. Le worker lance aujourd’hui OCR seulement si texte natif insuffisant.
- Paragraphes/colonnes séparés et troncature du contexte peuvent omettre une solution malgré sa présence dans l’index. Le correctif géométrique CHG-0138 est limité et ne constitue pas une lecture générale des tableaux/schémas.

## Architecture cible — DERIVED / TARGET, FR-008–019, SEC-003/004

Question → filtrage des droits/index actifs → recherche hybride de passages sur le corpus autorisé → fusion de rangs → reranking commun → contexte textuel/visuel avec provenance propre à chaque passage → génération → contrôle des citations et soutien → réponse/clarification.

Une réponse peut citer plusieurs documents. Aucun choix exclusif de document avant recherche. Ne pas sommer arbitrairement des scores issus d’index/modèles/modalités différents ; modèles/versions compatibles et protocole de classement à vérifier. Les droits sont vérifiés avant recherche et à l’affichage de chaque source.

## Descriptions proposées — PROPOSED / OPTIONAL-CANDIDATE

Fiche document : titre réel, constructeur, équipement/famille, modèle/référence/version, langue, thèmes et courte description fondée sur les sources, avec pages justifiant ses champs. Inconnu = inconnu, aucune référence équipement devinée. Provenance de chaque champ extraite/dérivée et validation à tracer.
Contexte de chunk : identité documentaire/section/en-têtes/table/figure, contexte voisin pertinent. Description/contexte sert à retrouver et classer, jamais à remplacer le texte source cité. Texte original immuable séparé du contexte enrichi.
Description seule ou résumé global ne décide pas du document autorisé à répondre. Expérimenter avec/sans métadonnées et contexte par chunk avant engagement.

## Raffinements à évaluer globalement

1. Diagnostic distinguant absence de source, absence de passage pertinent, extrait incomplet et citation refusée ; aucune certitude de pertinence inventée à partir d’un score non calibré.
2. OCR régional de zones raster sur pages mixtes, dédoublonnage du texte natif, audit par page ; modèles non-VLM locaux D:/models, aucun nouveau téléchargement décidé.
3. Conserver lignes/en-têtes de tableaux et liens paragraphes/figures/pages, contexte parent borné ; schéma traité comme visuel avec texte OCR et relations à vérifier, pas comme texte plat suffisant.
4. Contextes tronqués explicités, sélection de passages complets dans le budget ; aucune promesse de lecture exhaustive de tout le PDF à chaque question.
5. Petit jeu multi-documents vérifié avant/après : RTC, Installation Failed, alimentation, respirateur, inconnue, ambiguïté/conflit et document interdit ; mesurer extraction, retrieval, contexte et réponse séparément. Aucun résultat général tiré des seuls exemples connus.

Référence externe primaire : https://www.anthropic.com/research/contextual-retrieval — contexte de passage avant embeddings/BM25 puis reranking ; gains à revalider localement, aucun nouveau modèle ou service externe imposé.
PDF primaire : §4.1–4.2 p3–4, §8 p5–6, §9 p6–7. Descriptions/stratégies précises restent conception locale. MCP et livraison Phase3 non validés par ce document.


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
