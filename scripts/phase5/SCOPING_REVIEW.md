# Phase 5 — sécurité et gouvernance, revue du périmètre

2026-11-16. **OWNER INSTRUCTION / MANDATORY** : « Phase 5 sprint by sprint. don t go next sprint until tested and I validated ». Accord distinct reçu ensuite : « Je valide la livraison Phase 4 ; ouvrir P5-S1. » Phase4 livrée dans sa portée publiée ; seul P5-S1 ouvert. Aucun accord de ticket réel.

## Sources et qualification

PDF officiel SHA-256 `961370e018fa7b9a1e8193e843522128e564de602e3fbec3c006d0fc6071c496`, relu §3 p2, §6 p5 et §9 p6–7.

| Obligation | Origine / force | Parents |
|---|---|---|
| API FastAPI avec authentification et autorisation | FROM PDF / MANDATORY, §3 p2 | Architecture de référence ; SEC-003/004/005 |
| Filtrage utilisateur/groupes avant lecture et à l'affichage | FROM PDF / MANDATORY, §9 p6 | SEC-003/004 |
| Autorisation MCP par appel, accord exact et idempotence | FROM PDF / MANDATORY, §6 p5 | SEC-005/009/010 |
| Secrets hors Git/prompts/logs, données minimisées et protégées | FROM PDF / MANDATORY, §9 p6 | SEC-001/002/011 |
| Injections texte/OCR/MCP, destinations et budgets bornés | FROM PDF / MANDATORY, §9 p6–7 | SEC-006/007/008/012, NFR-004/005/011 |
| Aucun pilotage ou intervention autonome | FROM PDF / MANDATORY, §1–2 p1–2 | SEC-013 |

Découpage ci-dessous **DERIVED / TARGET** pour couvrir ces parents ; ce ne sont pas quatre sprints imposés par le PDF. Paramètres techniques **PROPOSED / OPTIONAL-CANDIDATE**, précisés avant le sprint concerné. L'ouverture S1 autorise ses choix locaux et leur réalisation ; clôture humaine après preuves reste requise.

## Sprints et portes

| Sprint | Portée | Preuves avant accord humain |
|---|---|---|
| P5-S1, OUVERT | Frontière FastAPI authentifiée, validation asymétrique de jetons, identité normalisée et droits courants côté serveur ; deux lectures MCP sous identité liée | Signatures/émetteur/audience/dates, usurpation, droits/révocation/panne ; vrai HTTP et vrai MCP sans création |
| P5-S2, NON OUVERT | Raccordement identité aux accès documentaires/recherche/affichage/sessions et interface ; intégration IdP Keycloak et cycle de session à consolider | Refus intergroupes, accès direct, reprise/révocation, connexion et déconnexion réelles |
| P5-S3, NON OUVERT | Consolidation injections texte/OCR/MCP, secrets, minimisation/audit, conservation/chiffrement et budgets/quotas | Attaques représentatives, absence de fuite et appels non autorisés, politiques mesurées |
| P5-S4, NON OUVERT | Restrictions réseau, consolidation intégrée, pannes/reprises et dossier de livraison | Régression, démonstration réelle, limites et empreintes ; clôture sprint puis livraison Phase5 distincte |

Tests et démonstration du sprint courant, puis validation explicite du propriétaire avant tout suivant. Phase6 NON OUVERTE. Les protections déjà livrées restent actives. Six appels modèle/trois MCP maximum conservés ; plafond global60s retiré localement CHG-0110, aucune conformité source revendiquée.

## Limites initiales

Streamlit existant reste une démonstration de propriétaire local de confiance ; créer une API protégée ne sécurise pas automatiquement cette interface. S1 ne publie ni recherche, ni ouverture documentaire, ni approbation/création HTTP. Aucun chemin HTTP ne transforme un rôle en accord humain. Les utilisateurs, données et tickets de démonstration restent fictifs. Matrice de rôles métier finale, TLS/déploiement distant, rétention/chiffrement final et quotas restent à documenter/tester dans les sprints concernés.
