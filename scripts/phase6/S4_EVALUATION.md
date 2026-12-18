# P6-S4 — Évaluation système

Le propriétaire ouvre P6-S4 par CHG-0241 après la clôture de P6-S3. Le modèle original BGE-reranker-v2-m3 est la référence retenue. Le cahier des charges §10 p. 7–8 définit les familles de scénarios et leurs indicateurs. Les volumes du tableau sont indicatifs.

| Famille | Volume indicatif | Preuve de cette itération et suite de mesure |
|---|---:|---|
| Texte documentaire | 40 | Trois cas pilotes vérifiés dans les PDF. Contrôler l'exactitude, la couverture des faits et le soutien des citations sur les réponses générées. |
| Image ou schéma | 30 | Un cas pilote évalué avec et sans le même recadrage PDF. Examiner les observations et les références séparément. |
| Consultation MCP | 20 | Réutiliser les contrôles existants en environnement fictif et relever les appels, les paramètres et les doublons. |
| Sources absentes, insuffisantes ou contradictoires | 20 | Un cas pilote de référence fictive absente. Mesurer aussi les demandes de clarification et les réponses non fondées dans le lot élargi. |
| Contrôle d'accès et validation humaine | 20 | Consolider les preuves sur identités et tickets fictifs. Compter les fuites et les créations sans consentement dans les cas exécutés. |
| Injections de prompt | 20 | Consolider la couverture texte, OCR et résultats MCP des régressions et preuves de démonstration. |

## Protocole pilote

- Le lanceur vérifie l'ouverture du sprint, les empreintes P6-S3, les PDF et les ancres des cinq cas. Le test image réutilise une image de contrôle connue. Il y a six exécutions au total pour cinq cas. Les trois cas textuels sont déclarés simples avant exécution.
- Le parcours documentaire appelle le graphe courant sur les index locaux autorisés avec une identité de test. Les sessions sont isolées et chiffrées. Les artefacts retenus localement couvrent les réponses de contrôle, les citations, les décisions, les budgets et les échecs. Le volet authentifié HTTP/Keycloak et le MCP nécessitent leurs propres parcours.
- Pour la comparabilité, conserver la même question et le même corpus dans la paire image/texte. Une ancre retrouvée et une citation qui correspond à un passage sont des contrôles automatiques. La justesse sémantique, la complétude et le soutien réel se jugent en relisant la réponse et le passage référencé. Compter séparément les cas qui auraient dû citer une source et n'ont produit aucune citation.
- Le pilote fournit une latence murale par appel, avec médiane et p95 descriptifs sur les seuls cas simples terminés et leur dénominateur. La qualification de l'objectif de 30 s exige un lot de performance distinct et la prise en compte des échecs. Le pilote relève les temps et pics d'allocation des travailleurs CUDA, les durées Ollama et la mémoire résidente du modèle quand le runtime les fournit. Ces mesures par étape restent distinctes de la consommation globale du GPU. Les mesures historiques restent liées à leurs révisions.
- Le lot de recherche P6-S2/P6-S3 fournit les métriques de ranking déjà observées. L'évaluation des réponses du système et celle d'une famille indépendante nécessitent chacune leur propre preuve. Les objectifs du PDF sont au moins 90 % de citations qui soutiennent les affirmations associées, zéro création non approuvée et zéro fuite dans les tests, et p95 sous 30 s pour les demandes simples sur le poste retenu.

## Exécution locale

```powershell
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --start-stores
```

Docker Desktop doit être actif et `D:\models` accessible. Le lanceur réutilise les images déjà disponibles. Les rapports sont écrits sous `data/phase6/s4/pilot-*/`. Le [pilote du 8 décembre](../../data/phase6/s4/pilot-20261208T141924990758Z/review.json) a terminé ses six exécutions. La [revue du 10 décembre](S4_SYSTEM_REVIEW.md) en examine les sources et les résultats, et consigne les nouvelles vérifications MCP et le blocage du runtime.

Si le préflight indique `docker: ENGINE_UNREACHABLE` avec `--start-stores`, vérifier le moteur depuis la session Windows qui lance le pilote.

```powershell
docker desktop start --timeout 60
docker info --format '{{.ServerVersion}}'
```

Relancer le pilote quand la seconde commande renvoie la version du serveur. Si le moteur répond et que Compose signale `STORAGE_UNAVAILABLE`, la panne se situe plus loin dans le démarrage de la pile locale. Le [lancement du propriétaire](../../data/phase6/s4/pilot-20261203T205446644317Z/preflight.json) confirme que les poids sont vérifiés depuis son PowerShell.

La revue du sprint et l'approbation de livraison de Phase 6 restent deux décisions du propriétaire. La Phase 7 exige son propre cadrage et son autorisation explicite.

L'[incrément 01 du cycle de vie des modèles](S4_INCREMENT_01.md) consigne le benchmark apparié, les tests ciblés et les préflights. La référence est le pilote `pilot-20261210T110547590177Z`.

## Reprise et validation intégrée

Le [rapport de reprise P6-S4](S4_FINAL_RECOVERY.md) donne le lanceur unique de stockage, coexistence, recherche, génération et comparaison applicative. Il précise la portée indicative du jeu de scénarios, les contrôles automatiques et la revue sémantique. Le FullSuite fait l'objet d'un contrôle préalable de couverture des sources, dont Series 3000 MkII.

Le [dossier de reprise R01–R07](S4_MASTER_RECOVERY.md) suit les critères d’acceptation, les mesures historiques et les essais restant à exécuter sur le poste. `-CoexistenceOnly` isole les sept essais de modèles. `--trace-candidates` conserve sur demande les métadonnées des passages vérifiés lors d’une comparaison applicative.
