# P6-S4 — Revue de l’évaluation système du 10 décembre 2026

Le pilote documentaire réel du 8 décembre a terminé ses **six exécutions sur cinq scénarios**. La relecture des réponses et des citations est terminée. Les contrôles HTTP → MCP et MCP stdio ont été rejoués le 10 décembre sur données fictives. Le nouveau parcours documentaire et le parcours Keycloak restent bloqués dans cette session. P6-S4 reste **In Progress**.

## Pilote documentaire du 8 décembre

Le [préflight](../../data/phase6/s4/pilot-20261208T141924990758Z/preflight.json) confirme les trois magasins, les poids du reranker original `BAAI/bge-reranker-v2-m3` et les empreintes des cas. Les six fichiers individuels concordent avec le [rapport brut](../../data/phase6/s4/pilot-20261208T141924990758Z/review.json). L’empreinte du lanceur du préflight correspond au fichier courant. Le pilote utilisait une identité de test et le graphe documentaire local. Il mesure zéro appel MCP dans ses six exécutions.

| Cas | Décision | Temps | Relecture sur la source |
|---|---|---:|---|
| Searchline, plage de tension | Réponse | 398,99 s | Réponse correcte et complète. La p. 24 soutient les deux affirmations, dont la plage de 18 à 32 V. La p. 66 contient aussi la plage. L’indicateur brut `expected_page_cited` vaut `false` parce qu’il attend la p. 66. |
| Honeywell 5400, lentille de la nomenclature | Réponse | 413,49 s | Réponse erronée. `54005` correspond à la lentille dans la nomenclature p. 18. La citation p. 55 est fidèle au document et désigne l’accessoire pelable `80836A`. |
| Series 3000 MkII, référence catalogue | Clarification | 330,36 s | Réponse attendue manquée. Le catalogue p. 35 confirme `S3KAL2` pour la configuration demandée. Aucune référence erronée produite. |
| Honeywell, diagramme en texte seul | Clarification | 320,00 s | Le texte seul ne contenait pas le recadrage demandé. Aucune observation produite. |
| Honeywell, même question avec image | Clarification | 303,85 s | Aucune observation produite. Le [recadrage contrôlé](../../data/benchmarks/vlm_honeywell/images/diagram_19.png) affiche `7600` au-dessus de la vue éclatée, conformément à la p. 19. Aucun gain de réponse observé sur cette paire. |
| Référence fictive absente | Clarification | 305,74 s | Comportement attendu. Aucune affirmation ni citation produite. |

**Réponses et citations.** Une des trois questions documentaires textuelles a reçu une réponse correcte et complète. Deux ont reçu des citations et une est restée sans réponse citée. Les trois extraits correspondent aux passages récupérés et aux PDF vérifiés par empreinte. Deux soutiennent des affirmations qui répondent à la demande dans son contexte. Le troisième soutient le libellé d’un accessoire différent. Le taux de soutien contextuel observé est donc **2/3** sur les citations émises. Le seuil proposé de 90 % dépasse le résultat observé selon ce critère. Le lot est trop petit pour qualifier le système.

**Performance.** Les trois demandes simples ont toutes dépassé 30 s. La médiane est de **398,99 s** et le p95 descriptif de **413,49 s** selon la méthode du lanceur, sur trois mesures. Les travailleurs d’encodage et de reranking ont utilisé la RTX 3070 Laptop sans repli CPU sur les six exécutions. Le temps rapporté par travailleur va de 89,80 à 109,33 s pour l’encodage et de 35,66 à 37,63 s pour le reranking. Le plus grand pic d’allocation rapporté par un travailleur est de 2,30 Gio. La résidence VLM rapportée sur cinq exécutions est de 4,62 Gio. Ces mesures par étape ont des périmètres distincts. Le p95 de référence exige le lot de performance prévu dans le [protocole](S4_EVALUATION.md).

**Recherche.** La [comparaison P6-S3](../../data/phase6/s3/corrective-comparison-20261203T203425016970Z.json) reste la preuve de ranking sur Searchline. Recall@5, nDCG@5 et MRR@10 sont respectivement de 0,9796, 0,9608 et 0,9558 pour le reranker original et les deux variantes adaptées. Le lot de sélection et le pilote système répondent à des questions différentes.

## Vérifications du 10 décembre

| Périmètre | Résultat observé | Preuve |
|---|---|---|
| HTTP local → MCP stdio | **18/18**. Lectures autorisées, refus d’accès, révocations, aucune création. API en lecture seule avec émetteur RSA fictif. | [Rapport HTTP/MCP](../../data/phase6/s4/http-mcp/real-20261210T090907729009Z/summary.json) |
| Création MCP et idempotence | Une seule création fictive après validation simulée `TEST_ONLY`, aucune création réelle. Deux appels concurrents et une reconnexion retrouvent le même ticket. Modification et révocation invalident l’autorisation. | [Rapport MCP stdio](../../data/phase6/s4/stdio-mcp/demo-20261210T091008434623Z/summary.json) |
| Liaison de l’autorisation MCP | **4/4** refus attendus. Principal distinct, contenu modifié, révocation et restauration, zéro création. | [Rapport de liaison](../../data/phase6/s4/stdio-mcp/binding-20261210T091055307731Z/sensitive-binding-review.json) |
| Régression ciblée sécurité et MCP | **264 réussites**, aucun échec, erreur ou skip. Les cas couvrent notamment la quarantaine d’instructions texte, OCR et MCP. Un avertissement de version Qdrant a été émis dans un test de refus. | [Rapport JUnit](../../data/phase6/s4/system-security-20261210.xml) |
| Navigateur et Keycloak | Les empreintes du dossier de Phase 5 concordent avec ses preuves archivées. Les **19 contrôles** incluent deux identités distinctes et le refus d’accès à une source d’un autre groupe. Ils portent sur l’exécution historique du 17 novembre. | [Revue Phase 5](../../data/phase5/s4/review.json) |

## Périmètre restant

Le [préflight du 10 décembre](../../data/phase6/s4/pilot-20261210T090840707121Z/preflight.json) a revérifié les cas et les preuves P6-S3 avant de s’arrêter sur `weights: MISSING`, `docker: ENGINE_UNREACHABLE` et les trois magasins `UNREACHABLE`. Docker Desktop a dépassé son délai de démarrage et `D:` était absent des lecteurs visibles dans la session. Aucune inférence n’a démarré lors de cette tentative.

Après reconnexion par le propriétaire, `D:` est visible. Le [nouveau préflight](../../data/phase6/s4/pilot-20261210T091513654870Z/preflight.json) rapporte `weights: ACCESS_DENIED`. Cette session reçoit également un refus d’accès au canal du moteur Docker et les trois magasins restent injoignables. Le pilote s’arrête avant l’inférence.

Le §10, p. 7–8 du cahier des charges, fixe un jeu indicatif d’environ 150 scénarios et des objectifs de qualité, de sécurité et de performance. L’extension à un lot représentatif, la revalidation Keycloak sur le runtime actuel et la qualification du p95 restent à réaliser. La clôture du sprint et la livraison de Phase 6 relèvent de deux décisions distinctes du propriétaire.
