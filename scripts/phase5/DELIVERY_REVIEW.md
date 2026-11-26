# Phase5 — dossier de livraison

**S1–S4 validés (CHG-0187/0192/0195/0198). Livraison Phase 5 en attente.** La clôture S4 est enregistrée et liée aux preuves. La décision restante porte sur la livraison Phase 5 dans la portée documentée ci-dessous. Phase 6 reste fermée.

## Périmètre vérifiable

| Frontière | Preuves et portée |
|---|---|
| Identité et droits | S1 : RSA de test fictif,484tests/18contrôles ; S2 : Keycloak réel,512tests/21contrôles. Jetons vérifiés, autorité courante, liaison unique sujet↔principal MCP ; pas de rôle converti en approbation |
| Documents/recherche/affichage | Principal par requête, préfiltrage des magasins réels, sources/pages protégées, reprise et revalidation ; trois sources autorisées de démonstration, pas qualification corpus final multi-familles |
| Confidentialité | S3 :561tests/15contrôles, sessions/checkpoints/photos chiffrés et expirables ; traces brutes désactivées, audit fermé, minimisation textuelle bornée ; hôte/clé de confiance et archives historiques distincts |
| Données hostiles |20cas locaux texte/OCR/MCP, OCR CUDA sur vue de contrôle dérivée d'une page autorisée et retour stdio hostile refusé ; données jamais capables de choisir une destination ou une approbation. Aucune garantie universelle |
| Budgets et destinations |6modèles/3MCP par demande, quotas par sujet et GPU par admissions ; restrictions applicatives locales et sentinelles réseau S4, pas pare-feu/isolation native globale. Override60s CHG-0110 conservé |
| Actions sensibles | MCP exact, autorisation par appel, contenu/identité/accord lié, idempotence Phase4 recontrôlée en S4 ; création HTTP fermée. Tickets fictifs/gestes TEST_ONLY, aucun ticket réel approuvé |
| Longues demandes et pannes | S4 : admission courte, file privée chiffrée, annulation coopérative, résultat non publié avant fin, absence de replay des travaux interrompus et reprise des terminés ; pas préemption instantanée des appels natifs |

## Accords et limites conservés

- S1 : `data/phase5/s1/human-approval.json`, guide S1_README ; limites de l'émetteur fictif conservées.
- S2 : `data/phase5/s2/human-approval.json`, guide S2_README ; nominal255,94s, pas p95, interface de démonstration.
- S3 : `data/phase5/s3/human-approval.json`, guide S3_README ; nominal406s, premier vérificateur incomplet et reprise indépendante réussie. Payloads volontairement purgés, aucune reconstitution JSON inventée.
- S4 : [guide](S4_README.md), [décisions](S4_DESIGN.md), preuves finales à l'issue de la démonstration. Correction du lanceur Ollama et de la course d'expiration explicitement documentées ; aucun bilan historique réécrit.

Les comptages sont historiques sur leurs révisions ; la régression S4 sélectionnée consolide les suites précédentes, pas tous les benchmarks anciens GPU/ingestion. Aucune conformité p95/qualité/citations≥90%/photographique globale, qualification réglementaire ou produit final livrable multiplateforme déduite. Évaluation/reranker Phase6 et déploiement/frontend final Phase7 restent futurs, sous revue séquentielle. VLM/poids inchangés ; aucune adaptation supplémentaire hors reranker autorisée.

## Consolidation finale — CHG-0197

608tests PASS (47nouveaux),19contrôles web réels PASS consolidés, deux démonstrations MCP sensibles séparées. Nouveau nominal307.844s/4modèles/0MCP/3sources, admission1226ms ; aucune qualification p95. Les607/605tests antérieurs et nominal376/400s portent sur leurs révisions, jamais substitués au verdict final. Source applicative finale inchangée pendant régression04 et nouveau parcours ; échecs d'expiration, de liste de sessions, de fixture/encodage et de paramètres de contrôleur conservés.

La création HTTP reste fermée ; la démonstration de création MCP est FICTIVE/TEST_ONLY, pas une validation de ticket réel ni une approbation distante du produit final. Annulation coopérative, garde réseau applicative sans isolation OS générale et16fichiers techniques résiduels après coupure restent des limites de portée. Révisions/dépendances/poids/PDF/index et preuves approuvées recontrôlés ; [preuve finale](../../data/phase5/s4/review.json).**Décision attendue du propriétaire.** Approuver la livraison Phase 5 dans le périmètre testé et avec ses limites publiées.
