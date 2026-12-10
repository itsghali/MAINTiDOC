"""Audit or compare P6-S3 variants on identical frozen candidate pools."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import mean

from maintidoc.retrieval_evaluation import compare, evaluate
from s3_data import (BASELINE, METHODS, OUTPUT, audit, candidate_pools, candidate_recall, digest,
                     frozen_inputs, load_split, mrr_at_10, require)
from s3_model import MODEL_ROOT, load_adaptation, load_base, score_rows, scoring_rows
from train_s3_reranker import write_json


HISTORICAL_HEAD = OUTPUT / "p6-s3-train-20261203T170036Z/summary.json"


def rank_comparison(cases, original, adapted):
    details = {}
    for case in cases:
        uid = case["id"]
        base, candidate = original[uid], adapted[uid]
        require(base["scores"].keys() == candidate["scores"].keys(), f"Non-identical candidate lists: {uid}")
        relevant = {key for key, grade in case["outputs"]["relevance"].items() if grade > 0}
        shifts = {key: candidate["scores"][key] - score for key, score in base["scores"].items()}
        ranks = [{key: i for i, key in enumerate(result["ranking"], 1) if key in relevant}
                 for result in (base, candidate)]
        details[uid] = {"ranking_changed": base["ranking"] != candidate["ranking"],
                        "top5_changed": base["ranking"][:5] != candidate["ranking"][:5],
                        "relevant_ranks": {"original": ranks[0], "adapted": ranks[1]},
                        "relevant_rank_changed": ranks[0] != ranks[1], "score_deltas": shifts}
    score_changes = [abs(value) for row in details.values() for value in row["score_deltas"].values()]
    return {"queries_with_changed_ranking": sum(row["ranking_changed"] for row in details.values()),
            "queries_with_changed_top5": sum(row["top5_changed"] for row in details.values()),
            "queries_with_changed_relevant_rank": sum(row["relevant_rank_changed"] for row in details.values()),
            "mean_absolute_score_change": mean(score_changes), "max_absolute_score_change": max(score_changes),
            "queries": details}


def pooled_first_stage(cases, pools, partition, rrf_k):
    results = {}
    for case in cases:
        uid = case["id"]
        scores = dict.fromkeys(pools[uid], 0.0)
        for method in METHODS:
            for rank, passage in enumerate(partition["predictions"][method][uid]["ranking"], 1):
                scores[passage] += 1 / (rrf_k + rank)
        results[uid] = {"ranking": sorted(scores, key=lambda uid: (-scores[uid], uid)), "scores": scores,
                        "latency_ms": 0.0}
    return results


def checkpoint(summary_path):
    summary = json.loads(summary_path.read_bytes())
    require(summary["status"] == "COMPLETE" and summary["series_3000_accessed"] is False
            and summary["excluded_sources_from_training"] == ["searchline_fr", "series_3000"],
            f"Invalid training summary: {summary_path}")
    best = summary["best"]
    require(best, f"Missing selected checkpoint: {summary_path}")
    return Path(best["checkpoint"]), best["epoch"], best.get("checkpoint_sha256"), best.get("state_sha256")


def score_variant(rows, device, max_length, summary_path=None):
    import torch

    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    model, tokenizer = load_base(device)
    proof = None
    if summary_path is not None:
        path, epoch, checksum, expected_state = checkpoint(summary_path)
        proof = load_adaptation(model, path, epoch, checksum)
        require(expected_state is None or proof["state_after"] == expected_state, "Selected adaptation state changed")
    predictions = score_rows(model, tokenizer, rows, max_length, 4, device)
    execution = {"device": torch.cuda.get_device_name(), "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
                 "peak_reserved_bytes": torch.cuda.max_memory_reserved(), "checkpoint_proof": proof}
    return predictions, execution


def review(args):
    from filelock import FileLock
    from importlib.metadata import version
    from maintidoc.security.outbound import helper_offline
    import torch

    helper_offline()
    root = MODEL_ROOT.resolve(strict=True)
    require(torch.cuda.is_available(), "CUDA is required for the comparative evaluation")
    device = torch.device("cuda")
    manifest, archived = frozen_inputs()
    split = "test" if args.historical_test else "validation"
    _, cases, corpus = load_split(manifest, split)
    partition = archived["partitions"][split]
    pools = candidate_pools(cases, partition)
    variants = {"original": None, "head_only": HISTORICAL_HEAD}
    max_length = 512
    if args.training_summary:
        selected = json.loads(args.training_summary.read_bytes())
        require(selected["selection_source"] == "searchline_fr" and selected["status"] == "COMPLETE"
                and selected["manifest_sha256"] == archived["manifest_sha256"]
                and selected["baseline_sha256"] == digest(BASELINE), "Corrective checkpoint has incompatible selection evidence")
        max_length = selected["config"]["max_length"]
        require(max_length in (256, 512), "Invalid selected sequence length")
        variants["corrective"] = args.training_summary
    rows = scoring_rows(cases, corpus, pools)
    predictions = {"no_reranker": pooled_first_stage(cases, pools, partition, archived["rrf_k"])}
    executions = {}
    with FileLock(str(root / "locks/maintidoc-gpu.lock"), timeout=60):
        for name, summary_path in variants.items():
            predictions[name], executions[name] = score_variant(rows, device, max_length, summary_path)

    evaluations = {name: evaluate(cases, result) for name, result in predictions.items()}
    metrics = {name: evaluation["global_metrics"] for name, evaluation in evaluations.items()}
    deltas = {name: compare(evaluations["original"], evaluation) for name, evaluation in evaluations.items()}
    for name, values in metrics.items():
        values["metrics"]["mrr10"] = mrr_at_10(cases, predictions[name])
    for name, values in deltas.items():
        values["mrr10"] = metrics[name]["metrics"]["mrr10"] - metrics["original"]["metrics"]["mrr10"]
    coverage = candidate_recall(partition)
    misses = set(coverage["no_relevant_in_union"])
    covered = [case for case in cases if case["id"] not in misses]
    conditional = {}
    if covered:
        for name, result in predictions.items():
            predictions_with_relevant = {case["id"]: result[case["id"]] for case in covered}
            conditional[name] = evaluate(covered, predictions_with_relevant)["global_metrics"]["metrics"]
            conditional[name]["mrr10"] = mrr_at_10(covered, predictions_with_relevant)
    metrics["no_reranker"].pop("latency_ms")  # Pooled archival rankings contain no new runtime measurement.
    result = {"status": "COMPLETE", "sprint": "P6-S3", "split": split,
              "scope": "historical benchmark, never model selection" if args.historical_test else "model selection only",
              "candidate_recall": coverage, "runtime_versions": {
                  name: version(name) for name in ("torch", "transformers")},
              "latency_scope": "tokenization and CUDA scoring to CPU per query, excluding loading and retrieval",
              "max_length": max_length, "batch_size": 4,
              "metrics": metrics, "metrics_where_relevant_candidate_available": conditional,
              "execution": executions, "predictions": predictions,
              "deltas": deltas,
              "query_comparisons": {name: rank_comparison(cases, predictions["original"], predictions[name])
                                    for name in variants if name != "original"}}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", action="store_true", help="Run the static archive and Honeywell data audit without CUDA")
    parser.add_argument("--training-summary", type=Path, help="Optional corrective training summary selected on Searchline")
    parser.add_argument("--historical-test", action="store_true", help="Evaluate the selected checkpoint on archived Series 3000")
    args = parser.parse_args()
    require(not args.audit or not (args.training_summary or args.historical_test), "Audit cannot be combined with scoring options")
    require(not args.historical_test or args.training_summary, "Historical evaluation requires an already selected checkpoint")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    name = "audit" if args.audit else "comparison"
    path = OUTPUT / f"corrective-{name}-{stamp}.json"
    try:
        result = audit() if args.audit else review(args)
    except Exception as error:
        write_json(path, {"status": "FAILED", "type": type(error).__name__, "detail": str(error)})
        print(f"[P6-S3] Failed report: {path}", flush=True)
        raise
    write_json(path, result)
    print(f"[P6-S3] {path}", flush=True)


if __name__ == "__main__":
    main()
