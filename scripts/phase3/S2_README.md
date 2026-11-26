# P3-S2 — raccordement du graphe au parcours local

Autorisation propriétaire « valide S1. next sprint », CHG-0113. DERIVED / TARGET,
parents FR-008–018/020/022/023/027/028, CON-010 ; PDF §4.2 p4, §6 p4–5,
§7 p5, §8 p5–6, §9 p6–7. Historique et brouillon obligatoires sur parcours nominal
par instruction propriétaire CHG-0111 ; plafond global60s retiré CHG-0110.

Le graphe utilise le retrieval P2 existant en préparation seule, puis historique,
génération et contrôle VLM séparés. LangChain RunnableLambda compose le parcours ;
PydanticOutputParser valide les objets déjà décodés strictement ; PromptTemplate
prépare le brouillon déterministe avec ticket_draft_v1.yaml. Les prompts de réponse
et contrôle restent inchangés. L’analyse visuelle reste celle du prompt de réponse
existant ; visual_analysis_v1.yaml séparé n’est pas livré par ce sprint.

Le budget partagé par requête compte les tentatives avant transport : BGE texte,
CLIP texte et photo (si présents), un appel predict reranker, chaque chat VLM ;
chargement/déchargement sans prompt ne comptent pas comme inférence. Maximum6
opérations modèle et3ports MCP, sans rejeu automatique modèle. Les lots internes
d’un même predict ne sont pas de nouveaux appels API. Budget étendu conservateur
local DERIVED, pas une définition d’unité prétendue explicite dans le PDF.
Les scopes imbriqués ne peuvent réinitialiser l’allocation. Verrou GPU partagé
entre threads du graphe, libéré après invocation même en erreur.

UI : identifiant équipement explicite ; manque d’identité → clarification sans
modèle. Absence du fournisseur historique → HISTORY_UNAVAILABLE, réponse/brouillon
bloqués. Aucun historique vide fabriqué en production. Le serveur réel MCP reste
Phase4. La démonstration injecte un port TEST_ONLY et l’affiche comme fictif ;
aucun historique industriel réel, aucune création ni approbation active.

Relecture des droits avant/après étapes et à l’affichage. L’empreinte de cohérence
P2 inclut le nouvel état d’orchestration (brouillon/historique) quand présent ; les
anciennes réponses P2 gardent leur calcul. Ce contrôle n’est ni signature, ni jeton.
Checkpoint mémoire local ; aucune API de reprise exposée, durabilité à livrer S3.

## Reproduction

```powershell
$env:PYTHONPATH='src'
$env:LANGSMITH_TRACING='false'
$env:LANGCHAIN_TRACING_V2='false'
.venv/Scripts/python.exe -m pytest tests/test_live_workflow.py tests/test_orchestration.py tests/test_assistant_runtime.py tests/test_grounding.py tests/test_calibration_metrics.py tests/test_evidence_context.py tests/test_retrieval.py tests/test_retrieval_verifier.py tests/test_assistant.py tests/test_presentation.py tests/test_manual_import.py tests/test_manual_processing_ui.py tests/test_image_import.py -q
.venv/Scripts/python.exe scripts/phase3/verify_s2.py
```

La démonstration nécessite magasins locaux/UI, modèles existants sous D:/models,
Ollama et CUDA. Aucun téléchargement. Cas fixés : Searchline alimentation, référence
absente, commande physique, équipement absent, historique indisponible. Rendu
Streamlit, droits et brouillon modifié refusé. Résultats/versions/empreintes sous
data/phase3/s2/ ; chaque exécution neuve conserve les échecs. Aucun p95 global,
taux de qualité, durabilité de session ou MCP réel déduit de ces quelques cas.

API consultée : [PydanticOutputParser](https://reference.langchain.com/python/langchain-core/output_parsers/pydantic/PydanticOutputParser).


Corrections CHG-0116 : réponses UI historiques sans graphe à régénérer ; validation documentaire refusée → clarification/abstention sans faits ni brouillon. Erreur de cohérence/prompt non absorbée. Manuel préalablement indexé requis, indexation séparée disponible. Première suite réelle5PASS avant ces corrections ; nouvelle suite six cas avec photo réelle en cours. Les tests et suites initiaux en échec restent conservés.


## Bilan P3-S2 — CHG-0117 — 2026-11-09

**207tests PASS**, zéro échec/erreur/skip :167régressions P2 (fixture UI adaptée),24tests S1,16nouveaux cas S2. **6parcours intégrés PASS sur révision finale figée** : réponse Searchline18–32V/brouillon/pause, référence absente, photo incompatible, commande physique, identité équipement absente, historique indisponible. Cinq réponses réautorisées/rendues Streamlit ; sixième cas = refus attendu HISTORY_UNAVAILABLE. Brouillon modifié refusé ; anciennes réponses sans graphe à régénérer. Comptage réel partagé avant effets : modèle/historique5/1 Searchline,3/1 référence absente,5/1 photo,0/0 risque/identité absente. Bornes6modèle/3MCP testées ; aucune création ni approbation exposée.

Nuances : historique TEST_ONLY et équipement fictif, aucun transport MCP réel (Phase4). Fournisseur absent bloque le parcours nominal. Photo réelle : abstention sans faits/brouillon, clarification vide, photo_status=readable_identified ; pas de question explicite ni certification d’identification. Pas de critique VLM supplémentaire des abstentions. Analyse visuelle dans le prompt answer existant ; visual_analysis_v1.yaml séparé non livré. LangChain RunnableLambda/PromptTemplate/PydanticOutputParser actifs, ticket_draft_v1 déterministe versionné. Checkpoint mémoire, durabilité/reprise S3 non ouverte. Manuel déjà indexé requis ; indexation séparée existante conservée.

Durées finales observées : Searchline150,844s, référence absente192,422s, photo210,297s, risque0,547s, identité absente0,515s. Petit lot de développement connu : aucun p95 global, qualité générale ou diagnostic garanti. Objectif p95<30s non démontré ; plafond global60s retiré localement CHG-0110, aucune conformité à la prescription source revendiquée. Modèles, prompts answer/evidence et backend ingestion inchangés ; catalogue VLM identique avant/après. Corps applicatif et configuration inchangés pendant la suite finale.

Échecs conservés : premier harnais arrêté avant inférence sur champ catalogue incorrect ; workflow01.xml12PASS/1FAILED (code budget) ; guard-red01.xml2FAILED (ancien affichage/photo) ; regression03.xml206PASS/1FAILED (changement de prompt absorbé). Correction finale CONSISTENCY_FAILED bloquante ; regression04.xml207PASS. Première suite réelle5PASS avant ces gardes conservée, seconde6PASS sur révision finale. Aucun résultat ancien transformé en succès.

Préservation :212/213entrées du manifeste de preuves P2 identiques ; la seule différence est tests/test_assistant.py, fixture UI mise au contrat sans retirer d’assertion. Version antérieure conservée exactement dans data/phase3/s2/test_assistant-before-ui-contract.py, SHA conforme au manifeste P2. Audit S4 :55/56empreintes actuelles identiques ; pyproject.toml diffère par dépendances orchestration ajoutées en S1 approuvé. Anciennes approbations et preuves inchangées ; aucune prétention56/56 actuelle. S1 VALIDÉ CHG-0113,5/5tâches, accord data/phase3/s1/human-approval.json.

**T01–T04 achevées ; démonstration/bilan T05 achevés, accord humain T05 EN ATTENTE. S2 TESTÉ/DÉMONTRÉ, NON VALIDÉ HUMAINEMENT ; S3/S4 NON OUVERTS ; Phase3 NON LIVRÉE. Code applicatif modifié : OUI.** Guide partagé scripts/phase3/S2_README.md ; preuves data/phase3/s2/review.json. Aucun staging/commit/push ; notes privées sauvegardées séparément.


## Clôture P3-S2 / ouverture P3-S3 — CHG-0118 — 2026-11-09

OWNER INSTRUCTION / MANDATORY : « s2 valide. next sprint ». S2 VALIDÉ dans la portée CHG-0117,207tests et6parcoursPASS avec historique TEST_ONLY, limites publiées conservées. Empreintes code/preuves recontrôlées inchangées ; accord data/phase3/s2/human-approval.json. T05 clôturée,5/5tâches ; aucun test/modèle relancé pour cet accord. S3 AUTORISÉ / EN COURS : sessions persistantes, reprise au point humain, isolation utilisateur, droits actuels et approbation exacte invalidée par modification. Aucune création MCP avant Phase4 ; S4 NON OUVERT, Phase3 NON LIVRÉE.
