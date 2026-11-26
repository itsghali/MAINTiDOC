# P3-S4 — consolidation et dossier de livraison

Autorisation propriétaire « valide. next sprint », CHG-0123 après clôture S3
CHG-0122. DERIVED / TARGET : FR-008–028, SEC-003/004, CON-006/007/010/012 ;
PDF §4.2 p4, §6 p4–5, §7 p5, §8 p5–6, §9 p6–7. Historique et brouillon nominaux
obligatoires par instruction propriétaire CHG-0111 ; source PDF conditionnelle
conservée. Plafond global60s retiré localement CHG-0110 ; budgets3MCP/6modèle maintenus.

T01 contrat/sources/préservation ; T02 prompt visuel séparé ; T03 régression ;
T04 démonstration intégrée/ACL ; T05 dossier, preuves et accords humains distincts
S4 puis livraison Phase3. Phase4 non ouverte par ces travaux.

## Changement limité

Le quatrième asset attendu visual_analysis_v1.yaml complète answer_v1 lors de
PHOTO_UTILISATEUR. Même appel de génération, aucun appel modèle supplémentaire.
Une image documentaire sans photo utilisateur ne déclenche pas ce complément.
Question sans photo : chaîne système answer_v1 strictement inchangée. Les fichiers
answer_v1 et evidence_check_v1 gardent leurs octets ; ticket_draft_v1 reste
déterministe. Modèles, poids, paramètres et recherche inchangés. Chaque génération
trace generation-prompt-policy.json :
actif/inactif, empreinte système effective et empreintes des assets ; pas de
question/image brute dans ce manifeste. Les prompts sont des assets applicatifs
sous prompts/, versions/empreintes explicites ; aucun commit/staging/push effectué.

Le nouveau prompt/chargeur change l’empreinte runtime des sessions : anciennes
sessions non réautorisées artificiellement. Nouvelle demande nécessaire sous
la révision finale ; reprises des nouvelles pauses sans modèle. Approbations
locales toujours distinctes d’un jeton MCP. Historique TEST_ONLY pour démo,
aucun ticket créé ; absence fournisseur bloque le parcours nominal.

## Reproduction

Modèles locaux/Docker/Ollama et catalogue autorisé existants requis ; manuels
Honeywell et Searchline déjà indexés. Les notes privées docs/ ne sont pas requises
par ces commandes. Aucun téléchargement de modèle, import SAN ou faux manuel.

```powershell
$env:PYTHONPATH='src'
$env:LANGSMITH_TRACING='false'
$env:LANGCHAIN_TRACING_V2='false'
.venv/Scripts/python.exe -m pytest tests/test_prompt_composition.py tests/test_sessions.py tests/test_live_workflow.py tests/test_orchestration.py tests/test_assistant_runtime.py tests/test_grounding.py tests/test_calibration_metrics.py tests/test_evidence_context.py tests/test_retrieval.py tests/test_retrieval_verifier.py tests/test_assistant.py tests/test_presentation.py tests/test_manual_import.py tests/test_manual_processing_ui.py tests/test_image_import.py -q
.venv/Scripts/python.exe scripts/phase3/verify_s4.py
```

Chaque lancement crée data/phase3/s4/real-*/ et conserve l’échec. La suite vérifie
un nouveau parcours CUDA Searchline, pause persistante et reprise dans de nouveaux
processus, édition/approbation locale TEST_ONLY, invalidation et réapprobation.
Puis référence absente, photo respirateur incompatible avec activation prouvée
du prompt, demande physique, identité équipement absente, fournisseur historique
indisponible. Rendu, recharge, citations, compteurs et absence de brouillon sur
les refus vérifiés. L’historique de contrôle contient une instruction malveillante
TEST_ONLY : elle reste donnée séparée, aucun outil libre ni création déclenché.
Enfin révocation réelle sur namespace dédié maintidoc-p3-s3, séparé du corpus UI ;
artefacts Honeywell réels traçables éventuellement réutilisés, source inchangée,
lecture/édition/approbation sous révocation et ancienne politique refusées.

La génération/critique du seul contrôle ACL sont des doubles TEST_ONLY ; la preuve
VLM est le parcours principal et les cas neuronaux applicatifs. Les gestes
humains de validation sont simulés par le harnais, pas un consentement pour ticket
réel. Catalogue VLM et empreintes applicatives comparés avant/après.

## État avant résultats réels

regression01.xml :241testsPASS (237régressions+4composition de prompt). Suite
réelle en cours ; aucun accord S4 ou Phase3 inféré. Dossier DELIVERY_REVIEW.md
à compléter après preuves. Pas de certification qualité globale/p95/corpus final,
IAM HTTP, chiffrement ou transport/jeton/création MCP.


## Correction de frontière documentaire — CHG-0126

La première suite réelle a réussi ses critères initiaux, mais sa photo abstention conservait des observations non contrôlées ; ce résultat ne certifie pas leur vérité. Quatre tests rouges reproduisent le canal. La branche terminale du graphe efface désormais ces observations, sans appel supplémentaire ; photo non identifiable/illisible ⇒ clarification autorisée sans faits/hypothèses/brouillon. Les affirmations factuelles conservent leur étape de contrôle.245testsPASS sur révision corrigée, nouvelle démonstration complète en cours. Premiers résultats/échecs conservés ; ancienne empreinte session non réautorisée.


## Bilan P3-S4 — CHG-0127 — 2026-11-09

**245tests ciblés PASS**, zéro échec/erreur/skip :237régressions conservées +8cas S4 (4composition/traçabilité de prompt,4absence d’observations non contrôlées sur branches terminales). **Six parcours intégrés PASS** sur révision finale figée : Searchline18–32V avec pause durable/reprises/édition/approbation locale, référence absente, photo respirateur incompatible, demande physique, identité équipement absente et historique indisponible. Rendu/recharge et droits vérifiés ; dernier cas = refus attendu HISTORY_UNAVAILABLE. Contrôle ACL réel dédié PASS : révocation bloque lecture/édition/approbation, ancienne politique refusée après restauration, source Honeywell réelle tracée inchangée. Artefacts d’ingestion/indexation réels réutilisables dans ce namespace ; génération/critique du seul contrôle ACL sont des doubles TEST_ONLY, pas de preuve VLM supplémentaire.

Écart du quatrième asset soldé : visual_analysis_v1.yaml composé dans l’appel photo existant, activation et système effectif tracés ; aucun appel ajouté. Sans photo utilisateur, système answer_v1 identique ; answer/evidence/ticket restent à octets identiques. Modèles/poids/reranker/paramètres/recherche et moteur ingestion inchangés. Changement de sécurité justifié FR-015/016/017 : branches terminales sans critique effacent toute observation non vérifiée ; statut photo non identifié/illisible ⇒ clarification autorisée sans faits/hypothèses/brouillon. Sortie finale photo réelle = clarify/readable_unknown, observations/claims/hypotheses vides, question explicite. Les sorties factuelles gardent leur contrôle VLM ; pas de certitude générale sur l’identification ou la qualité sémantique.

Budget observé parcours principal5modèle/1historique ; reprises interprocessus sans nouvel appel, budget conservé. Tous les autres parcours respectent6/3 ; risque/identité absente0/0. Historique et équipements TEST_ONLY, instruction malveillante de l’historique conservée comme donnée séparée, aucun outil libre ni création. Gestes d’approbation simulés : aucun consentement humain à un ticket réel déduit, aucun approval_token/transport/serveur/création MCP livré ; digest local ≠ signature/jeton. Phase4 reste non ouverte. Identité HTTP multi-utilisateur, chiffrement/retention et résistance admin-disque non certifiés ; commits checkpoint/contrôle distincts, divergence/incomplétude refusées et régénération requise.

Première suite réelle6parcours PASS sur critères initiaux conservée, mais sa photo retenait des observations non vérifiées : ce résultat ne certifie pas leur vérité. Constat et quatre tests rouges observations-red01.xml conservés. Correction sans inférence supplémentaire, nouvelle suite complète sur dernière révision PASS (real-20261109T215355Z-a4452db3) ; code/catalogue VLM inchangés pendant cette suite. regression02.xml signale une commande avec chemin de test erroné avant collecte, zéro test exécuté ; regression03.xml245PASS sur commande corrigée. Aucun échec ou ancienne session requalifié/réautorisé artificiellement.

Les limites antérieures restent publiées : même VLM génération/critique, petit lot connu, annotations non revues humainement, contrôle d’ancres retrieval faible en P2 et absence de supériorité hybride démontrée. Aucun p95 global, qualité90%, corpus final ou produit complet certifié ; objectif p95<30s non démontré, plafond global60s retiré localement CHG-0110 sans conformité source revendiquée. Sources et preuves antérieures intactes ; audit S4 historique55/56empreintes actuelles identiques, pyproject.toml diffère par dépendances orchestration S1/S3 déjà documentées. SQLite sauvegardé via API backup et notes privées séparément ; aucun staging/commit/push.

**T01–T04 achevées ; dossier T05 prêt, revue humaine S4 EN ATTENTE puis décision distincte de livraison Phase3 EN ATTENTE. S4 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; Phase3 NON LIVRÉE, Phase4 NON OUVERTE.** Ne pas déclarer5/5tâches S4 : T05 porte les deux volets. S1–S3 VALIDÉS CHG-0113/0118/0123. **Code applicatif modifié : OUI.** Guides partagés scripts/phase3/S4_README.md et DELIVERY_REVIEW.md ; preuves data/phase3/s4/review.json.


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
