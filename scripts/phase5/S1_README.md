## Validation P5-S1 et ouverture P5-S2 — CHG-0187 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide P5-S1 ; ouvrir S2. » S1 VALIDÉ dans la portée CHG-0186 :484tests,18contrôles HTTP/MCP réels, émetteur RSA fictif et limites conservées. Empreintes code/preuves recontrôlées identiques ; accord `data/phase5/s1/human-approval.json`. T05 clôturée,5/5 tâches S1 ; aucun test/modèle relancé pour cet accord, aucun ticket réel approuvé.

**P5-S2 seul OUVERT** : Keycloak réel, identité documentaire/recherche/affichage/sessions et interface. Tests/démonstration puis validation humaine avant S3. S3/S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. États antérieurs d'attente S1 historiques.

# P5-S1 — API d'identité et lectures MCP

Phase4 livrée par accord distinct CHG-0184. P5-S1 autorisé CHG-0185 ; **clôture humaine en attente**, S2–S4 non ouverts. [Périmètre et séquence](SCOPING_REVIEW.md), [décisions et sources](S1_DESIGN.md).

## Ce qui fonctionne

API FastAPI séparée, lecture seule. Jeton Bearer RS256 vérifié contre le bundle JWKS public contrôlé par l'administrateur ; émetteur, audience, dates, sujet et identifiant de jeton vérifiés. Rôles/groupes effectifs limités à l'intersection des claims signés et des droits actuels. Sujet inscrit et actif obligatoire. Chaque sujet possède une liaison MCP distincte ; aucun groupe, rôle ou en-tête transmis par le client ne choisit cette identité interne.

| Route | Résultat |
|---|---|
| `GET /api/v1/me` | Sujet, rôles et groupes effectifs, aucun email ni identité interne MCP |
| `GET /api/v1/equipment/{id}/history` | Lecture MCP sous identité liée ; contrôle serveur MCP conservé |
| `GET /api/v1/equipment/{id}/tickets` | Tickets ouverts fictifs du service de démonstration autorisé |

Pas de route d'écriture/approbation, de téléchargement documentaire ou de recherche dans cet incrément. Aucun rôle n'autorise à lui seul la lecture d'un équipement. Droits relus avant restitution ; résultat abandonné si politique, clés ou identité ont changé. Aucune atomicité distribuée après le dernier contrôle revendiquée.

## Installation et lancement local

Depuis la racine, environnement Python3.11 du projet avec dépendances MCP déjà installées :

```powershell
uv pip install --python .venv/Scripts/python.exe -r scripts/phase5/security-requirements.lock
$env:PYTHONPATH='src'
$env:MAINTIDOC_AUTH_ISSUER='https://identity.example.invalid/realms/maintidoc'
$env:MAINTIDOC_AUTH_AUDIENCE='maintidoc-api'
$env:MAINTIDOC_AUTH_JWKS_FILE='C:/private/maintidoc/jwks.json'
$env:MAINTIDOC_AUTH_AUTHORITY_FILE='C:/private/maintidoc/authority.json'
$env:MAINTIDOC_MCP_DATABASE='C:/private/maintidoc/fictional-maintenance.sqlite3'
.venv/Scripts/python.exe -m uvicorn maintidoc.security.api:from_environment --factory --host 127.0.0.1 --port 18505 --no-access-log
```

Chemins/URL d'exemple à remplacer par configuration contrôlée. Aucun fichier `.env` chargé implicitement, aucun utilisateur de secours. La base doit déjà exister avec permissions individuelles explicites ; les bases du harnais sont isolées de la base utilisateur. MCP2.3.0 reste disponible via le groupe optionnel `mcp`/verrou Phase4. Configuration absente : démarrage refusé. Fichiers d'autorité absents/invalides en fonctionnement :503, jamais un compte implicite.

JWKS : export public de l'IdP de confiance, clé RSA publique de signature ≥2048bits avec `kid` unique. Aucune clé privée dans le bundle. Le code ne suit aucune URL contenue dans le jeton. Rotation : publier atomiquement le nouveau bundle ; retrait d'une ancienne clé invalide ses jetons à la prochaine vérification. Export/rafraîchissement automatique de Keycloak reste S2.

Exemple de répertoire serveur **PROPOSED / OPTIONAL-CANDIDATE**, ne crée ni compte IdP ni permission MCP :

```json
{
  "revision": 1,
  "subjects": {
    "SUBJECT-IDP-FICTIF": {
      "active": true,
      "roles": ["technicien"],
      "groups": ["groupe-fictif-a"],
      "maintenance_user": "utilisateur-mcp-fictif-a",
      "tokens_valid_after": 0,
      "revoked_jti": []
    }
  }
}
```

Répertoire privé (`data/security/` ignoré, ou emplacement privé externe), écriture réservée à l'administrateur de confiance. Révision à avancer à chaque modification ; publication par remplacement atomique. Pour invalider les anciens jetons, avancer `tokens_valid_after` à un timestamp **strictement supérieur à leur `iat`**, le conserver lors d'une restauration des droits ; sinon une restauration peut rendre les jetons encore valides utilisables. `revoked_jti` révoque individuellement. Aucune protection contre un administrateur restaurant un ancien répertoire ou une ancienne horloge.

Réponses sans cache ; erreurs401 authentification,403 autorisation,503 autorité/MCP indisponible. Journaux applicatifs de cette frontière : statut et code fixes uniquement. Désactiver les journaux d'accès du serveur évite d'enregistrer les paramètres d'URL. Aucun JWT dans les URL ou arguments de lancement ; transmission par en-tête Authorization. Audit/secrets global et transport distant seront consolidés en S3/S4.

## Vérifier sans modèle/GPU

```powershell
$env:PYTHONPATH='src;scripts/phase1;tests'
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_security_identity.py -q
.venv/Scripts/python.exe -X utf8 scripts/phase5/verify_s1.py
```

Le démonstrateur lance un vrai serveur HTTP sur socket local et de vrais sous-processus MCP ; sujets/tickets fictifs. Émetteur RSA fictif distinct de Keycloak, clé privée uniquement en mémoire, jetons non persistés. Chaque lancement crée un nouveau dossier `data/phase5/s1/real-…/`, journal serveur et base isolée dans `private/` ignoré. Processus HTTP du harnais arrêté après vérification. Aucune modification du catalogue, des tickets ou des magasins utilisateur.

## Limites et passage de sprint

Les preuves couvrent cette API S1, pas une connexion Keycloak/PKCE réelle. **Streamlit existant reste une démonstration locale avec propriétaire de confiance**, sans raccordement à cette authentification. S2 doit traiter l'identité dans l'interface, la recherche, les sources et les sessions ; droits documentaires existants toujours appliqués dans leur portée locale. Pas de serveur distant/TLS, certification globale d'injections, chiffrement/rétention, quotas utilisateur ou restrictions réseau déduite.

Durée maximale de jeton300s/RS256 et absence de cache : choix locaux, aucune valeur attribuée au PDF. Matrice de rôles métier finale ouverte. VLM, autres modèles, poids, sources et index inchangés. Budgets existants et override60s CHG-0110 conservés. Tests historiques et échecs préservés ; aucun PASS ne clôture T05. Après bilan et revue des preuves, validation humaine S1 avant S2 ; livraison Phase5 distincte après son dernier sprint.


## Bilan vérifié — CHG-0186

59nouveaux tests dédiés PASS (`targeted03.xml`) ; régression484PASS (`regression02.xml`), zéro échec/erreur/skip. Suite :425tests antérieurs exactement repris +59S1, pas une réexécution des anciennes suites GPU/stockage Phase1. 18contrôles en vrai HTTP → vrai stdio MCP PASS,0modèle/0création. Preuves/empreintes : `data/phase5/s1/review.json`, démonstration `real-20261116T221147718785Z/summary.json`. Ancien code applicatif/tests/prompts et troisPDF sources identiques à la baseline.

Premier ciblé arrêté à l'import (PYTHONPATH absent), conservé `targeted01.xml` ;56tests initiaux PASS `targeted02.xml`, puis59sur révision finale. Première régression interrompue lors de la mise à jour de contexte, processus absent vérifié avant nouvelle exécution ; `regression01.log` partiel conservé sans résultat global. `regression02` termine sur même code applicatif que démonstration. Deux ajouts d'environnement (`fastapi0.163.1`, `annotated-doc0.0.6`), aucun remplacement ; compatibilité129paquets vérifiée. Journaux/tests/accords historiques intacts.

T01–T04 achevées ; T05 attend la validation humaine explicite. S2–S4 non ouverts. Code applicatif modifié OUI, module sécurité ajouté ; interface, modèles, index et sources existants inchangés. Aucun staging/commit/push.
