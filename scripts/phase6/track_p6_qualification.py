"""Register a preserved Phase 6 result and its local evidence in MLflow."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

import mlflow
from mlflow import MlflowClient


def numeric_leaves(data, prefix=""):
    for name, value in data.items():
        safe = re.sub(r"[^A-Za-z0-9_. /-]", "_", name)
        if safe != name:
            safe += "_" + hashlib.sha256(name.encode()).hexdigest()[:8]
        key = f"{prefix}.{safe}" if prefix else safe
        if isinstance(value, dict):
            yield from numeric_leaves(value, key)
        elif type(value) in (int, float) and math.isfinite(value):
            yield key, value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--artifact", type=Path, action="append", default=[])
    args = parser.parse_args()
    attachments = [args.metrics, *args.artifact]
    for path in attachments:
        if not path.is_file():
            parser.error(f"Evidence file required: {path}")
    fingerprints = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in attachments}
    stamp = hashlib.sha256(json.dumps(fingerprints, sort_keys=True).encode()).hexdigest()
    document = json.loads(args.metrics.read_bytes())
    store = args.store.resolve()
    store.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(store.as_uri())
    experiment = mlflow.set_experiment("MAINTiDOC Phase 6")
    client = MlflowClient()
    previous = client.search_runs([experiment.experiment_id],
                                  f"tags.evidence_sha256 = '{stamp}' AND attributes.status = 'FINISHED'")
    if previous:
        run_id = previous[0].info.run_id
    else:
        with mlflow.start_run(run_name=args.label) as active:
            run_id = active.info.run_id
            mlflow.set_tags({"evidence_sha256": stamp, "provenance": "local recorded evidence"})
            for field in ("manifest_sha256", "head", "git_revision", "status", "split", "scope",
                          "max_length", "batch_size", "model", "application_diff_sha256"):
                value = document.get(field)
                if isinstance(value, (str, int, float)):
                    mlflow.log_param(field, value)
            for path in args.artifact:
                if path.name == "revision.json":
                    revision = json.loads(path.read_bytes())
                    mlflow.log_param("recorded_git_head", revision["head"])
                    mlflow.log_param("application_diff_sha256", revision["application_diff_sha256"])
            tables = {key: document[key] for key in ("total", "metrics", "execution", "deltas",
                                                      "by_category", "by_modality") if key in document}
            for i, path in enumerate(attachments):
                mlflow.log_artifact(str(path), f"evidence/{i:02d}")
            mlflow.log_dict(fingerprints, "evidence/sha256.json")
            mlflow.log_metrics(dict(numeric_leaves(tables or document)))
    saved = client.get_run(run_id)
    print(json.dumps({"tracking_uri": store.as_uri(), "experiment_id": experiment.experiment_id,
                      "run_id": run_id, "logged_numeric_metrics": len(saved.data.metrics),
                      "evidence_sha256": stamp, "status": saved.info.status}, indent=2))


if __name__ == "__main__":
    main()
