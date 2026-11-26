## Livraison Phase4 et ouverture P5-S1 — CHG-0184/0185 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « Je valide la livraison Phase 4 ; ouvrir P5-S1. » Phase4 VALIDÉE/LIVRÉE dans la portée du dossier partagé, S1–S4 et compléments CHG-0181/0183, limites publiées conservées. Empreintes des preuves historiques et du complément applicatif recontrôlées ; accord `data/phase4/phase4-delivery-approval.json`, snapshot courant séparé. Les412/425tests restent historiques sur leurs révisions ; aucun test/modèle relancé pour l'accord. T05 P4-S4 intégralement clôturée,5/5 tâches. Aucun ticket réel approuvé.

Instruction exacte : « Phase 5 sprint by sprint. don t go next sprint until tested and I validated ». **P5-S1 seul OUVERT**, frontière FastAPI authentifiée, identité et droits serveur, lectures MCP. [Cadrage partagé](../phase5/SCOPING_REVIEW.md), [décisions S1](../phase5/S1_DESIGN.md). Tests/démonstration puis validation explicite avant S2. P5-S2–S4 NON OUVERTS, Phase5 NON LIVRÉE, Phase6 NON OUVERTE. Streamlit existant reste démonstration locale de confiance ; aucune sécurisation globale déduite de la nouvelle API. Anciens états d'attente Phase4 historiques.

# Phase 4 — dossier de livraison pour revue

**Révision locale complémentaire — CHG-0181/0183 :** message de refus maintenance précisé, puis catalogue de cinq fiches fictives liées aux modèles des manuels avec sélecteur par nom. [Guide courant](CATALOGUE_README.md), preuves complémentaires `scratch/mcp-document-catalogue/`. Les preuves S4 ci-dessous restent historiques sur leur révision approuvée ; elles ne constituent pas une nouvelle inférence sur cette révision complémentaire. Livraison humaine Phase4 toujours en attente.

## Clôture humaine P4-S4 — CHG-0179 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « approuve », réponse à la demande de clôture P4-S4 après CHG-0178. **P4-S4 VALIDÉ dans la portée présentée** :412tests PASS et parcours réel final achevé par reprise de sa pause, données/ticket fictifs et gestes AppTest TEST_ONLY ; toutes limites publiées conservées. Empreintes du code, du manifeste final et des preuves recontrôlées identiques, accord data/phase4/s4/human-approval.json ; aucun test/modèle relancé, aucun résultat historique FAILED/PENDING réécrit. Volet revue humaine S4 de T05 achevé ; **T05 reste partielle pour la décision distincte de livraison Phase4**, pas de5/5global affirmé. **Phase4 NON LIVRÉE, livraison humaine EN ATTENTE ; Phase5 NON OUVERTE.** Cet accord de sprint n'approuve aucun ticket réel. Code applicatif modifié dans cette clôture : NON ; staging/commit/push : NON. Les anciennes attentes de clôture S4 décrivent l'historique.

## P4-S4 prêt pour revue humaine — CHG-0178 — 2026-11-16

**S1–S3 VALIDÉS. S4 :18 nouveaux tests, régression finale412PASS**, zéro échec/erreur/skip. Coupures de processus avant/après commit, concurrence, révocation, stockage et injections MCP contrôlés dans la portée publiée. Correction unique : refus connus du SDK conservés malgré leurs enveloppes d'erreurs, sans exposer les détails inconnus. Démonstration finale sur code figé achevée par reprise de sa pause : réponse Searchline sourcée, injection MCP isolée des prompts, accord AppTest TEST_ONLY puis un seul ticket FICTIF, reçu relu dans nouveau processus ;4appels modèle enregistrés dans le parcours initial,0nouveau lors de la reprise,3MCP au total. FAILED/anciens résultats intacts ; D: restauré par le propriétaire avant revalidation des sources/droits. preuves data/phase4/s4/review.json. T01–T04 achevées ; T05 partielle, attend **clôture humaine S4 puis décision distincte de livraison Phase4**. Phase4 NON LIVRÉE, Phase5 NON OUVERTE. Code applicatif modifié : OUI, workflow.py seulement ; aucun modèle/poids/source/index modifié ni nouvelle dépendance. Limites locales et absence de qualification qualité/p95/photographique globale conservées.

S1–S3 validés CHG-0169/0172/0175. S4 en consolidation. Aucun PASS ne remplace la clôture S4 ni la décision distincte de livraison Phase4 ; Phase5 reste non ouverte.

## Portée du service de démonstration

| Élément | Source et qualification | Preuve de référence |
|---|---|---|
| Serveur MCP et trois signatures exactes | FROM PDF / MANDATORY §6 p5 | S1_README, S2_README ; découverte protocole réelle |
| Droits à chaque appel, identité de lancement locale | Obligation FROM PDF / MANDATORY §6 p5/§9 p6 ; mécanisme local DERIVED / TARGET | Refus, révocation/restauration et compte désactivé |
| Aperçu complet, utilisateur/contenu exact, modification imposant revalidation | FROM PDF / MANDATORY §6 p5 | API S2, UI S3, gestes simulés TEST_ONLY |
| Clé d'idempotence, création sans doublons | FROM PDF / MANDATORY §6 p5 ; transaction SQLite locale DERIVED / TARGET | Concurrence, réponse perdue et coupures avant/après commit |
| Retours MCP traités comme données | FROM PDF / MANDATORY §9 p6–7 | Injections contrôlées isolées des prompts et du rendu Markdown |
| Graphe/UI, historique si nécessaire, ticket si demandé | FROM PDF / MANDATORY et conditions §6 p4–5 ; UI locale DERIVED / TARGET | S3/S4, pause/édition/accord/création/reprise |
| Compteurs6modèle/3MCP | FROM PDF / MANDATORY §9 p7 | Réservations avant effet ; tentative échouée consommée |

## Ce que la livraison ne certifie pas

Service de démonstration local à données fictives ; le profil local_owner/lanceur/admin disque est de confiance. Pas d'IAM HTTP multi-utilisateur, de jeton standard imposé au PDF, de lien automatique équipement-manuel, de certification générale contre toutes injections ou de transaction distribuée atomique. Une révocation documentaire après le dernier contrôle pré-effet peut laisser un ticket commis dont l'affichage sera refusé. Les rétentions/chiffrement/quotas d'exploitation restent à consolider ; Phase5 ne diffère pas les contrôles présents.

Format opaque et durée300s sont des choix locaux évalués dans S2, pas des exigences PDF. Les essais d'horloge contrôlée ne certifient pas le recul de l'horloge système ou le rollback d'une sauvegarde. Ticket créé = données fictives du service démo, jamais commande physique ou diagnostic garanti. Le VLM reste inchangé ; adaptation du reranker en Phase6 uniquement. Aucun taux qualité/citations global, p95<30s, corpus final ou qualification photo déduit d'un nominal connu. Plafond global60s retiré localement CHG-0110 ; prescription source et écart conservés, aucune conformité source prétendue.

## Décisions attendues

1. Clôture humaine P4-S4 après bilan/tests/démonstration et contrôle des empreintes.
2. Décision distincte de livraison Phase4, après clôture S4 et acceptation des limites.

Les accords historiques et toutes les sorties FAILED/PENDING restent intacts. Les essais AppTest ne remplacent pas le geste humain exigé pour un ticket réel. Notes privées locales sauvegardées séparément ; ce dossier reste exploitable sans `docs/`.
