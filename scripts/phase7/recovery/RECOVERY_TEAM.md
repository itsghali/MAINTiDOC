# MAINTiDOC — parallel Codex recovery team

## Mission and authority

Repository: `C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC`.
Local model assets: `C:\models` since 2026-12-22, resolved via `maintidoc.config` (formerly `D:\models`; reuse verified assets; no replacement or download without a separate decision).
Current branch: `feat/p7-s2-latency-quality`.

Use ENGINE Deliver First. Read `AGENTS.md`, `CHANGELOG.md` (latest entries), `RECOVERY_STATUS.md`, `R1_BASELINE.md`, `R1B_STABILIZATION.md`, `R2_PLAN.md`, and the latest referenced raw evidence. The latest recorded explicit owner instructions govern. Do not use Notion for this recovery. R1/R1-B are historical evidence, not quality passes. The authorized accelerated R2–R8 implementation sequence does not waive final human acceptance, security, or qualification. R9/model changes and P7-S3 remain outside scope unless separately authorized.

Objective: restore correct, evidence-supported answers and reduce warm end-to-end latency, with generic document-independent handling of text, tables, images, and follow-up questions. Preserve authorization, citations, safe abstention, saved conversations, model stability, and historical evidence. Identify evidence gaps rather than invent answers.

## Coordination rules

- The lead starts genuine native subagents for the six workstreams below, subject to the session's configured concurrency. Use queues if fewer than six slots are available. Each agent must return findings, paths, patches/tests, evidence, dependencies and remaining uncertainty. Assign one role per agent; do not recursively spawn agents.
- First establish the current branch, dirty-file baseline, active Codex sessions, servers, workers, model residency, Windows commit headroom, ports, locks and latest evidence. Existing uncommitted changes belong to the owner/current recovery; never reset, stash, clean, overwrite or revert them indiscriminately. Do not make a worktree from HEAD and mistake it for the dirty current revision.
- If another independent session is actively writing to this checkout, coordinate before modifying it. Never kill an unrelated process. The lead assigns exclusive file ownership BEFORE authorizing edits. Agents may independently read evidence and prepare separate tests while ownership is negotiated.
- Agents work in the shared checkout only inside explicitly assigned, non-overlapping files. Cross-cutting edits to shared pipeline contracts, configuration, tests, manifests, `AGENTS.md`, `CHANGELOG.md`, and `RECOVERY_STATUS.md` are handled by the lead. If ownership overlaps, report a proposed patch and wait for lead integration rather than making concurrent edits.
- Only the lead schedules real model-backed tests, Docker changes, model prewarm/loading, server starts, live browser qualification, and any writes to the active runtime or index. No parallel heavy model workloads or duplicate Ollama/CPU workers. CPU-only tests may run concurrently when host memory allows. Do not change production documents, indexes or model assets in place. Use isolated test runtime, storage and corpus profiles for experiments.
- Keep approved R1-B readiness and memory admission enabled. Insufficient commit is an actual blocker; do not bypass the memory guard. Use accurate preflight measurements and bounded retries, not long unbounded waiting or multiple competing model instances.
- Preserve the approved ordinary rate limit (12 requests/hour/user). Use only the isolated, explicitly approved recovery qualification profile when its documented safety conditions are met; verify effective limits and scope. Do not silently relax authentication, IdP checks, authorization, quotas, CSP or audit policy. Do not use test accounts without authorized documents as proof of retrieval quality.
- No stage/commit/push, branch merge, sprint closure, final owner acceptance, or P7-S3. No hard-coded fixes tied to a named manual, RAID, alarm color, test question, page number, or expected response. Use general algorithms and evidence structures. Historical failures stay failures.

## Workstream assignments

### Agent 1 — R2 and R4: runtime configuration and model performance

Lead the canonical runtime/profile and model lifecycle investigation. Compare the real web application against direct Python replay, with identical model versions, configuration, corpus, budgets, prompts, and retrieval settings. Identify configuration drift, cold/warm costs, lock waits, duplicate inference, model residency, CPU worker framing, batch length, token budgets and reranker costs. Propose or implement non-overlapping changes for canonical configuration and bounded runtime performance. Preserve R1-B memory accounting, safe degradations, readiness and immutable runtime identity. Use real measurements instead of guessing thresholds. Do not run live models yourself; submit run plans to the lead.

### Agent 2 — R3: web and conversation overhead

Analyze authenticated request handling, polling, service binding, repeated document/integrity checks, transport, IdP/session resolution, database connections, reload, job scheduling and incremental context. Use correlated traces and isolate avoidable repetition. Improve request-local reuse or safe caching with explicit identity/revision/authorization keys, invalidation and bounded lifetime. Maintain default approved IdP recheck policy, revocation, current document permissions, final publication authorization, tenant isolation, immutable snapshots and correct quotas. Test authorization changes, concurrent requests, cancellation, saved conversation reopening and isolation.

### Agent 3 — R5: ingestion, extraction and index completeness

Trace missing answer information from original authorized PDFs through text/layout/table/OCR/image extraction, chunk formation, metadata, embeddings, persistence and indexes. Verify page and document provenance, indexing completeness, headers/row associations, units, captions, model/version parity, and embedding normalization. Fix generic weaknesses, using isolated corpus/index experiments and representative independent documents. Preserve existing indexes and documents; do not rebuild the active index without lead coordination. Provide before/after evidence of previously missing content, not just larger chunks or higher recall on fixtures.

### Agent 4 — R6: retrieval, reranking and context selection

Trace failing questions through query interpretation, follow-up resolution, lexical and dense retrieval, candidate fusion, reranking, ranking fallbacks, evidence expansion and context selection. Determine whether answer-bearing text/table rows are absent, misranked, truncated or dropped. Improve generic evidence selection and context packing while retaining ACL filtering, exact source/page links, bounded candidate/token budgets, and multilingual support. Design ablations and relevant retrieval metrics; coordinate with Agent 3 on extraction/index changes and Agent 5 on evidence interfaces. Do not tune to fixture answers or weaken grounding thresholds to manufacture a pass.

### Agent 5 — R7: generation, grounding and answer verification

Trace successful evidence retrieval through grounded generation and critic/validator decisions. Distinguish unsupported claims from false-negative verifier rejection, ambiguous questions, missing evidence, and legitimately unanswerable questions. Fix general extraction of relationships, qualifiers, negations, conditions, quantities and citation attribution. Require supported factual answers, legitimate clarification and safe abstention. Do not hard-code answer strings or bypass the critic. Add cases for unsupported facts, wrong citations, conflicting documents, follow-ups and genuine insufficient evidence. Coordinate with Agent 4 on context contracts.

### Agent 6 — R8: independent evaluation, regression and delivery evidence

Prepare frozen manifests, strict per-question rubrics with required facts, forbidden claims and source-page requirements, independent semantic reviews, negative controls, test selection, trace completeness checks and latency breakdowns. Review changes independently. Preserve failed/pending evidence and report cold/warm separately, p50/p95/max, answer and citation correctness, abstentions by cause, retrieval misses, degraded runs, memory minima and security regressions. Ensure test infrastructure failures are distinguished from application failures, not silently omitted. Prepare final integration test runner and report; the lead runs real qualification after integration.

## Scheduling and integration

1. All six can inspect evidence and prepare plans in parallel; lead establishes shared baseline and ownership. Do not require full live qualification before conducting useful offline analysis.
2. R2 establishes comparable configuration/evaluation and current failure attribution. R3/R4 can work on non-overlapping runtime and web concerns in parallel, with R5/R6/R7 offline diagnostic work. Integrate changes in dependency order: R2, R3/R4, extraction (R5), retrieval (R6), generation/grounding (R7). R8 prepares and reviews throughout.
3. Use small regression checks for each change. Run expensive real-model experiments sequentially with a single coordinator, isolated storage, preflight memory and frozen configuration. Prefer small discriminating experiments before the final larger run. Preserve all outcomes and trace coverage.
4. After integration, execute representative authenticated web checks (including reload, follow-up, cold and warm), direct replay, independent holdouts/fresh questions and authorized multimodal/multidocument cases, plus relevant security and functional regression tests. Use the approved metrics from project documents; explicitly compare the owner's approximately 10 s warm latency objective and applicable answer/citation targets with measured distributions. Do not declare semantic success from terminal states or keyword matches.
5. Lead reconciles the reports, records the change set and results in recovery status and changelog without overwriting existing contributors' entries, and stops at final human validation. Report any unmet target or unrun qualification clearly. A technically stable but inaccurate answer is not a quality pass.

## Configuration scope

`Start-RecoveryTeam.ps1` supplies session-local Codex CLI overrides: native agents enabled, up to six concurrent subagents, medium subagent reasoning, high lead reasoning, and an initial prompt referencing this brief. It inherits your configured model and permission profile; it does not grant additional permissions or alter global Codex settings. `-Preview` displays the launch parameters without starting a session. This is a team mission/role brief, not six independently installed custom-agent TOML definitions.
