# Pipelines par phase — état courant

## LangSmith implémenté — CHG-0148

[Guide d'utilisation et statut](LANGSMITH_README.md) : instrumentation filtrée raccordée au pipeline courant, off par défaut, local offline ou export SDK explicite. Le pipeline de recherche reste inchangé. Connexion SaaS et qualité sur corpus réel non vérifiées ; les statuts CHG-0147 « planifié » suivants sont historiques.

## Lecture actuelle et observabilité prévue — CHG-0147

Le bilan CHG-0144 en fin de fichier prévaut : **recherche globale implémentée/testée/démontrée**, revue humaine/livraison Phase 3 en attente. Les sections mono-document et « pas encore implémentée » ci-dessous sont des états historiques datés.

Pipeline courant : accès/corpus actif → encodage commun → **BGE-M3 dense + BM25 → RRF** dans chaque index → regroupement → **BAAI/bge-reranker-v2-m3** commun → contexte → VLM → vérification. LangSmith est un complément **planifié** qui observera ces opérations après filtrage des données. Voir [data flow, spans et limites Qdrant](LANGSMITH_PLAN.md#7-propagation-spans-et-instrumentation-concrète). Aucun moteur de recherche ajouté.

2026-11-10 — CHG-0134. OWNER INSTRUCTION / MANDATORY locale : rendre explicite
le pipeline possible en Phase3 et affecter le reste à la phase adéquate.
Ce découpage est local ; les conditions du PDF restent inchangées.

## Phase3 — pipeline documentaire disponible en mode mono-document

Préparation issue de Phase1 : PDF autorisé → conservation de l’original →
extraction native / OCR si nécessaire → éléments et provenance → index texte/visuel.
Une photo importée est validée/conservée, puis jointe à la question ; elle ne
constitue pas un manuel indexé et son analyse attend la demande.

```mermaid
flowchart TD
    Q[Question et photo facultative] --> A[Vérifier accès et source active]
    A --> D[Contrôler la demande et la photo]
    D --> R[Recherche autorisée et reranking]
    D -->|Demande hors rôle| X
    D -->|Photo inexploitable| C
    R --> E[Extraits et images documentaires pertinents]
    E --> G[Génération locale avec sources]
    G --> V[Vérifier citations et soutien]
    V --> S[Réponse sourcée]
    A -->|Accès refusé ou source indisponible| X[Arrêt explicite]
    R -->|Preuves absentes ou insuffisantes| C[Clarification ou abstention]
    G -->|Photo inexploitable ou risque| C
    V -->|Références non soutenues ou conflit| C
```

LangGraph porte l’orchestration ; recherche/reranker proviennent de Phase2.
Les droits courants, liens document/version/page/élément, refus et budgets restent
appliqués. Aucun identifiant équipement requis pour consulter un manuel ; aucun
appel historique, brouillon, approbation de ticket ou création dans ce parcours.
Les contrats de maintenance déjà préparés et tests internes TEST_ONLY sont
conservés comme préparation de Phase4, sans dépendance pour cette consultation.

FROM PDF / MANDATORY : ancrage et références §4.2 p4, gestion d’incertitude §8
p5–6, orchestration §6–7 p4–5, accès §9 p6–7. Mode UI documentaire et répartition
opérationnelle : OWNER INSTRUCTION / MANDATORY locale ; enchaînement concret
DERIVED / TARGET, parents FR-008–019, SEC-003/004, CON-006/007/010.

## Suite affectée aux phases adéquates

| Phase | Périmètre de réalisation restant | Limite actuelle |
|---|---|---|
| 4 — MCP | Identifiant confirmé → historique autorisé si nécessaire → réponse vérifiée → brouillon si demandé → prévisualisation → approbation exacte → création serveur idempotente ; consultation des tickets ouverts | Connexion réelle et création non livrées ; revue/autorisation Phase4 requise. PDF §6 p4–5 ; conditions « si nécessaire » / « si demandé » conservées. |
| 5 — Sécurité/gouvernance | Consolider authentification, autorisations, secrets, injections, journalisation minimale et politiques de conservation/chiffrement | Les contrôles documentaires et refus existants restent obligatoires dès maintenant ; aucun report de sécurité de base. PDF §9 p6–7. |
| 6 — Évaluation/adaptation | Corpus/scénarios vérifiés, mesures recherche/réponse/citations/sécurité/temps, comparaison sans/original/adapté ; adaptation exclusive du petit reranker | VLM inchangé, résultats y compris négatifs publiés ; pas de qualité globale déduite des tests ciblés. PDF §5 p4, §10 p7–8. |
| 7 — Produit/déploiement | Intégration et interface finales, déploiement reproductible, suivi, retour arrière, limites et démonstration | L’allègement Streamlit actuel améliore le prototype ; ne vaut pas livraison du produit final. PDF §11 p8, §13–14 p9–10. |

L’ordre professeur et les validations séquentielles restent ceux de PLAN.md.
Aucune ouverture ou validation d’une phase ultérieure créée par ce document.
S4 Phase3 validé CHG-0128 ; livraison humaine Phase3 toujours en attente.

## Interface courante

Un bouton « Ajouter un fichier » (PDF/JPG/PNG reconnu automatiquement), question/photo et réponse avec sources ; aucun PDF présélectionné (CHG-0162).
Panneau « Réglages de l’assistant » retiré (CHG-0164) : profil de ressources et
recherche visuelle gérés automatiquement côté application. Questions enregistrées
et exploration détaillée restent repliées ; pas de tableaux de vecteurs,
inventaire, matériel ou métriques techniques affichés par défaut.

Preuves précédentes :252tests distincts CHG-0130 ; Searchline18–32Vcc page66,
147,594s sur cette révision antérieure. Aucune nouvelle mesure modèle inventée
pour le présent remaniement visuel ; résultats de validation au CHANGELOG.md.


Amendement correctif CHG-0138 : la sélection de contexte peut compléter le
premier passage avec des colonnes textuelles alignées voisines, relues sous
droits actuels et citées séparément. Association géométrique candidate uniquement ;
aucune suppression du contrôle des citations ou des garde-fous. Voir le journal.


## Phase3 — cible globale requise, pas encore implémentée — CHG-0141

P3-C1 À RÉALISER / À TESTER avant livraison Phase3. Le diagramme précédent décrit
le parcours mono-document existant, pas une livraison de la recherche globale.

```mermaid
flowchart TD
    Q[Question et photo facultative] --> A[Accès et index actifs du corpus autorisé]
    A --> R[Recherche hybride de chunks dans tous ces documents]
    R --> K[Fusion et reranking commun]
    K --> C[Contexte pertinent avec provenance de chaque source]
    C --> G[Génération documentaire]
    G --> V[Vérification citations et soutien sous droits actuels]
    V --> S[Réponse sourcée éventuellement multi-documents]
    A -->|Source interdite ou indisponible| X[Exclusion ou arrêt explicite selon le cas]
    C -->|Preuves insuffisantes ou ambiguës| N[Clarification ou abstention]
    V -->|Soutien absent ou contradiction| N
```

Descriptions documentaires et contexte par chunk enrichissent la recherche sans
remplacer les sources originales ; aucun choix manuel de PDF requis. Cas connus,
accès refusés, ambiguïtés, versions, pannes et budgets doivent être testés. Voir
GLOBAL_RETRIEVAL_REVIEW.md et critères P3-C1 du dossier DELIVERY_REVIEW.md.
MCP/historique/tickets restent en Phase4 ; aucune nouvelle phase ouverte.


## P3-C1 — recherche globale implémentée, validation en cours — CHG-0143 — 2026-11-10

OWNER INSTRUCTION / MANDATORY « ok implement it now ». L’interface appelle désormais le graphe documentaire en mode corpus autorisé ; le manuel affiché sert à l’exploration et ne filtre plus la question. Index actifs seulement, refus des sources interdites avant toute lecture descriptive/recherche ; documents non préparés signalés comme non recherchés. Une indisponibilité ou incompatibilité d’un index autorisé bloque explicitement plutôt que prétendre à une recherche complète.

Implémentation DERIVED / TARGET, FR-008–019, SEC-003/004 : un encodage question/photo, recherche hybride dense+BM25/RRF dans chaque index autorisé compatible, regroupement des candidats puis un seul reranking commun. Profils descriptifs extractifs : titre du fichier et extraits originaux des deux premières pages (900caractères maximum, pages/éléments tracés), sans constructeur/modèle/équipement devinés. Descriptions utilisées pour classement seulement, pas comme preuve citée ; pas de ré-embedding/indexation ni fine-tuning. Poids inchangés.

Contexte borné à cinq textes et réglages pages/images existants, éventuellement plusieurs documents. Colonnes voisines autorisées conservent leurs sources séparées. Images reliées aux pages textuelles choisies, photo utilisateur dans son canal. Chaque citation garde source/version/génération/index/page/élément/hash. Les identifiants d’éléments homonymes de deux PDF restent distincts. Descriptions, droits et source de tous les documents recherchés sont relus avant classement, après récupération, après génération/critique et à chaque affichage/reprise ; snapshots liés à la cohérence de réponse. Révocation d’une source du corpus invalide l’ancienne réponse, même si non citée. Sessions globales séparées des sessions mono-document et chargement indépendant de l’explorateur.

Premier essai réel RTC sur trois documents PASS,154,719s,4appels modèle/0MCP ; cette révision intermédiaire précède la dernière garde de révocation. Régression finale266tests PASS, contrôle rouge de révocation conservé puis corrigé ; nouvel essai réel final en cours. Les anciennes preuves mono-document restent historiques. Aucune garantie générale extraction/qualité/p95/échelle de production ; modèle génération/critique identique, corpus de trois documents connus, IAM HTTP final non livré. P3-C1 non clôturé humainement, livraison Phase3 en attente, MCP non ouvert.


## P3-C1 — bilan technique final — CHG-0144 — 2026-11-10

**IMPLÉMENTÉ / TESTÉ / DÉMONTRÉ ; revue humaine du complément et livraison Phase3 EN ATTENTE.**266tests ciblés PASS, zéro échec/erreur/skip ;13cas nouveaux de corpus, contrôle rouge révocation conservé puis corrigé. Nouvelle question exacte RTC sur révision finale :3index autorisés interrogés,60candidats, reranking commun, réponse vérifiée Searchline page65,159,063s,4appels modèle/0MCP. Même réponse/session affichée et rechargée avec respirateur dans l’explorateur, sans nouvelle inférence. Capture navigateur après redémarrage montre « Recherche dans tous les documents autorisés et prêts » et « Manuel à explorer » ; réglages assistant conservés.

Trois recherches/rerankings CUDA réels supplémentaires retrouvent la bonne source : Installation Failed→Searchline63, nettoyage RU6500→respirateur76, alimentation→Searchline66. Ces trois essais sont de récupération uniquement, pas trois nouvelles réponses VLM. Une demande complète supplémentaire sur pièce absente ZXQ-999999 termine en abstention avec claims vides, aucun fait inventé. Révision et modèles inchangés pendant ces contrôles finaux ; cas connus, pas de qualité/p95 général certifié ni OCR régional nouveau livré.

Preuves : scratch/global-implementation/review.json, final-regression.xml, rtc-final.json, real-ui.json, final-code.json ; dossier data/presentation/global_validation/9f2df7300daf4adf86bc0a8ddb78cd8e/summary.json. Guide reproductible scripts/phase3/GLOBAL_IMPLEMENTATION_README.md. Traces runtime corpus/global_validation exclues de Git, notes privées sauvegardées séparément. Aucun staging/commit/push. Aucune livraison humaine Phase3 ni ouverture MCP déduite de ces PASS.
