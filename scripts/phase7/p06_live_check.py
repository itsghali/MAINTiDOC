"""P06 (P7-S4) live observability check helper: scrape /metrics and log one MLflow run.

Run only after owner approval of the live-check gate and confirmation that P04's
live run has finished. Never touches main folder paths; writes evidence solely
under the supplied output directory (default data/phase7/s4/p06/).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

from maintidoc.tracking import DEFAULT_EXPERIMENT_NAME, DEFAULT_MLFLOW_STORE_REL, log_mlflow_run

REQUIRED_METRIC_NAMES = (
    "maintidoc_request_duration_seconds",
    "maintidoc_stage_duration_seconds",
    "maintidoc_gpu_memory_used_bytes",
    "maintidoc_gpu_inference_concurrency",
    "maintidoc_vlm_calls_per_request",
    "maintidoc_mcp_calls_per_request",
    "maintidoc_verdicts_total",
    "maintidoc_citations_verified_ratio",
    "maintidoc_reranker_degraded_total",
    "maintidoc_admission_rejections_total",
    "maintidoc_tickets_created_total",
    "maintidoc_ticket_approval_refusals_total",
)


def scrape_metrics(url: str) -> str:
    with urllib.request.urlopen(url, timeout=5) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Unexpected HTTP status {resp.status} from {url}")
        return resp.read().decode("utf-8")


def parse_scalar_metrics(prometheus_text: str) -> dict[str, float]:
    values: dict[str, float] = {}
    for line in prometheus_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.rsplit(" ", 1)
        if len(parts) != 2:
            continue
        metric_key, raw_val = parts
        try:
            num = float(raw_val)
        except ValueError:
            continue
        if metric_key in {
            "maintidoc_gpu_memory_used_bytes",
            "maintidoc_gpu_inference_concurrency",
            "maintidoc_citations_verified_ratio",
            "maintidoc_reranker_degraded_total",
            "maintidoc_tickets_created_total",
            "maintidoc_vlm_calls_per_request_sum",
            "maintidoc_vlm_calls_per_request_count",
            "maintidoc_mcp_calls_per_request_sum",
            "maintidoc_mcp_calls_per_request_count",
        }:
            values[metric_key] = num
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics-url", default="http://127.0.0.1:9108/metrics")
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--mlflow-store", type=Path, default=None)
    parser.add_argument("--experiment", default=DEFAULT_EXPERIMENT_NAME)
    parser.add_argument("--run-name", default=None)
    parser.add_argument("--wall-seconds", type=float, default=None)
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out_dir or (repo_root / "data" / "phase7" / "s4" / "p06" / f"live-{ts}")
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_metrics = scrape_metrics(args.metrics_url)
    present = {name: (f"# TYPE {name} " in raw_metrics) for name in REQUIRED_METRIC_NAMES}
    missing = [name for name, ok in present.items() if not ok]
    if missing:
        raise RuntimeError(f"Missing Prometheus metrics in scrape: {missing}")

    scrape_path = out_dir / "metrics-scrape.txt"
    scrape_path.write_text(raw_metrics, encoding="utf-8")

    scalars = parse_scalar_metrics(raw_metrics)
    if args.wall_seconds is not None:
        scalars["live_question_wall_seconds"] = float(args.wall_seconds)

    summary = {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "metrics_url": args.metrics_url,
        "metrics_scrape_sha256": hashlib.sha256(scrape_path.read_bytes()).hexdigest(),
        "all_twelve_present": True,
        "scalars": scalars,
    }
    summary_path = out_dir / "metrics-summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    store_path = args.mlflow_store or (repo_root / DEFAULT_MLFLOW_STORE_REL)
    run_info = log_mlflow_run(
        run_name=args.run_name or f"p06-live-check-{ts}",
        metrics=scalars,
        repo_root=repo_root,
        store_path=store_path,
        experiment_name=args.experiment,
        artifacts=[scrape_path, summary_path],
        tags={"sprint": "P7-S4", "prompt": "P06", "run_kind": "live_check"},
    )
    mlflow_path = out_dir / "mlflow-run.json"
    mlflow_path.write_text(json.dumps(run_info, indent=2), encoding="utf-8")
    print(json.dumps({"out_dir": str(out_dir), "summary": summary, "mlflow": run_info}, indent=2))


if __name__ == "__main__":
    main()
