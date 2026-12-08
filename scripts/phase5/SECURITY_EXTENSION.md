# Phase 5 — extension sécurité, confidentialité et conformité

2026-12-08 — demande propriétaire : « add all of security suggestions in phase 5 ». Extension du périmètre local, pas une prescription supplémentaire attribuée au PDF. CHG-0199 et preuves S1–S4 conservées, aucun nouveau PASS ou accord de livraison. Les trois issues sont en Backlog; l'implémentation n'est pas ouverte.

## Séquence et gouvernance

P6-S4 reste le sprint actif et conserve son périmètre. Après sa clôture explicite, ouvrir P5-S5 avec autorisation; S6 puis S7 après tests, démonstration et acceptation du précédent. Requalifier les scénarios P6 affectés après durcissement, sans modifier les preuves historiques. Avant implémentation P7, obtenir acceptation S7, livraison étendue Phase 5 et accord de cadrage Phase 7. Ce séquencement est proposé pour préserver le travail actif; pas de démarrage implicite. LEARN → BUILD → TEST → REVIEW → Human Acceptance, branche par sprint, PR et merge autorisé. Aucun changement de modèle, index, corpus ou artefact validé sans décision distincte.

## P5-S5 — confidentialité et conformité (#28)

- Cartographier finalités, données et flux (identité, PDF/OCR, RAG, prompts, sessions, logs, sauvegardes, images, médias futurs, Telegram, fournisseurs). Déterminer responsable/sous-traitants, destinataires, bases légales, champ territorial RGPD et loi 09-08, transferts, formalités CNDP et exemptions. Registre et notice de confidentialité. Consentement uniquement quand base appropriée.
- Privacy by design/default; minimisation, pseudonymisation, chiffrement, politique de rétention justifiée et tests de suppression sur surfaces applicables. Vérifier archives et Streamlit historique sans supprimer les preuves; distinguer effacement logique, supports, WAL et sauvegardes.
- Droits applicables : accès, rectification, effacement, opposition et autres droits selon régime; vérification de l'identité et procédures/outils de traitement des demandes. Évaluer AIPD/DPIA et DPO lorsque requis.
- Procédure incident/violation, notification applicable, responsabilités et escalade, exercice sur données fictives. Préparer les formalités, sans dépôt ou déclaration réelle sans mandat du responsable.
- Définir contrat de confidentialité pour caméra, microphone, vidéo/voix/avatar et Telegram: permissions, information, enregistrement, rétention, révocation et transfert. L'intégration des clients reste Phase 7.
- Livrables: inventaire/diagrammes, matrice juridique sourcée (applicable, non applicable justifié, inconnu), registre, notice, procédures, tests des mécanismes et gaps; acceptation humaine.

## P5-S6 — durcissement (#29)

- STRIDE, frontières de confiance, actifs, risques et priorisation. Matrices OWASP Web Top 10 2025, LLM Top 10 2026, Agentic Applications; contrôle et cas négatif associé à chaque risque pertinent.
- Revoir IAM/ACL, sessions, CSRF, API, fichiers/OCR, validation des entrées/sorties, SSRF, réseau, secrets, audit, quotas; TLS/HTTPS, Keycloak, services/conteneurs, moindre privilège, rotation de clés et profils local/production.
- SAST/SCA, analyse de dépendances/conteneurs/secrets, SBOM et versions verrouillées si approprié. Trier selon exploitabilité et portée; correctifs minimaux avec régression; aucune mise à jour aveugle.
- Tests isolés autorisés de prompt injection, fuite, empoisonnement, provenance, vecteurs/ACL, sorties, abus de capacités MCP, contournement approbation et consommation. Refus, citations, abstention et validation humaine exacte conservés.
- Livrables: modèle de menaces, registre de risques, matrices, rapports reproductibles et correctifs prouvés, limites et acceptation humaine.

## P5-S7 — qualification et livraison (#30)

- Régression sur révision figée: accès négatifs, isolation, cycle de vie des données, attaques représentatives, garde MCP et idempotence, résilience et incident simulé. Intégration réelle autorisée; vérifier TLS/profil déploiement si disponible, marquer non testé sinon.
- Rejouer scénarios P6 affectés après modifications, conserver anciens FAILED/PASS et séparation des révisions. Tableau des résultats et risques résiduels; risques critiques/élevés non résolus bloquants, sauf acceptation motivée et légalement admissible.
- Revoir obligations du responsable et formalités CNDP; aucune certification juridique ni dépôt prétendu. Les écarts bloquant l'usage réel restent explicites.
- Contrat sécurité/privacy pour P7 web/desktop/mobile et média, tests sur appareils et canaux réels en P7, pas de nouveau ticket réel, pas d'enregistrement/transfert non autorisé.
- Acceptation humaine S7 puis livraison étendue séparée; Phase 7 nécessite accord de cadrage.

## Références officielles consultées le 2026-12-08

- CNDP, formalités: https://www.cndp.ma/formalites/ ; conditions: https://www.cndp.ma/conditions/
- UE, règlement 2016/679: https://eur-lex.europa.eu/eli/reg/2016/679/oj/fra
- OWASP Web Top 10 2025: https://top10.owasp.org/
- OWASP LLM Top 10: https://genai.owasp.org/llm-top-10/ ; édition 2026 annoncée le 2026-09-01: https://genai.owasp.org/2026/09/01/owasp-genai-security-project-unveils-2026-top-10-for-llm-applications-new-agent-control-standard-and-sponsors-as-community-tops-30000-members/
- OWASP Agentic Applications: https://genai.owasp.org/2025/12/09/owasp-genai-security-project-releases-top-10-risks-and-mitigations-for-agentic-ai-security/

## Limites

Sécurité existante = périmètre testé dans les rapports S1–S4, pas certification de conformité, sécurité production ni protection universelle contre injections. Documentation et issues seulement pour cette extension. Ne pas traiter de données personnelles réelles, lancer de pentest externe ou déposer des formalités au nom du responsable sans autorité. Les documents privés locaux et le tableau GitHub Projects doivent être synchronisés et vérifiés séparément.
