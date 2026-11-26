# P3-C1 — recherche globale implémentée

## LangSmith implémenté — CHG-0148

[Guide d'utilisation et statut](LANGSMITH_README.md) : instrumentation filtrée raccordée au pipeline courant, off par défaut, local offline ou export SDK explicite. Le pipeline de recherche reste inchangé. Connexion SaaS et qualité sur corpus réel non vérifiées ; les statuts CHG-0147 « planifié » suivants sont historiques.

## Limite de cette implémentation et suite LangSmith — CHG-0147

Le retrieval global décrit ici existe ; **l'instrumentation LangSmith reste planifiée**. Les traces métier locales actuelles ne sont pas des traces LangSmith. `live_workflow.py` force le SDK désactivé. Le [complément P3-LS](LANGSMITH_PLAN.md) prévoit instrumentation des appels réels, filtres de données et baseline sans changer l'algorithme ; aucun résultat historique ci-dessous ne valide ce complément.

2026-11-10. Autorisation propriétaire CHG-0142 après périmètre CHG-0141.
État : implémentation,266tests ciblés, RTC complet, trois récupérations réelles
et abstention complète sur référence absente PASS ; revue humaine en attente.
Bilan final CHG-0144 au CHANGELOG.md.

## Utilisation

Ouvrir Streamlit, importer un PDF ou une photo si nécessaire, puis poser la
question. La recherche porte sur tous les documents autorisés avec index actif.
Le sélecteur **Manuel à explorer** sert à l’aperçu détaillé ; son choix n’est
pas un filtre de la question. Sources non préparées signalées comme telles ;
une erreur de magasin n’est pas présentée comme une recherche complète réussie.
Les réglages de l’assistant restent disponibles dans la barre latérale.

## Parcours exact

1. Découvrir les index actifs et vérifier l’autorisation serveur de chaque source.
2. Constituer un profil extractif : nom du fichier et extraits originaux des deux
   premières pages,900caractères maximum, page/élément/source tracés. Aucun nom
   d’équipement, référence ou constructeur deviné ; aucun résumé modèle.
3. Encoder une seule fois la question et les entrées visuelles éventuelles.
4. Recherche hybride dense+BM25/RRF par index autorisé compatible (20candidats
   par index dans le réglage courant), puis un seul reranker commun sur tous
   les candidats, avec profil et texte original distingués.
5. Retenir le contexte borné (5textes maximum, pages/images selon réglages),
   enrichir de colonnes voisines vérifiées lorsque possible, garder une citation
   distincte par élément/source. Images documentaires liées aux pages retenues.
6. Générer puis vérifier citations exactes et soutien. Chaque source est relue
   sous droits/version/index actuels avant classement commun, avant affichage et
   à toute reprise. Descriptions jamais utilisées à la place du passage cité.

Aucun ré-embedding du corpus, poids modifié, téléchargement, fine-tuning ou
MCP requis. Budget maximal existant6appels modèle/3MCP conservé ; RTC observé
4modèle/0MCP, requête texte +reranking +génération +critique. Sessions corpus
séparées du namespace mono-document. Nouvelle empreinte applicative : anciennes
sessions nécessitent régénération, aucun ancien accord réautorisé artificiellement.

## Preuves reproductibles

```powershell
$env:PYTHONPATH='src'
.venv/Scripts/python.exe -m pytest tests/test_corpus.py -q
.venv/Scripts/python.exe scripts/phase3/verify_global.py
```

La première commande exerce des services/modèles contrôlés ; la seconde les
vrais modèles locaux CUDA et magasins existants, sur Searchline110 et respirateur76.
Chaque lancement réel conserve ses propres traces ; aucune validation de phase
ou consentement ticket n’est déduit d’un succès. Le cas RTC global complet est
conservé dans scratch/global-implementation/rtc-final.json ; affichage du résultat
Searchline avec respirateur dans l’explorateur vérifié par real-ui.json.

## Limites publiées

Prototype propriétaire local et petit corpus connu, pas une certification de
production multi-utilisateur ou de montée en charge. Parcours par index actif
avec schémas/poids compatibles ; panne/incompatibilité refuse la requête plutôt
qu’un repli partiel silencieux. La validation sémantique reste automatique par
le même VLM ; aucun taux de qualité/p95 global garanti. Contexte/extraits bornés,
lecture complète de toutes les pages à chaque question non revendiquée. L’OCR
régional de pages mixtes et l’interprétation générale des schémas ne sont pas
livrés par cette correction. Voir GLOBAL_RETRIEVAL_REVIEW.md et limites d’audit.

Livraison humaine Phase3 toujours en attente ; MCP reste Phase4 non ouverte.
