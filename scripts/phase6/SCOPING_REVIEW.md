# Phase 6 — Cadrage de l’évaluation et de l’adaptation du reranker

**CHG-0232 - 3 décembre 2026.** P6-S3 est ouvert pour la préparation technique. Le lancement de l'adaptation reste conditionné à la confirmation documentée de l'usage du manuel d'entraînement.

**CHG-0230 - 3 décembre 2026.** [P6-S2 - Jeux de données et baselines](S2_WORKING_PLAN.md) est validé et clôturé sur le jeu v2 et les baselines locales. L'ouverture de P6-S3 reste soumise à un accord explicite. L'autorisation d'entraînement reste à établir.

**CHG-0214 - 27 novembre 2026.** Le propriétaire a ouvert P6-S2 après la clôture de P6-S1 et la régression locale CHG-0213 (611/611).

**État au 26 novembre 2026.** Cette page conserve la proposition CHG-0204. Le propriétaire a autorisé P6-S1 par « continue ». Le [dossier S1](S1_REVIEW.md) présente le pilote (CHG-0205), son complément et le bilan technique CHG-0207. La livraison Phase 5 est enregistrée dans `data/phase5/phase5-delivery-approval.json` (21 novembre). Les empreintes de son dossier de livraison et du rapport S4 correspondent à cet accord.

**CHG-0208.** Le propriétaire a accepté le bilan CHG-0207 par « validate ». L’accord figure dans `data/phase6/s1/human-approval.json`. La clôture attendait la régression de référence.

**CHG-0209 — 27 novembre 2026.** La régression de référence a terminé avec 610 réussites et un échec sur le prérequis local `D:/models/vlm_ollama`. La clôture de S1 attend une régression réussie et P6-S2 reste bloqué.

## Exigences et objectifs de la spécification

| Référence | Origine et force | Application en Phase 6 |
|---|---|---|
| PDF §5, p. 4 | FROM PDF / MANDATORY | Adapter exclusivement un petit reranker multilingue. Le VLM reste inchangé. Constituer 800 à 1 500 triplets vérifiés (question, passage pertinent, négatif difficile), séparés en entraînement, validation et test par document ou famille d’équipements. Comparer sans reranker, avec l’original et avec l’adapté. Rapporter nDCG@5, MRR@10 et qualité des réponses finales, même en cas de dégradation. |
| PDF §10, p. 7–8 | FROM PDF / INDICATIVE | Environ 150 scénarios système, répartis à titre indicatif en texte (40), image ou schéma (30), MCP (20), sources absentes/insuffisantes/contradictoires (20), accès et validation humaine (20), injections (20). Ce jeu sert à l’évaluation système et possède son propre inventaire. |
| PDF §10, p. 7–8 | FROM PDF / MANDATORY | Mesurer Recall@5, nDCG@5, MRR@10, exactitude et complétude des réponses, validité et soutien des citations, apport multimodal par comparaison au texte seul, abstention, appels d’outils, sécurité, médiane/p95, mémoire et temps GPU. Analyser manuellement les cas difficiles. |
| PDF §10, p. 8 | FROM PDF / TARGET | Au moins 90 % de citations soutiennent les affirmations associées, zéro création sans approbation et zéro fuite entre groupes dans les tests, p95 inférieur à 30 s sur les demandes simples. |
| PDF §11, p. 8 | FROM PDF / MANDATORY | Versionner les entrées et révisions des expériences et consigner les résultats dans MLflow. La configuration d’expérimentation locale reste à préciser. |

## Point de départ vérifié dans le dépôt

- Le pipeline documenté utilise BGE-M3 dense, BM25 et RRF, puis `BAAI/bge-reranker-v2-m3`. Le reranker de Phase 2 est la référence pré-entraînée proposée pour la comparaison. L’évaluateur de recherche hors ligne existe et ses conventions, dont la profondeur effective de MRR, devront être vérifiées avant réutilisation. [Guide de l’évaluateur](../phase3/LANGSMITH_README.md#évaluation-offline)
- Le catalogue de démonstration référence les manuels Searchline Excel et Honeywell respirateurs, ainsi qu’un manuel pédagogique SAN fictif. Les modèles 5400, 7600 et RU6500 référencent le même PDF Honeywell. Ces références historiques ne déterminent pas l’autorisation actuelle pour l’entraînement, l’indépendance des sources ou leur capacité à alimenter trois partitions. [Catalogue](../phase4/CATALOGUE_README.md)
- La Phase 5 documente un parcours web nominal de 307,844 s. Cette observation justifie de mesurer séparément la latence de bout en bout et celle du reranking. Le p95 des demandes simples et le taux de soutien des citations restent à mesurer sur un jeu défini à cet effet. [Dossier de livraison Phase 5](../phase5/DELIVERY_REVIEW.md)

## Découpage proposé pour la revue humaine

| Sprint | Périmètre et livrable attendu |
|---|---|
| **P6-S1 — Faisabilité des données et protocole** | Inventaire des sources autorisées, essai d’annotation sourcé, proposition de partitionnement et décision de faisabilité. |
| P6-S2 — Datasets et baselines | Constituer et vérifier les jeux, versionner les annotations, établir les baselines sans reranker et avec le reranker original. |
| P6-S3 — Adaptation du reranker | Mesurer la faisabilité sur le GPU local, entraîner uniquement le reranker, sélectionner la configuration sur la validation, puis comparer les trois variantes sur le test gelé avec les mêmes candidats et les mêmes conditions. |
| P6-S4 — Évaluation système et livraison | Évaluer le système sur les catégories du §10, analyser les échecs et publier les résultats, les limites et la recommandation de conserver ou de remplacer le reranker original. Soumettre le dossier à validation humaine. |

## P6-S1 — Périmètre soumis à approbation

1. Inventorier les manuels disponibles et distinguer les droits d’usage pour l’évaluation et pour l’entraînement. Relever pour chaque source sa version, sa famille, sa langue et son empreinte. Regrouper les traductions, versions, copies et dérivés d’une même source pour éviter les fuites entre partitions.
2. Proposer une séparation par famille si le corpus le permet, ou par document avec regroupement des versions et dérivés. Comptabiliser les exemples envisageables par groupe. L’usage du SAN fictif restera identifiable dans les résultats et dépendra de son admissibilité et de son utilité pour l’expérience. Si les groupes autorisés sont insuffisants, documenter les sources complémentaires nécessaires avant de continuer le volet adaptation.
3. Préparer un lot pilote de triplets avec pages et justification du positif et du négatif difficile. Vérifier qu’un négatif plausible ne répond pas lui aussi à la question. Les annotations en attente de revue gardent ce statut. Distinguer ce lot de développement des cas réservés au test final.
4. Préparer les règles de comparaison et de notation avant de consulter les résultats du test final. Figer le budget de candidats, la révision documentaire, les paramètres et le VLM entre variantes de reranking. Définir la population des demandes simples, le mode de mesure de la latence et le dénominateur du soutien des citations. Rapporter aussi les réponses qui auraient dû être sourcées et n’ont fourni aucune citation.

**Critères de fin de S1 proposés.** Inventaire et autorisations traçables, séparation des groupes contrôlable, triplets pilotes vérifiables à la page, décision de faisabilité motivée et protocole versionné. Pour la revue humaine, ouvrir le passage positif et le négatif d’un triplet, contrôler leur jugement, puis vérifier que les versions d’une même source se trouvent dans un seul ensemble. Exécuter les contrôles de partition et les tests ciblés de l’évaluateur utilisés par le sprint si celui-ci est approuvé. La clôture de S1 et le passage à S2 exigent ensuite la validation explicite du propriétaire sur les preuves.

**Décision historique, CHG-0204.** Le périmètre de P6-S1 ci-dessus a été autorisé par le propriétaire (« continue », CHG-0205). Les choix de modèle à adapter, d’hyperparamètres et de configuration MLflow seront examinés dans les sprints concernés. Les poids et caches hors VLM relèvent de la règle locale `D:\models`. Le frontend final et les interactions média relèvent de la Phase 7.

## P6-S3 — Préparation et conditions d'exécution

- [Accord d'ouverture](../../data/phase6/s3/opening-approval.json) lié à la clôture de P6-S2. Le manuel Honeywell 5400/7600/RU6500 contribue les 200 triplets d'entraînement pour 55 questions. Searchline Excel sert à la validation et Series 3000 au test. CHG-0235 confirme explicitement l'usage du PDF Honeywell présent dans le manifeste v2 pour l'entraînement; seules les versions dérivées et les autres familles restent soumises à leur propre statut d'autorisation.
- `scripts\phase6\Run-P6-S3-Preflight.cmd` contrôle les empreintes du jeu v2 et du rapport CUDA validé, puis l'identité des candidats, questions et jugements. L'option `--check-model` vérifie aussi l'empreinte des poids locaux. Le contrôle n'exécute aucun apprentissage.
- L'option `--probe-cuda` réalise un pas AdamW sur la tête de score de la révision archivée de `BAAI/bge-reranker-v2-m3`, avec une question et deux passages synthétiques. Elle vérifie que les paramètres de la tête changent et écrit le temps du pas, les pics de VRAM allouée et réservée, et les versions dans `data/phase6/s3/synthetic-cuda-*.json`. Le reste du modèle est gelé et aucun poids modifié n'est sauvegardé. Ce test mesure la faisabilité de ce pas sur la tête de score. Pour l'adaptation sur le corpus, sélectionner les paramètres sur Searchline Excel et consigner la configuration, les versions, les empreintes et les mesures dans MLflow.
- Une fois les paramètres figés, comparer sans reranker, avec l'original et avec l'adapté sur les mêmes listes de candidats BM25, dense et RRF du test Series 3000. Reprendre Recall@5, nDCG@5 et MRR@10, documenter les échecs et transmettre les variantes à P6-S4 pour la mesure des réponses de bout en bout.
