# P4-S4 — consolidation MCP

## Clôture humaine P4-S4 — CHG-0179 — 2026-11-16

**OWNER INSTRUCTION / MANDATORY.** Accord exact : « approuve », réponse à la demande de clôture P4-S4 après CHG-0178. **P4-S4 VALIDÉ dans la portée présentée** :412tests PASS et parcours réel final achevé par reprise de sa pause, données/ticket fictifs et gestes AppTest TEST_ONLY ; toutes limites publiées conservées. Empreintes du code, du manifeste final et des preuves recontrôlées identiques, accord data/phase4/s4/human-approval.json ; aucun test/modèle relancé, aucun résultat historique FAILED/PENDING réécrit. Volet revue humaine S4 de T05 achevé ; **T05 reste partielle pour la décision distincte de livraison Phase4**, pas de5/5global affirmé. **Phase4 NON LIVRÉE, livraison humaine EN ATTENTE ; Phase5 NON OUVERTE.** Cet accord de sprint n'approuve aucun ticket réel. [Dossier de livraison](DELIVERY_REVIEW.md). Code applicatif modifié dans cette clôture : NON ; staging/commit/push : NON. Les anciennes attentes de clôture S4 décrivent l'historique.

## P4-S4 prêt pour revue humaine — CHG-0178 — 2026-11-16

**S1–S3 VALIDÉS. S4 :18 nouveaux tests, régression finale412PASS**, zéro échec/erreur/skip. Coupures de processus avant/après commit, concurrence, révocation, stockage et injections MCP contrôlés dans la portée publiée. Correction unique : refus connus du SDK conservés malgré leurs enveloppes d'erreurs, sans exposer les détails inconnus. Démonstration finale sur code figé achevée par reprise de sa pause : réponse Searchline sourcée, injection MCP isolée des prompts, accord AppTest TEST_ONLY puis un seul ticket FICTIF, reçu relu dans nouveau processus ;4appels modèle enregistrés dans le parcours initial,0nouveau lors de la reprise,3MCP au total. FAILED/anciens résultats intacts ; D: restauré par le propriétaire avant revalidation des sources/droits. [Dossier de livraison](DELIVERY_REVIEW.md), preuves data/phase4/s4/review.json. T01–T04 achevées ; T05 partielle, attend **clôture humaine S4 puis décision distincte de livraison Phase4**. Phase4 NON LIVRÉE, Phase5 NON OUVERTE. Code applicatif modifié : OUI, workflow.py seulement ; aucun modèle/poids/source/index modifié ni nouvelle dépendance. Limites locales et absence de qualification qualité/p95/photographique globale conservées.

S1–S3 validés CHG-0169/0172/0175. S4 autorisé CHG-0175, [plan de consolidation](S4_PLAN.md). Clôture S4 puis livraison Phase4 sont deux décisions humaines distinctes ; Phase5 non ouverte.

## Vérifier

Depuis la racine, PowerShell :

```powershell
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe -m pytest tests/test_mcp_resilience.py -q
.venv/Scripts/python.exe scripts/phase4/verify_s4.py
```

Les tests de résilience utilisent de vrais processus Python, transactions SQLite et échanges MCP stdio, avec frontières documentaires/modèles contrôlées TEST_ONLY. Ils interrompent uniquement leurs processus enfants et leurs bases fictives temporaires. Coupure avant commit : rollback puis création unique. Coupure après commit avant réponse : reprise du même reçu, sans doublon. La concurrence UI, la révocation après commit, l'expiration avant effet, l'absence/restauration de stockage et la perte du reçu restent des états explicites, sans retry automatique ni disparition fictive d'un effet commis.

Le harnais réel crée un dossier neuf sous `data/phase4/s4/real-…`. Il injecte du texte malveillant TEST_ONLY dans l'historique et un ticket fictifs, pose une question documentaire réelle via Streamlit/AppTest, vérifie les sources et le soutien par modèles locaux puis vérifie : données MCP affichées littéralement et absentes des prompts documentaires, pause avant accord, clic exact simulé, un seul ticket fictif, reprise dans un nouveau processus sans effet supplémentaire. Les gestes AppTest ne sont jamais une approbation humaine réelle du propriétaire.

Les rapports de chaque tentative, succès ou échec, restent dans leurs dossiers. Bilan final et empreintes : `data/phase4/s4/review.json`. [Dossier de livraison](DELIVERY_REVIEW.md).

## Utilisation et périmètre

[Guide interface S3](S3_README.md), [contrats/serveur S1](S1_README.md), [approbation/idempotence S2](S2_README.md). Source PDF §6 p4–5 : historique si nécessaire, ticket si demandé, trois signatures exactes et droits serveur par appel ; accord du contenu exact et idempotence. Modalités de test DERIVED / TARGET selon S4_PLAN, pas nouvelles exigences PDF.

Les limites locales restent : profil propriétaire de démonstration, pas IAM HTTP multi-utilisateur ; API humaine de confiance hors outils MCP ; pas de transaction distribuée atomique entre droits documentaires et création ; horloge/admin disque de confiance ; rétention/chiffrement à consolider en Phase5 ; aucune résistance certifiée au rollback d'une base ancienne. Les compteurs3MCP/6modèle restent appliqués ; override temporel CHG-0110 conservé. Pas de qualification générale anti-injection, qualité/p95, corpus final ou photo déduite de ces cas connus. Aucun pilotage machine, intervention autonome, diagnostic garanti ou adaptation VLM.
