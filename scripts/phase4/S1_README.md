# P4-S1 — serveur MCP local de lecture

## Validation P4-S1 et ouverture P4-S2 — CHG-0169 — 2026-11-15

OWNER INSTRUCTION / MANDATORY : « ok », réponse à « Valider P4-S1 ? ». S1 VALIDÉ dans la portée CHG-0168 (346 tests dont 23 S1, démonstration réelle, limites conservées). Empreintes du code et des preuves recontrôlées identiques ; accord data/phase4/s1/human-approval.json, snapshot approuvé conservé. T05 clôturée, 5/5 tâches S1. Aucun test/modèle relancé pour cet accord. Selon l'autorisation séquentielle CHG-0167, S2 autorisé : approbation serveur, création/idempotence ; tests/démonstration puis accord humain avant S3. S3/S4 NON OUVERTS, Phase4 NON LIVRÉE. Aucun ticket approuvé par cet accord de sprint.

État : TESTÉ / DÉMONTRÉ, validation humaine de clôture EN ATTENTE. S2–S4 NON OUVERTS ; Phase4 NON LIVRÉE. Autorisation CHG-0167, bilan CHG-0168. [Décisions et limites](S1_DESIGN.md).

## Livré

Vrai client et serveur du SDK officiel Python MCP 2.3.0, processus stdio local. Deux outils découverts par MCP :

- `get_equipment_history(equipment_id)`
- `get_open_tickets(equipment_id)`

Signatures FROM PDF / MANDATORY, §6 p5 ; contrôle des droits à chaque appel. Réponses strictes étiquetées `demo_fictional=true`. Historique vide et panne distingués, autorisations relues sans redémarrer. `create_ticket` non annoncé et invocation refusée ; création et jeton/idempotence relèvent de S2 après accord S1. Le serveur ouvre sa base en lecture seule et ne peut créer de ticket.

## Exécuter depuis la racine du dépôt (PowerShell)

Installer les dépendances optionnelles MCP dans l'environnement du projet existant :

```powershell
uv pip install --python .venv/Scripts/python.exe -r scripts/phase4/mcp-requirements.lock
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe scripts/phase4/verify_s1.py
```

Le script crée un dossier neuf sous `data/phase4/s1/demo-…`, initialise une base fictive, lance le serveur et le client, vérifie lectures/vide/refus/révocation/panne, puis ferme les processus. `summary.json` contient le protocole négocié, les outils et les résultats. La révocation est une modification explicite d'administration de la base de démonstration, pas une écriture par un outil MCP.

Pour préparer une base démo dédiée et lancer manuellement le serveur stdio :

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe -m maintidoc.maintenance.server --database data/phase4/local-demo.sqlite3 --initialize-demo
.venv/Scripts/python.exe -m maintidoc.maintenance.server --database data/phase4/local-demo.sqlite3 --user demo-tech
```

Initialisation refusée si le fichier existe déjà. Le serveur attend ensuite un client MCP sur stdin ; stdout reste réservé au protocole. Un client Python peut utiliser `connect(database, user_id)` et `read(client, tool, equipment_id)` dans un contexte async. Identifiants fictifs : `demo-tech` autorisé, `demo-denied` sans droits, `demo-disabled` désactivé ; `DEMO-E1` contient un historique et un ticket ouvert, `DEMO-EMPTY` est vide. Aucun équipement réel ou lien avec un manuel n'est présumé.

## Vérification

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe -m pytest tests/test_mcp_maintenance.py -q
```

Preuves de cette livraison technique : `data/phase4/s1/review.json`, `tests02.xml` (23 PASS), `regression01.xml` (346 PASS, dont les 23 S1 et 323 régressions), dossier de démonstration référencé dans la revue. Le premier `tests01.xml` conserve 10 échecs/13 succès : le SDK filtre l'environnement hérité et le processus enfant ne trouvait pas le package. Le client transmet désormais explicitement le chemin du package depuis sa propre installation, sans reprendre les variables de secrets du processus parent.

## Limites

Identité fixée par un lanceur local de confiance, un processus par identité ; aucune authentification HTTP multi-utilisateur ni protection contre l'administrateur du disque certifiée. Permissions contrôlées dans la transaction de chaque lecture ; aucun résultat antérieur ne devient une autorisation durable. Données strictement fictives, 100 entrées maximum ; dépassement refusé sans troncature silencieuse. Les retours d'outils sont des données non fiables, pas des instructions. Pas d'intégration LangGraph/UI maintenance, de modèle/GPU, de création ni d'approbation de ticket dans S1. Les tests infrastructure GPU/stockages historiques ne sont pas relancés. Le choix stdio/SQLite est local DERIVED / TARGET, pas une technologie imposée par le PDF ; HTTP et politique des jetons restent à arbitrer dans le sprint concerné.
