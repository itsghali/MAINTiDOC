# P5-S3 — confidentialité, données hostiles et quotas

S1/S2 validés ; S3 seul ouvert par « Je valide P5-S2 ; ouvrir S3. » (CHG-0192). Décisions avant code : [S3_DESIGN.md](S3_DESIGN.md), PDF §2p2 / §9p6–7. Paramètres et mécanismes locaux **PROPOSED / OPTIONAL-CANDIDATE**, pas prescriptions PDF. S4 fermé, Phase5 non livrée.

## Changements

- Surface web authentifiée : résultats, checkpoints LangGraph et métadonnées chiffrés Fernet, propriétaires pseudonymisés, format fermé sans repli plaintext. Nouvelle base séparée ; anciennes sessions/preuves intactes.
- Traces brutes désactivées sur ce parcours. Dossiers éphémères, photo déchiffrée transmise au helper en mémoire ; environnement des helpers limité explicitement, sans secrets d'identité/stockage/export.
- Questions : minimisation d'emails, numéros français et secrets reconnaissables. Sources/sorties sensibles refusées. Motifs hostiles explicites mis en quarantaine avant génération/affichage ; couches existantes JSON/rôles/citations/capacités fermées conservées.
- Quotas persistants par sujet, réservés avant effet ; échec consommé. Une demande active par sujet entre processus. Valeurs :12demandes,96modèles,60MCP,24admissions GPU,12photos par heure ;30connexions anonymes/heure. Budgets par demande6modèle/3MCP et verrou GPU existants conservés.
- Audit : opération issue d'une liste fixe, statut, heure, corrélation opaque et sujet HMAC ; aucun texte/URL/exception/jeton. Refus de restitution métier si écriture d'audit impossible. Enveloppes HTTP bornées et16requêtes simultanées par processus.
- Rétention locale : résultats/checkpoints/photos3600s ; audit86400s, compteurs jusqu'à86400s après fin de fenêtre, réservations86400s. Expiration immédiate en lecture ; purge logique au démarrage et toutes60s pendant le fonctionnement. Bases logiquement bornées.

## Vérification

Tests S3 : `tests/test_security_governance.py`. Régression sélectionnée =512tests S2 plus49nouveaux cas, pas relance de tous les benchmarks historiques GPU/ingestion.

```powershell
$env:PYTHONPATH='src;scripts/phase1;tests'
.venv/Scripts/python.exe -m pytest tests/test_security_governance.py -q
```

Pour une nouvelle démonstration, réutiliser uniquement le realm Keycloak fictif S2 existant et préparer de nouveaux magasins privés :

```powershell
.venv/Scripts/python.exe scripts/phase5/prepare_s3.py --source <dossier-S2-local>
.venv/Scripts/python.exe scripts/phase5/serve_s2.py --runtime <nouveau-dossier>/private/runtime.json
node scripts/phase5/verify_s2_browser.cjs <nouveau-dossier>
node scripts/phase5/verify_s3_governance.cjs <nouveau-dossier>
```

Le dernier vérificateur attend un redémarrage réel du serveur via ses marqueurs `restart-ready.json` / `restart-done.json`. Il injecte un texte hostile dans sa seule base MCP FICTIVE puis restaure cette ligne ; il expire ensuite ses seules sessions de démonstration pour vérifier refus et purge. Gestes automatisés **TEST_ONLY**, aucun accord de ticket réel. OCR : `verify_s3_ocr.py --output <nouveau-dossier-ocr>` utilise une vue de contrôle dérivée d'une page autorisée, jamais ingérée ni substituée au manuel original ; docTR et poids locaux D: existants.

## Limites

Filtrage déterministe borné, ni protection universelle contre les injections ni anonymisation générale des pixels/visages. Pas de certification qualité/photo/p95. Quota GPU exprimé en admissions, pas garantie de durée GPU ou de pic VRAM. Concurrence HTTP locale au processus ; pas de défense réseau distribuée. Audit précoce des refus d'enveloppe/admission non garanti. Effacement logique, sans certification forensique SSD/WAL/backups ; aucun nettoyage de preuves/PDF/index. Chiffrement dépend d'une clé serveur et d'un hôte de confiance. Les archives historiques et la démonstration Streamlit propriétaire restent hors de la nouvelle politique automatique. Aucun modèle/poids/source/index ni dépendance remplacé ; frontend final en Phase7. Pannes/annulation et consolidation finale restent S4 après accord humain.

## Résultats figés — CHG-0194

561tests PASS (49nouveaux),15contrôles réels PASS. [Manifeste](../../data/phase5/s3/review.json). Nominal406s,4modèles/0MCP ; reprise UI sourcée et nouveau processus sans modèle. Premier vérificateur navigateur incomplet après sauvegarde serveur, arrêté de façon contrôlée ; cause transport/finalisation non établie. Reprise indépendante réussie et capturée. Les deux résultats ont été volontairement expirés puis purgés : preuve conservée par assertions, métadonnées et capture UI, aucun export JSON brut du nominal reconstitué après purge. Vue OCR de contrôle autorisée,26mots reconnus et bloqués ; photo de contrôle expirée purgée par le minuteur serveur, observée après45,79s. Échecs ciblés initiaux et erreur de fixture conservés, révisions finales vertes. **T05 attend validation humaine ; S4 fermé.**
