# Registre Initial des Risques — MAINTiDOC

## Risques de l’extension d’interaction — CHG-0189

[Revue d’intégration](scripts/phase7/INTERACTION_INTEGRATION_REVIEW.md) : risques locaux `DERIVED / TARGET`, parents SEC-001–012 et EXT-INT-001–009 ; évaluation/protections à démontrer avant activation. Points prioritaires : mauvaise liaison d’identité Telegram ; diffusion documentaire vers un tiers ; transcription erronée d’un identifiant/nombre/négation ; parole émise avant vérification ; capture persistante après fin d’appel ; réadhésion média après révocation ; rejeu de tours ou de création à la reconnexion ; saturation CPU/GPU et délai d’appel. Un TTL média seul ne démontre pas l’arrêt d’un participant connecté. Mesures et oracles détaillés dans la revue ; aucun contrôle média PASS ou risque résolu affirmé.


> **Statut :** Cadrage initial non approuvé (`PROPOSED`)  
> **Livrable officiel :** Livrable 1 — Cadrage, architecture et analyse des risques (*FROM PDF §13, P.9*)  
> **Source de référence :** `Projet IA Générative Multi Modale V2.pdf` (Sections 1, 2, 8, 9, 10, 11)

---

## 1. Méthodologie d'Analyse des Risques

Ce registre répertorie les risques associés au projet MAINTiDOC en distinguant :
- **Risques Explicites (`R-EXP-xx`) :** Risques directement identifiés et formulés dans le cahier des charges officiel.
- **Risques Dérivés (`R-DER-xx`) :** Risques techniques, opérationnels ou projets découlant raisonnablement de l'architecture retenue.

---

## 2. Risques Explicites du PDF

| ID | Description du Risque | Source PDF | Impact Potentiel | Stratégie d'Atténuation Prévue |
| :--- | :--- | :--- | :--- | :--- |
| **R-EXP-01** | **Interprétation erronée menant à un incident physique**<br>L'opérateur applique une consigne erronée ou croit à un diagnostic garanti. | §1, §2, P.1-2 | Dommage corporel, casse équipement. | Exclusion formelle du pilotage physique. Avertissement documentaire systématique. Réponses strictement sourcées. Abstention si doute. |
| **R-EXP-02** | **Création abusive ou doublons de tickets GMAO**<br>Création de tickets fantômes par l'agent ou requêtes répétées. | §6, §9, P.5, P.6 | Encombrement de la maintenance, désorganisation. | Approbation humaine explicite préalable. Aperçu complet du contenu. Jeton lié à l'utilisateur. Clé d'idempotence anti-doublon. |
| **R-EXP-03** | **Injection de prompt (Prompt Injection)**<br>Document vérolé, consigne masquée dans une image (OCR) ou retour MCP malveillant. | §9, P.6-7 | Exfiltration de données, élévation de privilèges, contournement de règles. | Documents et retours outils traités comme des données non exécutables. Validation Pydantic stricte. Jeu de test de 20 injections dédiées. |
| **R-EXP-04** | **Fuite de documents et contournement d'accès**<br>Un technicien accède à des manuels d'une autre famille ou d'un groupe non autorisé. | §4.2, §9, P.4, P.6 | Atteinte à la confidentialité industrielle. | Filtrage des permissions avant récupération (pre-filtering), puis vérification à l'ouverture/affichage des images. |
| **R-EXP-05** | **Hallucinations et fausses citations**<br>Le modèle cite une page ou une figure qui n'existe pas ou ne soutient pas l'affirmation. | §4.2, §8, §10, P.4, P.6, P.8 | Perte de confiance, erreur opérationnelle. | Vérification automatique des références et du format avant affichage. Obligation que la citation soutienne l'affirmation. Objectif >= 90%. |

---

## 3. Risques Dérivés (Techniques & Projet)

| ID | Description du Risque | Justification Dérivée | Impact Potentiel | Stratégie d'Atténuation Prévue |
| :--- | :--- | :--- | :--- | :--- |
| **R-DER-01** | **Saturation mémoire GPU (OOM sur GPU cible 8 Go)**<br>Les modèles (VLM, embeddings, reranker, OCR) saturent les 8 Go de VRAM disponibles sur la RTX 3070 Laptop lors du traitement multimodal. | Contrainte matérielle réelle disponible (8 Go VRAM, 32 Go RAM) face à l'hypothèse théorique 24 Go du PDF §11 | Crash CUDA Out-of-Memory, indisponibilité du service d'inférence. | Quantification rigoureuse (4-bit/8-bit), redimensionnement d'images, taille de contexte bornée, sémaphore unitaire d'inférence et stratégies de gestion mémoire (chargement séquentiel, déchargement actif, déport CPU sur les 32 Go de RAM). L'exécution simultanée multi-modèles n'est pas présumée. |
| **R-DER-02** | **Latence excessive (> 30s en p95)**<br>La chaîne OCR + RAG + Reranking + VLM dépasse le seuil acceptable en atelier. | Dérivé de §10 (objectif p95 < 30s demandes simples) | Rejet par les techniciens de maintenance. | Utilisation d'un reranker léger multilingue, filtrage vectoriel efficace, limitation des boucles LangGraph (budget 60s). |
| **R-DER-03** | **Dégradation OCR sur schémas scannés**<br>L'OCR local produit du texte corrompu sur des schémas électriques complexes. | Dérivé de §4.1 (documents scannés, schémas) | Échec de la recherche sémantique. | Conservation des images originales pour transmission directe au VLM ; extraction PyMuPDF native prioritaire. |
| **R-DER-04** | **Absence de gain après fine-tuning du reranker**<br>Le reranker adapté n'améliore pas significativement nDCG@5 / MRR@10. | Dérivé de §5 (publication résultats même sans gain) | Effort d'adaptation non valorisé en gain RAG. | Protocole d'évaluation transparent comparant sans / avec origine / avec adapté. Publication explicite des résultats selon directive PDF. |
| **R-DER-05** | **Régression lors des mises à jour de composants**<br>Une mise à jour de modèle ou de prompt dégrade la qualité des réponses. | Dérivé de §7, §11 (MLOps et rollback) | Baisse de qualité non détectée en production. | Versionnement Git des prompts (`answer_v1.yaml`, etc.), suivi MLflow, tests de non-régression automatisés, procédure de rollback. |
