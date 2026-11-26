# P3-S1 — socle d’orchestration

Autorisation propriétaire CHG-0111. DERIVED / TARGET : FR-012–018, FR-020,
FR-022–029, CON-010 ; PDF §6 p4–5, §7 p5, §8 p5–6, §9 p6–7.
Historique et brouillon obligatoires sur parcours autorisé identifié :
OWNER INSTRUCTION / MANDATORY locale, conditions source conservées dans PLAN.

Graphe LangGraph réel ; ports explicites de services. Accès relus avant/après
opérations ; absence équipement/preuves, refus et erreur bloquent le brouillon.
Réponse/contrôle réutilisent les validateurs P2. Brouillon déterministe depuis
les affirmations vérifiées ; interruption avant approbation. Aucun outil de
création exposé. Historique vide valide accepté, indisponibilité bloquante.

S1 isolé : aucun raccordement Streamlit, transport MCP, inférence nouvelle,
jeton d’approbation, persistance durable ou authentification HTTP livré.
Identité fournie par appelant serveur de confiance ; graphe/checkpointer privés.
Ne pas exposer invoke/update_state/resume directement à un client. Les compteurs
couvrent les ports de ce graphe sans boucle ; S2 doit mesurer les vrais appels
imbriqués. Historique conservé séparément, pas intégré au prompt S1.
LangChain core est installé comme dépendance ; raccordement des composants S2.

## Reproduction

Bibliothèques : `uv pip install --python .venv/Scripts/python.exe langgraph==1.2.20 langchain-core==1.7.6 pydantic==2.14.2`.
Aucun modèle téléchargé. Inventaire exact dans data/phase3/s1/review.json.

```powershell
$env:PYTHONPATH='src'
$env:LANGSMITH_TRACING='false'
$env:LANGCHAIN_TRACING_V2='false'
.venv/Scripts/python.exe -m pytest tests/test_orchestration.py -q
.venv/Scripts/python.exe scripts/phase3/demo_s1.py <dossier-trace-P2-avec-result.json-et-support-response.json>
```

La démonstration rejoue les preuves/réponse/contrôle enregistrés de P2 dans le
nouveau graphe avec identité et historique TEST_ONLY. Elle ne revalide pas les
droits actuels du corpus, la qualité générale ni une connexion MCP.

API consultées : [StateGraph](https://reference.langchain.com/python/langgraph/graph/state/StateGraph),
[interruptions](https://reference.langchain.com/python/langgraph/types/interrupt).

Tests S1 : chemins obligatoires, refus/clarification, droits révoqués pendant
historique, schémas invalides, erreur historique, citation inventée, contradiction,
photo inconnue, séparation des données d’outils et absence de fuite entre sessions.
Premier échec de collecte sans PYTHONPATH conservé graph01.xml ; commande corrigée
graph02.xml : 24 PASS. Régression combinée regression01.xml : 191 PASS (24+167).
Clôture humaine S1 EN ATTENTE ; S2 NON OUVERT ; Phase3 NON LIVRÉE.


## Clôture propriétaire — CHG-0113

« valide S1. next sprint » : S1 VALIDÉ dans la portée ci-dessus ; T05 clôturée,5/5tâches. Empreintes code/preuves inchangées avant accord ; data/phase3/s1/human-approval.json. Aucun test/modèle relancé pour cet accord ; S2 autorisé, phase3 non livrée. Les mentions antérieures d’attente restent historiques.
