# P6-S4 recovery and evaluation dossier

The [owner’s 14 December plan](MAINTiDOC-P6-S4-Recovery-Plan.md) now governs execution. [PLAN.md](../../PLAN.md#p6-s4--plan-de-reprise-actif-du-14-décembre-2026) tracks current task status. This dossier preserves the earlier plan and evidence.

**Status as of 13 December 2026 in Casablanca.** P6-S4 remains blocked for final live qualification. Work continues on `feat/i03-s1-independent-worker-managers`, based on `59bdaad`, with the existing local changes. The source of the evaluation targets is the official specification §10, pp. 7–8, verified against the SHA-256 in `AGENTS.md`. The proposed targets are at least 90% of citations supporting their claims and end-to-end p95 below 30 s for simple requests on the selected hardware. The under-10 s warm text objective comes from the owner’s recovery plan.

## Execution tracker

| Increment | Status | Verified work and remaining criterion |
|---|---|---|
| R01 Coexistence | BLOCKED | Standalone probe shares the seven existing experiments and verifies participating assets, cache state, CPU inference output, GPU residency and child cleanup. The archived workstation run passed 5 of 7 stages. The new session cannot read `D:\models`. Stable three-model inference and repetition remain unverified. |
| R02 Traceability | TESTING | Archived Series target traced through native retrieval, fusion, reranking and Qwen context. Added bounded candidate metadata, retrieval/rerank scores, selection exclusions and final citation tracking. The frozen application preflight could not reach its stores or weights. Run new traces for Series, Searchline, the missing-source and multilingual controls. |
| R03 Answer quality | BLOCKED | Both Series pages and the bounded bilingual comparison were checked against the original PDF. Retained the existing expanded bilingual depth-10 candidate. Preserved `ENCODING_FAILED` through the graph and kept the benchmark backend failure distinguishable in diagnostics. Independent evaluation and the causes of worker exit and backend failure remain open. |
| R04 Lifecycle | BLOCKED | Existing independent worker managers, manifest checks, serialized startup, optional Streamlit prewarm and idle expiry were retained. Historical warm traces show BGE and reranker cache hits with Qwen resident. Real current-revision startup, concurrent requests, idle expiry and worker recovery remain open. |
| R05 Application latency | TESTING | Verified historical request timing and distinguished rehearsal-specific identity subprocess time. Avoided eager extraction metadata reads when there is no usable column anchor. Preserved fresh authorization, source integrity and backend binding checks. Current before/after timing, production p95 and the warm objective remain open. |
| R06 Multimodal | TESTING | Streamlit and the authenticated backend share the attachment budget. Plain text uses zero attachments. Visual requests with an available attachment slot prefer verified visual hits on the selected source page. Local fixtures test this association. Real relevant, irrelevant and unreadable photos plus GPU transitions require the workstation. |
| R07 Final evaluation | BLOCKED | Frozen pilot inputs and source anchors were rechecked. The historical comparison, protocol, code hashes, commands and remaining acceptance criteria are recorded below. Final execution and human review remain open. |

## Confirmed causes and remaining uncertainty

### Documentary answer quality

- The first isolated run already had `p23-paragraph-458` in the verified index. It answered S3KAL2 on p. 35 and clarified on the icon question. In the later native comparison, the legacy depth-10 profile ranked the icon passage 23rd–24th after fusion, outside its reranker budget. The passage never reached Qwen. With indicator vocabulary expansion, the bilingual channel ranked it first and the combined pool ranked it 8th–9th in the paired depth-10 trials. The original reranker moved it to first place, it survived packing, and Qwen cited the Test Pass icon and its once-per-second flashing on p. 23. The reference was independently matched to the original PDF page. [First isolated run](../../data/phase6/s4/rt08-asset-recovery-20261213T190105925130Z.json) · [Native comparison](../../data/phase6/s4/rt08-asset-recovery-20261213T193105892805Z.json)
- Raw and normalized lexical channels missed the icon passage. The dense channel returned it at rank 10. Expansion alone left it outside the selected context at depth 0, and depth 5 never reranked it. The observed failure was upstream of generation. The matching original PDF quote rules out missing extraction for this case. Compatible BGE model hashes are checked against the frozen archive and the live path checks the model manifest and vector dimensions. No new live check established complete embedding parity for every active index.
- The historical resume report records `PUBLISHED_AND_AUTHORITY_VERIFIED` for the authorized Series manual. The remaining warm depth-10 negative trial failed at the rehearsal backend identity operation. The depth-20 warm text-series trial also failed through `read_reply` with `ENCODING_FAILED`. The failures are distinct. A fresh run is needed to determine the Docker or worker process cause and observe recovery. [Depth-10 failure](../../data/phase6/s4/rt08-asset-recovery-20261213T193105892805Z.comparison/depth-10-control-missing-series-reference-warm/diagnostics-control-missing-series-reference-text_only.json) · [Depth-20 failure](../../data/phase6/s4/rt08-asset-recovery-20261213T193105892805Z.comparison/depth-20-text-series-warm/diagnostics-text-series-text_only.json)

### Response latency and resource pressure

- With Qwen and BGE already loaded, the workstation’s sampled available commit fell to **1.36 GiB** while adding the reranker. The **2 GiB commit floor** stopped that stage and prevented the final three-model inference. This confirms the protection triggered. The samples do not establish what made total host commit spike or whether running the diagnostic without the rehearsal stack is sufficient. The physical floor remains 1 GiB. [Coexistence samples](../../data/phase6/s4/rt08-asset-recovery-20261213T193105892805Z.json)
- The archived warm depth-10 icon request took **26.23 s**. Exclusive operation timing attributes about 6.99 s to Ollama requests, 5.81 s to worker replies, 5.72 s to source integrity, 4.76 s to service binding and 1.33 s to rehearsal backend identity. The identity span runs inside application wall time when using the isolated benchmark adapter. Removing or subtracting it does not establish production latency. Cold model preparation dominated several requests that took roughly five minutes. [Warm request timing](../../data/phase6/s4/rt08-asset-recovery-20261213T193105892805Z.comparison/depth-10-control-series-icon-warm/control-series-icon-text_only.json)
- An earlier Searchline `MODEL_UNAVAILABLE` ended after 331.89 s. Ollama returned HTTP 500 at preload, and the runner log showed an allocation assertion before generation. The request had not reached its preload timeout. The archive does not identify the precise allocation responsible for that assertion. The current candidate prepares Qwen before loading the CPU models and verifies residency under the shared GPU lock. [Earlier failure and correlation](../../data/phase6/s4/rt08-runtime-failure-analysis-20261213T024008414463Z/summary.json)
- The first new standalone run stopped at `DRIVE_ACCESS_DENIED`. The live application preflight reported inaccessible weights and unreachable PostgreSQL, Qdrant and MinIO. Docker's command-line probe returned access denied for the Windows engine pipe. These results describe this session's access. The prior workstation run already verified those services. [Standalone preflight](../../data/phase6/s4/coexistence-isolated-20261213T214134920023Z.json) · [Live preflight](../../data/phase6/s4/rt08-application-20261213T214730837327Z/preflight.json)

## Measured before and after

The application rows compare the same three Series questions and the same cold/warm design on the archived workstation run. Answer correctness here is the frozen decision, fact-anchor and citation-page check. Quote checks were independently repeated against the actual PDF pages. The ranking row uses a separate archived retrieval comparison of 224 questions with one judged positive each. Neither cohort establishes current-revision or general system performance.

| Metric | Archived baseline | Archived candidate | Difference and scope |
|---|---:|---:|---|
| Positive trials with expected answer facts and cited page | 2/4 | 4/4 | +50 percentage points for Series, legacy depth 10 → bilingual depth 10. |
| Citation traceability and exact normalized quote in original PDF | 2/2 | 6/6 | Both 100% for emitted claims. System-wide citation support remains unqualified. |
| Recall@5 for one-judged-positive replay | 211/224 | 216/224 | +2.23 percentage points, archived native hybrid → candidate rerank. |
| Safe missing-source trials | 2/2 | 1/2 | One warm request failed before a safe answer could be established. |
| Median warm latency for completed requests | 23.35 s (n=2) | 26.23 s (n=2) | +2.88 s. Completed subsets differ. Neither meets the under-10 s objective. |
| Median cold latency for completed requests | 288.89 s (n=2) | 289.77 s (n=3) | +0.88 s. Completed subsets differ. |
| All failed acceptance checks | 2/6 | 1/6 | Two answer-quality failures in the baseline. One backend-stage failure in the candidate. |
| Execution failures | 0/6 | 1/6 | The baseline's two clarifications completed inference but failed the quality check. |
| p95, model reload count and peak memory | Unqualified | Unqualified | Archive gives individual request timings, cache hits and process samples. A representative matched current run is pending. |

Depth 10 is the incumbent candidate for the next live evaluation, with the original approved reranker. In a 36-question retrospective depth replay it reached Recall@5 on 28 questions, compared with 25 at depths 0 and 5 and 26 at depth 20. These figures characterize development evidence. The icon case was used during tuning and must be treated as a development control even though the source retains its historical `test` label. Keep independent cases disjoint by document or equipment family and freeze the application questions, expected decisions, source revisions, cold/warm conditions and sample size before collecting final results. [Machine-readable review](../../data/phase6/s4/recovery-master-archive-review-20261213T214834435280Z.json)

Historical retrieval counts provide an English and French cross-check. The Series family’s historical test split reached 62/64 → 63/64 on English and 3/7 → 5/7 on French at Recall@5. French Searchline validation reached 94/98 → 96/98. These are archived ranking outcomes with small French Series coverage. The final answer-generation holdout still needs to be chosen and executed. [Frozen archived ranks](../../data/phase6/s4/rt08-f66-reranking-20261213T012534068961Z/rankings.jsonl)

## Architecture and change inventory

```mermaid
flowchart TD
    A[Authorized PDF registration] --> B[Extraction and page provenance]
    B --> C[Source text and retrieval representation]
    C --> D[Text and visual embeddings]
    D --> E[Verified index generation]
    B --> F[Original source objects]
    E --> G[Authorized search]
    F --> G
```

```mermaid
flowchart TD
    Q[Question and optional photo] --> A[Current access and request limits]
    A --> T[Text encoding and lexical channels]
    A --> V[Visual encoding for visual requests]
    T --> F[Fusion and original reranker]
    F --> C[Pack original authorized passages]
    V --> C
    C --> G[Qwen generation and evidence review]
    G --> P[Verify citations and current access]
    P --> Z[Answer or safe non-answer]
```

```mermaid
flowchart TD
    A[Startup or request admission] --> B{Compatible runtime identity?}
    B -->|Yes| C[Reuse live worker and model state]
    B -->|No| D[Verify manifest and prepare worker]
    C --> E[CPU BGE and reranker]
    D --> E
    C --> F[GPU Qwen or visual stage]
    D --> F
    E --> H[Idle expiry or worker fault]
    F --> H
    H --> I[Release or recover under existing locks]
```

| Area | Implementation |
|---|---|
| Standalone coexistence | `Run-P6-S4-AssetRecovery.ps1`, `run_s4_asset_recovery.py`, `s4_asset_inventory.py`. Verify the pinned reranker, compatible BGE and Ollama manifest and blobs. Reuse resource monitoring and the shared GPU lock. Record CPU process IDs and cleanup. |
| Local diagnostic capture | `observability.py`, `retrieval.py`, `corpus.py`, `live_workflow.py`, `assistant_service.py`, `run_s4_pilot.py`. Capture verified candidate ranks and scores, original-passage provenance, exclusions and accepted citations. Capture is bounded and explicit. The trace stores excerpt hashes and lengths, with no raw excerpt or question in the trace. |
| Failure classification and timing | `orchestration.py`, `observability.py`, `run_s4_pilot.py`, `s4_series_rehearsal.py`. Preserve safe worker failure codes. Expose the exclusive rehearsal identity time. Report warm failure count and calculate the descriptive percentile from completed trials. |
| Text and photo behavior | `request_router.py`, `assistant_ui.py`, `security/documents.py`, `corpus.py`, `context.py`, `assistant_service.py`. Apply a text-only budget at both application entry points, avoid unnecessary geometry reads, and attach retrieved visuals only when their verified index and page match the selected documentary evidence. |
| Regression | `test_s4_asset_recovery.py`, `test_s4_final_recovery.py`, `test_orchestration.py`, `test_live_workflow.py`, `test_corpus.py`, `test_assistant.py`, `test_rt08_application.py`. Exercise standalone control flow, safe failure handling, trace minimization, visual source linkage, text-only UI behavior and paired benchmark routing. |

## Reproduction from the repository root

Use the Windows session with access to the approved weights and services. The coexistence command creates a uniquely named `coexistence-isolated-*.json` report and returns a nonzero exit code on a failed gate. Use the established services if healthy. `--start-stores` on the pilot checks the existing stack and starts it only if the required stores are unreachable and its preflight permits it.

```powershell
# Model identity, resource admission, coexistence and cleanup
.\scripts\phase6\Run-P6-S4-AssetRecovery.ps1 -CoexistenceOnly

# Start the existing interface on loopback with tracing disabled
$env:PYTHONPATH = 'src'
$env:MAINTIDOC_OBSERVABILITY_MODE = 'off'
$env:LANGSMITH_TRACING = 'false'
$env:LANGCHAIN_TRACING_V2 = 'false'
$env:MAINTIDOC_CANDIDATE_RETRIEVAL = '1'
.\.venv\Scripts\python.exe -m streamlit run .\streamlit_app.py --server.address 127.0.0.1

# After coexistence passes, run the paired text application fixture with diagnostics
$env:MAINTIDOC_CANDIDATE_RETRIEVAL = '1'
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --start-stores --application-repetitions 1 --application-case text-searchline --trace-candidates

# Isolated Series comparison, photo control and integrated FullSuite
.\scripts\phase6\Run-P6-S4-AssetRecovery.ps1 -SeriesBenchmark
.\scripts\phase6\Run-P6-S4-Pilot.cmd --live --multimodal-pair
.\scripts\phase6\Run-P6-S4-AssetRecovery.ps1 -FullSuite

# Reference regression. The historical live S4 contracts have a separate harness.
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -B -X utf8 -m pytest -q '@scripts/phase6/reference-regression-tests.txt'

# Evidence index
Get-ChildItem .\data\phase6\s4 | Sort-Object LastWriteTime -Descending | Select-Object -First 15 Name
```

## Acceptance checklist

| Criteria | Technical status |
|---|---|
| AC01–AC04 Assets, coexistence and persistent runtime | Approved asset identities and warm cache behavior have archived evidence. Live coexistence failed its resource gate and current-session verification is blocked. |
| AC05–AC10 Documentary quality, evidence and citation support | Known Series positive cases have verified original quotes. The warm failure and independent system-wide quality, abstention and citation coverage remain open. |
| AC11–AC13 Latency | The archived warm text-only development sample misses 10 s. Official p95 and cold reduction remain unqualified. |
| AC14–AC15 Multimodal and regression | Local diagnostic and application tests cover representative behavior. Current real photo, storage and workstation-dependent contracts require live access. |
| AC16–AC18 Security, resources and preservation | Fresh rights and file/backend verification stay in place. The archived safeguard worked and historical evidence remains available. Current live authorization and real runtime stress tests remain pending. |
| AC19–AC20 Documentation and technical review | Tracker and partial technical dossier are available. Final reproducible live review and owner acceptance remain pending. |

## Verification records

- The final local runs passed **1,010 tests** across disjoint suites, 647 reference and 363 supplemental. Both had zero failures, errors or skips. The reference run emitted one Qdrant client compatibility warning. The earlier 321 targeted tests overlap these suites. [Reference JUnit](../../data/phase6/s4/recovery-master-reference-20261213T215138808134Z/reference.xml) · [Supplemental JUnit](../../data/phase6/s4/recovery-master-supplement-20261213T215329730723Z/supplement.xml) · [Verification and file hashes](../../data/phase6/s4/recovery-master-verification-20261213T215514227479Z.json)
- The local launcher dependency check passed. The latest isolated preflight returned code 1 and produced zero model experiments due to `DRIVE_ACCESS_DENIED`. The authenticated workload and the paired photo benchmark remain unverified on this revision. [Latest isolated preflight](../../data/phase6/s4/coexistence-isolated-20261213T214950939837Z.json)
- An indiscriminate `pytest tests` run stopped while collecting the historical live S4 contract suite, which requires `MAINTIDOC_S4_OUTPUT` and its prepared isolated stores. The existing reference list and the supplemental local suite run separately. The seven historical live modules remain in their dedicated harness. [Collection record](../../data/phase6/s4/recovery-master-tests-20261213T214722282096Z/full.xml)
