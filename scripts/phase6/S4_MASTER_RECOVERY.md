# P6-S4 recovery and evaluation dossier

The [current recovery record](#current-p6-s4-recovery) tracks work authorized on 15 December. The earlier plan and evidence below are historical.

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

## Current P6-S4 recovery

**In progress · I08B–I09A.** Branch `feat/p6-s4-generic-low-latency`, base `472042ffab5eebd6508ee6e1e167df6ab73f6353`. CHG-0310 and the preceding uncommitted work were present at intake. The evidence below is local. Human acceptance, merge and Phase 7 remain gated.

- Rechecked the official PDF hash. §10 pp. 7–8 classifies citation support ≥90% and simple p95 <30 s as targets. The owner’s warm <10 s objective and the new independent semantic thresholds are P6-S4 engineering targets. The previously inspected 12 cases are development evidence.
- I08 reference `data/phase6/s4/i08-combined-batch4-20261215-134146`. 11/12 requests completed, 4/12 fully correct, 2/12 partial, 0/2 visual answers correct. Recall@5 100% on measured eligible cases. All-request p50 9.92 s and p95 14.00 s include the failure. The 11 completed requests with observed reuse show p95 10.82 s. Readiness 293.43 s. Peak sampled RAM 28.93 GiB and VRAM 7,216 MiB.
- I08B hypothesis. Compare the rejected candidate with the actual sources and reviewer output to distinguish malformed citations, missing synthesis, false rejection and legitimate uncertainty. The first attempted folder contained a diff and revision manifest only. `scripts/phase6/run_p6s4_qualification.py` now adds the Phase 6 module directory for embedded invocation and supports selective capture gated to the exact frozen synthetic manifest. It records packed source text, attachment count and mapping, candidate, validation and review events. It omits image bytes and never enables production tracing. The new run is `data/phase6/s4/i08b-targeted-20261215T141423828Z`.
- Qualification PostgreSQL, MinIO, Qdrant and dedicated Ollama were listening. The governed runtime checks storage identity and source hashes before requests. Verified local Qwen Q8 tag digest matches I08. The runner uses pinned workers from `data/phase1/s1/environment.json`, with `.venv` for orchestration.
- Historical Windows regression `data/phase6/s4/delivery-final-candidate-20261215/local-regression.xml` records 1,125 passed and one WinError 5 in concurrent near-expiry refresh. Both implicated near-expiry and expired-token tests passed on rerun. A stress check of 480 native lock acquisitions showed zero access errors here. The failure is intermittent or environment dependent.
- Historical legacy-live XML records 22 setup errors before ingestion. A fresh dedicated Compose command reproduced `all predefined address pools have been fully subnetted`. `MAINTIDOC_S4_SUBNET_POOL` now allows an explicitly selected unused private `/24`, divided into separate `/28` networks per instance. `10.210.61.0/24` was selected on this host after checking Docker subnets and Windows routes. The new instance 0 started all three pinned stores and reached Compose readiness, then was stopped with its volumes preserved. The full live legacy regression still needs execution.

### Diagnostic results and candidate

| Case or lane | First observed problem and evidence |
|---|---|
| Full CPU-first startup | Qwen Ollama preload HTTP 500 after 70.69 s, after CPU workers loaded. No request executed. Total failed preload 222.69 s. Peak host use approached 31.34 GB in the last samples. [Startup trace](../../data/phase6/s4/i08b-targeted-20261215T141423828Z/startup.json) |
| H01 and H02 | H01 passed exact citation checks and cited the actual register reference, but the reviewer returned `supported=false`. The entity name appeared in another authorized passage on the same page. H02’s two supported statements passed. [H01](../../data/phase6/s4/i08b-qwen-first-20261215T141855292Z/H01.json) · [H02](../../data/phase6/s4/i08b-qwen-first-20261215T141855292Z/H02.json) |
| H03 and H04 | H03’s packed context contained both premises. It first clarified and then abstained. A mixed-revision lazy import changed the helper signature during this diagnostic and caused `TypeError` after reconsideration. H04 cited both actually documented alternatives, omitted the diagnostic context request, and received `supported=false`. Its 115.27 s includes 103.93 s reloading Qwen after H03’s failure. [H03](../../data/phase6/s4/i08b-qwen-first-20261215T141855292Z/H03.json) · [H04](../../data/phase6/s4/i08b-qwen-first-20261215T141855292Z/H04.json) |
| H07 | Both values passed semantic review, but the comparison and difference were missing. [H07](../../data/phase6/s4/i08b-qwen-first-20261215T141855292Z/H07.json) |
| H09 and H10 | H09 failed during CPU CLIP-text weight deserialization with Windows 1455, before the CHG-0310 span. H10 received one associated image, but Ollama returned empty content before any review. H10 took 424.67 s, with 314.76 s in worker replies and 101.97 s in Qwen preload. The diagnostic process exited `0xC00000FD` after H10, before H12. Exact native stack failure cause remains open. [H09](../../data/phase6/s4/i08b-qwen-first-20261215T141855292Z/H09.json) · [H10](../../data/phase6/s4/i08b-qwen-first-20261215T141855292Z/H10.json) |

- Grounding candidate. Preserve exact quotations and current authorization. Compact document/version aliases help the reviewer connect explicit same-section evidence and table headers. Evaluate support separately from coverage. Allow cited, reviewed alternatives in a bounded clarification. Permit verified partial answers with a visible coverage note. Keep safety and unresolved conflict gates. Permit one visual format retry with the exact same image bindings.
- Calculations candidate. `src/maintidoc/assistant/calculations.py` supports a two-operand comparison, difference, sum, ratio and percent change. Each numeric literal and unit must appear in a verified assertion and its exact authorized quotation. Incompatible units are refused. The reviewer checks operand meaning, direction and relevance. The UI displays the deterministic result with both citations.
- Startup candidate. The reactive Streamlit path now demands full CPU preload before enabling submit. Qwen admission overlaps only with read-only model manifest checks. CPU allocations wait for both. Qualification automatically starts existing Compose containers when a port is closed. CLIP load retries once after evicting the optional reranker on a confirmed memory allocation failure. Release/retry does not replay the user request. Current code adds no model, weights or dependency.
- Verification. 163 targeted tests passed on the initial candidate. The first broad local suite completed 1,215 tests with 1,213 passed and two failures. A result projection assumed `decision` was present on an empty legacy fixture. That compatibility defect was fixed. Native PDF subprocess extraction failed under the concurrent live run, then passed on targeted rerun. The 60-test rerun covers both earlier failures and the historical near-expiry refresh case. [Broad JUnit](../../data/phase6/s4/i08c-regression-20261215T143038056Z/local-regression.xml) · [Targeted JUnit](../../data/phase6/s4/i08c-targeted-20261215T143419560Z/tests.xml) · [HTTP and STDIO MCP](../../data/phase6/s4/i08c-mcp-20261215T142952488Z)
- Fresh holdout. Five unseen synthetic documents and 40 bilingual, predeclared cases were frozen against the I08C candidate revision digest. They cover ten diagram questions, a raster-only bulletin, true ambiguity, cross-document evidence, arithmetic, conflict and missing evidence. The shared authoring process and correlated questions limit independence across cases. No results from this set entered candidate tuning. [Frozen holdout](../../data/phase6/s4/qualification-independent-20261215T143829751Z/manifest-validated.json)

Rollback scope. Preserve the dirty intake diff in the I08B `application.diff` and existing untracked evidence. To revert startup behavior, remove the full-preload selection from the reactive UI and use the earlier sequential preload path. The legacy IPAM override is opt-in. Candidate grounding and arithmetic are scoped to the generic documentary route. Preserve historical source and index hashes.

### I08C disposition and I08D experiment

- The [I08C development run](../../data/phase6/s4/i08c-candidate-20261215T143419560Z) completed 12/12. Manual review gives four fully correct, two partial and six incorrect. Both visual candidates were correct and had the expected image attached to both model calls, but both were rejected by semantic verification. H07 showed a correct seven-point calculation with both sources, without naming the higher mode explicitly. H09 reached semantic review, so the earlier visual reauthorization defect cannot yet be considered live-tested. [Scored metrics](../../data/phase6/s4/i08c-candidate-20261215T143419560Z/metrics.json) · [Bound semantic review](../../data/phase6/s4/i08c-candidate-20261215T143419560Z/semantic-review.tsv)
- The 12 requests gave p50 8.08 s, p90 12.23 s and p95/max 13.80 s. Eight were under 10 s. Observed retrieval R@5 was 100% on 11 eligible cases. Peak sampled request RAM was 26.56 GiB and VRAM was 6,956 MiB. Only six citations were emitted, all supported on manual review. Coverage remains insufficient despite the six supported citations.
- Readiness took 559.83 s on the measured run, versus 293.43 s for I08. Qwen consumed 134.32 s on the initial load. The BGE/CLIP worker reply consumed 274.62 s, followed by 33.91 s for reranking. Qwen expired during CPU warm-up and loaded again for 105.41 s. D: is a healthy external USB disk. Windows sampled a busy disk queue during model reads. The test does not establish an invariant storage rate. I08D extends Qwen’s lifetime only during startup and then restores the five-minute idle timer. Check that this removes the duplicate load while still verifying full model readiness.
- [Prompt replay](../../data/phase6/s4/i08d-prompt-replay-20261215T144703505Z). A shorter reviewer supported H01, H02, H04 and both correct visual candidates. H12 remained falsely rejected. Each of the two unsupported controls contained a negative reviewer verdict, but the false verdict was assigned to the wrong claim. Keep the whole-candidate rejection rule. The claims-first reconsideration correctly extracted both H03 premises, but returned an empty abstention marker. I08D recovers only that inconsistent wire format into a candidate subject to the full independent reviewer. It preserves explicit abstention and conflict decisions.
- Security regression passed 186 tests, with one Qdrant compatibility warning. The real Streamlit launcher returned HTTP 200 on its process health route. Runtime startup and submit-to-render are separate checks. [Security JUnit](../../data/phase6/s4/i08c-security-20261215T144305633Z/security.xml) · [Entrypoint health](../../data/phase6/s4/i09a-production-entrypoint-20261215T144150963Z/health.json)

### I08D development result

- The [frozen development run](../../data/phase6/s4/i08d-candidate-20261215T145013935Z) completed 11/12, with eight fully correct, two partial, one incorrect and one execution failure. H01, H07 and both visual cases improved over I08C. Both displayed visual answers passed live source reauthorization, covering the CHG-0310 span. H04 preserved the two alternatives but omitted the specific follow-up. H12 still gave a false conflict. All 11 displayed citations were supported in this limited sample. [Bound review and metrics](../../data/phase6/s4/i08d-candidate-20261215T145013935Z/metrics.json)
- Full readiness took 148.07 s. Model processes were cold with filesystem caches warm from prior runs. The trace shows one 3.94 s Qwen load and a 0.02 s idle timer refresh. The ten requests with observed model reuse gave p50 8.68 s, p90 12.84 s, p95/max 14.18 s and six responses under 10 s. The all-request p95/max was 78.25 s, including a Qwen reload after the H03 error. Peak request RAM 26.44 GiB, VRAM 6,957 MiB. No observed worker model cache misses during requests.
- H03 exposed a missing `deepcopy` import in the retry path. The new service-level test reproduced the `NameError` under an actual request budget. The repair builds the claims-first schema without mutating the original. The targeted suite passed 119 tests after repair. The generic reviewer also groups the current document packets contiguously and distinguishes a request for a specific case from a request to list possibilities. No change to exact quotations, image binding or authorization checks.

### Repaired candidate and remaining gates

- The [six-case corrected live run](../../data/phase6/s4/i08d-corrected-20261215T145817829Z) completed 6/6 on the repaired revision. H03 generated both relevant premises on its bounded retry, then one claim was rejected by the reviewer. H04 provided the two documented alternatives without the required follow-up. H12 was still falsely rejected. H07 and both visual questions were fully correct. The first request was cold at 212.10 s. H09 also loaded the visual encoder, so its 22.32 s cannot be classified as fully warm.
- The earlier local regression passed 1,218 of 1,219 tests. Its one failure was the reproduced retry bug on the pre-fix code. It also passed the native PDF subprocess test that previously failed under concurrent runtime load. The fixed revision passed all **1,219 tests**, with one expected Qdrant compatibility warning. [Pre-fix JUnit](../../data/phase6/s4/i08d-regression-20261215T145540285Z/local-regression.xml) · [Corrected JUnit](../../data/phase6/s4/i08d-final-regression-20261215T150324392Z/local-regression.xml)
- The corrected runtime files match all 113 inputs in the [revision manifest](../../data/phase6/s4/i08d-corrected-20261215T145817829Z/revision.json), SHA-256 `69d4604e88d5b11b43f457a4e1dbe84a68862b4e9eefbae73207274b228e154a`. The five fresh synthetic PDFs were indexed in 284.64 s in the qualification stores with a separate ACL group. The [read-only audit](../../data/phase6/s4/qualification-independent-20261215T143829751Z/index-audit.json) verified both raster OCR anchors against extracted and indexed text. Stock authority refused both original PDF and index access to a different group. The fresh cases had not been executed during the repair.

### Production and independent qualification

- `scripts/phase6/Start-P6S4Reactive.ps1 -GenericPreview -Port 8502` started the actual local Streamlit entrypoint. On opening it in the browser, the app reused and started the three existing production containers. It exposed the question form after model readiness in 140.3 s with warmed filesystem caches. Two verified Searchline answers rendered in 27.22 s and 12.97 s by browser observation. Page 24 of the cited original PDF visibly rendered. Both requests exceeded 10 s. This verifies the local-owner Streamlit path. The authenticated FastAPI/Keycloak documentary readiness path remains separate. [Browser verification](../../data/phase6/s4/i09a-production-entrypoint-20261215T144150963Z/browser-verification.json)
- The [40-case independent run](../../data/phase6/s4/i09b-independent-20261215T151253768Z) is in progress using the candidate and five-document [evaluation binding](../../data/phase6/s4/qualification-independent-20261215T143829751Z/evaluation-binding.json). The contaminated 12-case development set is separate. The legacy cold restore and ingestion tests are queued after the independent run to avoid GPU overlap.

Next action. Assess independent semantics against the source-checked manifest, report per-category and warm latency results, then read the isolated legacy suite results. Human acceptance remains gated.


### I10-S2 candidate - CHG-0314 - 2026-12-15 15:56 UTC

- Applied source-checked OCR packet, documentary image ordering and narrow bilingual intent-routing corrections. Retained unchanged authorization, citation validation, model weights and storage.
- The I09B artifacts are preserved. F10/F12 contain correct deterministic calculation payloads. F26/F27 prove Ollama failure and subsequent reload, not the exact runner crash cause.
- Next: targeted regression, focused development replay with existing synthetic documents, then remaining semantic and runtime work. Human acceptance remains gated.


### CHG-0315 — P6-S4 I10-S3 candidate — 20261215T165247961811Z

- Generic documentary generation/review prompt candidate: clarify request intent, require explicit requested attributes, and separate text/image premises. Canonical citation, authorization, safety, calculation and model budget contracts unchanged. I10-S2 224 targeted tests and 15-case development evidence retained. I10-S3 local Windows regression and live validation pending; no human acceptance or merge. Synthetic diagnostic capture restricted to the hash-bound development harness, not production.


### CHG-0316 - P6-S4 I10-S3 rejected; restore I10-S2 reference - 20261215T171620386785Z

- I10-S3: 123 software tests passed, 20/20 development requests completed; semantic regressions and higher paired warm median observed. F10 lost calculation; F19/F22 failed generation validation; F39 supported claim discarded with unsupported extra claim. F24/F28 improvements preserved as evidence, not promoted. Restore exact I10-S2 assistant service and archive S3-only source/tests outside active tree. No models, indexes, PDFs, authorization or historical benchmark evidence changed. No inference or new regression executed by this restoration. P6-S4 remains open; no acceptance or merge.
- Evidence: review archive SHA-256 `4a9a65572cf8854c29637d6632b69a826209eee13c6dd13c8a9564b64c841270`; rejected source backup `data/phase6/s4/i10-s3-rejected-20261215T171620386785Z/candidate-source-backup.zip`.


### CHG-0317 - P6-S4 I10-S3B candidate wire contract

- Derived candidate: distinct text and attached-document-image claim alternatives; numeric quantity syntax in calculation wire schema. Short text fragments unable to supply a 12-character quotation are not offered as standalone text citations in the mixed schema. Canonical grounding, authorization, review and prompts unchanged. No model/index/data changes. Development replay excludes four previously malformed responses and admits the recorded cross-modal and arithmetic controls; provider constrained-decoding compatibility and live quality are pending. P6-S4 stays open.
- Reference backup: `data/phase6/s4/i10-s3b-build-20261215T175624190039Z/reference-backup.zip`.


### CHG-0318 - P6-S4 I10-S4 consolidated delivery candidate

- Generic bounded same-page table-row/column guards, source-scoped independent review, explicit requested-facet hints, verified partial disclosure and a budgeted independently re-reviewed text-only subset. Cross-modal generation keeps separate textual and visual claims and existing byte-bound citations. Compact reviewer wire elides mechanically known fields; derived image encodings are request-local only. No NLI integration, weights, indexes, source documents, dependencies, ACL, or model budget changes. Local source reconstruction passed 90 selected software tests; one context policy test needs psycopg. Windows adapter/security regression, live quality, latency and independent qualification remain pending. Historical evidence retained; no acceptance, merge or Phase 7 authorization.
- Reference backup: `data/phase6/s4/i10-s4-build-20261215T185721795294Z/reference-backup.zip`.


### CHG-0319 - P6-S4 I10-S4 candidate rejected; restore exact I10-S3B

- CHG-0318 software regression: 1290 passed; development: 40/40 complete, median 13.69 s, p95 20.97 s. Paired 15-case median 16.39 s vs 11.01 s, F22 regression and F27 improvement. No independent qualification or delivery acceptance.
- Review showed unchanged average Ollama request time on 14 paired substantive requests; largest latency increases in adapter construction, CPU worker replies and manifest checks. Causality remains unresolved; do not infer prompt or recovery calls caused the slowdown.
- Live review SHA-256: `e09fcb7c1ea0159d40f2a2ea0ff5d186ac7c0b4d68457a4d8250ba7e16c73681`.
- Candidate archive: `data/phase6/s4/i10-s4-rejected-20261215T192920830235Z/candidate-source-backup.zip`, SHA-256 `e09bc4480d0a5a5b2bb514d643548d91c62d2f42a245f05e01b2ac84c2c50b09`.
- Restored exact reviewed reference source and test bytes; all historical logs, data, indexes, weights and evidence preserved. No inference, Git writes, merge, closure or P7 authorization. Prior reference regression preserved; not a new test run.

### I10-S5 — CHG-0320

**DERIVED / MANDATORY** from documentary verification, uncertainty and access control in PDF §4.2 and §8–9, p. 4–6. **PROPOSED / BENCHMARK_HYPOTHESIS** for lifecycle and semantic changes. The owner targets ≥90% correct, warm p95 <10 s, zero runtime failures and no unsupported publication in negative controls.

The [trace comparison](../../data/phase6/s4/i10-s5-diagnosis.json) reconstructs the 15 shared cases. Median 11.01 → 16.39 s. Both ran 28 Ollama calls, with mean duration 2.98 → 2.99 s. Service constructions 1,005 → 1,000, mean duration 0.64 → 38.95 ms. Manifest checks 168 → 168, mean duration 4.68 → 108.79 ms. CPU worker replies averaged 0.554 → 1.247 s, while inference averaged 0.524 → 0.729 s. No model load was recorded in those paired requests. Request decode and pipe time stayed below 1 ms per call on average. This demonstrates slower execution of the same operations. The host-level cause of the difference remains unproven.

The [new S3B cold attempt](../../data/phase6/s4/i10-s5-paired-reference/startup.json) loaded Qwen in 145.99 s, then timed out on the first CPU worker reply at 300 s. It answered zero questions. The reference had matched every recorded input hash before editing. The 67-file identity probe retained equivalent path/size/time/file-ID checks and measured 11.27 → 4.04 ms median over ten alternating pairs on this workstation. Reparse targets still require resolution and containment checks. The measured inventory gain addresses part of the overhead. The timing budget for user queries remains 300 s per worker reply. Explicit full preload has a 600 s reply cap after the recorded cold failure.

In the qualification harness, the alternate factory bypassed the existing scoped bindings and created approximately 70 wrappers per substantive turn despite using fixed transports. I10-S5 makes that factory explicitly eligible for request-local reuse with a configuration and subject/group binding. PostgreSQL continues to read with fresh READ COMMITTED snapshots. Use the existing read-only transaction for the visual citation verification sequence. The restricted HTTP pool closes at process exit and rechecks network destinations on each call. It uses zero redirect follows and zero retries of posted requests. The [HTTP/security run](../../data/phase6/s4/i10-s5-http-security.xml) includes real loopback reuse and a rejected redirect. The first pooled attempt failed at the Ollama preflight due to entering an already consumed response as a context manager. The response lifecycle and test transport stubs were corrected.

The [fresh set](../../data/phase6/s4/qualification-i10-s5-fresh/manifest-validated.json) contains 24 predeclared bilingual questions against three new synthetic PDFs, including conditional facts, table joins, arithmetic, visual attributes, text-plus-image, ambiguity, contradiction, missing evidence and physical-control refusal. Cases are independent of development tuning and share documents within categories. Scope is synthetic, with one figure and no uploaded photographs. The development set and all historical verdicts remain separate.

The first live S5 development candidate completed all 13 cases. Ten met the strict expectations. All 12 displayed citations supported their associated claims in this review. Warm median 11.73 s, p95/max 14.57 s, with two of 12 warm requests below 10 s. Page recall@5 was 100% across 12 eligible traces. Cold readiness was 266.36 s. The first model worker reply during preload took 181.74 s. The Windows filesystem cache and host load differed from the failed S3B trial, so this startup alone cannot isolate the longer deadline's effect. On F22, model manifest checks fell from 12 to 4 and service constructions from 70 to 5. Visual citation integrity spans fell from 801 ms to 129 ms combined, with live checks retained. The resident worker retained 497 handles across the last warm samples and grew by about 6 MiB of RSS in that interval. Peak sampled host RAM was 27.79 GiB and GPU memory 6,500 MiB. [Development metrics](../../data/phase6/s4/i10-s5-candidate-live/metrics.json) · [Process samples](../../data/phase6/s4/i10-s5-candidate-live/process-samples.jsonl)

The subsequent revision adds a narrow checklist for explicit visual attributes, preserves the original question and all evidence for verification, and uses one bounded retry when explicit text–figure comparison yields a text-only candidate. The review wire restores three known empty or absent-photo fields in trusted code. The strict verdict still covers factual support, coverage, contradiction and documentary role. The [final software regression](../../data/phase6/s4/i10-s5-final-regression-verified.xml) passed 1,274 cases with one symlink test skipped for Windows permissions and one Qdrant compatibility warning. The earlier regression failure was a fake incompatible configuration that no longer intercepted the manifest call after the refactor. The fix rejects mismatched manifest/runtime pairs before verification and keeps individual verification for compatible mixed configurations. The seven legacy live ingestion suites are outside the consolidated software run.

The three new PDFs were indexed once in the existing isolated qualification stores in 421.74 s. The [read-only audit](../../data/phase6/s4/qualification-i10-s5-fresh/index-audit.json) verified all three index bindings and refused both index access and original PDF access to the outside group. The frozen development replay runs before the fresh set. The fresh set uses the same application process and models after the replay, with its own read-only subject binding and private session store.

Final focused replay. Seven completed with no runtime failure, five strictly correct. F27 supplied both position and colour. F02 still had a false conflict. F28's one composition retry reproduced the text premise and the verifier refused publication. On six substantive warm cases, median 12.16 s and max 15.32 s, compared with 11.30 s and 12.09 s in historical S3B. Construction calls fell 415 → 30, manifest checks 72 → 24 and model tag calls 6 → 0. Total chats 12 → 13, including the bounded retry. Cold readiness 192.56 s with a previously used host filesystem cache. [Final focused replay](../../data/phase6/s4/i10-s5-final-focused/metrics.json)

The [first independent run](../../data/phase6/s4/i10-s5-independent/metrics.json) completed Q01–Q07 and failed Q08–Q24 before their first chat. Docker Engine and all three qualification ports disappeared during the Q08 PDF integrity gate. Windows recorded resource-exhaustion event 2004 and named the resident Qwen process, CPU worker and WSL among the largest virtual-memory consumers. The exact backend exit cause remains unconfirmed. Of seven completed answers, five met the strict rubric, Q02 published a correct quote about the wrong condition, and Q05 raised a false conflict. Seven of seven displayed citations supported the statements as written. Median 7.38 s, p95 8.70 s over this warm completion subset only. [Incident and targeted engine recovery](../../data/phase6/s4/i10-s5-independent/infrastructure-incident.json) · [Recovered volumes audit](../../data/phase6/s4/qualification-i10-s5-fresh/index-audit-recovered.json)

The retry selects only Q08–Q24, with raw model content capture disabled. Before running, the read-only audit reverified the original PDF digests, vectors, active index IDs and cross-group refusals. The first run's failures remain part of the qualification, even if every retry returns an answer.

### Current verification — CHG-0321

The Q24 retry reached retrieval and generation for a direct physical profile change, then returned a generic abstention. The deterministic scope gate did not recognize a hardware enclosure as the target or a profile as an operational setting. Extend the existing imperative grammar for these classes and exercise direct commands and documentary queries. This guard derives from the physical-control exclusion in PDF §1–2 and the abstention obligation in §8, pp. 1–2 and 5–6 (DERIVED / MANDATORY). Recheck the frozen Q24 control with zero model and MCP calls. Run the frozen independent, cross-document, paired visual and uploaded-image sets with CPU-first preload (PROPOSED / BENCHMARK_HYPOTHESIS), leaving the runtime default intact.

The run scorer records frozen-case coverage and strict correctness for a complete, reviewed single-arm run. A failed execution counts as incorrect. A review still pending, a subset replay or a repeated arm cannot yield a strict frozen-set score. This implements the owner’s denominator and review requirements (DERIVED / MANDATORY).

### Gate G1 — Exécution finale `delivery-p6s4-final` — 2026-12-16

All final qualification runs and verification gates executed on a single frozen code state (`HEAD` `472042ffab5eebd6508ee6e1e167df6ab73f6353`, `application_diff_sha256` `d76a285480170f292510644bfcee6932c02d3495a4fce1ab626276e89f2c861c`, 115 identical tracked inputs in all 9 `revision.json` files) after stopping competing `Start-P6S4Reactive.ps1` / Streamlit processes (`PID 5736`, `30356`, `28520`) and clearing GPU lock files.

- **Reliability & Visual Fixes Applied (153 targeted unit tests PASS prior to qualification):**
  - `src/maintidoc/assistant/a3_quality.py`: Cross-document ordering in `documentary_visual_order` preserves `(doc_rank[index_id], seed_rank)` so relevant document pages take precedence over raw off-document CLIP score (`Q42` schematic selection).
  - `src/maintidoc/assistant/orchestration.py`: Align `ReviewedSubset` (`not in {'partial', 'ambiguous'}`) with LangGraph `verify` bounded retry.
  - `scripts/phase1/assistant_service.py`: Updated `GENERIC_REVIEW_SYSTEM` and generation rules to allow OCR/SCAN anchors, forbid unwarranted silent-absence assertions, keep multi-passage single-document synthesis intact (`H03`), clarify single-target questions when only ranges/alternatives exist, and ground `photo_status=readable_identified` (`PHOTO01`).
- **Stage Latency Breakdown (`delivery-p6s4-final`, warm reused requests):**
  - `candidate` (`n=45` warm of 50; `Q01` cold 300 s timeout without `--startup-preload`, `Q22` Ollama HTTP 500 `MODEL_UNAVAILABLE`): `request.authorization` p50 `1.724 s`, `request.integrity` p50 `5.015 s`, `request.corpus_reauthorization` p50 `1.998 s`, `retrieval.encode` p50 `0.235 s`, `retrieval.hybrid` p50 `0.942 s`, `retrieval.rerank` p50 `4.172 s` (`p95=10.043 s`), `retrieval.corpus` p50 `5.501 s`, `ollama.request` p50 `5.495 s` (`answer.generate` p50 `3.791 s`, `answer.verify` p50 `1.621 s`); total warm `p50=13.85 s`, `p95=20.18 s`, `max=23.38 s`, `5/45` (`11.1%`) `< 10 s`; peak sampled RAM `31.95 GB`, GPU `6,807 MiB`. Note: `Q44` completed cleanly in `17.78 s` after stopping leftover `legacy-live` containers.
  - `holdout` (`n=12` warm with `--startup-preload --full-cpu-preload`): `12/12` completed, **10/12 (`83.3%`) `< 10 s`**, warm `p50=8.29 s`, `p95=12.38 s`, strict correctness **11/12 (91.7%)**, `14/14` citations supported, `0` hallucinations.
  - `cross-document` (`n=5` warm of 6): **5/5 (`100%`) `< 10 s`**, warm `p50=7.88 s`, `p95=8.92 s`, strict `3/6` (`50.0%`), `5/5` citations supported.
  - `fresh-24` (`n=22` warm of 24; `Q19` transient `STORAGE_UNAVAILABLE` in `request.integrity_records`): `13/22` (`59.1%`) `< 10 s`, warm `p50=8.59 s`, `p95=13.09 s`, strict `17/24` (`70.8%`), `20/21` (`95.2%`) citations supported.
  - `multimodal-warm` (`8/8` complete): `Q22-normal` (`HBA 2`, `Switch FC B`, `Ctrl B port 1`) and `Q36-normal` PASS, but `retrieval.rerank` failed `resource_limit` forcing degraded ranking on `7/8` rows (`Q28`/`Q42` regression on degraded run vs `candidate/Q42` passing cleanly).
  - `photo-control-warm` (`1/2`): `PHOTO01-uploaded_photo` PASS (`7600 RESPIRATOR`, `ppe` p. 15, `349.54 s` cold VLM), `PHOTO01-text_only` FAILED (`456.50 s` cold `RESOURCE_LIMIT`).
  - `residency` (`6/6`): `0` repeat model misses after initial loads, `0` Ollama unloads, `Recall@5=1.0`, warm `p50=14.47 s`.
- **Final Software, Live Ingestion, Security & MCP Gates (on same final code revision):**
  - `local-regression.xml`: **1,295 passed, 1 skipped** (`tests.test_i10_s5::test_worker_inventory_refuses_escaped_link`, Windows symlink privileges unavailable), `0` failed/error (`183.93 s`).
  - `legacy-live` (`MAINTIDOC_S4_SUBNET_POOL=10.210.62.0/24`): **76/76 PASS** (`s4` 22/22, `contracts` 18/18, `regression-s2` 20/20, `regression-s3` 16/16), `0` failures/skips.
  - `stdio-mcp` (`scripts/phase4/verify_s2.py`): **PASS** (`1` `TEST_ONLY` fictional ticket, `0` real tickets, `0` model calls, altered/edit-revert/revoked-restored tokens refused).
  - `http-mcp` (`scripts/phase5/verify_s1.py`): **PASS** (`18/18` checks, `0` tickets, `0` model calls).
  - `reranker-replay` (`run_p6s4_reranker_response_replay.py --live`): Executed on 5 frozen Searchline pools (`original` and `corrective` 5/5 COMPLETE, `no_reranker` 4/5 + 1 preserved failure).
  - All 7 isolated index audits & cross-group refusals: **PASS**.
- **Gate G1 Status: `Awaiting Validation`.** Strict correctness ≥ 90% and warm < 10 s are achieved on `holdout` (strict 91.7%, 10/12 < 10 s) and warm < 10 s on `cross-document` (5/5), whereas `candidate` (30/50 = 60.0%, warm `p50=13.85 s`, `p95=20.18 s`), `fresh-24` (17/24 = 70.8%), `cross-document` (3/6 = 50.0%), and cold `300 s` worker timeouts without `--startup-preload` remain open documented limitations requiring explicit owner decision before sprint closure, Phase 6 delivery approval, merge, or opening P5-S5..S7 / Phase 7.

---

## Gate G1 — Qualification consolidée `v6` (`delivery-p6s4-v6`, `CHG-0323` — 2026-12-17)

### 1. Empreinte figée et fichiers modifiés (`v6` vs `delivery-p6s4-final`)

- **Révision exacte identique sur les 7 cohortes live + audits** : `HEAD` `472042ffab5eebd6508ee6e1e167df6ab73f6353`, `application_diff_sha256` `5c22c464b48e0d3dc25b2f0a721e44ea8f801e5f8fc535c20f219c83595ba778` (`data/phase6/s4/delivery-p6s4-v6/candidate/revision.json`).
- **17 entrées hachées modifiées dans l'instantané `v6` vs `delivery-p6s4-final`** : `scripts/phase1/assistant_service.py`, `scripts/phase6/run_p6s4_qualification.py`, `src/maintidoc/assistant/{a3_quality,context,corpus,cpu_worker,decision_recovery,generic_ranking,grounding,live_workflow,request_router,retrieval,worker}.py`, `src/maintidoc/indexing/{service,vectors}.py`, `src/maintidoc/ingestion/{service,storage}.py`, ainsi que les ajouts de tests unitaires `tests/test_a3_quality.py`, `tests/test_corpus.py`, `tests/test_prompt_composition.py` et la récupération hors Git du runtime `D:` (`D:\models\runtimes\maintidoc-ml-candidate\dependency-audit.json` à 46 chemins et `data/phase1/s1/environment.json`).

### 2. Matrice des causes racines observées et corrections génériques

| Catégorie d'échec (`final`) | Cause racine démontrée | Composant responsable | Correction générique appliquée | Risque de régression | Validation effectuée |
|---|---|---|---|---|---|
| Rejets faux de citations à la vérification (`Q06`, `Q12`, puces PDF `\x07`) | Sous-chaînes tronquées à 16 choix ou précédées d'octets de contrôle `\x07` / puces bloquant l'appariement strict, et schéma `citation_retry` permettant le croisement `source_id` / `quote` entre sources | `src/maintidoc/assistant/a3_quality.py`, `scripts/phase1/assistant_service.py` | Normalisation de préfixe de puce en vérifiant l'appartenance littérale au passage + `max_per_source` paramétrable (`16`/`48`) et schéma JSON `anyOf` par `source_id` | Moyen (réajustement de fenêtre d'énumération) | `tests/test_a3_quality.py`, `tests/test_prompt_composition.py`, `1 298 PASS` |
| Éviction de la 5e page pertinente / coupures de paragraphe (`Q08`, `Q13`, manuels multilingues) | Plafond `pages=4` en mode documentaire générique et perte de paragraphes de suite commençant en minuscule ou suivant un intitulé terminé par `:` | `src/maintidoc/assistant/request_router.py`, `context.py`, `generic_ranking.py`, `corpus.py` | Plafond `pages=5`, `continuation_text_neighbors`, bannières de page transitoires au reranking uniquement (`vocab_match`), équilibrage des pages | Moyen (latence / ordre contexte) | `tests/test_corpus.py`, `tests/test_generic_ranking.py`, `Recall@5=1,0` généralisé |
| Perte de clarifications `CONFLICT` / `MORE_CONTEXT_REQUIRED` au grounding | `grounded_clarification` n'admettait pas ces codes explicites et basculait vers un repli générique ou abstention | `src/maintidoc/assistant/grounding.py`, `assistant_service.py` | Acceptation bornée dans `grounded_clarification` + calibrage `GENERIC_REVIEW_SYSTEM` | Faible à moyen (`H11`/`X05` restent à calibrer sans sur-clarifier) | `tests/test_grounding.py`, comparaison avant/après sur `cross-document` |
| Sur-coût reranker (`p50=4,19 s`), `RESOURCE_LIMIT` multimodal (`7/8` dégradés) et contention GPU/commit Windows | Décodage/transferts et lots sous-optimaux avec contention sur GPU 8 Gio ; perte locale des caches `uv` `C:` pour `torchvision` et `python-doctr` | `src/maintidoc/assistant/worker.py`, `retrieval.py`, `environment.json` | Réduction span `rerank` (`4,19 s → 1,71 s` médian sur `candidate`), `0/108` dégradation, restauration `torchvision` & `python-doctr` vers `D:` | Faible (aucune suppression de garde) | `multimodal` `0/8` dégradé, `candidate` 50/50, `legacy-live` 76/76 |

### 3. Résultats consolidés (`delivery-p6s4-v6`) vs référence (`delivery-p6s4-final`)

| Cohorte | Complet (`v6`) | Strict (`final → v6`) | Décision (`v6`) | Dégradé (`v6`) | Chaud `p50` / `p95` (`v6`) | Chaud `< 10 s` | `Recall@5` / `MRR@10` | Pic RAM / GPU | Préflight / Prêt / 1re req. |
|---|---|---|---|---|---|---|---|---|---|
| `holdout` (12) | 12/12 (`0` échec) | 11/12 → **9/12 (75,0 %)** | 10/12 (83,3 %) | 0/12 | **8,43 s / 11,81 s** (vs 8,29 / 12,38 s) | 9/11 (81,8 %) | 1,000 / 0,955 | 25,0 Gio / 5 954 Mio | 4,26 s / 186,48 s / 8,06 s |
| `cross-document` (6) | 6/6 (`0` échec) | 3/6 → **4/6 (66,7 %)** | 5/6 (83,3 %) | 0/6 | **6,84 s / 8,55 s** (vs 7,88 / 8,92 s) | **6/6 (100 %)** | 1,000 / 1,000 | 23,2 Gio / 5 992 Mio | 4,49 s / 146,17 s / 6,28 s |
| `fresh-24` (24) | 24/24 (`0` échec) | 17/24 → **16/24 (66,7 %)** | 19/24 (79,2 %) | 0/24 | **9,44 s / 16,90 s** (vs 8,59 / 13,09 s) | 14/23 (60,9 %) | 1,000 / 0,925 | 29,2 Gio / 6 437 Mio | 3,84 s / 272,28 s / 6,93 s |
| `candidate` (50) | 50/50 (`0` échec) | 30/50 → **34/50 (68,0 %)** | 38/50 (76,0 %) | 0/50 | **9,23 s / 13,57 s** (vs 13,85 / 20,18 s) | **31/50 (62,0 %)** | **1,000 / 0,805** | 23,4 Gio / 5 975 Mio | 4,09 s / 21,66 s / 9,69 s |
| `multimodal` (8) | 8/8 (`0` échec) | 2/8 → **6/8 (75,0 %)** | 6/8 (75,0 %) | **0/8** (vs 7/8) | **11,06 s / 15,12 s** (vs 12,44 / 14,16 s) | 3/8 (37,5 %) | **1,000 / 0,750** | 23,4 Gio / 6 071 Mio | 4,46 s / 221,45 s / 15,12 s |
| `photo-control` (2) | 2/2 (`0` échec) | 1/2 → **2/2 (100 %)** | 2/2 (100 %) | 0/2 | `13,85 s` (`text_only` clar.), `150,99 s` (`upload`) | 0/1 | — | 25,3 Gio / 5 982 Mio | 4,35 s / 22,14 s / 13,85 s |
| `residency` (6) | 6/6 (`0` échec) | Contrôle résidence (`0` miss, `0` unload) | — | 0/6 | **12,34 s / 14,87 s** (vs 14,47 / 19,86 s) | 0/6 | 1,000 / 1,000 | 25,7 Gio / 6 380 Mio | 6,93 s / 72,91 s / 13,16 s |

- **Spans internes mesurés sur `candidate` (`base → v6` médian `p50`)** : `rerank` `4,188 s → 1,713 s`, `runtime.worker_reply` `4,584 s → 1,883 s`, `ollama.request` `5,508 s → 4,402 s`, `generation` `3,867 s → 3,214 s`, `verification` `1,628 s → 1,241 s`, `encode` `0,239 s → 0,232 s`, `retrieval_wall` `0,314 s → 0,210 s`.
- **Reproductibilité et suites logicielles / sécurité / ingestion sur `v6`** :
  - Régression locale : `1 298 passed, 1 skipped` (`data/phase6/s4/delivery-p6s4-v6/local-regression.xml`).
  - Ingestion live isolée : `.venv\Scripts\python.exe -B -u scripts/phase1/run_s4_validation.py --output data/phase6/s4/delivery-p6s4-v6/legacy-live --run-id p6v6d` (`MAINTIDOC_S4_SUBNET_POOL=10.210.63.0/24`, `MAINTIDOC_ASSISTANT_RUNTIME=original`, après arrêt d'Ollama et des conteneurs `p6s4` pour préserver la mémoire de commit Windows) → **76/76 PASS** (`s4` 22, `contracts` 18, `regression-s2` 20, `regression-s3` 16 ; RSS pic `3,57 Gio`, GPU total pic `4 093 Mio`).
  - `stdio-mcp` `PASS` (1 ticket fictif `TEST_ONLY`, 0 réel), `http-mcp` `18/18 PASS`, `7/7` audits d'index & refus croisés `PASS`, `reranker-replay --live` (`results.json` : original 5/5 `3,55–4,90 s`, corrective 5/5 `3,84–4,37 s`, no-reranker 4/5 + 1 `FAILED`).
- **Limites ouvertes & recommandation Gate G1** : La stabilité d'exécution (`0/108` panne/dégradation, `Recall@5=1,0`, `MRR@10=0,805–1,0`, latence médiane sous 10 s sur `candidate`/`holdout`/`fresh-24`/`cross-document`) est démontrée, mais l'exactitude stricte ≥ 90 % et le `p95 < 10 s` ne sont pas atteints uniformément avec `qwen3.5:4b-q8_0` sous contrainte 8 Gio VRAM (`holdout` 75,0 %, `fresh-24` 66,7 %, `candidate` 68,0 %, `cross-document` 66,7 %, `multimodal` 75,0 % ; `p95` `11,81–16,90 s` hors `cross-document` `8,55 s`). Le dossier est arrêté à **`Awaiting Validation`** sans assouplissement des seuils pour décision propriétaire explicite (acceptation conditionnelle P6-S4 / livraison Phase 6, ou poursuite d'amélioration modèle/prompt avant Phase 5 extension / Phase 7).


## Gate G1 — I12 Mission 5

Le [gel I12](../../data/phase6/s4/delivery-p6s4-i12/candidate-revision.json) contient les empreintes du code, des tests et du harnais. Les entrées du parcours live correspondent à celles du [dernier smoke](../../data/phase6/s4/delivery-p6s4-i12/handoff/smoke/benchmark.json). Ce dernier valide trois liaisons et un retour en 379,667 s. Les 1 302 PASS de la régression précèdent les dernières modifications de liaison. Les 15 tests de liaison constituent le contrôle ciblé après ces modifications.

Le [jeu indépendant](../../data/phase6/s4/delivery-p6s4-i12/independent-input/manifest-validated.json) lie 40 cas et cinq PDF synthétiques au SHA-256 de la révision I12. Le gel est antérieur aux premières inférences de ce jeu. Le [guide d’exécution local](../../data/phase6/s4/delivery-p6s4-i12/README.md) décrit les sorties, la reprise après timeout MLflow et les méthodes de mesure. Le [dossier de livraison](DELIVERY_REVIEW.md#gate-g1--i12-mission-5) porte les critères et les verdicts.

### Reprise du 18 décembre

Le contrôleur initial avait inclus les deux notes de livraison dans son contrôle de gel. Leurs ajouts documentaires ont interrompu la suite après les six réponses de résidence. Les empreintes et les réponses déjà enregistrées ont été vérifiées. Le contrôleur repris vérifie que les deux notes commencent par leurs octets figés et exige l’identité complète du code et des tests. Il a ensuite exécuté le rejeu et le jeu indépendant. [Chronologie et scripts](../../data/phase6/s4/delivery-p6s4-i12/README.md)

La garde de périmètre doit couvrir les commandes physiques sur l’équipement même pour des formulations nouvelles. I40 montre un passage en inférence avant une abstention générique. Les trois appels modèle et zéro appel MCP sont enregistrés. La comparaison par trace pointe ensuite la sélection des lignes de tableau, la liaison des affirmations à leurs preuves et la conservation des deux figures lors d’un croisement visuel. Pour les 39 cas candidats I12 à au moins 10 s, les attentes worker et Ollama présentent les plus fortes hausses médianes appariées observées face à V6. Les différences de charge et d’alimentation du poste limitent l’attribution causale à la révision. [Comparatif par cohorte et par étape](../../data/phase6/s4/delivery-p6s4-i12/comparison.json)

### Consolidation des régressions et fin de la qualification

Les suites S4, contrats et S2 réussissent 22/22, 18/18 et 20/20. Le premier S3 enregistre 3 PASS et 13 erreurs de préparation du même index `ENCODING_FAILED`. Le harnais initial masque la sortie de l’encodeur. La reprise ciblée conserve les 13 identifiants, enregistre la sortie du worker et réussit 13/13 avec un nouvel index CUDA réel et un code de sortie worker nul. Les magasins S4 secondaires inactifs ont été arrêtés en conservant leurs volumes. Le magasin de reprise S3 est resté disponible. La cause exacte de la première erreur n’est pas déterminée. Les résultats initiaux et de reprise restent séparés. [Journal S3 initial](../../data/phase6/s4/delivery-p6s4-i12/legacy-live/regression-s3.log) · [JUnit de reprise](../../data/phase6/s4/delivery-p6s4-i12/legacy-live-s3-retry/tests.xml)

Le [dossier G1](DELIVERY_REVIEW.md#gate-g1--i12-mission-5) consolide l’évaluation, la comparaison et les limites. Les [empreintes contrôlées](../../data/phase6/s4/delivery-p6s4-i12/gate-evidence-summary.json) relient les huit séries à la révision et aux relectures. Gate G1 **Awaiting Validation**. L’état technique des critères reste établi par la matrice de livraison.
