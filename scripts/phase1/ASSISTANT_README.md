# Assistant documentaire local — périmètre de raccordement

**Interface courante — CHG-0164 :** aucun panneau technique de réglages. Question et photo éventuelle uniquement ; recherche dans tous les index actifs autorisés, sans PDF présélectionné. Le serveur applique le profil local testé (contexte4096/pages3), une image au maximum dans cette interface ou zéro pour une liste sans photo. Une demande explicite de figure/schéma/voyant/étiquette déclenche automatiquement la recherche visuelle à partir de la question (500caractères maximum). Le modèle reste celui du service local ; aucune sélection de modèle ou extension de budget par la sortie d'un LLM. Les anciennes valeurs de sliders/champ visuel du navigateur sont ignorées. Les paramètres techniques décrits plus bas relatent l'historique ou les bornes internes, pas des contrôles utilisateur courants.

Autorité propriétaire, 2026-11-05 : « My streamlit has to have the same function »,
capture question + recherche visuelle + réponse locale. Cette instruction autorise
le raccordement de cette démonstration ; la livraison phase1 a été approuvée séparément CHG-0090 ; phase2 ouverte, sans livraison phase2 déduite de cette démonstration. Choix de raccordement DERIVED / OPTIONAL, parents DATA-004/008,
FR-010, SEC-003/004 ; PDF §2 p1–2, §3 p2–3, §4.2/§5 p4, §8 p5–6.

Le parcours reprend les décisions locales déjà testées : BGE-M3 + BM25 natif
Qdrant → RRF textuel → BGE-reranker-v2-m3 préentraîné ; canal visuel CLIP séparé ;
Qwen3.5-4B Q8_0 inchangé sur Ollama. Le code SAN n’est pas importé. Les harnais
de benchmark sont lus pour compatibilité, pas importés comme composants métier.

Question et recherche visuelle optionnelle portent sur le manuel actif sous le
profil propriétaire local déjà documenté. Une photo JPG/PNG peut être jointe.
Les deux collections conservent leurs espaces de scores ; aucune addition de
scores texte/image. Profondeur20, RRF k60, maximum5pages,2images et contexte
4096–8192 : paramètres bornés de cette démo, pas nouveaux objectifs PDF.

Les candidats de chaque branche sont préfiltrés par les métadonnées/génération/
index et les groupes du serveur. Les éléments retenus sont revérifiés par
IndexService avant reranking et après génération, puis avant tout réaffichage.
Les citations désignent les seuls éléments transmis. Les assertions documentaires
doivent fournir un extrait exact de leur source ; un second contrôle VLM examine
leur soutien et les contradictions. Tout refus de validation donne clarification
ou abstention. Identité et extrait exact ne garantissent pas seuls le soutien
sémantique ; la qualité reste à évaluer et à vérifier humainement.

Les observations visuelles et hypothèses restent séparées des faits documentaires.
Photo illisible/non identifiable, preuves insuffisantes ou contradictoires :
clarification/abstention. Aucun contrôle de machine, diagnostic garanti ou MCP.

Calculs CUDA séquentiels et verrou GPU partagé avec phase1. Workers dans le
runtime local existant, modèles/cache non-VLM sous la racine configurée (`C:\models`, `MAINTIDOC_MODEL_ROOT`), sans téléchargement
ni repli CPU. Serveur Ollama dédié loopback11435, magasin VLM existant
`<racine modèles>/vlm_ollama`, modèle fixé qwen3.5:4b-q8_0 ; le serveur11434 de l’utilisateur
reste distinct. Les poids sont replacés en RAM après les forwards des encodeurs/reranker.
Le helper CUDA est ensuite terminé avant le chargement du VLM : empty_cache seul
ne libère pas son contexte CUDA. Les requêtes observées peuvent prendre plusieurs
minutes ; les p95 des anciens benchmarks ne décrivent pas cette page.

Résultats de raccordement, tests et limitations à compléter après l’exécution
réelle. La présence de ce document ne vaut ni résultat PASS ni livraison validée.


## Utilisation

Dans la page Streamlit existante : importer/sélectionner le manuel actif, saisir
**Question du technicien**, éventuellement une description **Recherche visuelle
CLIP**, puis **Poser la question**. Un nouveau manuel est ingéré/indexé avant
la recherche ; un index actif existant est utilisé sans duplication. Docker Desktop doit fonctionner ; le parcours redémarre les conteneurs dédiés
si nécessaire. Les pertes de magasins sont signalées sans réponse de substitution.

La barre latérale contient **Modèle Ollama**, **Contexte (tokens)**, **Images
transmises au VLM**, **Pages documentaires retenues** et **Tester Ollama**.
Le modèle reste celui sélectionné dans le projet, pas celui du Mac de référence.
Les images importées sont sélectionnables dans le formulaire de question ; elles
ne sont pas ajoutées à la collection des pages/figures des manuels.

La réponse sépare faits sourcés, observations sur la photo et hypothèses. Chaque
fait renvoie à un identifiant S1… dont le panneau affiche l’extrait exact, la page
originale et les métadonnées. Les formulations de clarification sont bornées :
aucun fait libre ne contourne le contrôle de citation par ce champ.

Les traces par requête sont conservées sous data/presentation/live/<sha>/
assistant_runs/<uuid>/ : requêtes/résultats des workers, filtres et rangs Qdrant,
réponses du générateur/contrôleur et code de l’essai. Elles peuvent contenir
question, extraits autorisés et image de test utilisateur ; elles restent locales,
sans publication et sans secret de stockage. Tout réaffichage relit les droits
actuels et la même génération ; un résultat périmé est retiré.

Les contrôles de soutien par VLM ne constituent pas une garantie sémantique. Une
citation exacte peut être inadéquate à une question ; la revue des réponses et
l’évaluation complète restent à faire selon les phases. Aucun finetuning ni
LangGraph/MCP/authentification HTTP finale livré par cette démonstration.

## Vérification reproductible

```powershell
.venv/Scripts/python.exe -m pytest tests/test_presentation.py tests/test_manual_import.py tests/test_manual_processing_ui.py tests/test_image_import.py tests/test_assistant.py -q
.venv/Scripts/python.exe scripts/phase1/verify_assistant.py 33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94
```

La deuxième commande effectue de vraies inférences CUDA et lance Ollama local.
Elle consomme du temps/mémoire ; ce n’est pas une lecture du bilan précédent.
Bilan CHG-0091 :59 tests de régression/contrôle ciblé PASS dans
`data/presentation/assistant-regression-20261105-final04.xml`. Trois requêtes
réelles avec modèles locaux, droits/index relus et rendu AppTest actuel vérifié :

| Cas | Résultat | Temps observé |
|---|---|---:|
| Question alimentation + recherche visuelle Searchline | Réponse18–32V, citation exacte p24, critique de soutien positive |314,2s |
| Référence absente ZXQ-999999 | Abstention, aucun fait accepté |268,7s |
| Photo utilisateur jointe | Proposition non étayée rejetée, clarification, aucun fait accepté |326,8s |

Bilan structuré : `data/presentation/assistant-final-summary-20261105.json`.
Les snapshots de code de chaque essai sont conservés ; aucune révision commune
figée ni exécution neuronale supplémentaire n’est inventée lors du bilan.
Les deux premiers résultats ont été recontrôlés sous droits actuels après la
correction de démarrage/nettoyage des services ; le cas photo a été relancé
réellement après interruption de ses services. Les échecs et diagnostics restent
conservés. Le cas photo démontre la transmission et le refus sûr, pas une
reconnaissance générale d’équipement validée.

**Limite actuelle importante : environ4–6minutes sur ces requêtes.** Chargement
et changement de contexte CUDA/poids dominent ces essais ; aucune garantie p95
n’est déduite des anciens benchmarks. La qualité et les performances du produit,
le corpus complet et les scénarios de contradiction restent à évaluer en phase2.
Phase1 livrée CHG-0090 ; phase2 ouverte, livraison non validée.


## Correction du parcours local — 2026-11-10

OWNER INSTRUCTION / MANDATORY locale : ingestion/indexation automatiques après
import autorisé du PDF ; bouton « Poser la question », même action de demande.
Photo importée présélectionnée pour la question, analyse seulement à sa soumission.
« Réessayer la préparation du manuel » permet une reprise explicite après échec.
Le traitement n’est pas relancé à chaque interaction Streamlit.

Consultation documentaire seule autorisée explicitement : mode par défaut,
LangGraph recherche → génération → vérification, sans identifiant imposé,
historique ou brouillon. Droits, sources, critique et refus inchangés.
Mode maintenance distinct : identifiant confirmé et historique toujours requis ;
connexion MCP non livrée, aucun historique fictif ajouté. Identifiant manquant :
clarification explicite avant recherche, sans faux diagnostic de sources insuffisantes.

DERIVED / TARGET, PDF §4.1–4.2 p3–4 et §8 p5–6 : les échecs gardent les index
incomplets inactifs. Diagnostic technique limité au type d’exception ; aucun
texte documentaire brut dans ce diagnostic. Verrou GPU occupé → RESOURCE_LIMIT.
Anciennes sessions liées à la révision précédente nécessitent régénération.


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


## Contexte de colonnes alignées — CHG-0138

Un symptôme retrouvé peut être un paragraphe isolé dans la colonne gauche d’un
tableau de dépannage. Si au moins deux paragraphes sont alignés à sa droite
sur la même ligne de départ, leur lecture bornée sous droits actuels complète
le contexte ; chacun conserve sa propre référence. Cette proximité géométrique
ne prouve pas une relation causale : le contrôle du soutien reste obligatoire.
Maximum cinq passages, même source/version/génération/page pour les voisins,
budgets existants inchangés. Aucune réingestion ni suppression des refus de
citations. Le cas Installation Failed/Searchline page63 a révélé cette lacune.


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
