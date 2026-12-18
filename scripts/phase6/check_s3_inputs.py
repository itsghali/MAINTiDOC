"""Verify the frozen inputs for P6-S3 without training a model."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from subprocess import TimeoutExpired

from run_s2_dataset_baseline import CUTOFF, DEFAULT_DATASET, METHODS, RRF_K, load_benchmark
from run_s2_lexical_pilot import ROOT, require
from run_s2_reranker_pilot import (
    MODEL_PATH, MODEL_REVISION, MODEL_SHA256, OUTPUT_DIR, RUNTIME, run_cuda_worker, verify_weights,
)


CLOSURE = OUTPUT_DIR / "closure-approval.json"
OPENING = ROOT / "data/phase6/s3/opening-approval.json"
BASELINE = OUTPUT_DIR / "dataset-v2-baseline-cuda-20261203T110848553134Z.json"


def read_verified_json(path, expected_sha256):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected_sha256, f"Checksum changed for {path.name}")
    return json.loads(raw)


def check_inputs():
    opening = json.loads(OPENING.read_bytes())
    closure = read_verified_json(CLOSURE, opening["previous_sprint_closure_sha256"])
    evidence_hashes = closure["evidence_sha256"]
    manifest_path = DEFAULT_DATASET / "manifest.json"
    manifest_sha = evidence_hashes[manifest_path.relative_to(ROOT).as_posix()]
    manifest = read_verified_json(manifest_path, manifest_sha)
    baseline_sha = evidence_hashes[BASELINE.relative_to(ROOT).as_posix()]
    baseline = read_verified_json(BASELINE, baseline_sha)
    require(baseline["status"] == "COMPLETE" and baseline["manifest_sha256"] == manifest_sha
            and baseline["partition_files"] == manifest["partitions"], "Baseline and dataset differ")
    require(baseline["cutoff"] == CUTOFF and baseline["rrf_k"] == RRF_K, "Retrieval settings changed")
    reranker = baseline["models"]["reranker"]
    require(reranker["revision"] == MODEL_REVISION and reranker["sha256"] == MODEL_SHA256,
            "The base reranker differs from the P6-S2 reranker")

    datasets, corpora, evidence = load_benchmark(DEFAULT_DATASET)
    pool_counts = {}
    for split, cases in datasets.items():
        archived = baseline["partitions"][split]
        require(archived["questions"] == cases, f"{split}: archived questions or judgments changed")
        expected_ids = {case["id"] for case in cases}
        predictions = archived["predictions"]
        for method in METHODS:
            original, reranked = predictions[method], predictions[f"{method}_reranked"]
            require(original.keys() == reranked.keys() == expected_ids, f"{split}/{method}: missing predictions")
            for case_id, row in original.items():
                pool = row["ranking"]
                ranked = reranked[case_id]
                require(len(pool) <= CUTOFF and len(set(pool)) == len(pool)
                        and set(pool) <= corpora[split].keys() and ranked["input_ranking"] == pool
                        and len(ranked["ranking"]) == len(pool) and set(ranked["ranking"]) == set(pool),
                        f"{split}/{method}/{case_id}: candidate pool changed")
        pool_counts[split] = len(cases) * len(METHODS)

    return {"status": "FROZEN_INPUTS_VERIFIED", "manifest_sha256": manifest_sha, "baseline_sha256": baseline_sha,
            "dataset": evidence["dataset_checks"], "candidate_lists_by_partition": pool_counts,
            "reranker": reranker, "adaptation_source_use_confirmed_in_opening": opening["adaptation_source_use_confirmed"]}


def run_synthetic_probe(reranker):
    runtime = json.loads(RUNTIME.read_bytes())
    request = {"path": str(MODEL_PATH), "versions": runtime["versions"], "max_length": reranker["max_length"]}
    responses = run_cuda_worker(runtime, [request], [str(Path(__file__).with_name("probe_s3_cuda.py"))],
                                "one synthetic reranker optimization step", sprint="P6-S3")
    require(len(responses) == 1, "Unexpected synthetic probe response count")
    result = responses[0]
    require(result["status"] == "SYNTHETIC_STEP_PASSED", result.get("error", "Synthetic step failed"))
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = OPENING.with_name(f"synthetic-cuda-{timestamp}.json")
    report = {"sprint": "P6-S3", "reranker": reranker, "runtime_versions": runtime["versions"], **result}
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return str(path), report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-model", action="store_true", help="Also verify the local reranker weight file")
    parser.add_argument("--probe-cuda", action="store_true", help="Verify weights and run one synthetic CUDA step")
    args = parser.parse_args()
    report = check_inputs()
    if args.check_model or args.probe_cuda:
        try:
            verify_weights()
        except (OSError, ValueError) as error:
            parser.exit(1, f"Frozen inputs verified. Could not verify the local reranker weights: {error}\n")
        report["local_weights_verified"] = True
    if args.probe_cuda:
        try:
            path, result = run_synthetic_probe(report["reranker"])
        except (OSError, ValueError, TimeoutExpired) as error:
            parser.exit(1, f"Synthetic CUDA probe failed: {error}\n")
        report["synthetic_cuda"] = {"report": path, **result}
    print(json.dumps(report, indent=2))
