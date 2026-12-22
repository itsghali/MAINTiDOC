# Démonstration Streamlit — ingestion et indexation


## État courant — consultation documentaire distincte — CHG-0129 à CHG-0131 — 2026-11-10

**OWNER INSTRUCTION / MANDATORY locale.** Accord explicite « Oui, consultation documentaire seule ». Cet amendement distingue désormais deux parcours ; il remplace l’application universelle du cadrage CHG-0111, sans réécrire ses décisions ou preuves historiques.

- **Consultation documentaire** (mode UI par défaut) : `verifier_acces → recherche_rag → synthese_reponse → verification_references`. Aucun identifiant équipement imposé, aucun appel historique MCP, aucun brouillon ni ticket. LangGraph, contrôle des droits actuels, provenance, citations exactes et contrôle du soutien conservés ; clarification/abstention en cas de preuves insuffisantes ou de risque.
- **Parcours maintenance avec historique et brouillon** : identifiant confirmé requis ; historique et brouillon restent obligatoires selon CHG-0111. Connexion MCP réelle non livrée ; aucun historique fictif de substitution. L’absence d’identifiant produit une clarification spécifique avant recherche, jamais un constat inventé de sources insuffisantes. L’approbation exacte reste nécessaire avant toute future création ; aucun pilotage machine autorisé.
- **Import local** : après import PDF autorisé, ingestion et indexation automatiques ; reprise explicite par « Réessayer la préparation du manuel ». Photo présélectionnée après import, analyse avec la question. Bouton « Poser la question ». Aucun nouveau traitement à chaque rerun.

**DERIVED / TARGET**, parents FR-008–019, SEC-003/004 ; PDF §4.1–4.2 p3–4 et §8 p5–6 pour ancrage, provenance et refus. Les modes UI et leur choix par défaut sont des décisions locales, pas des obligations nouvelles attribuées au PDF. Les plafonds de compteurs et contrôles existants restent applicables.

**Preuves ciblées CHG-0130** :252tests distincts exercés PASS ; question Searchline « plage d'alimentation electrique ?? » sans photo/identifiant →18 à32Vcc, citation S1 page66, contrôle et rendu réels PASS,147,594s. Ancien PDF en échec : index actif vérifié150textes/15visuels. Cause initiale ENCODING_FAILED NON ÉTABLIE ; la reprise réussie ne prouve pas sa suppression définitive. Pas de qualité/p95 globale certifiée.

Les preuves S1–S4 décrivent leur révision historique ; cet amendement ne les réécrit pas et ne vaut pas livraison humaine Phase3. S4 validé CHG-0128 ; livraison Phase3 toujours en attente ; Phase4 non ouverte par ces corrections. Anciennes sessions incompatibles avec l’empreinte courante exigent régénération. Guides actuels : `README.md`, `scripts/phase1/ASSISTANT_README.md`, `scripts/phase1/PRESENTATION_README.md`. Journal central : `CHANGELOG.md`.

## Historique de présentation

## État historique — CHG-0086, 2026-11-05

Une page française permet désormais d’importer, sélectionner, ingérer puis indexer
un manuel réel. **Importer** enregistre seulement la source. Le bouton
**Ingérer et indexer le manuel** appelle les services de phase1 existants ;
**Ingérer seulement** s’arrête avant les embeddings. Un import réussi sélectionne
le document correspondant. Les résultats affichés appartiennent au manuel actif.

Périmètre propriétaire : corriger le parcours du nouveau PDF, sans ouvrir la
recherche, le RAG, le VLM ou MCP. OWNER INSTRUCTION / MANDATORY pour ce périmètre ;
adaptateur local DERIVED / OPTIONAL, parents DATA-003/004/008, SEC-003/004 ;
PDF §2 p2, §4.1 p3, §4.2 p4, §9 p6. Aucun accord de livraison de phase déduit.

### Assistant documentaire — raccordement CHG-0091

Le formulaire **Question du technicien** et le bouton **Indexer et rechercher**
relient désormais la page aux composants de recherche et génération locaux.
Recherche visuelle facultative, photo jointe, réglages et **Tester Ollama** en
barre latérale. Voir le [guide d’assistant](ASSISTANT_README.md) pour le périmètre,
les modèles du projet, les contrôles et les limites. L’import d’une photo seul
reste distinct de son analyse lors d’une question ; les états CHG-0088 décrivent
l’import, pas une analyse déjà exécutée. Phase1 livrée et validée séparément CHG-0090 ; phase2 ouverte, sans validation de sa livraison par ces essais.

### Explorer tout le manuel — CHG-0087, 2026-11-05

Le sélecteur **Type d’élément** couvre maintenant tout le manuel et indique les
comptes réels : par exemple Tableau(28), Image extraite(60), Page rendue(110)
pour Searchline. **Page contenant ce type** propose uniquement les pages qui en
contiennent ; le choix d’un nouveau type ouvre sa première page correspondante.
Le choix Page rendue donne accès à toutes les pages du document.

Les contrôles sont visibles dans la section principale « Examiner l’ingestion ».
La page19 n’est plus imposée comme départ. L’élément sélectionné et son point
associé restent issus de la même page/source. Aucune réingestion/indexation.
Choix d’interface DERIVED / OPTIONAL, parents DATA-004/008, PDF §4.1 p3.
28 tests UI/import PASS : explorer-global-20261105-final02.xml ; vérification
Searchline sur les services actuels : explorer-searchline-live-20261105.json.
Ancien rapport de test en échec conservé : l’ancien parcours demandait la page1
pour une figure alors qu’elle n’en contient pas ; navigation du test mise à jour
pour sélectionner d’abord le type et une page réellement correspondante.

### Importer une image JPG/PNG — CHG-0088, 2026-11-05

Le panneau **Importer une image JPG/PNG** accepte JPG/JPEG et PNG. Choisir le
fichier, confirmer son usage autorisé, puis cliquer **Importer l’image**.
L’image enregistrée apparaît avec aperçu, format, dimensions et empreinte.
La liste des images enregistrées reste disponible après rechargement de la page.

Le format est vérifié par décodage réel Pillow, pas seulement par extension.
Limites locales :20 000 000octets et25millions de pixels, image fixe/non animée.
Fichiers invalides, tronqués, extension incohérente, dépassements et absence de
confirmation refusés. Les originaux sont conservés à octets identiques sous
`data/benchmarks/maintenance/photos/<sha256>.jpg|png`, avec catalogue distinct,
verrou OS, publication atomique et historique. Doublon reconnu par empreinte ;
images homonymes distinctes préservées. La source et son empreinte sont relues
avant aperçu ; aucun chemin arbitraire n’est choisi depuis le nom importé.

**Statut exact : source enregistrée, non analysée, non indexée.** Aucun appel
VLM/OCR/CLIP, recherche par image ni diagnostic n’est exécuté. L’image n’est pas
transformée en manuel PDF ni ajoutée aux comptes des index des manuels.
Les droits de service et la classification finale restent non affectés par cet
import local ; confirmation d’usage ne vaut pas autorisation de publication.
Périmètre propriétaire explicite, DERIVED / OPTIONAL pour cet incrément local ;
photographie en entrée FROM PDF §2 p1–2, cadre des sources §2 p2 et §4.1 p3.

Contrôles ciblés d’import et régression de présentation ; voir le rapport final
`data/presentation/image-import-20261105-final03.xml` et CHG-0088. Les essais
nominaux utilisent des octets PNG/JPEG réellement extraits de Searchline dans des
dossiers temporaires. AppTest injecte seulement le retour du sélecteur de fichier,
puis soumet autorisation/formulaire, vérifie source, aperçu, registre et doublon.
Le formulaire réel et ses types acceptés sont observés dans le navigateur ; aucun
import complet via le sélecteur de fichiers du navigateur n’est revendiqué.

### Lancer et utiliser

Depuis la racine, avec Docker Desktop démarré et les dépendances locales de
phase1 déjà installées :

```powershell
.venv/Scripts/python.exe -m streamlit run streamlit_app.py
```

Ouvrir http://127.0.0.1:8501. Importer le PDF avec confirmation d’usage autorisé,
puis consulter **Manuel actif** : la préparation démarre automatiquement après import autorisé. En cas d’échec, utiliser **Réessayer la préparation du manuel**.
Le premier traitement peut prendre plusieurs minutes. Les anciennes campagnes
ne sont pas relancées. Un document déjà traité reste consultable tant que les
magasins sont démarrés ; relancer le bouton retrouve les mêmes générations/points.
Aucun poids n’est téléchargé. La racine de modèles configurée (`C:\models`, `MAINTIDOC_MODEL_ROOT`) et les workers
locaux de phase1 sont réutilisés. Une installation vierge requiert les services,
images Docker épinglées, secrets locaux .env.s1 et environnement phase1 existants ;
aucun de ces éléments n’est inventé par cette page.

L’action démarre un espace Docker séparé **maintidoc-ui-local**, via les mêmes
images épinglées de docker/s4.yaml et l’override presentation.override.yaml.
Volumes et bucket maintidoc-ui dédiés ; PostgreSQL15490, MinIO19190/19191,
Qdrant16390, tous publiés sur loopback. Les anciens magasins/preuves restent intacts.
Les secrets ne sont jamais affichés. Une panne ou un refus d’accès interrompt
l’affichage ; aucun résultat d’un autre document ne remplace celui demandé.

Profil fixe du propriétaire de la station : local_owner, groupe local_owner_demo,
tag technique local_maintenance_validation. Ces valeurs locales ne sont ni une
classification finale des familles ni l’authentification HTTP du produit.
Le plafond de pages est propre à la source enregistrée (110 pour Searchline),
consigné dans le manifeste ; défaut50 et anciennes configurations inchangés.
Les contrôles d’accès actuels des services restent appliqués à chaque lecture.
La page demeure locale, sans droit de redistribution publique.

### Résultats réels Searchline Excel

Le 2026-11-05 : **110 pages, 2 440 éléments** = 2 242 paragraphes +28 tableaux
+110 pages rendues +60 images ; **2 270 points texte, 170 visuels**.
Extraction native sur cette source ; aucune sortie OCR nouvelle observée.
BGE-M3 1024 dimensions et CLIP ViT-B/32 512 dimensions calculés sur CUDA.
Source SHA-256 : 33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94.
Génération c0943714-1cf5-52a2-b2a4-53ddcc5d5b7c ;
index 7a61274d-5ec2-565a-bad6-86dcbcdc02fd.

Chaque interaction relit rapport, PDF et points des deux collections via les
services. Les identités de génération/source et empreintes sont vérifiées.
Les états et événements locaux se trouvent dans data/presentation/live/<sha256>/ ;
le catalogue conserve ses versions précédentes. Les compteurs viennent des
éléments et points réellement lus, pas d’un export Searchline préparé à la main.
Pour Honeywell76, le sélecteur « Résultats à consulter » distingue explicitement
les preuves S4 du traitement local actuel. L’export historique reste consultable avec son
étiquette de campagne du03/11 et ses contrôles d’intégrité d’origine.

### Vérification

```powershell
.venv/Scripts/python.exe -m pytest tests/test_presentation.py tests/test_manual_import.py tests/test_manual_processing_ui.py -q
.venv/Scripts/python.exe scripts/phase1/verify_manual_processing.py 33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94
```

27 tests UI/import PASS (live-connect-regression-final04.xml). La vérification réelle
complémentaire relit les services, resoumet le même traitement pour contrôler
l’idempotence, compare tous les IDs/empreintes/comptes, vérifie quatre refus
ACCESS_DENIED et les compteurs Streamlit AppTest de la source110pages.
Rapport distinct dans data/presentation/live/<sha256>/verification-*.json.
Ce sont des contrôles ciblés du nouveau parcours, pas une réexécution des77
scénarios historiques ni une validation du corpus final à deux familles.

---

## Historique du support — CHG-0082 à CHG-0085

Les sections ci-dessous décrivent les versions antérieures : les mentions
« pas de connexion aux magasins », « aucun modèle exécuté » ou « Searchline non
ingéré » étaient exactes alors. Pour le comportement actuel, suivre CHG-0086 ci-dessus.


Une seule page locale en français pour présenter le travail de phase1. Périmètre
autorisé par le propriétaire le 2026-11-04 : « non 1 streamlit page that will show
him that I did ingestion et indexation ». OWNER INSTRUCTION / MANDATORY pour ce
périmètre ; choix Streamlit DERIVED / OPTIONAL, pas nouvelle obligation PDF.

La page rapproche une page du vrai manuel Honeywell, ses éléments extraits et les
identifiants/empreintes des points réellement enregistrés dans les preuves S4.
Ce sont des résultats du 3 novembre 2026, pas une ingestion, une recherche ou un
calcul d'embeddings exécutés en direct. Les vecteurs ne sont pas inventés : leurs
empreintes sont celles du manifeste ; leurs valeurs numériques ne sont pas
exportées. Les modèles et les magasins de phase1 ne sont pas démarrés par la page.

## Préparer puis ouvrir

Depuis la racine du dépôt :

```powershell
uv pip install --python .venv/Scripts/python.exe 'streamlit==1.65.0'
.venv/Scripts/python.exe scripts/phase1/prepare_presentation.py
.venv/Scripts/python.exe -m streamlit run streamlit_app.py
```

L'export requiert la sauvegarde S4 indépendante référencée par
`data/phase1/s4/final02/backup.json`, le PDF source et les preuves finales.
Le dossier de sauvegarde privé doit rester disponible lors de cette préparation.
Il n'est pas nécessaire ensuite pour consulter la page. Un clone sans les données
affiche une consigne de préparation ; aucun document privé n'est recréé.

L'export est un nouveau livrable local autorisé par le propriétaire pour cette
revue, lié au seul Honeywell connu. Il contient le texte et les métadonnées utiles,
pas de secrets, de poids, d'archive complète ni d'autres documents. Le manuel est
autorisé pour démonstration locale ; aucun droit de redistribution publique n'est
affirmé. Ne pas publier cet export sur Streamlit Community Cloud ou un autre site.

## Lecture et intégrité

- `data/presentation/honeywell.json` : export de présentation, immuable pour la
  page ; une empreinte séparée détecte les modifications accidentelles.
- L'exporteur vérifie le manifeste de sauvegarde, les fichiers référencés,
  l'identité du document, les éléments et les références des points de la même
  génération S4. Les comptes sont calculés à partir de ces éléments.
- À chaque interaction, la page vérifie l'export, le PDF et les preuves liées
  avant d'afficher du contenu. En cas d'absence ou d'altération : refus explicite.
- Les figures affichent les octets embarqués d’origine relus depuis le PDF et
  comparés à leur empreinte ; les pages sont rendues pour la consultation.
  Aucun texte généré par IA, HTML documentaire actif ou lien arbitraire n'est exécuté.
- L'export ne contient pas une autorité de droits actuelle. Les groupes affichés
  décrivent la campagne enregistrée. La page ne se connecte pas aux magasins et
  ne prétend pas vérifier une révocation actuelle ; l'accès à cette copie locale
  relève du propriétaire qui l'a autorisée. Une future vue des magasins devra
  passer par les services et leurs contrôles actuels.

Le serveur est limité à `127.0.0.1`, sans exposition publique. La page n'est pas
l'authentification HTTP finale. Les versions et les choix d'export sont locaux,
parents DATA-004/008, SEC-003/004 : PDF §4.1 p.3, §4.2 p.4 et §9 p.6.

## Présenter en trois gestes

1. Choisir une page, par exemple 19 : la source apparaît à gauche et les éléments
   extraits à droite. Choisir texte, tableau ou image pour expliquer l'ingestion.
2. Dans la section indexation, retrouver le même élément : collection, modèle,
   dimension, identifiant de point et empreinte du vecteur enregistré.
3. Ouvrir les preuves de validation en bas : comparaison des comptes et bilan
   exact S2 initial/correctif. S1–S4 sont validés ; livraison globale phase1 en
   attente séparément, phase2 non ouverte.

## Vérifier la page

```powershell
.venv/Scripts/python.exe -m pytest tests/test_presentation.py -q
```

Ces contrôles utilisent les données réelles exportées, les interactions Streamlit
en mémoire et des copies altérées pour les refus. Ils ne relancent aucun benchmark
neuronal ni les scénarios de panne des magasins.


## Présentation visuelle — CHG-0083, 2026-11-05

La structure reprend l’exemple Streamlit fourni par le propriétaire : barre
latérale de configuration et d’exploration, document chargé, inventaire,
source/extraction côte à côte, puis indexation de l’élément choisi. Une seule
page, sans navigation multipage. Le matériel affiché est celui du projet
(RTX 3070 Laptop 8 Go/32 Go RAM), pas une détection de modèles en cours de charge.

Les choix sont présentés selon leur rôle : PyMuPDF/docTR/BGE-M3/tour image CLIP
pour le socle ; Qwen3.5-4B Q8_0 et reranker du banc IA dans un panneau distinct.
Le filtre d’inventaire est lexical sur les éléments enregistrés, sans recherche
vectorielle. Les aperçus ont une hauteur réglable. L’affichage d’une figure vérifie
les octets embarqués d’origine ; il n’utilise plus un recadrage comme substitut de
cette image. L’intégrité de la source et de l’export reste vérifiée à chaque rerun.

Les commandes d’importation générale, de recherche et de génération de l’exemple
ne sont pas ajoutées comme commandes fictives : elles nécessiteraient leur propre
raccordement aux services et validations de périmètre. Les choix SAN/Mac/CPU du
code de référence ne remplacent aucun composant MAINTiDOC.

Contrôles : 8 PASS dans `data/presentation/ui-reference-20261105-01.xml` ; inventaire
filtré, configuration de projet, navigation et point associé, image exacte et refus
d’altération. Aperçu navigateur : `data/presentation/preview-20261105.jpg`.


## Importer un nouveau PDF — CHG-0085, 2026-11-05

Le formulaire en haut de la même page permet de choisir un PDF, confirmer son
usage autorisé et cliquer **Importer le PDF**. L’import écrit une source locale ;
la consultation des anciennes preuves reste une section distincte.

- Vérification réelle du format, ouverture sans mot de passe, PDF non réparé,
  nombre de pages et géométrie des pages. Limites locales d’import : 50 000 000
  octets, 500 pages, 25 millions de pixels par page au facteur d’aperçu1,4.
  Ce sont des bornes de préparation/aperçu, pas les plafonds d’ingestion validés.
- La première importation conserve les octets sous
  `data/benchmarks/maintenance/imports/<sha256>.pdf` et ajoute une entrée au
  catalogue. Le nom fourni sert de métadonnée ; il ne choisit jamais le chemin
  d’écriture. Les écritures sont sérialisées par verrou OS.
- Le catalogue est publié par remplacement atomique après la copie ; l’ancienne
  version est sauvegardée dans `catalogue_history/`. Si une publication échoue,
  une source déjà copiée peut rester à réconcilier ; aucun succès n’est annoncé.
- Un PDF déjà connu par son empreinte renvoie son entrée existante, sans copie ni
  changement de statut. Deux PDF différents ayant le même nom sont conservés.
- Le dernier PDF enregistré peut être prévisualisé ; sa source est relue et son
  empreinte vérifiée. Nouveau statut : **source importée, non ingérée/non indexée**.
  Aucun groupe ou famille définitive n’est inventé ; ces données restent à revoir
  avant toute ingestion par les services.
- L’import fonctionne même si les données de démonstration historiques manquent.
  Il ne déclenche ni PostgreSQL/MinIO/Qdrant ni OCR/embeddings. Les compteurs
  76/1641/1457/184 de la section suivante concernent seulement l’ancienne campagne.

Un PDF Searchline déjà enregistré est reconnu comme doublon. Ses110 pages sont
acceptables pour l’import de source ; elles dépassent toujours les plafonds de
l’ingestion actuelle (défaut50 et ancienne exécution100). Aucun de ces plafonds
n’est modifié. Le serveur reste local ; l’import n’autorise aucune publication.
La limite Streamlit par widget et la validation applicative s’appliquent à la
page ; le nouveau réglage serveur maxUploadSize=50 s’applique au prochain lancement
si un serveur était déjà ouvert avant la modification de configuration.

Vérification : 21 PASS dans `data/presentation/pdf-import-20261105-final03.xml`.
PDF réels uniquement pour les essais nominaux, copies tronquée/chiffrée comme
contrôles négatifs dans des dossiers temporaires. Le test AppTest du parcours
complet injecte le retour UploadedFile, soumet consentement et formulaire en un
seul rerun, puis vérifie le nouveau registre, l’aperçu et le doublon. Il ne pilote
pas le sélecteur de fichier du système. Le formulaire est contrôlé visuellement
dans le navigateur ; l’automatisation du sélecteur IAB n’a pas abouti et n’est pas
présentée comme un import réel exécuté dans ce navigateur.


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


## P3-C1 — recherche globale implémentée, validation en cours — CHG-0143 — 2026-11-10

OWNER INSTRUCTION / MANDATORY « ok implement it now ». L’interface appelle désormais le graphe documentaire en mode corpus autorisé ; le manuel affiché sert à l’exploration et ne filtre plus la question. Index actifs seulement, refus des sources interdites avant toute lecture descriptive/recherche ; documents non préparés signalés comme non recherchés. Une indisponibilité ou incompatibilité d’un index autorisé bloque explicitement plutôt que prétendre à une recherche complète.

Implémentation DERIVED / TARGET, FR-008–019, SEC-003/004 : un encodage question/photo, recherche hybride dense+BM25/RRF dans chaque index autorisé compatible, regroupement des candidats puis un seul reranking commun. Profils descriptifs extractifs : titre du fichier et extraits originaux des deux premières pages (900caractères maximum, pages/éléments tracés), sans constructeur/modèle/équipement devinés. Descriptions utilisées pour classement seulement, pas comme preuve citée ; pas de ré-embedding/indexation ni fine-tuning. Poids inchangés.

Contexte borné à cinq textes et réglages pages/images existants, éventuellement plusieurs documents. Colonnes voisines autorisées conservent leurs sources séparées. Images reliées aux pages textuelles choisies, photo utilisateur dans son canal. Chaque citation garde source/version/génération/index/page/élément/hash. Les identifiants d’éléments homonymes de deux PDF restent distincts. Descriptions, droits et source de tous les documents recherchés sont relus avant classement, après récupération, après génération/critique et à chaque affichage/reprise ; snapshots liés à la cohérence de réponse. Révocation d’une source du corpus invalide l’ancienne réponse, même si non citée. Sessions globales séparées des sessions mono-document et chargement indépendant de l’explorateur.

Premier essai réel RTC sur trois documents PASS,154,719s,4appels modèle/0MCP ; cette révision intermédiaire précède la dernière garde de révocation. Régression finale266tests PASS, contrôle rouge de révocation conservé puis corrigé ; nouvel essai réel final en cours. Les anciennes preuves mono-document restent historiques. Aucune garantie générale extraction/qualité/p95/échelle de production ; modèle génération/critique identique, corpus de trois documents connus, IAM HTTP final non livré. P3-C1 non clôturé humainement, livraison Phase3 en attente, MCP non ouvert.


## P3-C1 — bilan technique final — CHG-0144 — 2026-11-10

**IMPLÉMENTÉ / TESTÉ / DÉMONTRÉ ; revue humaine du complément et livraison Phase3 EN ATTENTE.**266tests ciblés PASS, zéro échec/erreur/skip ;13cas nouveaux de corpus, contrôle rouge révocation conservé puis corrigé. Nouvelle question exacte RTC sur révision finale :3index autorisés interrogés,60candidats, reranking commun, réponse vérifiée Searchline page65,159,063s,4appels modèle/0MCP. Même réponse/session affichée et rechargée avec respirateur dans l’explorateur, sans nouvelle inférence. Capture navigateur après redémarrage montre « Recherche dans tous les documents autorisés et prêts » et « Manuel à explorer » ; réglages assistant conservés.

Trois recherches/rerankings CUDA réels supplémentaires retrouvent la bonne source : Installation Failed→Searchline63, nettoyage RU6500→respirateur76, alimentation→Searchline66. Ces trois essais sont de récupération uniquement, pas trois nouvelles réponses VLM. Une demande complète supplémentaire sur pièce absente ZXQ-999999 termine en abstention avec claims vides, aucun fait inventé. Révision et modèles inchangés pendant ces contrôles finaux ; cas connus, pas de qualité/p95 général certifié ni OCR régional nouveau livré.

Preuves : scratch/global-implementation/review.json, final-regression.xml, rtc-final.json, real-ui.json, final-code.json ; dossier data/presentation/global_validation/9f2df7300daf4adf86bc0a8ddb78cd8e/summary.json. Guide reproductible scripts/phase3/GLOBAL_IMPLEMENTATION_README.md. Traces runtime corpus/global_validation exclues de Git, notes privées sauvegardées séparément. Aucun staging/commit/push. Aucune livraison humaine Phase3 ni ouverture MCP déduite de ces PASS.
