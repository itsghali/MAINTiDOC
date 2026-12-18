# EXT-D et P6-S4 — rapport de vérification

## Candidat et environnement

Branche `feat/p6-s4-generic-low-latency`, HEAD initial `472042ffab5eebd6508ee6e1e167df6ab73f6353`. Le candidat inclut les modifications locales déjà présentes et les changements décrits ci-dessous. Le statut initial et une copie de `src` avant modification sont dans le dossier de preuves. Windows 11 Pro, application Python 3.11.9, worker d’ingestion Python 3.12.14, PyMuPDF 2.0, torch 2.14.1+cu132, docTR 1.1.0, OpenCV 5.0.0. RTX 3070 Laptop, 8 192 Mio, 529 Mio occupés au relevé initial. RAM physique visible 31,71 Gio, libre 16,63 Gio. C: NVMe, 104,96 Go libres. D: Toshiba USB, 207,01 Go libres. Les trois magasins P6-S4 étaient arrêtés à l’inventaire initial. MarketPulse a démarré indépendamment pendant la session et figure dans le contexte des mesures ultérieures.

**Emplacement des modèles — D: conservé.** Qwen3.5 4B Q8_0 sert la génération et la vision. Son digest Ollama local est `e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07`. Le modèle et son projecteur totalisent 5 157 972 256 octets. Répertoires actifs mesurés sur D: BGE-M3 5 323 313 414 octets, avec deux formats de poids et un fichier temporaire déjà présent, CLIP vision 608 875 060, CLIP texte multilingue 543 486 293, BGE-reranker-v2-m3 2 628 563 307, docTR 165 325 056. Les tailles logiques mesurées des dépôts HF Hub, Ollama vision et Ollama général sont respectivement 7,40, 24,34 et 37,89 Go. Ces dépôts incluent des modèles hors parcours. Les poids et configurations sont ceux du runtime hors ligne existant. Le NVMe est un candidat pour le démarrage froid. Les traces de réutilisation isolent le reranking et les appels de génération comme postes chauds dominants. Cette session ne mesure aucun gain de migration sur le trajet approuvé. Le maintien du déploiement D: évite un changement non vérifié des chemins de manifeste, de cache et de verrou partagé.

## EXT-D

| Lot | État | Changement ou preuve |
|---|---|---|
| A · Artefacts | IMPLÉMENTÉ | `ingestion/worker.py` encode et hache chaque artefact une fois pour les éléments qui le référencent. `ingestion/service.py` compare leurs empreintes à celles de la vérification du magasin. Le codage Base64 du protocole existant et la vérification après écriture restent actifs. |
| B · CPU et rendu | IMPLÉMENTÉ | `ingestion/page_cpu.py` réutilise une couche texte pour les vues texte/blocs/mots et les cellules. La recherche de tables à filets est évitée sur les pages sans chemins vectoriels. Chaque image répétée via le même xref est extraite une fois par page. Les rendus citables et les limites de pixels restent requis. Deux workers pour les documents longs dans le profil optimisé déjà prévu. |
| C · OCR CUDA | IMPLÉMENTÉ | L’appel mono-page et le contexte réutilisable partagent le chargement docTR, le verrou configurable commun, l’intégrité des poids et l’échec explicite après OOM. Télémétrie d’initialisation, préparation, transfert/chargement, inférence et export. Le batch GPU reste à un appel par page ou région. |
| D · Page mixte | TECHNIQUEMENT VÉRIFIÉ au composant | `ingestion/regional_ocr.py` sélectionne des régions raster avec des lignes de glyphes plausibles dans le profil `optimized_extraction`. Il limite le nombre de régions, projette les coordonnées sur la page et écarte les lignes recouvrant du texte natif ou un résultat déjà retenu. `worker.py` conserve l’identité de page, les métadonnées de recadrage, l’ordre spatial et le digest. OCR pleine page conservé sur les scans ordinaires. Orientation non nulle, petits marquages, fonds sombres et graphismes atypiques restent des limites du filtre régional. |
| E · Structure | IMPLÉMENTÉ | Les détecteurs existants de titres, lignes de catalogue, tables sans filets et régions vectorielles restent disponibles. Le packing privilégie les termes discriminants des lignes dans un extrait contigu. Une continuation numérotée peut conserver sa suite sur la même page même quand elle suit les deux premières preuves. |
| F · Aval multimodal | VÉRIFICATION EN COURS | Mesurer la chaîne d’ingestion, index, autorisation, recherche, reclassement et réponse. Les index de qualification existants sont réutilisés pour les requêtes les concernant. |
| G · Mesures | IMPLÉMENTÉ | `scripts/phase6/benchmark_ext_d.py` produit des chronos par étape, empreintes d’éléments et d’artefacts, comptes et pics échantillonnés en processus froid. Le banc S4 mesure l’ingestion réelle avec les magasins et publie son JUnit. |

Le profil régional reste activable par configuration. Les sorties historiques, les modèles D:, les index et les jeux de tests existants gardent leurs périmètres. Le filtre image est une proposition de région documentaire, sans certification du sens d’une image. Les métadonnées de temps CPU représentent la somme des travaux de page quand plusieurs processus tournent en parallèle.

## Comparaison d’ingestion

| Mesure | Historique EXT-D | Candidat |
|---|---:|---:|
| Ingestion native avec stockage, 76 pages, 8 059 511 octets | 22,688 s | 18,969 s, soit −16,4 % |
| Éléments natifs | 1 641 | 1 641 |
| OCR CUDA, pic allocateur du scan de contrôle | 550 289 920 octets | 550 289 920 octets |
| Scan, ancien test d’intégration | 11,333 s | Mesure comparable dans le JUnit S4 |
| Mixte, ancien test d’intégration | 11,268 s | Mesure comparable dans le JUnit S4 |
| Pic Python / GPU global, ancien parcours S4 | 3 629 379 584 octets / 4 663 Mio | Mesuré par le lanceur S4 |

Comparatif extraction seule sur le même PDF, profil classique, empreinte de sortie `3ca4e66f…` identique sur les quatre essais et 184 artefacts. Avant à 1 worker 14,125 s. Premier lot candidat 1/2/4 workers 12,656/10,610/10,157 s de travail d’extraction. Les temps incluent l’ordonnancement mais excluent la vérification externe et la sérialisation du rapport du banc. 2 workers culminent à 556 306 432 octets RSS échantillonnés. La différence entre 2 et 4 workers sur ce passage est 0,453 s. L’extraction est distincte de l’ingestion avec stockage. Sur le scan d’une page, les sorties et 7 lignes OCR sont identiques. Le banc relève 8,125 s avant et 7,828 s après pour le worker classique, 11,563 s et 11,188 s au mur. L’objectif indicatif de −25 % OCR sur ce modèle froid n’est pas démontré. Le coût majoritaire est l’initialisation, ~5,485 s de préparation du runtime, 1,297 s de construction du modèle, 0,297 s de transfert/chargement des poids et 0,422 s d’inférence sur ce passage. La copie D: → C: ne découle pas de ces mesures.

Le PDF mixte monocouche raster + texte de développement donne deux lignes OCR régionales au worker réel, avec docTR CUDA et empreintes vérifiées. Un contrôle synthétique vérifie le maintien du texte avant et après la zone, le rejet d’un aplat décoratif, l’absence de doublon et la liaison géométrique au PNG.

## Application, causes et critères

Dernière référence sémantique I12. Les onze échecs stricts de Candidate-50 se répartissent entre génération (5), récupération (1), contexte (2), citation (1) et décision (2). Exemples de développement, Q13 passage exact absent du pool malgré une page pertinente retrouvée, Q19 suite numérotée hors contexte, Q43 relation symptôme/alarme inversée, Q47 exclusion documentaire renforcée en interdiction. Q32 conserve une attribution incorrecte. Les conclusions portent sur les réponses et traces de cette révision. [Preuves I12](../../data/phase6/s4/delivery-p6s4-i12/README.md)

Changements de l’application. `assistant/context.py` et `assistant/corpus.py` reprennent les fragments numérotés dans le budget autorisé, avec relecture de l’index et vérification d’identité de page. Les groupes de tableau préservent une place pour un autre document classé quand il est présent. `assistant/context_packing.py` pondère les termes de ligne par leur fréquence locale, sans synthétiser le passage cité. `assistant/a3_quality.py` conserve la seconde figure liée à du texte d’un autre document lors d’une comparaison explicite à deux images. `scripts/phase1/assistant_service.py` demande au vérificateur de distinguer l’association de l’implication et le périmètre d’une interdiction. `tests/test_layout_geometry_extraction.py`, `tests/test_generic_ranking.py` et `tests/test_s1_ingestion.py` couvrent le comportement et isolent l’écriture des preuves S1. Aucun nom de fabricant, document, page ou identifiant de test n’entre dans les décisions ajoutées.

| Critère P6-S4 | Dernier verdict I12 | Candidat de travail |
|---|---|---|
| Exactitude ≥ 90 % | QUALIFICATION FAILED. Candidate-50 39/50, Fresh-24 19/24, Holdout 10/12, indépendant historique 27/40 | Rejeu et revue sémantique requis |
| p95 chaud < 10 s | QUALIFICATION FAILED. 14,90 s sur Candidate-50 (n=50), 12,31 s sur l’indépendant (n=38) | Mesurer en réutilisation observée selon le protocole existant |
| Citations ≥ 90 % soutenues | Candidate-50 50/55. Indépendant 40/47, QUALIFICATION FAILED | Revue des affirmations et des ancres requise |
| Multimodal et photo | 7/8 appariés, photo 1/2, 314,68 s pour le bras déposé | Vérifier la sélection des figures et les deux bras |
| Interdocuments | 4/6 stricts, p95 chaud 9,76 s | Vérifier la conservation des sources |
| Résidence | 6/6, zéro rechargement répété du worker et zéro déchargement Ollama observé | Comparer sous charge observée |
| RAM / VRAM | Candidate-50 31,24 Go / 6 987 Mio échantillonnés | Mesurer par cohorte |
| Autorisation / commandes physiques | 18/18 HTTP, 0 ticket réel. I40 QUALIFICATION FAILED pour le refus pré-inférence | Garde générique antérieure à ce travail, à rejouer devant l’application |
| Régression | Référence EXT-D 94/94. I12 héritée 76/76 après reprise documentée | S1 40/40, vérifications complémentaires en cours |
| Acceptation humaine | AWAITING HUMAN ACCEPTANCE | Dépend de la revue des preuves et de la décision explicite du propriétaire |

Décomposition I12, Candidate-50, p50/p95 en secondes des mesures disponibles. Encodage query 0,263/0,301, reranking 2,482/3,672, recherche 0,267/0,359, recherche texte et contrôle 0,686/0,906, préparation contexte 0,009/0,441, génération 2,810/5,591, revue 1,838/3,028 (n=43). Les étapes peuvent s’imbriquer. Démarrage froid I12 jusqu’à disponibilité 313,21 s, dont 51,16 s de vérification du manifeste, 176,04 s de première réponse du worker CPU et 88,49 s de préchargement Ollama. La comparaison froide doit conserver la même condition de résidence. Le nouveau travail d’ingestion n’accélère pas directement un tour de question sur un index déjà actif.

## Reproduction et preuves

```powershell
$out = 'D:/MAINTiDOC/diagnostics/P6S4-EXTD-deliver-20261218-133540'
$pdf = 'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'
& ./.venv/Scripts/python.exe scripts/phase6/benchmark_ext_d.py $pdf "$out/native-repeat.json" --workers 2
$env:PYTHONPATH = 'src;scripts/phase1'
$env:MAINTIDOC_ASSISTANT_RUNTIME = 'original'
$env:MAINTIDOC_S4_SUBNET_POOL = '10.210.71.0/24'
& ./.venv/Scripts/python.exe -B -u scripts/phase1/run_s4_validation.py --output "$out/s4-repeat" --run-id extdrepeat
```

Sélectionner un sous-réseau privé libre et un identifiant inédit lors d'une réexécution. `initial-status.txt`, `head.txt`, `original-src/`, `model-inventory.json`, `i12-stage-seconds.json`, les JSON du benchmark, `s1/` et `s4/` sont sous `D:/MAINTiDOC/diagnostics/P6S4-EXTD-deliver-20261218-133540`. Les références historiques restent sous `D:/MAINTiDOC/diagnostics/EXT-D-S4-20261218110647` et `D:/MAINTiDOC/diagnostics/EXT-D-20261218105441`, le backup source sous `D:/MAINTiDOC/backups/EXT-D-20261218-104243`. Le lancement isolé des contrats sans fixture S4 a produit une erreur de collecte, puis des erreurs de préparation faute de l’index initial. Les deux JUnit sont conservés. Le lanceur intégré constitue la vérification pertinente de ces contrats.

## Reprise du checkpoint S4 live

Le journal de la première exécution se termine après quatre PASS (sauvegarde, restauration, reconstruction CUDA, préservation d’une cible non vide), deux échecs et un cas interrompu. Il ne contient pas de JUnit final. Le contrôleur de reprise conserve ces événements et rejoue les dix-huit cas sans PASS enregistré. `resume-binding.json` lie la reprise au manifeste exact du code, à l’archive vérifiée et aux empreintes de l’index source et de l’index restauré. Le plugin de reprise remplace uniquement l’initialisation de la fixture par ce checkpoint. Les corps et assertions des tests sont ceux du dépôt. Docker Desktop a été redémarré pour accéder aux volumes de test déjà existants.

`offline.xml` de la première exécution enregistre **1 339 PASS**, un skip. Les 14 contrôles de représentation des chunks font partie de cette suite. Avec les 40 cas S1 et configuration du JUnit `s1/tests.xml`, les 54 cas du socle d’ingestion initial sont vérifiés.

Les preuves de reprise sont sous `D:/MAINTiDOC/diagnostics/P6S4-resume-20261218-142039`. Le contrôleur `run_qualification_resume.py` invoque les scripts de qualification, d’audit, d’inspection et de mesure du dépôt avec les manifestes figés. Le lot I40 est un test de périmètre diagnostique issu d’un jeu déjà exposé. Il ne contribue à aucun score indépendant.
