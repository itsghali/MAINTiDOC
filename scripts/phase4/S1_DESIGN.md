# P4-S1 — décisions locales avant réalisation

2026-11-15. Portée autorisée CHG-0167. DERIVED / TARGET, parents FR-020/021, SEC-003/004/009 ; PDF §6 p4–5, §9 p6–7. Ces choix ne sont pas de nouvelles obligations PDF.

- Transport stdio local retenu : client lance un processus serveur, sans port réseau. Streamable HTTP candidat pour accès distant futur ; identité, Origin et déploiement seraient à revoir. SSE historique non retenu.
- SDK officiel Python MCP 2.3.0, MIT, Python>=3.10. Résolution préliminaire : sept ajouts, aucun remplacement. Version épinglée, environnement avant/après conservé. API v2 vérifiée, sans recopier les exemples v1.
- SQLite démo distinct des magasins/index existants. Utilisateurs, équipements, historiques et tickets fictifs explicitement étiquetés. Initialisation sans écrasement ; service en lecture seule. Identité fixée au lancement par l'hôte de confiance, jamais un argument outil ; un processus par identité. Administrateur disque et lanceur de confiance, aucune authentification HTTP multi-utilisateur certifiée.
- Autorisations et compte actif relus en transaction à chaque appel. Inconnu distingué après autorisation sur l'identifiant ; pas d'énumération des équipements hors droits. Liste vide = succès, stockage absent/invalide = erreur sans substitution.
- Entrées et sorties strictes, bornées : equipment_id seul ; types/champs supplémentaires refusés. Données outil non fiables, aucune instruction exécutée ni lien équipement-manuel inventé.
- Deux outils de lecture S1. create_ticket absent du catalogue et invocation refusée. Création, jeton et idempotence réservés à S2 ; connexion graphe/UI S3 ; consolidation S4.
- Tests : vrai initialize/list_tools/call_tool stdio, schémas, droits/refus, compte désactivé, révocation à chaud, inconnu, vide, panne, données invalides et absence de création. Démonstration sans modèle/GPU.

Sources : [SDK officiel](https://github.com/modelcontextprotocol/python-sdk), [client v2](https://py.sdk.modelcontextprotocol.io/client/), [transports](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports).

Autorisation propriétaire : « go ahead for phase 4, as always sprint by sprint and don t start next sprint until testing and validating current sprintà ». P4-S1 seul ouvert. Tests et démonstration puis validation humaine avant S2 ; S2–S4 NON OUVERTS, Phase4 NON LIVRÉE. Choix locaux à confirmer à la clôture humaine S1 ; jetons/signature/durée/idempotence restent TBD pour S2.
