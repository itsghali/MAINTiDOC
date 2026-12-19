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

---

## Extension sécurité — P5-S5 Confidentialité et conformité (`VALIDÉ` — `CHG-0336`, issue `#28`)

**Ouverture :** Accord propriétaire `« J'ouvre P5-S5 »` (`CHG-0334`, `data/phase5/s5/opening-approval.json`). Périmètre : [SECURITY_EXTENSION.md](SECURITY_EXTENSION.md#p5-s5--confidentialité-et-conformité-28).

| Volet | Réalisation | Preuve / Référence |
|---|---|---|
| Gouvernance & juridique (*not a lawyer's opinion*) | Inventaire + flux Mermaid, matrice Loi 09-08 / CNDP / RGPD art. 3 (sources consultées le `2026-12-19`), registre de traitements, notice FR, politique de rétention, procédures DSAR & incident + exercice sur table `S5-TT-01`, contrat confidentialité médias/Telegram Phase 7 | [PRIVACY_COMPLIANCE.md](PRIVACY_COMPLIANCE.md) |
| Purge de rétention (`dry_run=True` par défaut) | `purge_runtime` sur sessions documentaires/checkpoints, sessions web, jobs/quotas/audit, photos, traces JSONL ; `PRAGMA secure_delete=ON` + checkpoint WAL ; préservation explicite des preuves `data/phase*/` et archives Streamlit | [privacy.py](../../src/maintidoc/security/privacy.py), `test_security_s5_privacy.py` |
| Outil DSAR admin & refus post-effacement | `export_subject_data` / `erase_subject_data` (CLI + routes `/api/v1/admin/privacy/*` réservées à `responsable_maintenance` + allowlist `MAINTIDOC_PRIVACY_ADMIN_SUBJECTS`), tombe `erased_subjects` refusant tout accès ultérieur (`403 ACCESS_DENIED`) | [privacy.py](../../src/maintidoc/security/privacy.py), [api.py](../../src/maintidoc/security/api.py), [governance.py](../../src/maintidoc/security/governance.py) |
| Pseudonymisation logs/traces | `pseudonymize_subject` & `Span.subject(...)` (HMAC-SHA256 via `MAINTIDOC_OBSERVABILITY_HMAC_KEY`), mode `off` vérifié sans écriture brute | [observability.py](../../src/maintidoc/observability.py) |
| Démonstration & régressions | `verify_s5.py` `PASS` ; `test_security_s5_privacy.py` **`5 PASS`** ; régression locale complète **`1 353 PASS, 1 skip, 0 échec`** ; suite de référence **`692 PASS, 0 skip, 0 échec`** | [S5_README.md](S5_README.md), `data/phase5/s5/review.json` (`56dbabb0...`), `local-regression.xml` (`6695da3e...`), `reference-regression.xml` (`d90bb02b...`) |

**Clôture humaine P5-S5 (`CHG-0336`) :** Accord propriétaire exact `« J'accepte P5-S5 »` lié aux empreintes dans `data/phase5/s5/closure-approval.json`. `P5-S6`, `P5-S7` et Phase 7 restent fermés.
