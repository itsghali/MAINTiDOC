# P3-S3 — sessions durables et reprise humaine

Autorisation propriétaire « s2 valide. next sprint », CHG-0118. DERIVED / TARGET,
parents FR-020/022–028, SEC-003/004, CON-010 ; PDF §6 p4–5, §7 p5, §9 p6–7.
ADR-025 sélectionne SQLite local pour le prototype ; ce choix n’est pas imposé
par le PDF. LangGraph/SqliteSaver3.1.3 conserve les checkpoints sous
`data/agentic_sessions/sessions.sqlite`, avec métadonnées transactionnelles privées.

Reprise d’une session arrêtée au point humain, y compris dans un nouveau processus,
sans réexécuter retrieval, VLM ou historique. Identité propriétaire vérifiée avant
lecture du contenu/checkpoint ; droits, source, index, génération, groupes et
empreinte code/prompts/versions relus avant exposition/opération. Changement de
politique puis restauration des mêmes droits ne réautorise pas une ancienne
révision. Profil propriétaire local existant ; aucune authentification HTTP
multi-utilisateur ni protection contre un administrateur du disque revendiquée.
Chiffrement applicatif et durée de conservation restent Phase5/TBD.

Le budget est réservé et commit avant effet. Les appels tentés restent comptés
après arrêt brutal. Session interrompue au milieu d’un appel automatique : reprise
refusée, nouvelle demande explicite nécessaire ; aucun rejeu incertain. Verrou
par session entre processus et révision attendue protègent les écritures concurrentes.
SQLite journal WAL/synchronous FULL, pas de fallback mémoire en cas d’erreur.
Le stockage contrôle et le checkpoint ont des commits distincts : divergence sous
panne = refus fermé et régénération, pas une promesse de transaction distribuée.

Titre/description éditables ; changement d’équipement exige nouveau parcours.
Toute édition modifie la révision et annule l’approbation. Dans l’UI, cliquer
« Approuver » avec des modifications les enregistre uniquement : relire puis
approuver explicitement la nouvelle révision. Approbation liée au propriétaire,
révision et contenu exact ; anciens contenus/révisions refusés. État terminal
`approved_pending_mcp` : aucun ticket créé, aucun approval_token émis. Le digest
local est un contrôle de cohérence, ni signature ni jeton MCP. Phase4 devra encore
implémenter autorisation serveur, jeton et idempotence. Aucune approbation humaine
d’un ticket réel déduite des clics simulés de démonstration TEST_ONLY.

## Reproduction

```powershell
uv pip install --python .venv/Scripts/python.exe langgraph-checkpoint-sqlite==3.1.3
$env:PYTHONPATH='src'
$env:LANGSMITH_TRACING='false'
$env:LANGCHAIN_TRACING_V2='false'
.venv/Scripts/python.exe -m pytest tests/test_sessions.py tests/test_live_workflow.py tests/test_orchestration.py tests/test_assistant_runtime.py tests/test_grounding.py tests/test_calibration_metrics.py tests/test_evidence_context.py tests/test_retrieval.py tests/test_retrieval_verifier.py tests/test_assistant.py tests/test_presentation.py tests/test_manual_import.py tests/test_manual_processing_ui.py tests/test_image_import.py -q
.venv/Scripts/python.exe scripts/phase3/verify_s3.py
```

Le harnais crée un dossier neuf sous data/phase3/s3/. Il utilise un parcours CUDA
Searchline avec historique/équipement TEST_ONLY, puis reprise dans de nouveaux
processus et rendu/édition UI sans modèle. Les fonctions modèle sont interdites
dans ces processus de reprise. Gestes d’approbation simulés, aucune création.
L’autre volet ingère/indexe la vue mixte Honeywell réelle et traçable dans de
nouveaux magasins `maintidoc-p3-s3`, ports15493/19196/19197/16393. Révocation réelle
pour lecture/édition/approbation, restauration et ancien contexte refusé ; source
constructeur inchangée. Dans ce contrôle ACL, génération/critique sont des doubles
TEST_ONLY ; le calcul OCR/index est réel. Aucun faux manuel, aucune ACL UI modifiée.
Modèles non-VLM sous D:/models, aucun téléchargement ni import SAN.

Le premier essai réel a atteint et persisté la pause, puis échoué sur un clic de
harnais désactivé. Après correction du harnais seul, cette pause peut se récupérer
avec `verify_s3.py --resume-trace <dossier-agentic_runs-de-la-pause-intacte>` ; les
contrôles normaux restent actifs, ce mode n’exécute aucune nouvelle inférence VLM.
Les résultats initiaux en échec sont conservés, pas transformés en succès.

API : [SqliteSaver](https://reference.langchain.com/python/langgraph.checkpoint.sqlite/SqliteSaver).
S3 testé partiellement à ce stade ; bilan final et revue humaine en attente.
S4 non ouvert ; Phase3 non livrée. Pas de qualité globale/p95/corpus final certifié.


Correction CHG-0121 : chaque affichage en cache recharge la session autorisée et sa dernière révision ; ancien propriétaire/prompt/code refusé. Trois reproductions cache-red01.xml en échec conservées,237testsPASS après correction. L’empreinte incluant l’UI a changé : une nouvelle demande réelle est validée sur la révision finale, les anciennes sessions ne sont pas réautorisées artificiellement.


## Bilan P3-S3 — CHG-0122 — 2026-11-09

**237tests ciblés PASS**, zéro échec/erreur/skip :30nouveaux cas S3 +207régressions S1/S2/P2. Checkpoints LangGraph SQLite durables, propriétaire vérifié avant lecture, droits/source/index/génération/groupes/code/prompts/versions relus avant reprise, opération et affichage en cache. Nouvelle révision engagée par une autre opération immédiatement rechargée ; ancien propriétaire/version refusé. Budget réservé et commit avant effet, conservé après arrêt brutal ; sessions automatiques incomplètes non rejouées. Verrou interprocessus et révision attendue ; altération, corruption et divergence checkpoint/contrôle après erreur de commit refusées.

**Démonstration finale PASS sur révision applicative figée** : nouveau vrai parcours retrieval/reranker/VLM CUDA Searchline18–32V jusqu’à pause persistante, budget5modèle/1historique TEST_ONLY. Nouveaux processus : chargement, édition UI, approbation locale, nouvelle édition invalidant l’approbation, refus de l’ancienne révision et réapprobation exacte. Aucun appel modèle pendant ces reprises, budget inchangé, rendu Streamlit courant vérifié. L’UI enregistre d’abord les champs modifiés puis exige un second geste explicite. Gestes de validation simulés sur équipement/historique TEST_ONLY : **aucune approbation humaine d’un ticket réel déduite ; aucun ticket créé, aucun jeton MCP émis**. État local approved_pending_mcp, digest de cohérence ≠ signature/approval_token ; format/durée/signature et idempotence serveur restent à livrer Phase4.

**Contrôle ACL réel PASS**, magasins dédiés maintidoc-p3-s3 séparés du corpus UI : vue mixte Honeywell réelle tracée, ingestion/indexation réelles et réutilisation de leurs artefacts disponibles sans falsifier les exécutions. Révocation réelle bloque lecture/édition/approbation ; restauration des mêmes groupes ne réautorise pas l’ancienne politique. Source constructeur inchangée. Génération/critique de ce seul contrôle ACL = doubles TEST_ONLY ; ne pas les présenter comme une nouvelle inférence VLM. Aucun droit du corpus UI modifié.

Échecs conservés : sessions02.xml26PASS/1FAILED et première suite réelle FAILED sur clic de harnais désactivé ; harnais corrigé après traitement de la sélection. Reprise intermédiaire PASS de la pause réelle intacte sans nouvelle inférence (real-20261109T212617Z-a83476ff), avant correction du cache. Trois défauts cache UI reproduits cache-red01.xml3FAILED (propriétaire, prompt, révision), puis correction et regression02.xml237PASS. **Nouvelle demande CUDA complète et reprise/ACL PASS après cette dernière correction**, real-20261109T213101Z-0d657376 ; aucune ancienne session rendue artificiellement compatible ni échec requalifié. Code/catalogue VLM inchangés pendant la suite finale.

Limites : profil propriétaire local, aucune authentification HTTP multi-utilisateur ni protection contre administrateur disque certifiée ; conservation/chiffrement applicatif Phase5/TBD. Reprise uniquement au point humain : panne au milieu d’un appel ou divergence des commits exige régénération, sans promesse de transaction distribuée ni perte zéro sous coupure électrique. Historique MCP réel et création Phase4 non livrés ; VLM/reranker/poids/prompts réponse-contrôle inchangés. Template visual_analysis_v1 séparé toujours non livré. Pas de p95 global/qualité générale/corpus final certifiés ; plafond global60s retiré localement CHG-0110. Sources/proofs S2 et approbations historiques intactes ; audit S4 :55/56empreintes identiques, seul pyproject.toml diffère par les dépendances d’orchestration documentées S1/S3, backend phase1 inchangé.

États générés data/agentic_sessions et dossiers acl-sessions ignorés par Git ; sauvegardes SQLite cohérentes par API backup, notes privées sauvegardées séparément. **T01–T04 achevées ; démonstration/bilan T05 achevés, accord humain T05 EN ATTENTE. P3-S3 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; P3-S4 NON OUVERT ; Phase3 NON LIVRÉE. Code applicatif modifié : OUI.** Guide partagé scripts/phase3/S3_README.md ; preuves data/phase3/s3/review.json. S2 VALIDÉ CHG-0118 (5/5tâches), accord humain conservé. Aucun staging/commit/push.


## Clôture P3-S3 / ouverture P3-S4 — CHG-0123 — 2026-11-09

OWNER INSTRUCTION / MANDATORY : « valide. next sprint », réponse explicite au bilan CHG-0122. S3 VALIDÉ dans la portée237tests/reprise/ACL réelles avec historique/gestes d’approbation TEST_ONLY et limites publiées. Empreintes code, preuves et sauvegardes recontrôlées inchangées ; accord data/phase3/s3/human-approval.json. T05 clôturée,5/5tâches ; aucun test/modèle relancé pour cet accord. S4 AUTORISÉ / EN COURS : régression et démonstration intégrées, erreurs/outils indisponibles et dossier de livraison. Écart connu visual_analysis_v1 séparé à solder dans cette consolidation, sans appel modèle supplémentaire. Phase3 NON LIVRÉE, Phase4 NON OUVERTE ; accords distincts de clôture S4 et livraison Phase3 requis.
