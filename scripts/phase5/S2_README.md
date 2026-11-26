## Validation P5-S2 et ouverture P5-S3 — CHG-0192 — 2026-11-17

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide P5-S2 ; ouvrir S3. » S2 VALIDÉ dans sa portée CHG-0191 :512tests,21contrôles réels, nominal256s sans qualification p95, interface de démonstration et limites conservées. Empreintes code/preuves recontrôlées inchangées ; accord `data/phase5/s2/human-approval.json`. T05 clôturée,5/5 tâches S2 ; aucun test/modèle relancé pour cet accord, aucun ticket réel approuvé.

**P5-S3 seul OUVERT** : injections texte/OCR/MCP, secrets, minimisation/journalisation/conservation/chiffrement et budgets/quotas. Tests/démonstration puis validation humaine avant S4. S4 NON OUVERT ; Phase5 NON LIVRÉE, Phases6/7 NON OUVERTES. Frontend final et extension d'interactions restent Phase7 ; aucun développement média déduit.

# P5-S2 — connexion et documentation sous identité vérifiée

S1 validé CHG-0187. **S2 seul ouvert ; clôture humaine en attente.** [Décisions avant réalisation](S2_DESIGN.md), [séquence des sprints](SCOPING_REVIEW.md). Tests/démonstration puis validation explicite avant S3 ; livraison Phase5 distincte après S4.

## Parcours et frontière

Une interface web servie par FastAPI ouvre une connexion **Keycloak réelle, Authorization Code + PKCE S256**. Le navigateur ne reçoit qu'un cookie aléatoire HttpOnly/SameSite ; jetons chiffrés côté serveur avec clé injectée. State à usage unique, nonce, callback exact, issuer/audience/signature/dates vérifiés. Introspection Keycloak à chaque accès ; indisponibilité ou session révoquée = refus. Client confidentiel BFF : secret seulement serveur, aucun mot de passe utilisateur traité par MAINTiDOC.

Les rôles/groupes restent l'intersection des claims signés et de la politique locale courante. Le serveur construit un adaptateur documentaire propre à la requête, sans changer le `SUBJECT` d'un module partagé. PostgreSQL/Qdrant appliquent leurs filtres existants avant récupération ; originaux, pages et réponses revérifiés avant retour. Le catalogue ne publie aucun nom de document refusé.

Le graphe et les modèles existants sont réutilisés, recherche globale dans les sources autorisées, réponse/clarification/abstention et citations contrôlées. Les sessions documentaires appartiennent au sujet IdP ; reprise = relecture des droits, versions, sources et empreintes, sans nouvelle inférence. Aucun accès aux anciennes sessions `local_owner` depuis cette surface.

Photographies : upload borné8Mo/20millions de pixels, normalisation JPEG sans EXIF, stockage temporaire chiffré et lié au sujet ; aucune lecture implicite du registre photo partagé de démonstration. Durée candidate1h, contrôle d'expiration à chaque lecture. Les traces existantes du graphe nécessitent la consolidation de conservation/chiffrement S3 ; aucune politique globale de données certifiée par S2.

## Routes

| Route | Usage |
|---|---|
| `/`, `/auth/login`, `/auth/callback` | Interface et connexion, aucune donnée métier dans le HTML initial |
| `GET /auth/session`, `POST /auth/logout` | État minimal/CSRF et révocation locale avant demande de déconnexion IdP |
| `GET /api/v1/documents` | Catalogue autorisé uniquement |
| `GET /api/v1/documents/{sha}/pdf`, `/pages/{page}` | Original ou page rendue, droits vérifiés à chaque ouverture |
| `POST /api/v1/questions`, `POST /api/v1/photos` | Question/photo du sujet courant ; CSRF et origine exigés pour cookie |
| `GET /api/v1/sessions`, `/{id}` | Sessions propres encore valides et reprise gardée |
| Routes MCP S1 | Historique/tickets ouverts sous liaison individuelle et autorisations serveur |

Aucune route HTTP de création ou d'approbation de ticket. Consolidation multi-utilisateur du parcours sensible en S4 avant livraison Phase5 ; ne jamais prendre le rôle ou cette connexion pour un accord humain. Aucun pilotage physique ni diagnostic garanti.

**Ancien Streamlit :** démonstration de propriétaire local de confiance, conservée séparément. Ne pas exposer cette surface comme interface multi-utilisateur. Aucun fallback du nouvel espace vers son profil. Interface finale/déploiement restent Phase7.

## Configuration d'exploitation locale

Environnement projet existant avec groupes optionnels `security`, `mcp`, `orchestration`, `ingestion` et modèles locaux déjà évalués ; aucun téléchargement/fallback modèle. Lancer depuis la racine du dépôt avec `PYTHONPATH=src;scripts/phase1`. Paramètres S1 conservés (`MAINTIDOC_AUTH_ISSUER`, `...AUDIENCE`, `...JWKS_FILE`, `...AUTHORITY_FILE`, `MAINTIDOC_MCP_DATABASE`), puis :

| Variable serveur | Rôle |
|---|---|
| `MAINTIDOC_OIDC_CLIENT_ID` | Client BFF configuré dans Keycloak |
| `MAINTIDOC_OIDC_CLIENT_SECRET` | Secret injecté par l'hôte, jamais navigateur/URL/log |
| `MAINTIDOC_WEB_ORIGIN` | Origine exacte et callback `${origin}/auth/callback` |
| `MAINTIDOC_WEB_SESSION_DB` | Base privée de sessions ; parent réservé au serveur |
| `MAINTIDOC_WEB_ENCRYPTION_KEY` | Clé Fernet stable injectée ; changement empêche déchiffrement des sessions/photos anciennes |

```powershell
$env:PYTHONPATH='src;scripts/phase1'
.venv/Scripts/python.exe -m uvicorn maintidoc.security.web:from_environment --factory --host 127.0.0.1 --port 18506 --no-access-log --no-proxy-headers
```

Pas de fichier `.env` implicite, pas de clé/compte de secours. HTTP uniquement pour essai loopback explicite (`MAINTIDOC_AUTH_LOOPBACK_HTTP=1`, `MAINTIDOC_WEB_LOOPBACK_HTTP=1`) ; sinon issuer/origine HTTPS et cookie Secure exigés. Ne pas déployer la configuration dev telle quelle à distance. Les headers de proxy ne choisissent ni origine, ni identité.

Keycloak : flux standard activé, PKCE S256, redirect URI exacte, ROPC utilisateur désactivé. **Deux mappers d'audience distincts**, un pour `maintidoc-api`, un pour le client BFF : réunir les deux champs dans un seul mapper fait remplacer l'audience API par l'audience client dans la version évaluée. Mapper groupes explicite. Les autorisations MCP restent inscrites séparément ; aucune attribution automatique par rôle.

Clés : endpoint fixe de l'issuer configuré, jamais une URL du jeton. Connexions/session web actualisent le bundle public ; requêtes Bearer S1 continuent d'utiliser ce bundle contrôlé, à renouveler explicitement ou par une connexion web lors d'une rotation sans session web active. Aucun secret écrit dans le bundle. Toutes réponses métier sans cache ; aucun contenu brut dans les événements applicatifs de cette frontière.

Session web candidate1h absolue, login state5min ; access tokens≤300s selon S1, realm démo120s. Renouvellement sérialisé sous session active, identité/droits constants pour une opération en cours ; ne prolonge jamais sa durée absolue. Changement de politique serveur invalide les cookies existants avant renouvellement. Restauration avec révision avancée ne réactive pas les anciens cookies. Un administrateur restaurant tout un ancien fichier/horloge reste hors protection du prototype.

Déconnexion : CSRF+origine exigés, suppression locale commise avant appel IdP. En panne IdP, cookie local inutilisable mais fin SSO distante non attestée ; nouvelle connexion explicitement interactive. Une réponse déjà reçue ne peut pas être retirée d'un autre écran ; les nouvelles ouvertures sont refusées, la page de l'espace efface son état au contrôle de session périodique (15s) ou à son prochain accès refusé. Aucune transaction distribuée atomique revendiquée.

## Rejouer la démonstration isolée

```powershell
$env:PYTHONPATH='src;scripts/phase1;tests'
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_security_web.py -q
.venv/Scripts/python.exe -X utf8 scripts/phase5/prepare_s2.py
# Le harnais affiche uniquement le nouveau dossier de preuves, jamais les secrets.
# Dans un processus distinct, remplacer le chemin par ce dossier :
.venv/Scripts/python.exe -X utf8 scripts/phase5/serve_s2.py --runtime data/phase5/s2/real-.../private/runtime.json
node scripts/phase5/verify_s2_browser.cjs data/phase5/s2/real-...
```

`prepare_s2.py` utilise l'image officielle Keycloak26.8.2 épinglée par digest, port18507 loopback, realm/client/utilisateurs fictifs, base MCP isolée et secrets de test dans `private/` ignoré. Initialisation sans écrasement ; aucun magasin/index/source existant modifié. Les services documentaires locaux doivent déjà être disponibles. Le runtime privé de cette démonstration n'est pas une configuration de production.

Le harnais navigateur réutilise les installations locales existantes Playwright/Chromium/axe indiquées dans son code (aucune nouvelle dépendance Python). Adapter ces chemins à l'hôte pour une autre installation ; aucune bibliothèque ou code métier du prototype `lab2` importé. Nouvel essai = nouveau sous-dossier horodaté, anciens FAILED/interrompus conservés. Gestes automatisés **TEST_ONLY**, aucune validation d'un ticket réel.

## Limites de preuve

Lecture nominale et contrôles ciblés ne certifient ni qualité générale, p95/corpus final, totalité des photographies/injections, TLS distant, ni gouvernance/chiffrement des données de tout le produit. Un audit axe sans violation ne prouve pas une conformité WCAG globale ; comparaison visuelle **INCONCLUSIVE** en l'absence de baseline approuvée. Les mesures et échecs de ressources restent publiés. Quotas/réseau/rétention et parcours sensible multi-utilisateur doivent être consolidés avant livraison Phase5.


## Résultats figés — CHG-0191

Régression `data/phase5/s2/regression01.xml` : **512PASS** (484antérieurs +28S2), zéro échec/erreur/skip ;164,06s console. Les premières suites ciblées81/116/25/27PASS portent sur leurs révisions intermédiaires ; les28S2 finaux sont tous dans la régression. Celle-ci reprend exactement la suite consolidée S1 plus le nouveau module S2 ; aucune réexécution complète des anciens bancs GPU/stockage Phase1 prétendue.

Démonstration finale `real-20261116T223047097358Z/browser-2026-11-16T231310405Z/browser-review.json` :13contrôles PASS, vrai Keycloak, trois index réels recherchés avec filtres de groupe, BGE-M3/reranker/VLM locaux inchangés, réponse citée et ouverture protégée. 4appels modèle/0MCP pour la question, **255,94s observées**, pas un p95 ni conformité à la cible30s. Rendu375/768/1440px sans débordement, zéro erreur console, axe sans violation dans ce périmètre ; comparaison visuelle reste INCONCLUSIVE faute de baseline approuvée.

`revocation-2026-11-16T231837667Z/review.json` :8contrôles PASS, deux lectures UI/MCP réelles, révocation groupe puis IdP, ancien cookie toujours refusé après restauration, effacement UI, cookie/session serveur chiffrée et réponse gardée repris après redémarrage API, fin de session Keycloak confirmée. Reprise sans nouvel appel modèle, zéro création. Les deux comptes et tous gestes restent fictifs TEST_ONLY.

Échecs initiaux conservés : audience API puis audience du client d'introspection nécessitant deux mappers, nom original facultatif du catalogue, débordement375px corrigé, erreurs CUDA/pagination1455 et délais/arrêt contrôlé d'un navigateur après échec amont. Le propriétaire confirme « Ressources libérées ; réessaie. » : mémoire engagée observée44,2/47,71Go avant,35,16/47,71Go après ; aucune modification du fichier de pagination ou arrêt d'application tierce par l'agent. Première réussite neuronale sur la révision précédente conservée séparément ; nominal final entièrement rejoué après correction de concurrence SQLite.

Correction finale : appels IdP hors transaction SQLite, verrou de renouvellement par session, mise à jour conditionnelle empêchant de ressusciter une session déconnectée. Tests de30accès concurrents,8renouvellements simultanés (un seul effet) et déconnexion pendant renouvellement PASS. Bundle JWKS identique conservé sans remplacement pour limiter les conflits Windows. Photos unitaires : propriétaire/chiffrement/EXIF/limites ; pas de qualification photographique réelle globale.

Preuves, manifestes, snapshot et limites : `data/phase5/s2/review.json`. Aucun test/poids/modèle/index/source existant réécrit ; aucune nouvelle dépendance Python. T01–T04 achevées ; T05 attend l'accord humain S2. S3/S4 non ouverts, Phase5 non livrée. Code applicatif modifié OUI : sécurité et deux adaptateurs du cœur documentaire ; ancien Streamlit préservé. Aucun staging/commit/push.
