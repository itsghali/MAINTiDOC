# R8 qualification handoff

R8 is open. Final human acceptance remains separate. Only the recovery lead starts live models, servers, browser runs, or writes isolated run artifacts.

## Frozen sets

`r8_frozen_sources_v1.json` records SHA-256 for the existing 50-case qualification set, 12-case untouched holdout, 24 fresh cases, six cross-document cases, photo controls, and R1-B representative fixtures. Verify hashes before every comparison. Holdout and fresh sets are evaluation only; never use their answers to tune runtime behavior. The Phase 6 manifests are reference rubrics, not directly compatible with the R1-B web `CasesFile` shape. The lead must prepare a separately reviewed web mapping with required facts, forbidden claims, decisions, source pages, and document access. Freeze its hash before running.

## Lead-run order

1. Freeze code/runtime/profile/model versions, source and index revisions, prompts, web case mapping, and run configuration. Record the ordinary policy and isolated qualification policy separately. Verify TEST_ONLY runtime and authorized indexed documents. Preserve the 12-request ordinary quota.
2. Preflight Windows free commit and existing Ollama/model processes. Run one isolated authenticated web set at a time using `Run-R1BValidation.ps1`. Do not compete with an existing model process or bypass R1-B admission. Retain failed and aborted run directories.
3. Run direct Python replay with the same model, corpus, prompts, retrieval settings and budgets. Keep web and direct latency populations separate. Include cold, warming, warm, idle/reuse, reload, follow-up, photo, cross-document, conflicting, unanswerable, wrong-citation and authorization controls where the frozen sets permit them.
4. Run targeted tests plus functional and security regression and frontend build. Record one `regressions.json` per run: `{"suites":[{"category":"security","status":"PASS","passed":0,"failed":0,"errors":0},{"category":"functional","status":"PASS","passed":0,"failed":0,"errors":0},{"category":"frontend","status":"PASS","passed":0,"failed":0,"errors":0}]}`. Populate actual counts; report infrastructure errors separately, never omit them.
5. Create review template from each `browser-capture.json`. An independent reviewer checks every claim against its exact cited evidence, source page, question and any conflicting evidence. Fill `reviewer_type`, `reviewer`, `claims_reviewed`, `semantic_support_ok`, and every `claim_reviews` verdict with rationale. A review for another answer or changed evidence is rejected by `answer_sha256`.
6. Generate R8 report. Inspect every blocker and individual failure. Compare answer accuracy with ≥90%, citation precision with ≥90%, and warm p50/p95/max with the owner's approximately 10 s objective. Do not call terminal state or keyword match a quality pass. Publish all failures and incomplete checks. Human validates the final package; no sprint closure is implied.

```powershell
$env:PYTHONPATH = 'src;.;scripts/phase7/recovery'
.venv/Scripts/python scripts/phase7/recovery/r8_qualification.py --run-dir <isolated-run-dir> --cases <frozen-web-cases.json> --template <isolated-run-dir>/r8-review-template.json
.venv/Scripts/python scripts/phase7/recovery/r8_qualification.py --run-dir <isolated-run-dir> --cases <frozen-web-cases.json> --reviews <isolated-run-dir>/r8-bound-reviews.json --frozen scripts/phase7/recovery/r8_frozen_sources_v1.json --regressions <isolated-run-dir>/regressions.json --output <isolated-run-dir>/r8-report.json
```

The reporter reads existing artifacts only. `NOT_QUALIFIED` covers missing cases, traces, review, runtime/reload verification, memory timeline, regressions, or unmet measured targets. `READY_FOR_HUMAN_REVIEW` is a technical handoff, never owner acceptance. The current R1-B reviews are historical and lack answer digests; they cannot be reused as bound R8 reviews.
