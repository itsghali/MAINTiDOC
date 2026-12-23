# ADR-035 — Observability Metrics & Dashboard Stack (Supersedes ADR-016 `TBD`)

**Status:** **ACCEPTED** by the owner on 2026-12-23 (P7-S4, P06, `CHG-0510`).
**Supersedes:** The `TBD` metrics and dashboard backend placeholder in `ADR-016` (`docs/transversal/technical_architecture/technology_choices.md`).
**Provenance & Normative Force:** `DERIVED` (`FROM PDF §9, §10, §11, §14` — execution budgets, citation/latency monitoring, MLflow traceability, demo point 7) / `OPTIONAL-CANDIDATE` (specific dashboard tooling is a local architectural choice, not mandated by the PDF).

## Decision

1. **Metrics exposition (`src/maintidoc/metrics.py`):**
   - Expose twelve content-free Prometheus text-format (`0.0.4`) metrics from existing `maintidoc.observability` spans and non-P04 hooks on an opt-in, loopback-only HTTP server (`127.0.0.1`, default port `9108`, disabled unless `MAINTIDOC_METRICS_ENABLED=1`).
   - Strict bounded-enum allowlists on every label (`route`, `decision`, `stage`, `reason`); user questions, subjects, emails, equipment IDs, document titles, and secrets are forbidden in labels.

2. **Dashboard stack (`docker/observability.compose.yaml`, profile `observability`):**
   - Adopt **Option (a)**: opt-in **Prometheus + Grafana** under Docker Compose profile `observability`, bound strictly to `127.0.0.1` (`19090` Prometheus, `13000` Grafana), with one provisioned dashboard (`docker/observability/grafana/dashboards/maintidoc-overview.json`) and no hardcoded credentials (`GRAFANA_ADMIN_PASSWORD` required from environment).
   - Pin both images to their locally cached digests (`prom/prometheus:v3.2.1` and `grafana/grafana:11.6.0`), enforce `mem_limit: 256m` per container, `cap_drop: ["ALL"]`, `no-new-privileges:true`, and 24-hour / 256 MB Prometheus TSDB retention.

3. **MLflow tracking (`src/maintidoc/tracking.py`):**
   - Extend the existing Phase 6 local MLflow store (`data/phase6/mlruns`, `data/phase6/.mlflow-env`, `mlflow-skinny 3.3.2`) by writing Phase 7 / P10 runs to a separate experiment (`MAINTiDOC Phase 7`), leaving `MAINTiDOC Phase 6` strictly untouched.

## Alternative Considered and Not Selected

- **Option (b) — No new containers; read-only metrics page deferred to P08:** 0 MB extra disk and RAM, but leaves P7-S4 without a visual monitoring dashboard for demo point 7 (*FROM PDF §14*).

## Measured Resource Footprint

- **Pre-cached Docker image disk footprint (measured 2026-12-23 via `docker images` / `docker image inspect`):**
  - `prom/prometheus:v3.2.1` (`@sha256:6927e091...`): 415 MB virtual / 116.8 MB OCI layers (already cached locally → **0 MB additional download**).
  - `grafana/grafana:11.6.0` (`@sha256:62d2b9d2...`): 873 MB virtual / 181.1 MB OCI layers (already cached locally → **0 MB additional download**).
- **Live runtime RAM / volume disk cost (measured 2026-12-23 via `docker stats --no-stream` and `du -sb`, evidence `data/phase7/s4/p06/live-20261223T164502Z/observability-resources.json`):**
  - `maintidoc-observability-prometheus-1`: **22.39 MiB RAM** (8.74 % of `256m` cap), `/prometheus` volume **41,384 bytes (~40.4 KiB)**.
  - `maintidoc-observability-grafana-1`: **80.16 MiB RAM** (31.31 % of `256m` cap), `/var/lib/grafana` volume **30,893,287 bytes (~29.46 MiB)**.
  - **Combined live overhead:** **102.55 MiB RAM** (~0.10 GiB) and **~29.5 MiB runtime volume disk** while active; **0 MiB** when the opt-in `observability` profile is stopped.

## Limits & Post-P04 Follow-ups

- Because P04 runs in parallel on `src/maintidoc/security/{api,web,tickets,http,privacy,governance}.py` and `src/maintidoc/maintenance/{creation,ticket_demo}.py`, those files were not modified in P06:
  - `maintidoc_tickets_created_total` and MCP-side `maintidoc_ticket_approval_refusals_total` are wired via `src/maintidoc/maintenance/client.py`; in-process pre-MCP refusals in `creation.py` / `tickets.py` are **to wire after the P04 merge**.
  - `maintidoc_admission_rejections_total` is wired for memory admission (`runtime.memory_admission`) and job reservation (`job.reserve`) via `observability.py` span hooks; standalone `Governance.reserve()` rejections outside `job.reserve` are **to wire after the P04 merge**.
