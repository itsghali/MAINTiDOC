# Catalogue maintenance lié aux manuels — CHG-0183

Instruction propriétaire CHG-0182, conception [CATALOGUE_PLAN](CATALOGUE_PLAN.md). Organisation locale **DERIVED / TARGET**, parents FR-020–026, SEC-003/004/009. Les droits serveur et l'approbation du contenu exact restent **FROM PDF / MANDATORY**, spécification §6 p5. Aucune nouvelle exigence ou technologie imposée au PDF.

| Fiche fictive MCP | Référence documentaire | Page PDF, comptée depuis 1 |
|---|---|---|
| `DEMO-GAZ-001` | Détecteur de gaz infrarouge — Searchline Excel | Searchline, 1 |
| `DEMO-MASQUE-5400` | Masque facial complet — Honeywell 5400 | Honeywell, 39 |
| `DEMO-MASQUE-7600` | Masque facial complet — Honeywell 7600 | Honeywell, 39 |
| `DEMO-MASQUE-RU6500` | Masque facial complet — Honeywell RU6500 | Honeywell, 39 |
| `SAN-LAB-2000` | Baie SAN à deux contrôleurs, fictive | Manuel pédagogique SAN, exemple d'identifiant page 7 ; description page 2 |

Les noms/modèles sont tirés des manuels. Les identifiants `DEMO-*` sont locaux ; `SAN-LAB-2000` reprend l'exemple du manuel fictif. Aucun numéro de série ou équipement physique du propriétaire n'est établi. L'association enregistre SHA-256 et page ; elle ne filtre pas la recherche globale et ne remplace pas une citation vérifiée. Les cinq nouvelles fiches commencent sans intervention ni ticket.

## Utilisation

Actualiser l'application. Ouvrir « Maintenance de démonstration », cocher « Consulter la maintenance », puis choisir le nom de l'équipement. Son identifiant se remplit automatiquement ; le confirmer avant de poser une nouvelle question. Chaque changement dans la liste annule cette confirmation. Le brouillon de ticket reste facultatif et sa création exige ensuite un clic sur son contenu exact.

Les anciennes fiches `DEMO-E1`/`DEMO-EMPTY` et leurs tickets restent conservés, accessibles par la saisie directe selon les droits. La liste affiche les cinq fiches nommées autorisées aux deux lectures. La question documentaire seule ne consulte pas ce catalogue.

## Inscription explicite sur une base locale

Les trois PDF doivent être autorisés et prêts dans le corpus courant. Initialiser une **nouvelle** base seulement si nécessaire selon [S3_README](S3_README.md) ; ne pas écraser une base existante. Depuis la racine :

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe scripts/phase4/link_equipment.py --report scratch/catalogue-registration.json
```

Base par défaut : `data/phase4/local/service.sqlite3`, ou `MAINTIDOC_MCP_DATABASE` déjà configurée. Option `--database` disponible. Le fichier de rapport ne doit pas exister. L'inscription ajoute les fiches et trois permissions au seul profil existant `local_owner`, après vérification des octets originaux et des pages. Aucun historique/ticket n'est réécrit. Réexécution identique : aucun changement, aucun droit révoqué rétabli. Collision de métadonnées : transaction entièrement refusée. Une première inscription avance l'époque des droits et invalide les anciens accords ; régénérer les réponses sous les droits actuels.

Le sélecteur est une lecture interne filtrée du stockage local ; aucun quatrième outil MCP. Les signatures restent `get_equipment_history(equipment_id)`, `get_open_tickets(equipment_id)`, `create_ticket(equipment_id, title, description, approval_token)`.

## Vérification et limites

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe -m pytest tests/test_mcp_catalogue.py tests/test_mcp_workflow.py -q
```

Preuves locales : `scratch/mcp-document-catalogue/`. Tests sur les vrais PDF existants, vrais échanges stdio, bases isolées et frontières documentaires/modèles contrôlées. Le ticket de test est fictif, approbation simulée TEST_ONLY ; aucun ticket créé dans la base utilisateur. Vérification séparée de la base locale et du formulaire public sans inférence. Aucun modèle, poids, index ou dépendance ajouté. Les validations historiques de sprint restent attachées à leurs révisions ; la livraison humaine Phase4 reste distinctement en attente, Phase5 non ouverte.

Bilan 2026-11-16 : **31 tests ciblés PASS, 425 tests de régression PASS**, zéro échec/erreur/skip final. Première régression interrompue par le propriétaire : journal partiel conservé, aucune réussite déduite. Vérification locale séparée PASS : cinq fiches visibles, dix lectures MCP vides, trois outils exacts, sélection `DEMO-GAZ-001` dans le formulaire public avec confirmation encore fausse, historique/tickets anciens identiques à la sauvegarde. Seconde inscription : zéro ajout, cinq inchangées, même époque. Un premier harnais de vérification a échoué sur la forme de la réponse de découverte SDK ; correction du harnais seul, journal initial conservé.
