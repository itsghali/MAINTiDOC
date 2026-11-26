# Phase3 — choix documentaire automatique et listes de problèmes

2026-11-15 — instruction propriétaire CHG-0160, après diagnostic CHG-0159. Portée locale autorisée, pas de livraison humaine Phase3 déduite.

**Correction de portée CHG-0162 :** aucune présélection, y compris après migration d'une ancienne session ou import PDF. Toute question, listes comprises, commence par la recherche hybride dans chacun des index actifs autorisés et le reranking commun. La voie de liste ne contourne plus la recherche vectorielle. Les anciennes preuves CHG-0161 à0appel modèle décrivent la révision précédente ; la voie actuelle consomme les vrais appels query/reranker (2dans le cas nominal), sans génération VLM de la liste.

## Utilisation

- Poser la question directement. Les questions précises continuent de rechercher les index actifs autorisés puis d'appliquer le reranking commun ; aucune sélection manuelle de PDF n'est nécessaire.
- « liste tous les problemes ?? » : lecture des tableaux structurés disponibles. Dans le corpus testé, un seul document possède les tableaux reconnus ; Searchline est sélectionné automatiquement.
- « liste les problèmes Searchline Excel » : la portée indiquée dans la question est rapprochée des profils extractifs autorisés, puis les tableaux originaux sont vérifiés.
- Si plusieurs documents ont des tableaux correspondants, préciser le manuel ou l'équipement dans la question ; aucune source n'est choisie arbitrairement. Un équipement inconnu ne doit pas être remplacé silencieusement par un autre.
- Le choix « Manuel à explorer » est vide par défaut dans « Consulter le document ». Il ne filtre pas la recherche et ne constitue pas le choix de source de la réponse. La question reçoit `document=None` indépendamment du choix d'exploration.
- « Documents disponibles et descriptions » permet de consulter sur demande les courtes descriptions extractives des PDF autorisés. Elles sont bornées à360caractères, reliées aux pages/extraits des deux premières pages et revalidées avec les sources. Un produit n'est nommé que si le document le nomme ; aucune identité fabricant/modèle inventée. Les descriptions aident à reconnaître les documents, sans éliminer un index avant recherche ni servir de citations de réponse.

## Lecture structurée

`issue_catalogue.py` reconnaît les demandes d'énumération de problèmes/erreurs/défauts après la recherche vectorielle globale. Sans photo, il examine tous les originaux autorisés avant désambiguïsation de portée ; il repère les en-têtes explicites `Erreur/problème — Causes — Solution` (ou `Error/problem — Causes — Solution`). Il extrait les mots de la première colonne et les rattache à un élément de texte réellement indexé. Chaque ligne est relue par IndexService et reste liée au document/version/génération/page/élément/hash.

Les causes à droite ne deviennent pas des symptômes indépendants. Les lignes sont reproduites sans génération VLM et sans score de reranking inventé. La trace distingue les vrais appels query/reranker et la restitution `extractive_issue_catalogue_v1` avec `deterministic_extract_validation`. LangGraph contrôle le parcours et ses revalidations comme pour les autres questions ; l'extraction de liste n'est pas une inférence VLM ni une critique VLM simulée.

Le tableau de résultat peut montrer jusqu'à64 entrées distinctes, avec limites/colonnes reconnues indiquées. Les trois assertions du contrat de réponse habituel servent uniquement de résumé cité ; la liste structurée a son propre paquet borné, validé sur toutes ses entrées. Le paquet RAG habituel reste limité à7. Le reçu inclut la liste ; affichage et reprise relisent toutes ses preuves sous droits courants, y compris au-delà des trois assertions. Le sélecteur de source de la liste permet de consulter chaque page sans charger64 aperçus simultanément.

## Corrections communes

Dans le parcours global habituel, titres de dépannage, en-têtes de tableau et renvois génériques vers les tableaux ne remplissent plus les places d'extraits factuels ; les répétitions identiques dans une même source/version/génération sont dédoublonnées. Les IDs, la provenance et les garde-fous de citations restent inchangés. Une réponse rejetée par les contrôles de citation n'est plus présentée uniquement comme un manque de documents.

## Preuves et limites

**Bilan courant CHG-0163 :321tests PASS**, zéro échec/erreur/skip. Test réel avec ancien choix d'exploration injecté : présélection effacée, formulaire posé sans PDF, trois index autorisés recherchés et60candidats reclassés avant extraction des17symptômes Searchline61–65 ; rendu, reprise et aperçu S17 PASS. Budget réel2modèle (query/reranker),0MCP, pas de génération VLM de liste. Vérification des descriptions dans l'UI :3descriptions extractives bornées, aucune sélection avant/après. Rapport privé `scratch/global-scope-fix/review.json`, exécution réelle `data/observability/issue-list-20261115T105729Z/summary.json`. Les nombres et budgets CHG-0161 suivants sont historiques ; ils ne décrivent pas le parcours courant.

**Bilan final CHG-0161 :317tests ciblés PASS**, zéro échec/erreur/skip ; suites historiques d'infrastructure réelle S1–S4 non relancées. Régression réelle RAG/VLM nominale PASS sur la révision finale : question alimentation Searchline →18–32Vcc, citation p66 et contrôle de soutien vérifiés,4appels modèle/0MCP. Les empreintes de14fichiers applicatifs sont recontrôlées inchangées ; rapport privé `scratch/list-problems-fix/review.json`. Aucun nouveau contrôle distant LangSmith de cette révision revendiqué ; CHG-0157 reste sa preuve historique propre.

Essai réel via `verify_issue_lists.py` : formulaire Streamlit soumis avec le respirateur dans l'explorateur ; source choisie Searchline,17symptômes des pages61–65, rendu, reprise et aperçu de la dernière source PASS ; équipement ZXQ9999 → clarification sans fait ni appel modèle. Rapport privé sous `data/observability/issue-list-*` ; les sorties historiques refusées sont conservées séparément.

La couverture affichée porte sur les lignes structurées reconnues, pas sur tous les défauts possibles de tous les équipements. Un PDF scanné sans texte natif, un autre format d'en-tête ou une géométrie non reconnue peut nécessiter une clarification ; cette branche n'ajoute pas d'OCR ni de réingestion. Une question accompagnée d'une photo conserve le parcours multimodal existant. Pas de filtre universel de pertinence appris, ni promesse d'exhaustivité ou de diagnostic garanti.

Code/application et notes privées sont distincts : aucun poids, index, document original, droit ou ancienne preuve réécrit ; aucun ticket/MCP ajouté. Les anciens résultats sauvegardés doivent être régénérés s'ils ne correspondent plus à l'empreinte courante. Relancer l'application via `Start-MAINTiDOC.cmd` pour charger les modules actuels ; clé EU saisie au prompt si nécessaire, jamais dans le code.

## Reproduire

```powershell
.venv/Scripts/python.exe scripts/phase3/verify_issue_lists.py
```

Les tests dédiés `tests/test_issue_catalogue.py` couvrent extraction de la première colonne, exclusion des causes, source inconnue, ambiguïté, refus d'accès, liaison au reçu, graphe/reprise sans modèle, révocation et contrôle des preuves supplémentaires. Les résultats consolidés finaux et la régression neuronale nominale sont consignés dans CHANGELOG.md.

**Qualification :** conception locale DERIVED / TARGET, parents FR-008–018 et SEC-003/004 selon le cadrage existant ; les méthodes exactes sont des choix d'implémentation autorisés, pas de nouvelles exigences attribuées au PDF. Adaptation du reranker et corpus d'évaluation généraux restent Phase6 ; aucune adaptation du VLM.
