# R2 | Documentary configuration and controlled comparison

## Execution boundaries

| Entry point | RAG profile and implementation | Boundary / limitation |
|---|---|---|
| Authenticated Web: serve_s2 -> security.web -> Documentary | Shared resolver, interactive default, ScopedApp -> ask_workflow | Keycloak, authorization, quotas and source checks remain in place. |
| React client | The Web server decides inference configuration | Polling and display are Web overhead, not a ranking setting. |
| Local Streamlit demonstration | Explicit MAINTIDOC_DOCUMENTARY_PROFILE uses the shared adapter; ordinary unprofiled launch remains legacy | Local-owner document access must not be treated as equivalent to a governed Web principal. |
| Direct P6 qualification runner | Shared resolver, ScopedApp and common evidence-budget helper; generic-comparison default for the historical runner | Uses an isolated fixed corpus and a synthetic reader, not the live Web principal or index. Its latency is not Web parity evidence. |
| Windows Desktop / Tauri | No shipped Tauri integration in this checkout | Do not claim desktop parity or implement a new desktop client under R2. |

## Policy and rollback

Explicit process values override the named defaults; the Web launcher's private
runtime JSON overrides ambient process values; an explicit direct CLI profile
overrides the ambient profile name. An individual flag remains an explicit
override in either entry point. Start each comparison in a new process.
Interactive keeps generic ranking off by default. Generic-comparison opts in
to generic ranking, compact generation, linked quotes and its evidence budget.
Legacy selects the original, unoptimized inference defaults. Use an explicit
clean profile environment when rolling back; old overrides otherwise still apply.
Startup/warmup orchestration is separate: the Web launcher enables prewarm
unless explicitly disabled, while the direct runner's startup preload is a
command-line action. Record the actual preload state instead of inferring it
from a profile name alone.

The resolver rejects unsupported booleans, model runtime, idle retention,
reranker batch size and incompatible generic/candidate combinations before
loading the assistant. Effective CPU thread settings, model root, reranker
batch, VLM, and inference flags contribute to the stable fingerprint. Existing
worker allowlisting still carries only applicable deployment settings, with no
auth secrets. Matching fingerprints are necessary, not sufficient: compare
actual model revisions, worker placement, authorized index/document hashes,
prompt source and the same case/attachment manifest. Runtime identity continues
to reject incompatible saved sessions, including configurations that differ.

At present, both candidate profiles request a 4,096-token routing budget;
ordinary text routing allows three pages and generic documentary routing
allows five. Concrete candidate counts, passage counts and rerank representation
are implementation- and corpus-dependent, not guaranteed by the profile label.
Do not change models, ranking depths, security policy or indexes merely to
equalize a diagnostic.

## Commands

Read-only phase 6 profile probe, without services:
```powershell
.venv/Scripts/python -B scripts/phase6/run_p6s4_qualification.py candidate --documentary-profile interactive --profile-only
```

For a Web A/B comparison use separate R1-B run IDs and identical run inputs,
with -Set MAINTIDOC_DOCUMENTARY_PROFILE=interactive or generic-comparison.
Preserve the TEST_ONLY account, exact question and source versions, same
hardware and both original runs. Use the same startup and residency protocol;
exclude cold startup and report it separately. Compare authenticated Web arms
first. Do not compare timings against the Phase 6 direct corpus until the
source/index and real authorization boundary match. Independent citation and
answer review remain required; no automatic profile promotion.
