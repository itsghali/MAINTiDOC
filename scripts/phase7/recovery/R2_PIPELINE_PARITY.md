# MAINTiDOC · P7-S2 · R2 documentary pipeline parity

Owner decision recorded on 2026-12-21. **ACCEPT R1-B WITH DOCUMENTED LIMITATIONS — START R2.** R2 implementation, comparison, and verification are in P7-S2 scope. The working checkout for this run is `claude/practical-brahmagupta-epqyft` at `09bf9d9`, a descendant of the requested `feat/p7-s2-latency-quality` at `1b0693e`. It contains existing R2 work and uncommitted changes.

**R2 ACCEPTED WITH DOCUMENTED LIMITATIONS (CHG-0371).** The owner accepted the CHG-0370 verification of native and authenticated Web inference on the same four live generations. Shortlist, relevance and completeness defects remain tracked for their recovery stages. Profile A remains selected. R3 awaits a separate start decision. [Owner acceptance record](../../../data/phase7/s2/recovery/r2-acceptance.json).

Local evidence is in [`r2-selected-web-20261221T001652Z`](../../../data/phase7/s2/recovery/r2-selected-web-20261221T001652Z/). Earlier experiments retain their original manifests, outputs, and verdicts. The official specification and the approved P7-S2 scope are referenced in `AGENTS.md` and `data/phase7/s2/opening-approval.json`.

## Effective configurations

| Setting | A · interactive | B · generic-comparison | C · prior evidence-contract bundle |
|---|---|---|---|
| Model root, inference runtime | `D:/models`, optimized | Same | Same in run metadata |
| Text embedding and reranking | BGE-M3 and original BGE reranker, CPU FP32 | Same | Same |
| VLM and visual inputs | `qwen3.5:4b-q8_0` in local Ollama. CUDA visual/photo worker when routed | Same assets. Generic visual intent additionally recognizes geometry of markers | Interactive routing |
| Scheduling | 8 CPU threads, 1 interop thread, reranker batch 4, Qwen-first, 1,800 s CPU idle, 30 min VLM retention | Same current named defaults | Same current base profile |
| Retrieval | Candidate hybrid, dense and lexical channels on each authorized index. Equal-weight cross-manual RRF, k=60 | Same per-index inputs. Generic dense/lexical fusion with channel leaders retained | Interactive fusion with page dedupe, question-aware representatives and depth 20 |
| Reranking | Ordinary documentary representation with 10 or 20 slots and channel shortlist | Banner plus focused excerpt near 280 characters with 0/3/6/12 slots | Ordinary representation, 20 slots in the paired run |
| Context policy | 4,096 tokens and up to 3 pages for governed routing. Each page may contribute more than one fragment | 4,096 tokens and up to 5 pages. Compact documentary generation on eligible requests | Interactive budgets plus optional same-page companion and citable-unit experiments |
| Output policy | Existing documentary answer and evidence-check schemas, eligibility and recovery rules | Compact documentary generation, linked quotations and completeness review on eligible text | Prior opt-ins add strict claim checking, one bounded repair, complete quote IDs and coverage of surviving claims |
| Authorization and conversation | Current subject-scoped stores, reauthorization and accepted conversation context | Same Web boundary during A/B | Same boundary in the paired API/Web trial |

These settings describe documentary inference. Tickets, human approval, retention and ACL remain governed by the existing application services. Detailed model/index manifests for the historical direct benchmark are in its `startup.json`. That run bound seven source/index/generation triples. Each of the five matched Web A/B requests saw the same four source hashes in the rank trace. The catalogue snapshot records the four current index and generation IDs independently. The saved Web A/B records lack per-request generation IDs, complete model digests and a frozen dirty-file hash manifest. Hardware pressure also differed between runs.

### Entry points and loaded configuration

- `serve_s2.py` applies the private runtime JSON over ambient environment, then defaults startup prewarm on. `security.web` resolves and applies the validated profile before importing `assistant_service`. It checks the loaded adapter fingerprint, logs the resolved profile, and freezes the fingerprint in the runtime stamp. Authenticated runtime status exposes the fingerprint only. The synchronous API and conversation job both call `Documentary.ask`.
- The direct runner defaults to `interactive`, resolves explicit CLI profile over the ambient profile name, applies individual process flags, and checks the loaded adapter. `--startup-preload --full-cpu-preload` selects the matching measured preload. The historical P6 PowerShell orchestrator explicitly selects `generic-comparison` for its existing lanes. Native Python and Web now route through the same `Documentary.execute`, including content minimization, inspection, governance admission, attachment authorization and workflow dispatch. The direct runner retains an explicit text-only control and its existing isolated test principal. Only the API projection is published to Web.
- `assistant_ui` and `streamlit_app.py` are the local-owner Streamlit route. The Phase 3 PowerShell launcher uses local Streamlit. The Phase 6 reactive launcher sets explicit legacy preview flags. A named profile uses the shared adapter. Unprofiled Streamlit retains its local document authority and UI controls. The existing CMD smoke entry invokes Web tests. React uses same-origin `/api/v1` and receives no model config. The frontend package has the Tauri CLI entry, but this checkout has no `src-tauri` integration or desktop runtime to qualify.
- Model workers use allowlisted settings for root, scheduling and memory admission. The CPU worker reports actual placement, cache reuse, model loading and inference times. The parent retains retrieval, routing and generation policy. The worker environment excludes IdP and application credentials. The R2 runtime snapshot is frozen through a run, and code drift reports are separate from saved result identity.

## Controlled evidence and selection

The historical authenticated Web A/B packet uses the same five questions, the same four observed source hashes and the same documented comparison window. The first question includes startup. A warm median was **34.05 s**, B was **18.37 s**, a **15.68 s** observed difference on four warm pairs. Each profile had **3 strict failures and 2 pending semantic reviews**. B recalled the expected page in **4/5** versus **3/5** for A. C's later four-source authenticated API/Web replay reached **14/14** matching decisions and published claims, with **11/14** expected-answer assessments and **2/3** on its separate sealed cases. These are separate runs. **A stays selected**. B lost a component answer in native testing. C regressed voltage-range completeness and still missed the sealed transmitter-output passage.

| Regression | Earliest responsible stage supported by evidence |
|---|---|
| Original RAID | Each R1-B run passed the full p.2 fact into generation. The generated statement agrees with the PDF, but the critic returned `[false]` in both runs (E). |
| Reformulated RAID | In R1-B the generator input lacked the fact. On the separate A/B wording, the answer-bearing A row was #18 after fusion and missed the 10-pair prefix. B packed that row at #1 but its generator abstained (D). C reranked the row from #11 to #1 and published it with a duplicate statement. |
| Orange follow-up | R1-B packed an explanatory p.5 fragment mixed with unrelated material. Its trace lacks candidate rankings. The current A run retrieved the complete alarm row at #8 within the manual and #32 after fusion. It missed the reranker input, and the final answer asked for clarification. |
| Explicit orange alarm | The answer-bearing row was #43 after fusion in the historical A arm and #10 in B. Both excluded it before neural scoring and left it out of the prompt. C placed it at #15 inside the depth-20 window, then reranked and packed it at #1. |
| Installation Failed | The cited p.63 provides the failed AAI alignment criteria and the time of occurrence. A/B strict scoring failed this wording. On C the draft contained the right meaning but the coverage verdict abstained. |

`historical-per-question.json` preserves the recorded questions, ranking stages and input/output hit references, context excerpts, candidate and critic outputs, final claims and citations. Rank trace hashes identify recorded candidate text at each stage. They do not recover unavailable historical reranker tokenization or an effective follow-up query absent from that capture. `rank-A.json`, `rank-B.json`, `rank-C.json`, and `corpus-catalogue-snapshot.json` preserve page ranks and corpus bindings separately from passage verification. R1-B original and reformulated questions are fixtures only. `r1b-source-semantic-review.json` independently checks all five historical answer cases in each run against the exact authorized Searchline PDF, pages 24 and 63. Its source review is separate from the original strict machine results and from human acceptance.

`indexed-passage-hash-join.json` confirms four active source/index/generation bindings through the existing authorized local-owner read path. It joins seven exact indexed evidence chunks to their historical and current stage hashes. The exact matches establish that the current A misses happened **after candidate retrieval and before neural scoring**. In the selected run the original RAID row was #13, its warm paraphrase #26, the idle paraphrase #21, and the explicit orange row #47. None entered their rerank windows. The populated candidate pools distinguish these shortlist losses from extraction gaps and from a passage scored by the reranker then excluded during context packing.

## Selected profile in the authenticated application

The R1-B runner completed **12/12 turns and 12/12 reopened results** under the existing 12-request hourly ledger, with a stable runtime stamp and **12/12 correlated backend traces**. Full measured prewarm, 107.71 s readiness wait on the cold turn. Zero `RESOURCE_LIMIT`, `ENCODING_FAILED` or `CONSISTENCY_FAILED`. The sampled minimum was **11.56 GiB** free commit and **7,538 MiB** free physical memory. Peak GPU usage was **6,030 MiB**. Peak private commit was **8,453 MiB** for CPU workers and **8,788 MiB** for the Qwen runner. The runtime reported the same inference fingerprint at both ends. `ollama-observed.json` records the resident Qwen digest, 4,096 context and CUDA residence.

Strict quality was **2 pass, 7 fail, 3 pending independent review**. The negative controls passed. The original RAID question now retrieved no RAID fact into its prompt and returned a 4–20 mA signal explanation from another authorized manual. Its verifier accepted three evidence-supported but irrelevant claims. This is an evidence-selection failure with a separate relevance-check failure. Both `Installation Failed` responses retained when the message appears and lost the AAI explanation after the critic rejected two generated claims. `effective-retrieval-queries.json` matches the digest of all 11 retrieval queries, including the two expanded follow-ups. The physical-control refusal performed no retrieval. `selected-per-question.json` records the observed ranking and model events, published answer and citations. The two files together give 22 local worker replies and 21 Ollama calls across 12 turns.

## Performance attribution

Historical P6 replay completed 50/50 on the seven-document benchmark, 9.651 s median, 13.679 s p95, 31/50 under 10 s and semantic review pending. Its CPU reranker took 1.753 s median inference with 6–12 pairs, median model load 0 s. In R1-B's six trace-covered warm rerank calls, 10–15 pairs took 7.22–12.72 s. Worker inference dominated and warm model loads were zero. The generic route's bounded excerpt and smaller or skipped reranker window differ from A before transport. This is consistent with the matched Web A/B speed observation. Hardware pressure, candidate pair lengths and prewarm account for remaining uncertainty. The historical captures cannot isolate per-factor causal amounts.

| Measurement | R1-B first | R1-B second | R2 Web A |
|---|---:|---:|---:|
| Warm browser median / p95 (s) | 33.765 / 46.780 | 26.835 / 42.666 | 29.330 / 41.855 |
| Reload (s) | 5.57 | 9.05 | 5.23 |
| Warm documentary backend median (s) | 24.313 | 19.046 | 25.907 |
| Warm query encoding / hybrid candidate retrieval (ms) | 375 / 287 | 237 / 217 | 295 / 275 |
| Warm cross-channel fusion / context construction (ms) | 1.2 / 415 | 1.3 / 317 | 0.6 / 399 |
| Warm rerank span median (s) | 13.864 | 11.497 | 15.155 |
| Warm generation / verification span (s) | 3.100 / 2.300 | 2.745 / 2.009 | 2.765 / 2.164 |
| Warm session resolution / authorization span (ms) | 2,050 / 1,349 | 1,220 / 836 | 66 / 51 |
| Turns with correlated traces | 6/12 | 8/12 | 12/12 |

Span medians include only turns that entered the stage. Nested intervals may overlap. The warm median difference between display and backend job completion was 3.073 s in the selected run, including submit and UI delivery. A pure delivery interval was unavailable. The new warm median lies between the R1-B runs. The matched profile experiment and the latest browser run answer different performance questions. The traces do not establish a durable P7-S2 latency improvement.

### Native Python profile comparison

The revised direct entry point completed **6/6 per profile** on a separate, frozen seven-document P6 development corpus. The question manifest, index generations, model manifests, Ollama digest, CPU schedule and measured full prewarm all matched. A's loaded inference fingerprint equalled the authenticated A fingerprint. Native wall median was **14.386 s** for A and **11.798 s** for B. Reranker inference median was **6.820 s** for A and **2.156 s** for B. Median load was 0 s in both. A scored 10 pairs each time. B scored 6 once and 12 on five calls. This shows a change in reranker cost despite comparable pair counts and supports a representation effect. CPU contention and exact tokenizer cost were not isolated. A answered the exhalation-valve reference and B clarified. Both gave only a partial multi-step procedure, and both produced the expected pump range and compressor fan reference. These diagnostic assessments do not qualify semantic performance across the corpus. Per-case answers, citations, timings and trace inputs are in `direct-comparison.json` and the two native `benchmark.json` files.

### Matched live generations — CHG-0370

The local run [`r2-native-web-20261221T004958Z`](../../../data/phase7/s2/recovery/r2-native-web-20261221T004958Z/) completed **5/5 native/Web pairs**. Every turn used the same four source hashes, exact index and generation IDs, current authorization policy revisions, identical question within the pair and the same frozen `interactive` profile. The Qwen digest and 4,096-token residency matched before and after. The test waited for the real quota window, then recorded **10/12 requests**, **20/24 GPU charges**, and **38/96 model charges** on the same ledger. The standard zero-second IdP recheck applied to both paths. All ten turns completed and the Web output matched its reauthorized backend result.

| Fixed question | Native with authentication (s) | Browser visible (s) | Result in both paths |
|---|---:|---:|---|
| Searchline nominal voltage | 27.849 | 25.858 | Verified answer |
| Searchline voltage range | 20.405 | 25.747 | Verified answer |
| Installation Failed | 23.487 | 25.288 | Verified answer on AAI criteria |
| RAID level | 17.743 | 22.278 | Clarification, missing documented absence |
| Orange alarms | 24.265 | 27.300 | Clarification, missing alarm rows |
| Median | **23.487** | **25.747** | **3 correct, 2 incorrect** per path |

The median paired difference was **3.035 s**. Backend-only medians were **23.475 s** native and **22.199 s** Web. The paired difference includes transport, browser delivery and run-to-run variation. These five pairs do not establish a P7-S2 p95.

Both paths matched on routing, reranker candidate sets, exact packed-context hashes, configured prompt digests, final decisions, claims, citations and model budgets in all five pairs. Full fused ranks differed. In four cases the first difference was beyond the rerank window. The Installation Failed pool also had one different tail candidate out of 150. The orange case had the same 20 reranker candidates in different order, with the first difference at rank 5. These variations produced identical packed inputs. Exact indexed passage hashes put the answer-bearing RAID row at fused rank **18** and the orange table at **43** in both paths. Neither reached reranker input, confirming the shared shortlist failure before generation.

The source review separately checked all five published claims against the authorized PDFs. The two clarifications remain failures even though the paths agree. See `comparison.json`, `comparison-summary.json`, `rank-stage-comparison.json`, `answer-bearing-stage-join.json` and `semantic-source-review.json` in the run directory. The follow-up added **116 passing** focused parity, authorization, quota and conversation tests. R2 closes its technical comparison gate. R3 and P7-S3 remain pending owner decisions.

## Reproduction and rollback

### Matched native Python and authenticated Web

The paired harness uses one stock local Web factory, Keycloak session, policy ledger, worker pool and measured prewarm. It verifies the four authorized source/index/generation triples before the first measured request and from both workflow results in every pair. The browser uses a new conversation for each fixed question. Native Python calls `Documentary.execute` using the identity resolved and rechecked by the same `WebSessions` component. The test browser supplies the session to the native arm only through an inherited process pipe. The evidence files contain no session credential. The harness alternates which arm goes first. It uses the normal IdP recheck value of zero and waits for sufficient normal requests in the existing window.

With the existing local TEST_ONLY services available, run:

```powershell
$env:PYTHONPATH = 'src;.;scripts/phase1'
$id = 'r2-native-web-' + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
.venv/Scripts/python.exe scripts/phase7/recovery/r2_native_web.py `
  --runtime 'data/phase5/s4/real-20261220T055310136550Z/private/runtime.json' `
  --login-dir 'data/phase5/s4/real-20261220T055310136550Z' `
  --bindings 'data/phase7/s2/recovery/r2-selected-web-20261221T001652Z/corpus-catalogue-snapshot.json' `
  --cases 'data/phase7/s2/recovery/manifests/r2-gold-pages-v1.json' `
  --output "data/phase7/s2/recovery/$id"
```

The paired run for this report uses [`r2-native-web-20261221T004958Z`](../../../data/phase7/s2/recovery/r2-native-web-20261221T004958Z/). Chromium uses the installed Playwright browser or the binary named by `PLAYWRIGHT_CHROMIUM_EXECUTABLE`.

### Twelve-turn baseline and historical direct profile comparison

Run from the repository root under an authorized local TEST_ONLY runtime and an available quota window. The same five-second IdP recheck was used for comparison with R1-B. A normal application launch keeps the zero-second default. Use fresh run IDs and retain the runtime ledger. Begin with the local project Postgres, Qdrant, MinIO and Keycloak test services available.

```powershell
$id = 'r2-selected-web-' + (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$runtime = 'data/phase7/s2/recovery/r1-baseline-20261220T112700Z/private/runtime-r1.json'
& scripts/phase7/recovery/Run-R1BValidation.ps1 -RuntimeEnvFile $runtime `
  -RunDir 'data/phase5/s4/real-20261220T055310136550Z' -RunId $id -PreserveQuota `
  -Set MAINTIDOC_DOCUMENTARY_PROFILE=interactive,MAINTIDOC_IDP_RECHECK_SECONDS=5,MAINTIDOC_OBSERVABILITY_MAX_BYTES=200000000,MAINTIDOC_OBSERVABILITY_MAX_EVENTS=1000000

.venv/Scripts/python.exe scripts/phase6/run_p6s4_qualification.py candidate `
  --startup-preload --full-cpu-preload --documentary-profile interactive --profile-only

.venv/Scripts/python.exe scripts/phase6/run_p6s4_qualification.py candidate `
  --startup-preload --full-cpu-preload --documentary-profile interactive `
  --output "data/phase7/s2/recovery/$id/direct-interactive" --cases Q02 Q19 Q23 Q33 Q41 Q44

.venv/Scripts/python.exe scripts/phase7/recovery/r2_rank_report.py `
  --trace "data/phase7/s2/recovery/$id/quality-r1b.jsonl" `
  --manifest data/phase7/s2/recovery/manifests/r2-gold-pages-v1.json --markdown
```

Repeat the direct experiment with `generic-comparison` and a distinct output folder for the B arm. Use the original normal runtime without R2 overrides for rollback. Restart the backend process to apply explicitly selected settings. Set the direct profile to `generic-comparison` to reproduce the historical routing policy. Profile changes alter the runtime fingerprint. Keep the original ledger, source/index bindings and historical results. Rollback requires no storage migration.

## Automated verification

**468 passed** across documentary dispatch, profile switching and rollback, candidate ranking, runtime stability, security, quota and conversation suites. Security checks cover authenticated access, revocation, request quotas, storage integrity, content minimization and cancellation interfaces. The Playwright run also passed. The initial regression failed because the privacy test still intercepted the old internal call signature. The corrected test invokes public `ask` and intercepts the common graph boundary to assert minimization. The final optional-override validation was applied after the frozen runs. Profile probes matched both live/native fingerprints and effective defaults exactly. Full output is in `regression.xml`.

```powershell
$env:PYTHONPATH = 'src;.;scripts/phase1'
$security = @(Get-ChildItem tests/test_security*.py | Where-Object Name -notmatch 'attack|cve' | Select-Object -ExpandProperty FullName)
.venv/Scripts/python.exe -m pytest -q $security tests/test_recovery_qualification_policy.py `
  tests/test_r2_documentary_profile.py tests/test_p7_s1_conversations_api.py `
  tests/test_p7_s2_latency_quality.py tests/test_r1b_stabilization.py `
  tests/test_r2_evidence_contract.py tests/test_recovery_rank_path.py `
  tests/test_r2_page_dedupe.py tests/test_r2_rank_report.py tests/test_corpus.py `
  tests/test_generic_ranking.py tests/test_reactive_rag.py tests/test_assistant_runtime.py
```

## Remaining defects by roadmap stage

| Stage | Remaining work |
|---|---|
| R3 | Authenticated session/authorization and post-completion UI timing decomposition. |
| R4 | Isolate candidate representation length, batch, depth and CPU contention with fixed model residency. |
| R5 | Verify body prose, table rows and caption associations against active index generations wherever the trace lacks an answer-bearing indexed row. |
| R6 | Improve answer-bearing rows reaching the prefix and prompt, including orange follow-ups and component references. |
| R7 | Resolve false-negative critique, loss of completeness after repair or claim filtering, and generic abstention despite an explicitly documented absence. |

The 10-second and 90% P7-S2 objectives require separate qualifying evidence. R3 and P7-S3 await the owner's next decision.
