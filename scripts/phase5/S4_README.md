# P5-S4 — consolidation locale

## Clôture humaine P5-S4 — CHG-0198 — 2026-11-20

**S1–S4 validés.** Accord propriétaire « j valide » pour la clôture S4 dans la portée CHG-0197. La régression compte 608 tests réussis et les preuves réunissent 19 contrôles web distincts. Le nominal a duré 307,844 s. Le p95 reste non qualifié. L'annulation est coopérative et 16 fichiers techniques subsistent après les coupures testées. L'accord est lié au dossier vérifié dans `data/phase5/s4/human-approval.json`.

Le volet clôture S4 de T05 est achevé. T05 reste ouverte pour la **décision distincte de livraison Phase 5**, conformément à la règle 9. Phase 5 non livrée. Phases 6 et 7 non ouvertes. Les mentions d'attente de clôture S4 dans les entrées précédentes décrivent leur état historique.

Autorisation exacte CHG-0195 : « Je valide P5-S3 ; ouvrir S4. » Décisions avant réalisation : [S4_DESIGN.md](S4_DESIGN.md), ADR-033 local. Source : PDF §6p5/§9p6–7. Mécanismes et valeurs locaux PROPOSED/OPTIONAL-CANDIDATE ; tests puis clôture humaine S4 et décision **distincte** de livraison Phase5. Frontend final et médias restent Phase7.

## Comportement

- Profil applicatif local : URL/DSN vérifiés avant connexion ; seuls127.0.0.1/::1 et ports explicites des services existants. Qdrant/MinIO/Ollama/Keycloak sans proxies ambiants ni suivi des redirections ; DSN PostgreSQL contrôlé séparément avant libpq. Helpers modèles/MCP : fichiers locaux/stdio et garde complémentaire des connexions Python. Aucune règle de pare-feu hôte/Docker modifiée.
- Lanceur Ollama passé à la liste d'environnement autorisée, cloud désactivé. Rectification explicite de portée S3 : le helper CUDA était déjà protégé, mais le lanceur Go héritait encore de l'environnement serveur. Aucun secret retiré d'un historique en réécrivant sa preuve.
- UI : admission courte202, suivi d'une demande opaque, reprise après actualisation et lecture du résultat sous les droits courants. Entrée chiffrée, effacée de la file dès prise en charge ; aucun cookie/JWT durable. Résultat conservé dans la session chiffrée existante ; publication liée au travail et au propriétaire, réponse tardive annulée/interrompue non affichable.
- Quatre états de travail actifs maximum, deux threads et un actif par sujet ; quotas persistants réservés une seule fois. Les tâches annulées peuvent attendre leur acquittement dans l'exécuteur ; ce plafond ne qualifie pas toute consommation mémoire sous charge. États et données fonctionnelles expirables selon la politique S3. Au redémarrage, travaux incomplets marqués interrompus, jamais rejoués ; travaux terminés repris sans modèle.
- Annulation coopérative : demande persistante, arrêt avant les prochaines étapes contrôlées. Un appel natif/modèle en cours peut finir avant libération des ressources ; aucune préemption matérielle ou restitution des quotas promise. Après coupure brutale, un helper peut achever son appel avant fermeture du pipe, Ollama peut conserver temporairement son modèle et un dossier technique temporaire peut subsister. Ces résidus ne constituent pas une reprise automatique et n'incluent pas les traces brutes désactivées ; aucune garantie de nettoyage OS instantané.
- IAM : renouvellement anticipé30s sous verrou/CAS pour éviter l'expiration entre vérification et introspection. Aucune prolongation de la session absolue, aucun relâchement des dates JWT ; logout/révocation, sujet et politique gardent priorité.
- Création/approbation HTTP toujours non exposées. Validation exacte et idempotence du MCP de création Phase4 recontrôlées séparément en données fictives TEST_ONLY ; ce n'est pas une livraison d'approbation distante intégrée au produit.

## Vérification reproductible

```powershell
$env:PYTHONPATH='src;scripts/phase1;tests'
.venv/Scripts/python.exe -m pytest tests/test_security_consolidation.py -q
.venv/Scripts/python.exe scripts/phase5/prepare_s4.py --source <dernier-dossier-fictif-local>
.venv/Scripts/python.exe scripts/phase5/serve_s2.py --runtime <nouveau-dossier>/private/runtime.json
node scripts/phase5/verify_s4_browser.cjs <nouveau-dossier>
```

Le parcours attend un arrêt réel du serveur à son marqueur `restart-ready.json`, puis un nouveau processus avec la même configuration privée et un marqueur `restart-done.json`. Pendant cette coupure, le navigateur ne relance pas le modèle. La preuve conserve un export **explicite de la seule réponse nominale autorisée de contrôle**, hors des journaux runtime par défaut. Ne pas exporter de questions personnelles pour reproduire ce test.

MCP sensible : `scripts/phase4/verify_s2.py --output-root <nouveau-dossier-sensible>` réutilisé sans modification et `verify_s4_sensitive.py <nouveau-dossier>` ; gestes TEST_ONLY. La première vérification crée exactement un ticket FICTIF dans sa base dédiée, la seconde refuse les mauvais principal/contenu/jeton révoqué et n'en crée aucun.

## Limites

Garde applicative de code de confiance, **pas isolation OS ou de code natif arbitraire**. Déploiement distant/TLS, réseau distribué, produit final web/desktop/mobile et médias non qualifiés. Pas de certification p95, qualité, photo, PII ou résistance universelle aux injections. Quotas GPU par admissions ; effacement logique sans garantie SSD/WAL/backups. Archives historiques et ancien Streamlit propriétaire hors nouvelle politique automatique. Pas de migration implicite des anciennes sessions, aucun index/PDF/poids changé, aucun téléchargement/dépendance supplémentaire.

Les premiers résultats605PASS précèdent la correction du renouvellement. Un401 réel a interrompu le vérificateur malgré un nominal serveur400,688s/4modèles terminé ; course reproduite par deux tests FAILED avant correction, résultats conservés. Une erreur d'édition temporaire a interrompu une collecte, puis74tests ciblés passent. Aucun résultat de cet historique n'est converti en verdict final.

## Résultats finaux — CHG-0197

Régression608PASS/47nouveaux (regression04.xml),157,20s console ; un avertissement de version émis par la sentinelle Qdrant302, pas par le magasin nominal. [Manifeste](../../data/phase5/s4/review.json).19contrôles web réels PASS consolidés, nouveau nominal307.844s/4modèles/0MCP, admission1226ms,3sources et page66 chargée ; rechargement UI sans doublon, annulation via bouton, révocation, coupure réelle et nouveau processus. Compteurs inchangés, aucune inférence rejouée. Révision applicative finale figée identique pendant régression et démonstration. Le contrôleur initial finit FAILED sur attente de mon signal de redémarrage120s ; les contrôles de fin sont refaits avec fenêtre300s, sur le même résultat sans modèle supplémentaire.17contrôles PASS dans ce parcours de fin ; union de19contrôles distincts avec admission/rechargement initial, jamais réécriture du FAILED.

Les essais précédents607PASS et la reprise sur le nominal précédent restent historiques. Leur rechargement échouait avant découverte des travaux : la liste tentait d'ouvrir la session RUNNING sous son verrou ;503sur `/sessions` bloque alors le reste du chargement. Test SQLite/FileLock FAILED conservé, sessions en cours/échouées désormais omises ; une réponse momentanément verrouillée peut aussi être omise de la liste. Le diagnostic précédent centré sur une concurrence à la fin du nominal était incomplet. Une petite erreur de fixture après correction puis sa réparation sont conservées.16octets de libellés CP1252 normalisés UTF8, contrôlés avant la régression finale et ce nouveau parcours complet.

MCP : démonstration finale dédiée1nouveau ticket FICTIF et0réel ; autres essais isolés conservés, pas un comptage global de tous les tickets de test.4refus de liaison principal/contenu/révocation dans une autre base,0création dans celle-ci et0création HTTP. Aucun jeton d'approbation brut exporté. Après coupure,16fichiers techniques résiduels observés, pas de garantie de nettoyage OS immédiat ; secrets d'exécution/sujets bruts absents des fichiers inspectés (fichiers de verrou vides éventuellement exclus et comptés).**Clôture humaine S4 et livraison Phase5 attendues séparément.**
