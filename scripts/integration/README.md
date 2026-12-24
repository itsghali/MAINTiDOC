# Honeywell AI integration validation

Evaluation tooling only. No production application imports, endpoints, graph,
authentication deployment, MCP calls, training, commits or pushes.

`validate_ai_pipeline.py --output NEW_DIRECTORY` requires the selected local CUDA
models, docTR 1.1.0, SentenceTransformers, Transformers, PyMuPDF, Pillow, an isolated
Qdrant 1.20.0 server at port 6335 and Ollama 0.40.2 at port 11435. No model download
is authorized. All non-VLM weights/cache paths resolve under the configured model root (`maintidoc.config`, `MAINTIDOC_MODEL_ROOT`; `C:\models` since 2026-12-22).
The optional package-cache arguments concern Python code dependencies only.

The existing Honeywell PDF, image manifest and frozen VLM cases remain read-only.
Original benchmark source excerpts are evaluation labels only: retrieval searches
all 76 pages and independently ranks visual assets. No expected evidence is
injected into retrieval or generation. Chunking (1400 characters, stride 1000),
native RRF k=60, depth 20 and final text depth 4 are **PROPOSED /
BENCHMARK_HYPOTHESIS** harness parameters, not new production contract decisions.
Qdrant native rank origin must not be claimed equivalent to the archived Python
RRF implementation. Text and visual vectors/scores remain separate.

EvidencePackage follows `backend_architecture.md` §16; source/ranking details are
evaluation annotations. Serialized evidence is checked unchanged after generation.
The prior VLM evaluation schema (`decision`, `answer`, `observations`, `citations`)
is reused with citation identifiers limited to retrieved evidence. The response
must still undergo claim-by-claim support review; allowed-ID grammar alone never
establishes grounding or page correctness.

Every case releases encoders before reranking, releases reranker before Q8
generation, uses bounded 5-minute VLM keep-alive and explicitly unloads afterward.
CPU inference fallback is prohibited. A second generation on the same frozen
package measures warm **generation only**, not warm E2E. Cold model load duration
is recorded separately. Full warm E2E must not be inferred by subtracting load
duration or adding stage timings. RRF HTTP timing includes native prefetch;
fusion-only timing is unavailable. A continuous nvidia-smi sampler is needed for
peak VRAM; isolated phase samples do not establish the peak.

Each execution writes a new result directory; partial/error attempts are retained.
`REVIEW REQUIRED` and `IN PROGRESS` are never closure claims. No ADR is needed
unless validation produces a new architecture decision. The authoritative local
report is `docs/transversal/benchmarks/e2e_ai_integration_validation.md`.


## Corrective revalidation

`e2e_corrective_revalidation.py` reuses original run07 Qdrant vectors. It never
automatically reruns the18-case suite, OCR, or any component selection benchmark.
Phases: `--phase trace`, `--phase targeted`, isolated `--phase refine` with
`--ids`, then `--phase warm-regression --run run_YYYYMMDD_NN`. Targeted manual
semantic review is required before regression. New run folders only; source
artifacts and failed attempts remain read-only. Actual final run:20261102_09.

Use existing Python3.12 benchmark runtime/code caches (`<model root>/cache`,
CHG-0403) and the isolated selected
Qdrant/Ollama helpers. The optional `--source-run` selects retained diagnostic
artifacts. Final executed scripts are snapshotted in run09/code; source hashes
and full stage inputs/outputs are retained. `audit_corrective_revalidation.py RUN`
checks exact PDF spans/heading anchors, source IDs, frozen code and warm timings;
semantic_review.json records separate documentary support review.

Corrections: generic exact-ID constraints, explicit native section ancestry
through continuation pages, existing visual crop-type constraints/ambiguity
fallback, and compact dual-citation prompting. A one-reference answer validator
allows at most one bounded regeneration; both candidates and latency retained.
Manufacturer-specific values appear only in evaluation assertions, never in
retrieval/prompt rules. No new production contract or architecture decision.

Warm protocol: weights initialized/stored in host RAM between GPU phases; neural
forwards CUDA only. One full startup primer excluded in advance; ten following
complete requests retained. Required model transfers, unloads, Q8reload and any
repair are inside total wall time. No VLM-only replay or load-time subtraction.
Bounded Q8keep-alive5m never overrides release before another GPU phase.

Final10-case warm median11.69s/p95 13.04s; startup primer79.81s excluded.
Full source/limits and the preserved initial failure are in the current private
report. Technical closure does not approve any professor-phase delivery or
implement the MAINTiDOC application. No commit/push.
