# P6-S4 qualification evidence

P6-S4 remains open under the owner-authorized delivery-first recovery plan. The existing low-latency preview is the reference. This increment provisions evaluation tooling and fixtures. Qualification thresholds retain the authority documented in AGENTS.md and S4_EVALUATION.md. The sprint's warm objective is under 10 s. The PDF targets are p95 under 30 s for simple requests and at least 90% citation support. The recovery plan labels its other numeric engineering targets as proposed.

## Baseline data and boundary

- Isolated Compose project `maintidoc-p6s4-qualification`, with its own Postgres, MinIO and Qdrant volumes and loopback ports. The qualification runner uses a read-only principal scoped to the corresponding authorized fixture group. The default production network policy has no qualification rules. The harness aliases isolated ports in its own process.
- [Corpus index](../../data/phase6/s4/qualification-50-v1/corpus-index.json) and [current integrity audit](../../data/phase6/s4/qualification-50-v1/index-evidence-audit.json). Stock indexing verification checked payloads, vector hashes, collection counts, current authority and object hashes. Seven active indexes, 94 pages, 1,848 elements, 1,637 text vectors and 211 visual vectors. Catalogued ingestion wall time 213.723 s includes reuse of the valid PPE index built in the isolated stack during an earlier attempt.
- [Frozen manifest](../../data/phase6/s4/qualification-50-v1/manifest-validated.json), SHA-256 `f4a0ce9d61fd3c71e5a4f6ba3c4244a57462a550561d2cc02e0413321f966381`. The preserved draft has SHA-256 `4f68b7ec22b8500dd80d80008041a23ed1e548306bfcfbb0cc9496bfe70f8226`. Corrections document genuine source errors and scope referenced products in a corpus-wide query. The scan yields JNT-PA-09, the compressor panel shows blue, and the SAN diagram depicts two separate paths. Full source digest, page number and text checks run before freezing.
- [Synthetic development holdout](../../data/phase6/s4/qualification-holdout-v1/manifest-validated.json), SHA-256 `e2d33ded5ddf0ad40ec786f4df899dc17c44af2d5cd7e5768d2d9eebab4f5cb6`. Three French documents, 12 cases, separate ACL group. The diagram displays a purple circle at A and an orange near-square rectangle at B. Either precise visual description of the orange shape is acceptable. The cases have informed I08 tuning. The [current recovery record](S4_MASTER_RECOVERY.md#current-p6-s4-recovery) tracks the fresh independent set and candidate results.
- The request path uses the normal document router, authority checks, graph, models, grounding and verified completion in a governed application scope. The isolated adapter differs from the Streamlit owner adapter. HTTP, browser paint and actual user photos are outside this test boundary. Traces collect ranked passage identities without sending expected answers to the application. The request path receives only the question and the stock router output.
- Percentiles include sample counts. The scorer reports observed retrieval metrics on defined evidence with captured ranks, and separately reports the eligible denominator. Retrieval unit is a distinct document/page. Context-page coverage and exact quote matches are structural. Semantic claim entailment, answer correctness and completeness require a separate review.

## Cold-start evidence before baseline scoring

| Observation | CHG-0299 first request | Isolated preflight control |
|---|---:|---:|
| Request wall time | 163.834 s | 244.811 s |
| First CPU worker round trip | 103.438 s | 163.277 s |
| Encoder model load within that round trip | 86.590 s | 110.271 s |
| Exclusive runtime manifest check | 50.615 s | 2.767 s |
| Qwen admission | 0.070 s, already resident | 68.807 s |
| Sampled peak host RAM | unavailable in this prior run | 27.239 GB |
| Sampled peak whole-device VRAM | unavailable in this prior run | 6,748 MiB |

The preflight also consumed 11.101 s before the control request. It confirmed seven live source bindings and reproduced the reranker weight loader's Windows 1455 commit-limit error. It returned a direct answer via the explicitly recorded degraded route. It is outside the 50-question score. Device memory and RAM are whole-host measurements at sample times. The load times show when the time was spent. They do not establish a single invariant storage throughput or the effect of startup preloading.

Evidence: [CHG-0299 cold request](../../scratch/p6-s4-recovery/chg0299-worker-retention-20261215T010214Z/raid-first-text_only.json) and [preflight control](../../data/phase6/s4/qualification-50-v1/baseline-control-20261215T022010Z/benchmark.json).

## Reference result and causes

The [reference run](../../data/phase6/s4/qualification-50-v1/baseline-20261215T022500Z/benchmark.json) contains all 50 outcomes. [Metrics](../../data/phase6/s4/qualification-50-v1/baseline-20261215T022500Z/metrics.json), [semantic review](../../data/phase6/s4/qualification-50-v1/baseline-20261215T022500Z/semantic-review.json), [stage anchors](../../data/phase6/s4/qualification-50-v1/baseline-20261215T022500Z/stage-anchor-diagnostics.json) and [execution failures](../../data/phase6/s4/qualification-50-v1/baseline-20261215T022500Z/execution-failure-review.json) form separate records.

| Measure | Reference |
|---|---:|
| Completed and fully correct | 48/50 completed; 23/50 fully correct |
| Text retrieval, unique relevant pages | Recall@1 44.4%, @3 75.6%, @5 86.7%; MRR 0.630 (45 of 46 eligible traced) |
| Claim support | 41/44 citations (93.2%) |
| Visual retrieval | 1/4 visual queries reached visual search; no gold visual page entered context |
| Unjustified non-answer | 11/42 answerable cases |
| Fallback | 48/48 completed used degraded ranking |
| Latency, all requests | p50 8.963 s, p95 53.341 s, max 272.454 s |
| Latency with observed reuse | p50 8.678 s, p95 10.824 s, max 17.100 s, n=45 |
| Sampled host and GPU peak | 29.705 GB RAM and 6,775 MiB VRAM |
| Faults | Ollama HTTP 500 at semantic verification; Qdrant dense request timeout |
| Qwen preload calls | 3; first cold, after CUDA handoff, after failed verification |

The seven indexes passed the live integrity audit. The terminal absence case showed explicit text on the correct page; the output still requested an already known equipment reference. The applicable prompt had a generic clarification rule for missing evidence. Several other failures first show retrieval misses or context exclusions even when the correct page occurs somewhere in the ranked page list. The model read a specific example as a general fact in one response. Purely visual claims still require a text anchor in the existing citation protocol. Visual attachment or a correct page rank alone does not establish a verified answer.

The scan question's OCR evidence was third in text ranking. Visual-prioritized context selected an unrelated PDF image and omitted the OCR. The CUDA query helper consumed 183.700 s. It later incurred 69.135 s of Ollama preload after releasing residency. A qualified diagram phrase also failed a separate static reproduction with unfamiliar wiring and calibration examples. Existing source-specific baselines did not influence the wording of the independent synthetic holdout. Qualification failures informed the candidate changes.

The candidate uses the same CLIP-text checkpoint and normalized FP32 output in the CPU process already serving text queries. The photo route keeps its CUDA placement. Document-image candidates no longer displace ranked text on question-only visual lookups; shared text/visual source pages are considered first for attachments. The governed response exposes degradation without exception, process or path details. These changes address reproduced failures. The remaining cross-language retrieval misses and proof requirements for image-only claims still need separate evidence.

## Qualification I13

The [Gate G1 review](DELIVERY_REVIEW.md#gate-g1--dossier-consolidé-i13) compares the completed I12 and I13 runs and records their distinct scopes. I13 reproduced 39/50 strict on Candidate-50, 19/24 on Fresh-24, 10/12 on the development holdout and 3/6 on the cross-document set. The old independent set was sealed for I12. I40 is now a disclosed diagnostic case. Its I13 replay contributes to the scope guard verification only.

The PowerShell launcher accepts `-Lane` and `-FullCpuPreload`. It waits for the existing qualification stores, audits the selected prepared indexes and writes MLflow artifacts to the new run directory. The launcher records automatic metrics. Apply a fresh, benchmark-hash-bound semantic review using `score_p6s4_qualification.py --review`. A fully reviewed frozen singleton-arm cohort is required for a strict correctness rate. Paired image/text and uploaded-photo arms keep separate outcomes. For the I12 independent fixtures, use `audit_p6s4_qualification_indexes.py --verify-ocr-anchors` to validate raster-only anchors against extraction and indexed text.
