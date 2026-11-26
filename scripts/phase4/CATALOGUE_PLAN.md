# Catalogue MCP lié aux références des manuels

2026-11-16. Instruction propriétaire : « relis les au catalogue mcp but replace searchline Excel with an orther identifiant ». Autorise cinq fiches fictives liées aux références effectivement consultées ; choix local DERIVED / TARGET, pas de nouvelle exigence PDF ni inventaire réel automatique. Parents FR-020–026, SEC-003/004/009 ; droits serveur et accord exact FROM PDF / MANDATORY §6 p5 restent inchangés.

| Identifiant local retenu | Désignation de démonstration | Provenance du modèle |
|---|---|---|
| DEMO-GAZ-001 | Détecteur de gaz infrarouge — Searchline Excel | Manuel Searchline, p1 ; identifiant local, pas un numéro de série constructeur |
| DEMO-MASQUE-5400 | Masque facial complet Honeywell5400 | Manuel Honeywell, p39 ; identifiant local |
| DEMO-MASQUE-7600 | Masque facial complet Honeywell7600 | Manuel Honeywell, p39 ; identifiant local |
| DEMO-MASQUE-RU6500 | Masque facial complet HoneywellRU6500 | Manuel Honeywell, p39 ; identifiant local |
| SAN-LAB-2000 | Baie de stockage SAN à deux contrôleurs, fictive | Manuel pédagogique SAN, p2/p7 ; Equipment ID illustratif p7 |

Les modèles et noms sont établis par ces sources ; les fiches de maintenance et les nouveaux identifiants DEMO sont une organisation fictive explicitement demandée par le propriétaire. Aucune identité d'équipement réel, aucun historique ou ticket réel n'est inventé. Les nouvelles fiches commencent sans historique ni ticket. L'association au PDF est une provenance de catalogue, jamais une preuve de réponse, un filtre exclusif de recherche ou un droit documentaire supplémentaire.

Implémentation : extension SQLite additive, inscription explicite avec vérification des PDF autorisés/SHA/pages, sélection UI par nom et remplissage de l'identifiant. Listing interne limité aux équipements actifs autorisés aux deux lectures ; aucun quatrième outil MCP ajouté. Les trois signatures restent exactes. L'inscription initiale autorise seulement le profil local_owner existant ; réexécution idempotente sans rétablir de droits révoqués. Anciennes fiches DEMO-E1/DEMO-EMPTY et tickets conservés, sauvegarde SQLite cohérente avant opération ; anciens rapports jamais migrés. Les changements de droits avancent l'époque existante et invalident les accords antérieurs, revalidation obligatoire.

Tests : vérification des sources, idempotence/conflits/révocation, listing filtré, sélection/confirmation UI, vraies lectures et création TEST_ONLY sur nouvelle fiche avec reprise idempotente. Régression adaptée au changement de catalogue ; aucune nouvelle inférence ou qualification générale produit déduite. La livraison humaine Phase4 reste en attente, Phase5 non ouverte.
