# P4-S2 — création MCP après approbation exacte

## Validation P4-S2 et ouverture P4-S3 — CHG-0172 — 2026-11-16

OWNER INSTRUCTION / MANDATORY : « go ahead », réponse à « Valider P4-S2 ? », suivie de « continue ». S2 VALIDÉ dans la portée CHG-0171 :376tests, démonstration MCP réelle avec gestes TEST_ONLY/ticket fictif, limites conservées. Empreintes code/preuves recontrôlées inchangées, accord data/phase4/s2/human-approval.json et snapshot approuvé séparé. T05 clôturée,5/5 tâches S2 ; aucun test/modèle relancé pour cet accord. P4-S3 autorisé : parcours maintenance, MCP réel, prévisualisation/édition/geste humain/création via UI ; tests et démonstration puis validation humaine avant S4. S4 NON OUVERT, Phase4 NON LIVRÉE. Aucun ticket approuvé par cet accord de sprint.

Autorisation séquentielle CHG-0167, S1 validé CHG-0169. [Décisions locales et limites](S2_DESIGN.md). Le bilan chiffré et les empreintes sont dans `data/phase4/s2/review.json`. S3 et S4 restent fermés jusqu'à validation humaine S2.

## Fonctionnement livré dans ce sprint

Mode lecture S1 conservé par défaut. Le mode création expose exactement :

```text
get_equipment_history(equipment_id)
get_open_tickets(equipment_id)
create_ticket(equipment_id, title, description, approval_token)
```

FROM PDF / MANDATORY, §6 p5 : droits serveur par appel ; utilisateur et contenu exact approuvés ; modification imposant revalidation ; idempotence. Les schémas, SQLite, jeton et durée sont des choix locaux DERIVED / TARGET, pas des technologies/formats exigés par le PDF.

Un composant interne de confiance prépare et relit le brouillon complet ; après affichage et geste humain, il approuve cette prévisualisation exacte. Le serveur fournit un jeton opaque aléatoire ; seule son empreinte est stockée. Cet émetteur n'est pas exposé comme outil MCP. Le serveur vérifie propriétaire, contenu, révision, droits actuels, époque des droits et validité avant de créer.

Création et reçu d'idempotence sont une seule transaction. La clé persistante est résolue depuis le jeton : aucun argument supplémentaire ajouté à la signature officielle. Rejouer la même demande donne le même ticket. Deux brouillons distincts approuvés restent deux demandes distinctes.

Chaque édition invalide les accords, même retour au texte précédent. Réapprobation remplace le jeton précédent. Changement des droits/principaux/équipements invalide tous les accords précédents de manière conservatrice, même si les droits sont ensuite restaurés. Il faut relire puis approuver à nouveau. Durée locale retenue pour essai : 300s. Un effet non encore commis est refusé après expiration ; un reçu déjà commis reste relisible avec le même jeton/contenu, sans nouvelle création, sous droits courants et accord non révoqué. Rétention des jetons/reçus à définir pour exploitation.

## Démonstration reproductible (PowerShell, racine du dépôt)

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe scripts/phase4/verify_s2.py
```

Chaque lancement crée un dossier neuf `data/phase4/s2/demo-…` et une base fictive distincte. Approbations simulées **TEST_ONLY**, pas de geste humain réel ni ticket de maintenance réel. Deux processus MCP concurrents créent un seul ticket fictif ; reconnexion et reprise retrouvent le même ; altération, édition/retour et révocation/restauration refusées. `summary.json` ne contient aucun jeton ; les jetons restent en mémoire dans le harnais.

```powershell
.venv/Scripts/python.exe -m pytest tests/test_mcp_creation.py tests/test_mcp_maintenance.py -q
```

Tests de validité avec horloge injectée, changements de droits, concurrence SQLite, rollback par panne transactionnelle contrôlée et erreurs stockage. Les fixtures et gestes de tests ne valent pas approbation humaine d'un ticket réel.

## Utilisation technique du serveur dédié

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe -m maintidoc.maintenance.server --database data/phase4/s2-local.sqlite3 --initialize-creation-demo
.venv/Scripts/python.exe -m maintidoc.maintenance.server --database data/phase4/s2-local.sqlite3 --user demo-tech --enable-creation
```

L'initialisation refuse un fichier existant. Aucun changement des bases/preuves S1. Sans `--enable-creation`, seulement les lectures sont annoncées. Identité fixée par le lanceur local de confiance ; le modèle ne reçoit ni API d'approbation ni faculté de choisir une identité. Le client Python peut appeler `create_ticket` uniquement après réception d'un jeton émis par le composant de confiance.

## Limites conservées

UI humaine et rattachement LangGraph/session documentaire : S3, non livré ici. Authentification HTTP multi-utilisateur, chiffrement/rétention, résistance à l'administrateur disque, restauration d'une ancienne base ou recul de l'horloge système : non certifiés. Le compte local, le lanceur, le disque et l'horloge sont de confiance. Pas de pilotage physique, intervention autonome ou diagnostic garanti. Aucun modèle/GPU ni inférence réelle requis pour ce sprint ; les tests infrastructure historiques ne sont pas relancés. Une validation du sprint n'approuve aucun contenu de ticket.
