# P6-S1 — Revue de faisabilité du corpus et protocole v1

**26 novembre 2026.** Le propriétaire a autorisé le périmètre S1 par « continue », en réponse à la revue CHG-0204. Inventaire, pilote et protocole prêts pour revue humaine. **Verdict de faisabilité de P6-S1 : adaptation en attente.** Trois familles constructeur candidates ont été examinées. Les autorisations d’usage et la capacité à constituer 800 à 1 500 triplets vérifiés restent à établir. La clôture S1 et l’ouverture S2 attendent la validation humaine.

## Corpus disponible et droits d’usage

| Groupe indépendant | Source, version et langue | Usage local documenté | Décision pour l’adaptation |
|---|---|---|---|
| Détection gaz | Searchline Excel MAN0530 v12, FR, 110 pages | Ajout autorisé par le propriétaire et indexation de démonstration historiques. | Usage pour constituer le jeu d’adaptation à confirmer. |
| Protection respiratoire | Honeywell 5400/7600/RU6500 Rev A, EN/FR/ES/PT, 76 pages | Profil de démonstration et campagnes historiques. Trois modèles dans le même PDF. | Usage pour constituer le jeu d’adaptation à confirmer. Les vues OCR et traductions internes appartiennent au même groupe. |
| Stockage SAN fictif | SAN-LAB 2000, FR, 9 pages | Import et usage local de projet confirmés au registre. Version éditoriale non établie. | Admissibilité à confirmer. À identifier comme fictif dans toute mesure. |
| Pompe fictive | PA-100, FR, manuel 2 pages, tableau 1 page et scan 2 pages | Fixtures locales de recherche/OCR. Chaque fichier est identifié par son empreinte. | Pilote de développement. Les trois fichiers forment un groupe. |
| Compresseur fictif | CB-200, FR, manuel et schéma de 2 pages chacun | Fixtures locales de recherche. Chaque fichier est identifié par son empreinte. | Pilote de développement. Les deux fichiers forment un groupe. |

Sources vérifiées dans `data/benchmarks/maintenance/catalogue.json` et `data/benchmarks/embeddings/multidoc_confirmation/documents.json`. L’inventaire complémentaire contient les empreintes SHA-256 et la pagination de **8 PDF distincts** après dédoublonnage. Les variantes OCR Honeywell et les fixtures techniques des sprints précédents ne fournissent pas de groupes supplémentaires. Les droits du service en cours n’ont pas été vérifiés. Les preuves historiques correspondent à leurs profils de démonstration. [Inventaire et triplets pilotes](S1_PILOT.json)

**Bilan du pilote CHG-0205.** Deux groupes constructeur dans l’inventaire initial. Les documents fictifs servent au contrôle du protocole. Leur usage dans l’expérience finale changerait la population évaluée et exige une décision explicite. Les trois triplets de développement sont exclus du quota final. Le complément ci-dessous examine un troisième groupe candidat.

## Protocole proposé pour la suite de Phase 6

1. **Figer le corpus et les partitions.** Versionner sources, licences ou autorisations, SHA-256, groupes, langues et identifiants de passages. Attribuer les groupes aux trois ensembles avant la génération des exemples. Vérifier que chaque positif et négatif appartient au même ensemble que le triplet. Regrouper les traductions, versions, copies, scans et paraphrases proches. Affecter une source à un seul ensemble. Exclure les cas pilotes connus du test final. Choisir les proportions après comptage des groupes et candidats vérifiables.
2. **Annoter et tracer.** Conserver question, passage positif, négatif difficile, page, justification, statut de revue et révision d’index. Grader hors thématique ou insuffisant à 0, soutien partiel à 1 et soutien direct à 2. Contrôler les autres positifs plausibles. Réserver le jeu final avant réglage, puis publier les comptes par groupe, langue et statut de revue. Garder les documents sans droits confirmés hors du jeu d’adaptation.
3. **Comparer à candidats constants.** Figer corpus autorisé, version d’index, configuration dense/BM25/RRF, VLM, prompts et budget de candidats. Rejouer les mêmes identifiants de candidats dans l’ordre RRF, puis avec le reranker original et l’adapté. Dédupliquer avant de limiter à dix pour MRR@10, conserver les rangs courts réels, et noter les erreurs et timeouts. Dénominateur de Recall@5 : ensemble des pertinents jugés dans les qrels. Signaler séparément les requêtes sans pertinent et les cas où la récupération n’a ramené aucun pertinent. Comparer les scores appariés et analyser les régressions par langue et groupe.
4. **Évaluer le système.** Au sein du jeu d’environ 150 scénarios du §10, figer une population de demandes simples : question textuelle répondable, une intention documentaire, sans photo ni MCP. Mesurer le temps d’envoi à affichage, accès et file inclus, en distinguant froid et chaud, avec matériel et configuration consignés. Rapporter médiane, p95 par rang plafond, effectifs et échecs/timeouts à part. Pour le soutien des citations, compter les liens affirmation–citation qui soutiennent effectivement l’affirmation sur tous les liens émis. Consigner aussi les affirmations sourçables sans citation et les réponses sans citation sur les cas qui en exigent. Évaluer exactitude, complétude, abstention et sécurité dans des scénarios de démonstration autorisés, puis comparer multimodal et texte seul. Consigner les métriques et révisions dans MLflow au stade prévu. Les seuils du PDF sont des objectifs à mesurer.

## Preuves exécutées et revue humaine

| Contrôle | Résultat |
|---|---|
| Original et références du pilote | 8 empreintes et paginations vérifiées. Les 6 passages des 3 triplets sont localisés sur leurs pages et les distinctions d’annotation ont été relues. |
| Partitionnement | 4 contrôles hors ligne réussis : trois groupes théoriquement indépendants, refus de deux ensembles seulement, refus du manuel et du scan PA-100 séparés, refus du manuel et du schéma CB-200 séparés. Le cas positif teste la règle structurelle et ne constitue pas une affectation retenue. |
| Métriques | 8 tests existants de l’évaluateur réussis. Les deux vérifications additionnelles à la frontière MRR@10 donnent 0,1 au rang 10 et 0 au rang 11 après limitation de la liste dédupliquée. L’évaluateur natif calcule MRR à la profondeur fournie. |

Commande des tests existants depuis la racine sous PowerShell :

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_retrieval_evaluation.py
```

**Contrôle humain.** Ouvrir `pompe_a_manuel.pdf` et `compresseur_b_manuel.pdf` dans `data/benchmarks/embeddings/multidoc_confirmation/raw/`, page 1 dans les deux cas. Pour P6-S1-001, vérifier que les deux passages emploient le voyant orange mais que seul le premier répond pour PA-100/P101. Vérifier ensuite dans le manifeste que le scan, le tableau et le manuel PA-100 appartiennent au groupe `pa100`. Le lot pilote reste en attente de revue humaine. Aucune inférence, mesure de qualité système ni séance d’entraînement n’a été lancée. `D:` était indisponible pendant la revue hors ligne. Vérifier `D:\models` au moment de préparer les futurs essais avec modèles.

## Complément de revue — manuel Series 3000 MkII (26 novembre 2026)

Le PDF local intitulé *Technical Manual — Series 3000 MkII Gas Detector* (MAN0878) comporte 43 pages, toutes avec du texte extractible. SHA-256 : `c370dbd7c16a6471a3c5f9f561645d6882f19e467ddf25a32f86fc95b2cfac30`. Son empreinte diffère de celles du pilote. La couverture identifie une gamme de détecteurs distincte du Searchline Excel et des respirateurs. Elle fournit donc une troisième famille d’équipement **candidate** pour trois partitions constructeur. Avant de figer le corpus, confirmer les droits d’usage pour l’adaptation et rechercher les passages recopiés ou quasi identiques entre manuels, notamment les procédures génériques.

Le fichier `5cb2d9.pdf` (74 pages) est identifié en couverture comme *Honeywell MK V Line Maintenance Manual*, diffusé via ManualsLib. Son admissibilité au corpus et ses droits d’usage restent à établir. Il n’entre pas dans le décompte de trois familles candidates.

Ce contrôle porte sur l’identité, l’empreinte, la pagination et la présence d’une couche texte. Le pilote CHG-0205 conserve son jeu et ses résultats historiques.

## Bilan technique de fin de P6-S1 — CHG-0207

| Famille constructeur candidate | Pages | Blocs textuels distincts d’au moins 16 mots ou nombres |
|---|---:|---:|
| Searchline Excel | 110 | 528 |
| Honeywell respirateurs | 76 | 684 |
| Series 3000 MkII | 43 | 212 |
| **Total** | **229** | **1 424** |

Le [contrôle hors ligne](verify_s1.py) normalise la casse et la ponctuation des blocs PyMuPDF, puis déduplique les blocs identiques par PDF. Sur les trois paires de manuels, il a relevé **0 séquence commune de 16 mots ou nombres** et **0 paire de blocs à similarité de Jaccard ≥ 0,80** sur des fenêtres de cinq unités. Deux cas synthétiques vérifient la détection et le rejet. Cette méthode mesure le recouvrement lexical dans la couche texte. Les traductions, les paraphrases, les fenêtres traversant deux blocs et les éléments uniquement visuels restent à contrôler. Le comptage inclut potentiellement des notices, tables et passages sans question exploitable. Le nombre de triplets vérifiés issus des familles constructeur est **0 au stade S1**. La capacité d’annotation réelle reste inconnue.

**Proposition de partitionnement, DERIVED / PROPOSED.** Affecter chaque famille entière à un seul ensemble. Le cas structurel du vérificateur montre qu’une affectation à trois ensembles est possible si les trois familles deviennent admissibles. Avec trois familles, chaque ensemble dépendrait d’une seule famille. Le type d’équipement et la langue pourraient alors expliquer une partie des écarts. Fixer les affectations et proportions après vérification des droits, des similitudes résiduelles et du volume de questions distinctes par groupe. Pour le test final, rechercher aussi les questions et passages déjà exploités dans les campagnes des Phases 1–5 et les cas pilotes.

**Conditions d’admission, TBD / OPEN QUESTION.** Pour chaque édition, documenter la provenance et une autorisation couvrant l’usage en évaluation et/ou en adaptation, selon l’usage prévu. Les autorisations de démonstration historiques ne documentent pas ces deux usages. Produire un décompte de questions distinctes pouvant être reliées à un positif et à un négatif difficile dans leur partition. Si le volume ou la couverture restent insuffisants, des familles autorisées supplémentaires seront nécessaires avant de figer le jeu (PDF §5, p. 4).

Le pilote rejoué vérifie les 8 empreintes et paginations, les 6 passages, les frontières MRR@10 et 6 cas de partitionnement, dont le refus d’un triplet dont le négatif appartient à un autre ensemble. Les 8 tests dédiés à l’évaluateur ont été rejoués avec succès. Pour reproduire le contrôle hors ligne, lancer la commande suivante depuis la racine.

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -X utf8 scripts/phase6/verify_s1.py
```

**Régression ciblée : 204 tests réussis**, dont les 8 tests de l’évaluateur, avec 4 cas Streamlit désélectionnés. La suite globale `tests/` s’est arrêtée à la collecte : `test_s4_contracts.py` exige l’environnement isolé de la Phase 1. La relance sur les 31 fichiers de la régression de référence Phase 5 a collecté 611 tests et s’est bloquée sur le premier `AppTest` Streamlit, dans `socket.socketpair()` sous Windows. La tentative ciblée qui incluait les cas UI de `test_sessions.py` a rencontré le même blocage. Les résultats et traces disponibles sont référencés dans `data/phase6/s1/review.json`. **Régression complète en attente.** Relancer le jeu de référence dans l’environnement local où Streamlit peut ouvrir ses sockets de boucle locale.

```powershell
$env:PYTHONPATH = 'src'
$historical = Get-Content data/phase5/s4/regression04-command.json -Raw | ConvertFrom-Json
$suite = @($historical | Where-Object { $_ -like 'tests/test_*.py' })
.\.venv\Scripts\python.exe -X utf8 -m pytest @suite -q -p no:cacheprovider
```

**Validation humaine de P6-S1.** Relire le cas P6-S1-001 dans les deux manuels fictifs indiqués plus haut et comparer le verdict de faisabilité aux preuves. La clôture exige la régression de référence réussie et l’approbation explicite du propriétaire. Les droits pour chaque source et le démarrage de S2 exigent leurs propres confirmations selon leur périmètre.
