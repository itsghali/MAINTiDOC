# MAINTiDOC P6-S4 recovery review

13 December 2026 · `feat/i03-s1-independent-worker-managers` · working tree based on `59bdaad`

## Executive summary

P6-S4 is **blocked before live validation**. The original problems are unreliable documentary answers and excessive latency. A local catalogue gap prevents two Series 3000 MkII cases from reaching their relevant source. The workstation reported a file-system warning on the external model volume. This session independently encountered an access denial at the drive root. The original reranker exception and its relationship to the volume anomaly still require a controlled run.

The runtime now computes the cold model manifest once under the existing Windows file locks. The expected inventory comes from the index, paths are checked against the configured model root, metadata signatures surround lock acquisition and verification, and the locally computed hashes must match the index. The launcher performs the storage and asset checks before it starts the expensive stages. Live gates and pilot outcomes now distinguish a completed request from an answer that meets the fixture checks.

## Confirmed findings

| Finding | Evidence and scope |
|---|---|
| Qwen preload failure | In the 331.89 s request Ollama returned HTTP 500 during preload. The archived log records a GGML allocation assertion. The subsequent Qwen-first trace shows successful GPU residence after 57.52 s. Windows commit exhaustion was never established. |
| Reranker loading failure | The 306.03 s Qwen-first run loaded Qwen and completed BGE encoding and retrieval. The reused CPU worker then returned `asset_load / OSError / ENCODING_FAILED` before the reranker could score. The exact loader operation and OS error fields were absent from that historical reply. |
| Historical model path disappearance | The owner run at 10:26 UTC recorded WinError 3 and errno 2 during asset preflight and ran zero experiments. The subsequent Windows inspection reported that D: had disappeared temporarily. |
| Storage-level anomaly | The owner reported the Toshiba USB 3.0 disk online, with an exFAT volume at `Warning / Full Repair Needed`. The outcome of a full file-system consistency check, disk condition, and the contribution of USB resets, connection, power management or physical degradation remain open. |
| Current session boundary | D: and the model root return WinError 5 and errno 13. Windows volume, reliability and System event-log probes are restricted. Docker's Linux-engine pipe and the three local stores are unreachable. The direct dedicated Ollama endpoint probe timed out. |
| Application coverage gap | Three local registrations have `INDEXED` state, Honeywell, Searchline and SAN-LAB. The verified Series 3000 MkII PDF is present in evaluation evidence and absent from that indexed registration set. This blocks `text-series` and `control-series-icon` in FullSuite. Local registration evidence does not establish the state of the live stores. |

[Historical Qwen failure](../../data/phase6/s4/rt08-live-diagnostics-20261213T021733650744Z.json) · [Historical reranker failure](../../data/phase6/s4/rt08-live-diagnostics-20261213T024407048333Z.json) · [Owner asset preflight](../../data/phase6/s4/rt08-asset-recovery-20261213T102606238220Z.json) · [Recovery preflight and ranking evidence](../../data/phase6/s4/rt08-asset-recovery-20261213T143213618080Z.json)

### Storage and recovery decision

The launcher records volume operational state, disk information and read/write errors when the USB bridge exposes counters, dirty-bit status where available, free space, and a bounded Windows event sample. An event that mentions the current disk number is a correlation hint because Windows can reuse device numbers. A warning, dirty bit, uncorrected media errors, or an inaccessible drive blocks weight hashing and model loads. With a healthy, accessible volume the launcher measures sequential and random reads, small-file access, SHA-256 throughput, and CPU and GPU startup. Windows caching stays enabled, so these measurements describe the observed cache state and are unsuitable for a raw uncached-throughput claim.

Backup readiness is **unverified**. The source/vendor weights can be identified by revisions and hashes. Preserve any unique datasets, annotations, experiment outputs, configuration and database or object-store exports that exist only on D: before choosing a repair. Confirm that sampled files or exports can be read back from a separate healthy physical device. If device-correlated uncorrected reads or resets persist, prioritize recovery of irreplaceable data. With recoverable backups and a stable device, a diagnostic consistency check can use plain `chkdsk D:` from an authorized Windows session. A repair would modify exFAT metadata, require downtime, and may affect damaged files. The decision between a repair and recovery to another device requires the Windows evidence, a confirmed backup and the owner's explicit approval. [Microsoft chkdsk documentation](https://learn.microsoft.com/windows-server/administration/windows-commands/chkdsk) · [Microsoft storage error guidance](https://learn.microsoft.com/en-us/troubleshoot/windows-server/backup-and-storage/troubleshoot-data-corruption-and-disk-errors)

Fast storage candidates for later measurement are C: for small frequently imported dependencies and an intact model volume for large weights. The launcher records the selected interpreter and library roots. Existing evidence assigns a substantial cost to startup and weight loading. It does not yet quantify the internal-SSD versus USB contribution or justify a migration, a pagefile change, or a change to antivirus settings.

## Architecture and verified scope

| Area | Previous behavior | Recovery behavior |
|---|---|---|
| Cold manifest | Compute full hashes, acquire Windows locks, then compute full hashes again. | Validate the known inventory, acquire the locks and compute the manifest once. On warm requests, check file signatures and the index's expected model identities. |
| Runtime preflight | Direct snapshot lookup could conflate a missing mounted drive with an absent file. | Report drive, model-root, configuration, size and checksum failures at their own boundaries. Check the storage state again after coexistence. |
| Assets | Record reranker identity and hash BGE weights. | Compare BGE and CLIP files against the archived active index manifest, cross-check BGE against the frozen S2 model, verify the reranker snapshot and pinned weights, multilingual CLIP cache files, docTR weight prefixes, and Qwen's pinned manifest and declared blobs. Verify the Ollama tag digest before loading. The new inventory's live result remains pending. |
| Live evidence | A completed application benchmark could be counted as ready despite missing corpus coverage or pending semantic checks. | Run the frozen oracle and grounded cold/warm gate. Compare per-document Qdrant channels on the same vector and authorized index. Exercise the same diagram question with and without the image. Gate the broad paired application comparison on source coverage and the multimodal check. Record semantic review as pending. |
| Offline indexing | Experimental SQLite cache and a historical five-query CPU/CUDA parity run. | Use the same isolated cache builder with a bounded deterministic sample and 12 fixture queries. Compare FP32 vectors and sampled dense ranks, measure public encode throughput, record batch sizes and cache replay, and try a separately timed component breakdown. Matches can resume from committed cache batches when the profile matches. |

The runtime keeps BGE-M3 and the original reranker on CPU FP32 for the approved text route, Qwen3.5 4B Q8 on Ollama GPU, and the established visual and ingestion CUDA paths. The original reranker revision is `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`. The experiment reuses the production runtime selection and worker protocol. The transactional SQLite corpus samples are separate from application indexes. The ordinary documentary request reads existing authorized indexes and verifies source integrity. Source inspection found no call to PDF extraction, corpus re-embedding or index construction on that path. [Runtime manifest](../../src/maintidoc/assistant/runtime_manifest.py) · [Previous system review](S4_SYSTEM_REVIEW.md)

## Offline pipeline, retrieval and answer evidence

- The existing audits cover ingestion validation, native extraction and OCR, headings and adjacent blocks, catalogue rows, page and image references, normalization, source integrity, and vector binding. The Honeywell audit recorded 1,769 text elements and 312 catalogue records. PDF integrity, source immutability and candidate parity passed for that fixture. The three-document atomic catalogue review materialized 10 source-checked corrections among 392 records in an experimental copy. Its wider semantic review remains pending. [Honeywell audit](../../data/phase6/s4/chunk-final-20261211T000252257204Z.json) · [Catalogue candidate](../../data/phase6/s4/i03-s3-rt08-f5-c23-b24-materialized-20261212T221406741987Z/summary.json)
- This run verified the archived mapping and recomputed ranking counts for 224 questions and 4,967 passages by matching ranked IDs to the verified positive IDs. Six misses remain outside top 20 and two rank sixth. All eight are free-form. Seven are French queries, including three over Honeywell evidence. Catalogue matching, multilingual queries and context expansion were examined in the archived experiments. A held-out corpus and the current native Qdrant comparison are required before promotion. [Recomputed results and miss IDs](../../data/phase6/s4/rt08-asset-recovery-20261213T143213618080Z.json)

| Retrospective retrieval | Baseline hybrid | Candidate top-ten reranking |
|---|---:|---:|
| Hit@5 across 224 queries | 211/224 · 94.20% | 216/224 · 96.43% |
| Hit@20 across 224 queries | 218/224 · 97.32% | 218/224 · 97.32% |
| Catalogue Hit@5 | 188/188 | 188/188 |
| Free-form Hit@5 | 23/36 | 28/36 |

- The runtime oracle fixture check passed against the authorized PDFs in this session. The archived live oracle passed 8/8 automated checks on seven source-backed cases and an abstention case. The earlier review found three positive English answers in English and a negative English case that clarified in French. The new live oracle is pending. The active generation and verification remain the V1 pair. The archived V2 controls are exploratory and leave the graph and visual compatibility qualification open. [Current fixture verification](../../data/phase6/s4/rt08-f8-oracle-20261213T142725863076Z/summary.json) · [Historical oracle](../../data/phase6/s4/rt08-f8-oracle-20261213T001053559631Z/summary.json)
- The December 8 pilot produced one correct and complete answer across three text cases on its revision. Three verbatim excerpts were reviewed and two supported a relevant claim. The historical Honeywell image/text pair clarified in both modes. The current fixtures cover Searchline 18–32 V (pages 24 or 66), Honeywell lens 54005 (page 18), Series 3000 MkII S3KAL2 (page 35), the Honeywell diagram marking 7600 (page 19) and an invented reference. Fixture verification establishes the target evidence. The cold/warm pair verifies Searchline against the original PDF plus model reuse. The multimodal pair checks image-based evidence separately from the response in the absence of the image. [Historical pilot](../../data/phase6/s4/pilot-20261208T141924990758Z/review.json) · [Evaluation protocol](S4_EVALUATION.md)

## Performance and resources

| Measurement | Observed value | Scope |
|---|---:|---|
| Failed application request | 306.03 s | Historical Qwen-first run |
| Cold manifest | 37.38 s | Historical duplicated verification path |
| CPU worker startup | 105.50 s | Historical startup inside first CPU reply |
| BGE load / BGE inference | 81.87 s / 2.72 s | Same historical run |
| Qwen preload / full GPU residency | 57.52 s / 4,963,811,982 bytes | Same historical run |
| CPU/CUDA warm medians | 59.15 ms / 21.03 ms | Archived five-query encoding comparison, not indexing throughput |
| Worker-only cold / warm | 36.77 s / 2.48 s | Historical CUDA quick benchmark, not end-to-end |
| Available RAM / commit headroom | 21.55 GiB / 36.19 GiB | Owner's later preflight, before zero executed experiments |

Current end-to-end cold/warm latency, percentile estimates, disk throughput during model loading, indexing throughput and stable coexistence remain unmeasured. The launcher records startup separately from responses and tracks the warm under-10-second proposal. A pagefile decision needs commit evidence during the failure. The official specification §10 p. 8 proposes p95 under 30 seconds on simple queries and at least 90% of citations supporting their associated claims. Proposed sprint targets add 90% answer correctness, 100% citation traceability, and zero observed unauthorized retrieval and unsupported instructions. Thresholds need their own evaluated sample and denominators. [Five-query parity](../../data/phase6/s4/i03-s3-parity-20261212T211213000703Z/summary.json) · [Worker-only pair](../../data/phase6/s4/increment-01-quick-20261210T154448447383Z/review.json)

## Security and acceptance

The new live retrieval check calls the existing scoped adapters with test identities and checks refusal before the unauthorized principal can retrieve. The full HTTP/Keycloak, revocation, MCP approval, user isolation, and manual UI checks require the workstation services and their test fixtures. Prior P5-S4 evidence records 19 real web/Keycloak/MCP controls. The December 10 P6-S4 HTTP/MCP replay passed 18 controls under a fictional issuer, and a separate stdio demo used a fictional ticket. This run does not extend those counts to the current revision. [P5-S4 review](../phase5/S4_README.md) · [P6-S4 HTTP/MCP evidence](../../data/phase6/s4/http-mcp/real-20261210T090907729009Z/summary.json)

| Local test run | Result |
|---|---|
| 31-file reference suite | 645 passed, zero failures, errors or skips. One Qdrant compatibility warning during the local security checks. [Reference JUnit](../../data/phase6/s4/p6-s4-final-recovery-tests-20261213T142723315871Z/reference.xml) |
| Targeted runtime, retrieval, generation, security and pipeline checks | 594 passed, zero failures, errors or skips. One Qdrant compatibility warning. [Targeted JUnit](../../data/phase6/s4/p6-s4-final-recovery-local-20261213T143108206125Z/targeted.xml) |
| Final pilot, storage, cache and manifest rerun | 42 passed, including alternate Searchline citation page 24 and empty quote rejection. [Pilot and manifest JUnit](../../data/phase6/s4/p6-s4-final-recovery-local-20261213T143108206125Z/pilot-and-manifest.xml) |
| Attempted service-dependent checks | One collection attempt lacked `MAINTIDOC_S4_OUTPUT`. A broader attempt then had 22 setup errors from the unavailable dedicated Docker services and two failures from the missing live fixture variable. The local-only rerun omitted those four integration modules. Their real results remain open. |

The local passing suites overlap. They do not provide the live integration or hardware measurements.

| Package | Status | Evidence or remaining dependency |
|---|---|---|
| A · Storage | **BLOCKED** | Owner's exFAT warning and current session access denial. Reliability, event correlation and backup verification pending. |
| B · Model assets | **IMPLEMENTED — LIVE VALIDATION PENDING** | Verified historical identities and implemented model preflight. Work cannot read the assets. The historic reranker error is still open. |
| C · Coexistence | **BLOCKED** | Seven-step launcher available. Zero new real steps ran. |
| D · Offline pipeline | **IMPLEMENTED — LIVE VALIDATION PENDING** | Historical structure audits and replay reviewed. Bounded CPU/CUDA cache, throughput and rank comparison pending. |
| E · Retrieval | **IMPLEMENTED — LIVE VALIDATION PENDING** | Retrospective ranking verified. Current Qdrant comparison and Series 3000 source coverage pending. |
| F · Generation | **BLOCKED** | Frozen fixtures and historical oracle reviewed. Current oracle, graph responses, semantic correctness and citation judging pending. |
| G · Latency | **IMPLEMENTED — LIVE VALIDATION PENDING** | Single locked manifest pass covered locally. Current cold/warm timings, five-minute eviction and real worker recovery pending. |
| H · Multimodal | **IMPLEMENTED — LIVE VALIDATION PENDING** | Matched-mode pilot available. Real image retrieval, citation and CUDA handoff pending. |
| I · Security and integration | **BLOCKED** | Local regression and historical evidence available. Current live service, Keycloak, isolation, revocation and MCP checks pending. |
| J · Final validation | **BLOCKED** | Live benchmark, representative episode set and manual interface final validation remain open. |

The replay meets the proposed retrieval thresholds on its frozen set only. Answer correctness, citation traceability, unsupported instructions, unauthorized retrieval, warm response time, no unnecessary model reloads, live source reprocessing, model coexistence, worker recovery and multimodal acceptance have no current live verdict. Phase 7 remains at its separate owner scoping and approval gate.

## Reproduction and rollback

From the repository root in Windows PowerShell 5.1, run:

```powershell
.\scripts\phase6\Run-P6-S4-AssetRecovery.ps1 -FullSuite
```

The launcher writes `data/phase6/s4/rt08-asset-recovery-*.json` and links the pilot evidence. If storage is unhealthy, it stops before reading large model weights. If storage is healthy, the stateful coexistence sequence runs together so residency and process memory are comparable. Completed batches of the bounded offline comparison can resume from the same isolated SQLite caches. Series 3000 needs a deliberate source-registration and ACL decision before FullSuite can include it. Review the report before authorizing a repair or accepting P6-S4.

Change scope in this increment: `src/maintidoc/assistant/runtime_manifest.py`, the recovery and pilot launchers, `rt08_index_cache.py`, the helper files `Get-P6S4Storage.ps1` and `s4_{storage,asset_inventory,recovery_evidence,index_comparison,live_checks}.py`, tests and engineering records. To roll back the runtime optimization, restore the pre-increment two-pass cold manifest sequence in `runtime_manifest.py` and keep the file locks, warm signature checks and model comparison. The independent diagnostic scripts can be omitted from operator runs without changing the application. Earlier artefacts are retained for comparison.

## Workstation storage gate — 13 December 2026, 14:35 UTC

The PowerShell owner run could access both D: and D:\models. Windows reported the Toshiba USB disk online, with the exFAT volume flagged `Warning / Full Repair Needed` and the dirty bit set. The launcher returned `FILESYSTEM_DIRTY` before weight verification and ran zero coexistence experiments. The System log sample includes a Disk event 51 at 03:26 UTC mentioning the current disk number. That association does not establish which operation or device condition caused the earlier reranker failure. The direct event lookup and reliability counters were unavailable from their respective sessions. Backup readiness remains unverified. Docker and the three local stores were also unreachable at the initial probe. Prioritize confirming a recoverable copy of unique D: data on a separate physical device before choosing a repair. [Workstation recovery report](../../data/phase6/s4/rt08-asset-recovery-20261213T143547590719Z.json)

## Préparation des décisions de dépendance

La [procédure P6-S4](S4_DEPENDENCY_RESOLUTION.md) décrit les vérifications non destructives, la décision de sauvegarde, la proposition d'autorisation Series 3000 MkII et le contrôle des dépendances avant FullSuite.

## État de reprise Series 3000 MkII

DEC02 est approuvé pour le groupe existant `local_owner_demo`. La répétition d'inscription est vérifiée. L'ingestion isolée, les trois contrôles du graphe, la publication limitée au Series 3000 et son retrait ciblé en cas d'échec sont implémentés. La validation réelle reste en attente. Le propriétaire indique que D: fonctionne. La session Work ne peut toujours pas accéder à D: ni au moteur Docker local. Aucune nouvelle conclusion sur l'état physique ou le dirty bit n'en découle. [Lanceur et procédure](S4_DEPENDENCY_RESOLUTION.md#resume-after-a-fresh-storage-check)

| Critères | État courant |
|---|---|
| Autorisation explicite de la source | PASS pour DEC02 et l'inscription témoin. ACL réelle en attente. |
| Préservation des index et documents antérieurs | PASS pour la répétition d'inscription. Publication et vérification réelle en attente. |
| Régression logicielle | Voir les JUnit du dossier de reprise. La régression après l'exécution réelle reste à exécuter. |
| p95 simple < 30 s et texte chaud < 10 s | BLOCKED. Temps réels à requalifier après le rétablissement du parcours. |
| Hit@5 ≥ 90 % et Hit@20 ≥ 95 % | INSUFFICIENT EVIDENCE pour l'application réelle. Le replay reste historique. |
| Réponses correctes ≥ 90 %, citations traçables à 100 %, citations qui soutiennent la proposition ≥ 90 % | BLOCKED. Évaluation représentative et relecture des affirmations requises. |
| Aucune instruction non soutenue, fuite ou action sensible sans accord | BLOCKED. Cas négatifs et contrôle réel HTTP, Keycloak et MCP requis. |
| Aucun rechargement ou parcours d'ingestion inutile, coexistence, reprise des workers et multimodalité | BLOCKED. Contrôles et mesures sur le poste requis. |

P6-S4 reste ouvert. Les deux objectifs initiaux restent à qualifier. La Phase 7 est soumise à sa décision séparée.

### État après le premier pilote vivant Series 3000

Le rapport du poste valide l'index isolé, les volumes et le refus de l'autre groupe. La réponse S3KAL2 passe avec une citation page 35. Le pictogramme retourne `clarify`, ce qui bloque la publication. Le temps mural des deux exécutions est de 114,844 s et 21,170 s. Les questions diffèrent et ne forment pas une paire de latence à configuration comparable. La ventilation du deuxième appel attribue 11,486 s exclusives aux autorisations et à l'intégrité. [Revue des causes et du correctif](S4_SYSTEM_REVIEW.md#series-3000-qualité-et-latence-après-le-passage-isolé)

| Critère | Verdict | Portée |
|---|---|---|
| Réutilisation d'index et autorisation isolée | PASS historique | 826 points texte et 119 visuels, DEC02, refus de l'autre groupe. |
| S3KAL2 p. 35 | PASS historique | Cette réponse et sa citation sur le pilote isolé. |
| Pictogramme p. 23 | FAIL historique | Décision de Qwen `clarify`, vérificateur de citations non appelé. |
| Référence fictive et nouveaux essais | BLOCKED | Le premier pilote a arrêté avant le cas fictif. Le moteur Docker et D: sont inaccessibles depuis Work. |
| p95 simple, latence à chaud, exactitude et soutien des citations | INSUFFICIENT EVIDENCE | Le rejeu de rang et le pilote initial ne qualifient aucun seuil représentatif. |
| Publication, coexistence, FullSuite, multimodal et sécurité réelle | BLOCKED | Les étapes restent conditionnées à un pilote Series 3000 réussi et à l'exécution sur le poste. |

La commande combinée contient un comparateur à 10 candidats avec l'ancien vocabulaire et le pilote 0/5/10/20. Elle poursuit la publication et le FullSuite lorsque les trois cas de répétition passent. Aucun changement de modèle, de poids ou de droits n'est intervenu dans cette session. Les contrôles Keycloak/MCP et l'évaluation représentative restent requis pour le Human Validation Gate.
