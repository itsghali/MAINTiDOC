# P4-S4 — consolidation et dossier de livraison

2026-11-16. Autorisation séquentielle CHG-0167 après validation S3 CHG-0175. DERIVED / TARGET, parents FR-020–028, SEC-003/004/005/009/010 et CON-010. Obligations source FROM PDF / MANDATORY §6 p5, §9 p6–7 : droits par appel, accord exact, idempotence, retours d'outils non fiables et compteurs3MCP/6modèle. Plafond global60s retiré localement CHG-0110 ; pas de nouvelle conformité à cette prescription source prétendue.

| Tâche | Travail autorisé | Critère de preuve |
|---|---|---|
| T01 | Figer périmètre, code et preuves antérieures | Accord S3, snapshot et empreintes inchangés |
| T02 | Pannes/reprise, révocation et injections intégrées | Coupures de processus avant/après commit, concurrence, erreurs sûres et données MCP isolées |
| T03 | Régression consolidée | Suites locales S1–S3 + cas S4, aucun échec/erreur/skip masqué |
| T04 | Démonstration réelle finale | Formulaire, recherche/VLM/contrôle, vrai MCP, pause/accord TEST_ONLY, création unique et reprise nouveau processus |
| T05 | Bilan et deux décisions humaines distinctes | Clôture S4 puis livraison Phase4 ; aucun PASS ne vaut accord |

Cas additionnels : expiration avant effet payée sans retry, stockage maintenance absent/restauré sans fallback, droits révoqués après commit (reçu caché mais effet conservé), reçu manquant sans nouvelle création, appels inconnus refusés, injection historique/tickets jamais transmise comme instruction au modèle ni au rendu Markdown. Les coupures affectent exclusivement les processus et bases fictifs de tests. Aucun modèle, manuel, poids ou backend de stockage modifié pour fabriquer un succès.

Démonstration neuronale finale sur code figé : retour MCP malveillant contrôlé, contenu maintenu séparé des preuves et des prompts, réponse sourcée, bouton exact et ticket fictif uniquement. Les gestes AppTest restent TEST_ONLY. Pas de généralisation à toutes injections, au corpus final, à la photo ou à p95. Les limites identité locale/administrateur/horloge, rétention/chiffrement et absence de transaction distribuée restent publiées ; Phase5 n'est pas ouverte par S4.
