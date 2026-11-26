# P4-S3 — maintenance dans le parcours documentaire

## Validation P4-S3 et ouverture P4-S4 — CHG-0175 — 2026-11-16

OWNER INSTRUCTION / MANDATORY : « go ahead », réponse à « Valider P4-S3 ? ». S3 VALIDÉ dans la portée CHG-0174 :394tests, nominal réel avant la dernière garde d'affichage et refus UI réel final, gestes TEST_ONLY et limites conservées. Empreintes code/preuves recontrôlées inchangées ; accord data/phase4/s3/human-approval.json et snapshot approuvé conservé. T05 clôturée,5/5 tâches S3 ; aucun test/modèle relancé pour cet accord. S4 autorisé : consolidation intégrée, pannes/reprise, révocation/injections et dossier de livraison. Deux décisions distinctes après preuves : clôture S4 puis livraison Phase4. Phase4 NON LIVRÉE ; aucune ouverture Phase5 ni approbation d'un ticket réel.

## P4-S3 testé et démontré — CHG-0174 — 2026-11-16

**S1/S2 VALIDÉS CHG-0169/0172. S3 :18 nouveaux tests, régression finale394PASS**, zéro échec/erreur/skip. Parcours maintenance explicite raccordé au graphe et au vrai MCP : recherche globale, historique/tickets séparés des preuves, brouillon si demandé, pause, édition puis clic exact et création idempotente. Démonstration réelle modèles/magasins/Streamlit PASS : réponse Searchline citée, un ticket FICTIF créé par gestes AppTest TEST_ONLY, reprise depuis nouveau processus sans nouvel effet. Dernier changement limité à l'affichage des demandes arrêtées avant lecture :394tests et refus UI réel final0modèle/0MCP PASS ; nominal neuronal conservé sur sa révision précédente, pas réexécuté après ce changement d'affichage. Aucun accord humain d'un ticket réel prétendu. preuves data/phase4/s3/review.json. Base UI locale fictive prête, aucun ticket nouvellement créé dans cette base utilisateur. T01–T04 achevées ; T05 attend validation humaine. **S4 NON OUVERT, Phase4 NON LIVRÉE.** Code applicatif modifié : OUI ; modèles/poids/sources/index et backend stockage inchangés, aucune nouvelle dépendance.

S1 et S2 validés CHG-0169/0172. S3 autorisé CHG-0172, [conception locale](S3_DESIGN.md), ADR-028. S4 reste fermé jusqu'à validation humaine S3 ; Phase4 non livrée. Résultats et empreintes : `data/phase4/s3/review.json` une fois le bilan final constitué.

## Utiliser l'interface

**Catalogue nommé — CHG-0183 :** les références des manuels ont désormais leurs fiches fictives, dont `DEMO-GAZ-001` pour Searchline Excel. Choisir le nom dans la liste puis confirmer l'identifiant rempli ; [correspondances et inscription](CATALOGUE_README.md). Les anciennes fiches `DEMO-E1`/`DEMO-EMPTY` restent disponibles en saisie directe selon les droits. `Demo01` reste inconnu ; refus avant recherche, sans substitution automatique. Après changement de droits ou réingestion, régénérer les anciennes réponses.

La question documentaire globale reste le choix par défaut, sans équipement imposé ni appel MCP. Dans « Maintenance de démonstration », cocher « Consulter la maintenance », choisir une fiche autorisée et confirmer son identifiant. Cocher « Préparer un brouillon de ticket » seulement si un ticket est souhaité, puis poser la question habituelle.

Le graphe recherche dans tous les index autorisés, lit réellement l'historique et les tickets ouverts via MCP, puis génère/contrôle la réponse documentaire. Les données de maintenance sont affichées séparément comme données fictives consultées lors de cette réponse. Elles ne servent pas de preuve documentaire et ne deviennent pas des instructions. L'association de catalogue indique seulement la provenance du modèle, sans identification physique automatique ni routage exclusif vers un manuel.

Une réponse vérifiée peut produire le brouillon demandé, avec pause avant création. L'interface affiche l'identifiant, le titre et la description complets. Toute modification est enregistrée d'abord ; il faut relire la nouvelle révision puis cliquer séparément « Approuver et créer ce ticket fictif ». Ce geste émet l'accord serveur S2 et appelle `create_ticket` sur ce contenu exact. Aucun jeton n'est présenté dans l'interface ou stocké dans la session documentaire. Une validation de sprint n'approuve jamais un ticket.

Après création, le reçu et le contenu créés sont affichés. Recharger retrouve le même reçu sans nouvel appel MCP ni nouvel effet. Si une tentative n'a pas de reçu confirmé, aucun renvoi automatique n'est effectué ; il faut vérifier l'état ou formuler une nouvelle demande.

## Préparer une nouvelle base locale dédiée

Depuis la racine du dépôt, PowerShell :

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe -m maintidoc.maintenance.workflow --database data/phase4/local/service.sqlite3
```

Initialisation explicite, refus d'écrasement. Les bases S1/S2 et preuves historiques restent distinctes. Sans configuration, l'application utilise cette base avec l'identité de démonstration fixe `local_owner`. Le serveur stdio est lancé et fermé par le client selon les appels ; pas de port réseau supplémentaire. Pour une base de démonstration séparée, définir `MAINTIDOC_MCP_DATABASE` dans le processus qui lance l'application. Aucun fichier `.env` n'est chargé automatiquement.

## Tests et démonstration

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe -m pytest tests/test_mcp_workflow.py -q
.venv/Scripts/python.exe scripts/phase4/verify_s3.py
```

Les tests utilisent de vrais échanges MCP stdio et des frontières documentaires/modèles contrôlées TEST_ONLY. Le harnais `verify_s3.py` utilise le vrai formulaire Streamlit/AppTest, les magasins/index autorisés et les modèles locaux existants, sur une nouvelle base de maintenance dédiée. Il vérifie réponse sourcée, pause, édition puis second clic, création fictive et reprise depuis un nouveau processus. Ses gestes humains sont simulés TEST_ONLY ; aucun accord humain réel du propriétaire n'est prétendu.

## Contrôles et limites

Six appels modèle et trois appels MCP maximum par parcours : deux lectures et une tentative de création réservée durablement avant effet. La session documentaire conserve son compteur initial de deux lectures ; la liaison maintenance porte la tentative supplémentaire. Une erreur reste consommée, sans retry automatique. Le reçu est relu localement sous les droits courants, sans nouvel effet ni appel MCP.

La liaison privée associe utilisateur, session, empreinte de réponse et runtime au brouillon. La réponse documentaire figée et le brouillon éditable sont distincts ; les checkpoints historiques ne sont pas réécrits pour simuler une création. Sources/droits/runtime sont revérifiés au chargement, avant effet et à l'affichage. Tout changement de droits maintenance invalide conservativement l'ancien parcours. Une réponse ancienne incompatible doit être régénérée.

Identité locale et administrateur disque/horloge de confiance, aucun IAM HTTP certifié. L'API interne d'approbation est réservée au composant humain de confiance et absente des outils MCP. Pas de transaction distribuée atomique entre droits documentaires et création SQLite ; une révocation concurrente après le dernier contrôle peut laisser un effet commis dont l'affichage est ensuite refusé. Pas de garantie sous rollback d'une ancienne base ou recul de l'horloge. Durée locale du jeton300s conservée dans la portée S2, sans attribution au PDF. Aucun modèle modifié, pilotage physique, intervention autonome ou diagnostic garanti ; aucune qualité générale/p95/corpus final certifié par S3.
