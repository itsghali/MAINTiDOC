# P7-S1 — Revue et notes de livraison (Web + socle conversationnel)

**Branche :** `feat/p7-s1-app` (`CHG-0342`)  
**Contrats :** [P7-S1_CONTRACTS.md](P7-S1_CONTRACTS.md) · **Sécurité :** [S7_P7_SECURITY_CONTRACT.md](../phase5/S7_P7_SECURITY_CONTRACT.md)

---

## Périmètre couvert dans Checkpoint B (Web)

- **Backend conversationnel :** `ConversationStore` (`conversations.sqlite3`, chiffrement `StorageCodec`, `PRAGMA secure_delete=ON`, espace HMAC séparé `conversation-owner:`, dédoublonnage par `request_id`) et `ConversationFacade` (`Documentary.load` re-exécuté sur chaque lecture, isolation photo, canaux actifs `web` / `desktop_tauri`).
- **Routes HTTP & confidentialité :** `/api/v1/conversations*` sous session cookie/Bearer, contrôle CSRF sur mutations, limites d'enveloppe `GovernedHTTP`, intégration `purge_runtime` / `export_subject_data` / `erase_subject_data`.
- **Client Web React (`frontend/`) :** `main.tsx`, `App.tsx`, `styles.css` s'appuyant uniquement sur `shared/api/client.ts` et `shared/api/types.ts`, servi depuis `frontend/dist` sur `/` avec la CSP stricte inchangée (`default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`).
- **Rétrocompatibilité temporaire :** l'ancienne UI `web.html`/`web.js`/`web.css` reste accessible via `/legacy` et `MAINTIDOC_LEGACY_WEB_UI=1` jusqu'à accord de retrait.

---

## Limites connues et dette technique enregistrée

1. **État actif indéfini en cas d'erreur transitoire persistante :** dans `ConversationFacade._reauthorize_turn` ([conversations.py](../../src/maintidoc/security/conversations.py)), les erreurs transitoires levées par `jobs.view` (`RESOURCE_LIMIT`, `AUTHORITY_UNAVAILABLE`, `STORAGE_UNAVAILABLE`) préservent l'état actif courant (`queued` / `running` / `cancelling`) avec `verified_answer=None`, sans rien persister, afin qu'une contention passagère de verrou ne marque pas faussement un tour valide en échec. À l'inverse, toute erreur non transitoire (notamment `ACCESS_DENIED`) est **persistée** via `store.update_turn` comme état terminal `failed` : le tour ne peut plus jamais réapparaître en `complete`, même si l'accès est rétabli ou si le job se termine ensuite (vérifié par `test_reauthorize_turn_transient_errors_preserve_active_state_and_complete_reauthorizes`, qui contrôle aussi que le job sous-jacent atteint réellement `COMPLETE`). `ConversationStore.update_turn` refuse désormais toute écriture sur un tour `failed` ou `cancelled` (no-op silencieux) : un lecteur concurrent ayant vu le job `COMPLETE` avant le refus ne peut plus réécrire `complete`, et la façade renvoie l'état réellement persisté, sans réponse (`test_late_complete_write_after_terminal_state_is_refused`). L'interface n'affiche « Réponse vérifiée disponible. » que si le dernier tour est `complete` avec une réponse vérifiée ; sinon elle affiche le code d'erreur. **Limite :** si une erreur transitoire ne se résorbe jamais, le tour peut rester en état `'running'` (ou `'queued'` / `'cancelling'`) indéfiniment côté backend et UI (ajout d'un timeout UI / expiration explicite des tours bloqués = travail futur).
2. **Tauri 2 (Desktop Windows) :** hors Checkpoint B (étape dédiée suivante, option B BFF cookie sans jeton dans le binaire).
3. **Qualification infrastructure / mémoire locale :** les exécutions locales Ollama/reranker sous contrainte VRAM 8 Go / commit Windows sont sensibles aux charges concurrentes de la machine ; les défauts de mémoire (`std::bad_alloc`, `WinError 1455`, `OpenBLAS memory allocation failed`) ou d'accès `D:\` sont classés `INFRA_FAILURE` et non défaut applicatif. Le disque externe `D:` (`TOSHIBA EXT`, exFAT) signale toujours `Dirty` / `Full Repair Needed` (Warning Event 51 à 19:20:44 le 2026-12-19) ; aucune réparation destructive exécutée.

---

## Option B — Récupération générique par assertion vérifiée (`CHG-0343`, 2026-12-19)

### Cause racine confirmée (`DERIVED`, run `real-20261219T202335210056Z`, tour 2)
- **Session :** `82d404b6afab480493115676d214ed34` (`COMPLETE`, `model_calls=4`, `mcp_calls=0`, `elapsed_seconds=97.515 s`, mur `146 s`, `MAINTIDOC_GENERIC_PREVIEW` non défini).
- **Retrieval (`recherche_rag`) :** Searchline Excel p.63 retrouvé en tête (`S1` `p63-paragraph-1364` `0.9490`, `S2` `p63-paragraph-1365`, `S3` `p63-paragraph-1366` — identiques à `CHG-0144`), plus `S4` p.96 (`0.3514`) et `S5` p.93 (`0.3313`, paragraphe anaphorique hors sujet).
- **Génération (`synthese_reponse`) :** 3 assertions toutes conformes à `validate_answer()` (`quote_in_text=True`) — deux pertinentes (`S1`, `S2` p.63) et une hors sujet (`S5` p.93).
- **Critique (`verification_references`) :** en mode par défaut (`compact_review=False`), `apply_review()` rejetait tout le paquet dès qu'une assertion recevait `supported=false` → `UNSUPPORTED_CITATION` → `CITATION_REJECTED` (`claims=[]`, `evidence=[]`).

### Correctifs appliqués (génériques, sans règle PDF/équipement/page)
- [prompts/evidence_check_v1.yaml](../../prompts/evidence_check_v1.yaml) : règle générique de pertinence (citation exacte hors sujet → `supported=false`).
- [scripts/phase1/assistant_service.py](../../scripts/phase1/assistant_service.py) : branche `default_recovery` dans `review_value` (seconde passe critique indépendante sur les seules assertions retenues **face à toutes les sources**, avec `answer_coverage` et contrôle de pertinence ; `partial` + `retained_claim_indices`, `CONFLICT`, `OUT_OF_ROLE`, ou `UNSUPPORTED_CITATION` fail-closed). Comptage `model_chat_calls` aligné sur `subset_review_ollama`.
- [src/maintidoc/assistant/orchestration.py](../../src/maintidoc/assistant/orchestration.py) : `ReviewedSubset` autorisé en mode `documentary_only` sans photo (`answer_coverage=='partial'` hors `generic_documentary`) et filtrage de `evidence` sur les seuls `source_id` cités (hors contradiction) afin d'éliminer les preuves orphelines.
- [frontend/e2e/p7s1-live-smoke.spec.ts](../../frontend/e2e/p7s1-live-smoke.spec.ts) : assertions renforcées (`decision==='answer'`, `clarification===''`, `claims.length>0`, `evidence.length>0`, `claim.source_id ∈ evidence`). Question Searchline Excel et timeout 300 s inchangés.
- [tests/test_default_claim_recovery.py](../../tests/test_default_claim_recovery.py) : 10 nouveaux tests (5/10 rouge avant correctif, 10/10 vert après).

### Diagnostic latence rerank (`DERIVED`, tour 2 `202335210056Z`)
- `rerank.seconds = 41.55 s` (`inference_api_seconds = 41.53 s`, `model_loading_seconds = 0.0`, `worker_reused = true`, `cache_hits = ["reranker"]`, `gpu_lock_wait_seconds = 0.0`).
- **Bottleneck mesuré :** exécution **CPU FP32** du cross-encoder sur **80 paires** (`rerank_batch_size=4`), sans la stratégie d'élagage de profondeur Phase 6 (`MAINTIDOC_CANDIDATE_RETRIEVAL`). La cible chaude Phase 6 (`< 10 s`) reste **non atteinte** sur le profil par défaut.

### Résultats vérifiés et statut live
- **Tests hors ligne (778 passed, 1 skipped, 0 failed) :**
  - P7-S1 + récupération + grounding + live workflow + corpus + i10_s5 + prompt + multimodal + calculs + MCP : **209 passed, 1 skipped** (84,28 s).
  - Sécurité (`tests/test_security_*.py`) : **298 passed, 1 warning attendu** (51,27 s).
  - Orchestration + assistant + sessions + A3 + recovery + ranking + CPU worker + router + RT08 + context packing : **271 passed** (27,30 s).
- **Build frontend (`npm --prefix frontend run build`) :** **OK** (943 ms).
- **Reproduction retrieval-only live :** bloquée deux fois (`task-97`, `task-123`) par `OpenBLAS error: Memory allocation still failed after 10 retries, giving up.` (`ENCODING_FAILED`) pendant l'exécution concurrente du processus externe `PID 82416` (`cv_module\tools\evaluate.py`, 18,97 Go commit privé, non tué).
- **Smoke live P7-S1 (3/3) — `real-20261219T224455478294Z` : PASS (3/3, `12,2 min`)** après correctif du livelock de polling dans [App.tsx](../../frontend/src/App.tsx) (détecté sur `real-20261219T223155910521Z`, conservé `FAILED` : `refreshSession` toutes les `15 s` recréait l'objet `session`, ce qui annulait `GET /api/v1/conversations/:id` en boucle avant affichage de `complete`).
  - **Cas 1 (`case1_login_new_conversation_text_turn`) : PASS** — `425,4 s` mur (`elapsed_seconds=377,14 s` froid : `query` load `93,22 s`, `rerank` load `30,30 s` + inférence `53,71 s` / 80 paires CPU FP32, `gen` `5,97 s`, `review` `2,07 s`, `model_calls=4`, `claims=3`, `evidence=5`, CSP exacte).
  - **Cas 2 (`case2_follow_up_turn`) : PASS** — `196,3 s` mur (< `300 s`, `elapsed_seconds=113,66 s` chaud : `query` `0,60 s`, `rerank` `43,36 s` / 80 paires CPU FP32, `gen` `5,64 s`, `review` `2,17 s`, `model_calls=5`). Récupération Option B déclenchée en réel : `retained_claim_indices=[0, 2]`, `answer_coverage='partial'`, `evidence=['S1', 'S5']` (aucune preuve orpheline).
  - **Cas 3 (`case3_reload_reread_csp`) : PASS** — `44,1 s`, relecture ré-autorisée des 2 tours `complete`, CSP strictement inchangée.
  - **Limite sémantique enregistrée (Cas 2) :** la mécanique Option B a fonctionné exactement comme spécifié, mais le critique 4B (`qwen3.5:4b-q8_0`) a gardé `S1` (p.63 `0.9490`) + le distracteur `S5` (p.93 `0.3313`) et rejeté `S2` (p.63 voisin, cause AAI).
  - **Logs serveur & disque :** `oidc_callback_step` uniquement, 0 erreur Python, 0 événement disque sur 20 min.
- **Statut global P7-S1 :** **VALIDÉ / CLÔTURÉ (`CHG-0345`, accord exact : « Close P7-S1 »)** — [closure-approval.json](../../data/phase7/s1/closure-approval.json). Toutes les limites enregistrées restent ouvertes (`S2` vs `S5` Cas 2, latence chaude `113,66 s` / `< 10 s` non atteint, `Documentary.load` ~6,5 s, masquage `ENCODING_FAILED` → `EXECUTION_FAILED`, état actif indéfini sur erreur transitoire permanente, Tauri 2 desktop différé, `D:` `Dirty` / `Full Repair Needed`, P5-S7 en pause `CHG-0341`, un seul compte fictif `TEST_ONLY`, `EXT-INT-010`/Telegram/voix/avatar non livrés). **P7-S2 non ouvert ; aucun staging/commit/push/merge.**
