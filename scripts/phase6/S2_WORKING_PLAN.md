# P6-S2 — Jeux de données et baselines

**Ouverture le 27 novembre 2026 - CHG-0214.** Le propriétaire a ouvert P6-S2 après la clôture de P6-S1 et les 611 réussites de la régression locale CHG-0213. [Cadrage de Phase 6](SCOPING_REVIEW.md)

**Clôture le 3 décembre 2026 - CHG-0230.** Le propriétaire a validé le jeu v2 et les baselines locales par « valide P6 S2 ». La [décision de clôture](../../data/phase6/s2/closure-approval.json) lie l'accord aux empreintes du manifeste et du rapport CUDA. L'ouverture de P6-S3 et l'autorisation d'entraînement restent à établir.

## Admission du corpus

| Groupe | Usage documenté | Mention dans le PDF | Admission au jeu d'adaptation |
|---|---|---|---|
| Searchline Excel, MAN0530 v12, FR, 110 pages | Inscription locale approuvée, démonstration historique et pilote d'évaluation locale CHG-0216. | Honeywell Analytics, © 2012, p. 110. | Preuve couvrant l'adaptation à fournir. |
| Honeywell respirateurs, rév. A, 76 pages | Profil de démonstration et pilote CHG-0216. Les trois modèles partagent le même PDF. | Honeywell International Inc., © 2025, p. 76. | Preuve couvrant l'adaptation à fournir. |
| Series 3000 MkII, MAN0878 v8, 43 pages | Source téléchargée retenue pour l'évaluation locale dans CHG-0215 et incluse dans le pilote CHG-0216. | Honeywell Analytics, © 2015, p. 43. | Preuve couvrant l'adaptation à fournir. |
| SAN-LAB 2000, PA-100 et CB-200 | Fixtures fictives locales et pilote de développement. | Hors périmètre de la revue CHG-0221 des trois PDF constructeur. | Toute inclusion dans le jeu final exige une décision explicite. |

**Revue d'admission - CHG-0221.** Les trois empreintes et les 229 pages concordent avec les rapports du pilote. La revue des mentions extraites des PDF, des métadonnées et des registres locaux n'a pas trouvé d'autorisation couvrant la constitution du jeu d'adaptation et l'entraînement. Bilan sur les preuves disponibles : trois familles constructeur candidates, zéro admise et zéro triplet admissible. Les 1 424 blocs textuels distincts constituent un inventaire technique. La capacité d'annotation et l'affectation des trois partitions restent à établir après admission. Pour chaque édition, consigner la preuve et le périmètre d'usage avant d'estimer les questions distinctes annotables. [Catalogue local](../../data/benchmarks/maintenance/catalogue.json) · [Inventaire et limites P6-S1](S1_REVIEW.md)

**Incrément CHG-0215.** Le fichier `data/benchmarks/maintenance/12642_Series 3000 MKII_MAN0878_V8_1115_EMEA.pdf` avait été vérifié seul, avec 43 pages textuelles et 212 blocs distincts.

**Pilote local des trois sources — CHG-0216.** Les empreintes concordent avec celles de S1. Les trois PDF fournissent 229 pages textuelles et 1 424 blocs dédupliqués par document au seuil de 16 jetons. Le contrôle de recouvrement S1 a retrouvé zéro séquence exacte commune de 16 jetons et zéro paire de blocs au seuil de Jaccard de 80 %. Les trois partitions restent à valider selon les droits et les exemples disponibles.

Le [script du pilote](run_s2_lexical_pilot.py) réunit les 229 pages dans un index SQLite FTS5 en mémoire. BM25 retrouve la page annotée dans le top 5 pour 4 des 6 questions de développement (nDCG@5 0,605, MRR@10 0,583). Deux cibles sont hors du top 10, sur le rangement du respirateur et la durée de vie du Series 3000. Le rapport local `data/phase6/s2/lexical-pilot-20261203.json` contient les questions, les identifiants de pages et les classements. Les poids BGE-M3 et BGE-reranker sont inaccessibles depuis cette session avec l’erreur `PermissionError 13`. La comparaison dense/BM25/RRF avec et sans reranking reste à exécuter.

**Comparaison BM25 à candidats fixes - CHG-0217.** Le [lanceur Windows](Run-P6-S2-Reranker.cmd) rejoue les six questions et leurs listes BM25 archivées avec `BAAI/bge-reranker-v2-m3` en CUDA hors ligne. Il vérifie les empreintes de l'archive, des trois PDF et des poids locaux. Le rapport `data/phase6/s2/reranker-pilot-*.json` contiendra les scores par page, les classements appariés, les écarts de Recall@5, nDCG@5 et MRR@10 et le temps du bloc reranker. Les deux cibles absentes des listes BM25 ne peuvent pas être promues à ce stade. Les égalités de score conservent l'ordre BM25.

La reproduction BM25 et les contrôles à scores simulés ont réussi. Lors de la préparation CHG-0217, la session de travail a reçu `WinError 5` avant l'inférence. L'exécution CUDA a donc été lancée depuis la session Windows du propriétaire.

**Résultat CUDA sur le pilote - CHG-0218.** Le lancement Windows du propriétaire a produit `data/phase6/s2/reranker-pilot-20261203T093358344003Z.json`. Le rapport confirme les six listes de dix candidats et la RTX 3070 Laptop GPU. Recall@5 reste à 4/6. nDCG@5 baisse de 0,605 à 0,510 et MRR@10 de 0,583 à 0,458. Le respirateur Honeywell p. 11 recule du rang 2 au rang 4 et le Series 3000 MkII p. 22 du rang 1 au rang 2. Les deux cibles Searchline restent au rang 1 et les deux cibles absentes des listes restent hors classement. Le premier bloc, chargement compris, dure 82,06 s et les cinq suivants de 1,95 à 2,42 s. BM25 reste la référence pour ce pilote à six questions. Les baselines dense et RRF restent à mesurer.

**Comparaison dense et RRF - CHG-0219.** Depuis la racine du dépôt sous Windows, exécuter [Run-P6-S2-Retrieval.cmd](Run-P6-S2-Retrieval.cmd). Le pilote encode les 229 pages et les six questions avec BGE-M3 local sur CUDA, classe par similarité cosinus, puis fusionne les top 10 dense et BM25 avec RRF (`k=60`). Il vérifie les empreintes des deux rapports BM25 archivés, réutilise leurs résultats et mesure le reranking des top 10 dense et RRF. Le rapport `data/phase6/s2/retrieval-pilot-*.json` contient les six résultats, les listes et scores par question, les écarts appariés et les temps par étape. Il signale les rangs des deux pages absentes du top 10 BM25. Les tests avec vecteurs et scores simulés passent. Le lancement depuis la session de travail s'arrête sur `WinError 5` à la lecture de `D:\models\embeddings\bge-m3\model.safetensors`.

**Comparaison CUDA vérifiée - CHG-0220.** Le run Windows a produit `data/phase6/s2/retrieval-pilot-20261203T094335588615Z.json`. Les deux rapports archivés, les six listes par méthode, la fusion RRF et les métriques recalculées concordent. Le rapport confirme zéro erreur sur les six méthodes et l'exécution neuronale sur la RTX 3070 Laptop GPU.

| Méthode | Recall@5 | nDCG@5 | MRR@10 |
|---|---:|---:|---:|
| BM25 | 4/6 | 0,605 | 0,583 |
| BGE-M3 dense | 5/6 | 0,655 | 0,597 |
| RRF | 4/6 | 0,667 | 0,685 |
| BM25 + reranker | 4/6 | 0,510 | 0,458 |
| BGE-M3 dense + reranker | 5/6 | 0,677 | 0,625 |
| RRF + reranker | 5/6 | 0,677 | 0,625 |

La page 28 du Series 3000 MkII atteint le rang 4 avec BGE-M3 et le rang 9 avec RRF, puis le rang 1 après les deux rerankings. La page 16 du manuel Honeywell reste hors du top 10 des six méthodes. Les deux méthodes rerankées obtiennent les meilleurs Recall@5 et nDCG@5 de ce pilote. RRF seul obtient le meilleur MRR@10. Le chargement BGE-M3 (4,98 s), l'encodage de 235 textes (17,25 s) et les douze blocs de reranking dense/RRF (32,34 s cumulées) sont des temps d'étapes du pilote. La comparaison de développement est terminée. L'admission, la capacité d'annotation et les partitions du jeu final restent à établir dans P6-S2.

**Test local d'annotation - CHG-0222.** Le propriétaire a demandé d'utiliser les trois PDF existants pour un test. Le lot `data/phase6/s2/annotation-pilot-20261203.json` contient neuf nouvelles questions, trois par manuel. Chaque positif et négatif difficile est référencé par PDF, page, numéro de bloc et empreinte du texte normalisé. Les 18 blocs sont distincts et ont été relus dans les trois PDF. Huit paires se trouvent sur la même page. Par exemple, les deux blocs du Series 3000 MkII p. 6 donnent des références de montage différentes. Seul le bloc du capteur déporté répond à la question sur le kit déporté. Le lot est réservé au développement et attend la relecture humaine. La couverture des 800 à 1 500 triplets du jeu final reste à établir.

**Classement des passages annotés - CHG-0223.** BM25 place le positif en tête dans 5 des 9 paires et obtient 2 égalités et 2 inversions. Sur les 8 paires de la même page, il obtient 4 positifs en tête, 2 égalités et 2 inversions. L'index lexical est limité aux 18 blocs annotés et la comparaison porte sur deux candidats fixes par question. Les questions en français sur la lentille et le délai de réclamation du manuel Honeywell obtiennent deux scores nuls sur leurs paires de passages en anglais. Les deux inversions portent sur la référence du kit déporté et l'icône Test Pass du Series 3000 MkII. Rapport local `data/phase6/s2/passage-pilot-20261203T100122137484Z.json`.

Le [lanceur Windows](Run-P6-S2-Passages.cmd) rejoue les neuf mêmes paires avec le reranker original. Les contrôles du protocole avec scores simulés, la reproduction du pilote BM25 par page et les huit tests de l'évaluateur réussissent. La mesure CUDA reste à lancer depuis Windows après le refus d'accès `WinError 5` sur les poids dans la session de travail.

**Résultat CUDA par passage - CHG-0224.** Le reranker original place le passage pertinent devant son négatif dans 8 des 9 paires (88,9 %), avec zéro égalité et une inversion. BM25 en réussit 5 sur 9 (55,6 %). Sur les huit paires de la même page, le résultat passe de 4/8 à 7/8. Le reranker départage les deux égalités du manuel Honeywell et corrige le cas du pictogramme Test Pass. L'unique inversion restante concerne la référence du kit de montage déporté du Series 3000 MkII, p. 6. Le rapport `data/phase6/s2/passage-pilot-20261203T100315899158Z.json` a été vérifié sur les mêmes neuf paires et confirme l'exécution sur RTX 3070 Laptop GPU. Les annotations de ce lot de développement attendent la relecture humaine. P6-S2 reste ouvert.

**Validation du pilote par le propriétaire - CHG-0225.** L'accord « validate it » porte sur le pilote local de classement CHG-0224 et ses neuf paires de développement. La [validation](../../data/phase6/s2/passage-pilot-approval.json) est liée aux empreintes du lot annoté et des deux rapports de classement. Les résultats restent 5/9 pour BM25 et 8/9 pour le reranker, avec l'inversion `P6-S2-ANN-07`. P6-S2 reste en cours pour le jeu final.

**Constitution du jeu local - CHG-0226.** À la demande du propriétaire, [dataset-v1](../../data/phase6/s2/dataset-v1/manifest.json) fixe les trois familles pour la préparation locale. Les 36 triplets ont été relus dans les PDF sources. Chaque ligne JSONL contient la question, un attendu concis, deux repères PDF/page/bloc avec empreintes et la justification du négatif.

| Partition | Famille | Triplets vérifiés à la source |
|---|---|---:|
| Entraînement | Honeywell respirateurs | 12 |
| Validation | Searchline Excel | 12 |
| Test | Series 3000 MkII | 12 |

Le [vérificateur](verify_s2_dataset.py) contrôle les empreintes, les preuves textuelles, les doublons exacts de questions, les pages jugées des pilotes exclus et l'affectation des positifs et négatifs. Il retrouve zéro fenêtre commune de 16 mots et zéro paire presque identique à Jaccard ≥ 0,80 entre les partitions sur les passages du lot. Chaque partition contient une seule famille. Ces contrôles lexicaux couvrent le lot et ses exclusions documentées. La préparation des 800 à 1 500 triplets reste ouverte. Il manque 764 triplets vérifiés pour atteindre le minimum. Dans l'archive Honeywell, 53 des 65 questions historiques disposent d'au moins un positif direct hors des pages du pilote à réexaminer pour la partition train. Ce repérage ne valide aucun négatif difficile supplémentaire.

**Jeu local de 800 triplets - CHG-0227.** [Dataset v2](../../data/phase6/s2/dataset-v2/manifest.json) conserve les 36 triplets relus et ajoute 764 paires vérifiées par les tableaux de références. Les trois familles gardent leur affectation. Chaque nouveau positif est la ligne de la référence demandée. Chaque négatif est une ligne du même tableau ou groupe de commande, avec une autre référence, un autre libellé et une proximité de texte ou d'identifiant. Une question peut être appariée à plusieurs négatifs distincts. Les 800 triplets couvrent 224 questions uniques.

| Partition | PDF | Triplets | Questions distinctes |
|---|---|---:|---:|
| Entraînement | Honeywell respirateurs | 200 | 55 |
| Validation | Searchline Excel | 350 | 98 |
| Test | Series 3000 MkII | 250 | 71 |

Les [scripts](build_s2_dataset.py) reconstruisent les lignes à partir des PDF et des 36 annotations v1. Le [vérificateur](verify_s2_dataset.py) contrôle les 800 couples de références, leurs identifiants, les doublons de paires et les partitions. Il retrouve zéro recouvrement selon les deux contrôles lexicaux. En revue, ouvrir `s2-train-039` (Honeywell p. 20), `s2-validation-072` (Searchline p. 109) et `s2-test-021` (Series 3000 p. 35) pour vérifier une paire par manuel. Les questions de référence dominent le jeu. La baseline finale devra regrouper les négatifs par question et présenter les résultats des questions libres et des questions de catalogue. Le lot est à revoir dans P6-S2 avant validation du sprint.

## Baseline du jeu v2 - CHG-0228

Le [lanceur](Run-P6-S2-Baseline.cmd) regroupe les 800 triplets par question et indexe les passages annotés de chaque partition, dédupliqués par empreinte de texte et édition. Il évalue les listes de dix passages de BM25, BGE-M3 et RRF (`k=60`). Chaque liste est ensuite reclassée par le reranker original, avec les mêmes passages et à profondeur identique. Le rapport conserve les qrels, les repères des passages, les listes appariées, les erreurs, les latences par opération et les métriques par famille, langue et catégorie. Les passages non jugés contribuent pour zéro au gain. Cette mesure couvre les passages annotés du jeu v2.

| Partition BM25 | Questions | Passages | Recall@5 | nDCG@5 | MRR@10 |
|---|---:|---:|---:|---:|---:|
| Entraînement | 55 | 62 | 0,964 | 0,578 | 0,452 |
| Validation | 98 | 107 | 0,908 | 0,874 | 0,874 |
| Test | 71 | 79 | 0,169 | 0,123 | 0,136 |

Sur le test, Recall@5 vaut 7/12 pour les questions libres et 5/59 pour les questions de catalogue. Le positif reste hors du top 10 pour 40 questions de test. Rapport BM25 [dataset-v2-baseline-lexical-20261203T110114937627Z.json](../../data/phase6/s2/dataset-v2-baseline-lexical-20261203T110114937627Z.json).

Le contrôle à scores simulés couvre 224 questions, six variantes et la conservation de chaque liste de candidats après reranking. Les huit tests existants de l'évaluateur passent. Le lancement CUDA depuis la session de travail reçoit `WinError 5` sur `D:\models\embeddings\bge-m3\model.safetensors`. Le lanceur produit `data/phase6/s2/dataset-v2-baseline-cuda-*.json` quand les trois partitions terminent dans la session Windows avec accès aux poids. La comparaison neuronale et la revue du propriétaire restent requises pour la clôture. L'autorisation documentée pour l'entraînement reste à établir avant l'adaptation.

## Résultat CUDA vérifié et revue propriétaire - CHG-0229

Le lancement Windows du propriétaire a évalué les 224 questions du [jeu v2](../../data/phase6/s2/dataset-v2/manifest.json) avec les six variantes. Le [rapport CUDA](../../data/phase6/s2/dataset-v2-baseline-cuda-20261203T110848553134Z.json), SHA-256 `e79a946528905ad6122c31699128d87cd11df8a902a1412f2caea350148cb536`, est lié au manifeste `bb87016fbd3e1905dd3e0a1bb7ef208e411f0b21ccda2a5ab9eaf0cbfa947bff`. Le contrôle a reconstruit les questions et qrels, reproduit les listes et les scores BM25 et RRF, recalculé les métriques, puis vérifié l'identité des candidats avant et après reranking pour chaque question. Le rapport indique 3 024 couples question/passage scorés par le reranker sur RTX 3070 Laptop et zéro erreur d'évaluation.

| Méthode sur le test Series 3000 MkII | Recall@5 | nDCG@5 | MRR@10 |
|---|---:|---:|---:|
| BM25 | 12/71 | 0,123 | 0,136 |
| BGE-M3 dense | 22/71 | 0,244 | 0,233 |
| RRF | 16/71 | 0,189 | 0,198 |
| BM25 + reranker original | 19/71 | 0,183 | 0,175 |
| BGE-M3 dense + reranker original | 19/71 | 0,173 | 0,159 |
| RRF + reranker original | 17/71 | 0,164 | 0,155 |

Sur le test, BGE-M3 dense mène sur les trois métriques. Il atteint 10/12 au top 5 pour les questions libres et 12/59 pour les références de catalogue. Le reranker original améliore nDCG@5 de 0,060 sur les candidats BM25. Il le réduit de 0,071 sur les candidats denses et de 0,025 sur ceux de RRF. Les positifs sont absents des listes denses pour 42 questions sur 71. Sur la validation Searchline, RRF avec reranker atteint 97/98 au top 5 et un nDCG@5 de 0,972. Le corpus de mesure comprend les passages annotés et une seule famille par partition. Le p95 GPU de 344 ms mesuré sur le test couvre le scoring de l'union des candidats par question. Le rapport couvre la recherche sur ce jeu local.

**Revue humaine validée - CHG-0230.** L'accord couvre le jeu v2 et la mesure locale dans les limites ci-dessus. Les trois paires indiquées dans CHG-0227 restent disponibles pour la revue des annotations. L'autorisation du manuel Honeywell 5400/7600/RU6500 pour l'entraînement est établie par CHG-0235; l'adaptation reste à mesurer et soumettre dans P6-S3.

## Critères de revue de P6-S2

1. Admettre les éditions étayées par une autorisation et établir si le volume de 800 à 1 500 triplets vérifiés est réalisable. En cas de manque, documenter les familles et volumes à compléter. Le quota et la séparation par document ou famille proviennent du PDF, §5, p. 4.
2. Figer les groupes avant l’annotation. Garder éditions, traductions, scans et autres dérivés dans la même partition. Identifier et contrôler les recouvrements entre groupes. Garder les trois cas connus de S1 dans le développement.
3. Versionner les questions, passages, pages, jugements, statut de revue et révision d’index. Compter les cas et les groupes par partition et par langue. Vérifier que chaque positif et négatif appartient à la partition du triplet et que le négatif ne répond pas à la question.
4. Mesurer la baseline dense/BM25/RRF puis rejouer, pour les mêmes questions, les mêmes candidats avec `BAAI/bge-reranker-v2-m3` original. Consigner le corpus, les révisions, le budget de candidats, les scores Recall@5, nDCG@5 et MRR@10, la latence, les erreurs et les résultats appariés. Dédoublonner avant la coupure MRR@10.
5. Soumettre le dossier et les preuves à validation humaine avant P6-S3.

## Contrôles d’ouverture

Les 8 tests de l’évaluateur existant passent. Un contrôle synthétique a comparé deux ordres des mêmes candidats. Le passage pertinent était au rang 2 puis au rang 1. L’évaluateur a obtenu nDCG@5 de 0,63093 puis 1 et MRR@10 de 0,5 puis 1. Ces rangs construits vérifient le calcul et la comparaison appariée. Les baselines du corpus final attendent l’admission des sources.
