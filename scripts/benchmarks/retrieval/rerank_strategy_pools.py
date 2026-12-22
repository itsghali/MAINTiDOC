"""GPU-only completion of fixed text retrieval screening. Score only new pairs.

Existing dense/BGE-v2-m3 scores remain immutable and are checked against GPU anchors.
No parameter optimization, training, production implementation or model download.
"""
import argparse
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import hashlib
import json
import math
import os
import sys
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np

os.environ["HF_HOME"] = str(MODEL_ROOT / "huggingface")
os.environ["HF_HUB_CACHE"] = str(MODEL_ROOT / "huggingface/hub")
os.environ["SENTENCE_TRANSFORMERS_HOME"] = str(MODEL_ROOT / "sentence-transformers")

from screen_retrieval_strategy import ROOT, DATA, read_jsonl, sha, write_csv, load_functions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screening-dir", required=True)
    parser.add_argument("--model-path", default=str(MODEL_ROOT / "huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"))
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    screening, modelpath, out = Path(args.screening_dir).resolve(), Path(args.model_path).resolve(), Path(args.output_dir).resolve()
    model_root = MODEL_ROOT.resolve()
    if not Path(args.model_path).absolute().is_relative_to(model_root) or not modelpath.is_relative_to(model_root):
        parser.error(f"Model files must be addressed and physically stored under {model_root}")
    if out.exists():
        parser.error("Use a new output directory")
    if not modelpath.is_dir():
        parser.error("Pinned local model snapshot required")
    import torch
    from sentence_transformers import CrossEncoder

    assert torch.cuda.is_available(), "CUDA required; CPU fallback forbidden"
    previous = ROOT / "data/benchmarks/reranker/baseline/v2_m3_addition"
    oldmeta = json.loads((previous / "run_metadata.json").read_text(encoding="utf-8"))
    assert modelpath.name == "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
    weights_hash = sha(modelpath / "model.safetensors")
    assert weights_hash == "d9e3e081faff1eefb84019509b2f5558fd74c1a05a2c7db22f74174fcedb5286"
    validation = json.loads((screening / "validation.json").read_text(encoding="utf-8"))
    for rel, digest in validation["protected_files"].items():
        assert sha(ROOT / rel) == digest, rel
    protected = {str(p): sha(p) for p in [*screening.glob("*"), *previous.glob("*")] if p.is_file()}
    protocol = {
        "status": "PROPOSED / BENCHMARK_HYPOTHESIS", "candidate_budget": 20,
        "reranker": "BAAI/bge-reranker-v2-m3", "batch_size": 8, "dtype": "torch.float32",
        "max_length": 8192, "gpu_only": True, "reuse_existing_pair_scores": True,
        "anchor_queries": "First ten queries, first and last archived reranked candidates",
        "anchor_tolerance": {"atol": 1e-5, "rtol": 1e-4},
        "no_parameter_search": True, "training": False,
        "recommendation_rule": "Do not replace incumbent on first-stage recall alone. Require supported post-rerank quality benefit and review language/OCR failures; uncertain evidence retains incumbent. No automatic formal gate approval.",
        "timing_scope": "Only new-pair scoring, not comparable full-pipeline latency"
    }
    out.mkdir(parents=True)
    (out / "protocol.json").write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    units = {u["unit_id"]: u for u in read_jsonl(DATA / "corpus_units.jsonl")}
    queries = read_jsonl(DATA / "queries.jsonl")
    pools = {r["query_id"]: r["pools"] for r in read_jsonl(screening / "candidate_pools.jsonl")}
    old = {r["query_id"]: r for r in read_jsonl(previous / "rankings_bge-reranker-v2-m3.jsonl")}
    cache = {(qid, uid): score for qid, r in old.items() for uid, score in zip(r["top_20_units"], r["top_20_scores"])}
    functions = {"math": math, "np": np}
    load_functions(ROOT / "scripts/benchmarks/reranker/run_reranker_benchmark.py", {"compute_dcg", "evaluate_query"}, functions)
    load_functions(ROOT / "scripts/benchmarks/reranker/compute_reranker_statistics.py", {"paired_bootstrap"}, functions)
    evaluate, bootstrap = functions["evaluate_query"], functions["paired_bootstrap"]
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    start = time.perf_counter()
    model = CrossEncoder(str(modelpath), device="cuda", local_files_only=True)
    assert all(p.device.type == "cuda" and p.dtype == torch.float32 for p in model.model.parameters())
    assert model.max_length == 8192
    torch.cuda.synchronize()
    load_sec = time.perf_counter() - start
    anchor_pairs, anchor_expected, anchor_ids = [], [], []
    for q in queries[:10]:
        qid = q["query_id"]
        for uid in (old[qid]["top_20_units"][0], old[qid]["top_20_units"][-1]):
            anchor_pairs.append([q["query_text"], units[uid]["text"]])
            anchor_expected.append(cache[qid, uid])
            anchor_ids.append([qid, uid])
    actual = np.asarray(model.predict(anchor_pairs, batch_size=8, show_progress_bar=False))
    assert np.allclose(actual, anchor_expected, atol=1e-5, rtol=1e-4), "Historical scores not reproducible; do not mix cache"
    print(f"GPU anchors verified: {len(actual)}; max absolute difference {np.max(np.abs(actual-anchor_expected)):.9g}", flush=True)
    new_scores, timings, rankings = [], [], []
    for i, q in enumerate(queries):
        qid = q["query_id"]
        missing = sorted({uid for pool in pools[qid].values() for uid in pool if (qid, uid) not in cache})
        if missing:
            pairs = [[q["query_text"], units[uid]["text"]] for uid in missing]
            torch.cuda.synchronize()
            start = time.perf_counter()
            values = np.asarray(model.predict(pairs, batch_size=8, show_progress_bar=False))
            torch.cuda.synchronize()
            elapsed = time.perf_counter() - start
            assert np.isfinite(values).all()
            timings.append({"query_id": qid, "new_pairs": len(missing), "new_scoring_ms": elapsed * 1000})
            for uid, score in zip(missing, values.tolist()):
                cache[qid, uid] = score
                new_scores.append({"query_id": qid, "unit_id": uid, "score": score})
        for method, pool in pools[qid].items():
            # Keep stage-1 order for exact score ties, matching the original benchmark.
            ranked = sorted(pool, key=lambda uid: -cache[qid, uid])
            metrics = evaluate(ranked, q["relevant_units"])
            if method == "dense":
                assert ranked == old[qid]["top_20_units"]
                for key, value in metrics.items():
                    assert math.isclose(value, old[qid]["metrics"][key], abs_tol=1e-12)
            rankings.append({"query_id": qid, "method": method + "_reranked", "units": ranked,
                             "scores": [cache[qid, uid] for uid in ranked], "metrics": metrics})
        if (i + 1) % 25 == 0:
            print(f"Completed {i+1}/{len(queries)} queries; new pairs {len(new_scores)}", flush=True)
    by_method = {m: {r["query_id"]: r for r in rankings if r["method"] == m}
                 for m in sorted({r["method"] for r in rankings})}
    metrics = validation["protocol"]["evaluation"]["metrics"]
    summaries = []
    for method, rows in by_method.items():
        for label, qids in validation["slices"].items():
            if qids:
                summaries.append({"method": method, "slice": label, "count": len(qids),
                                  **{m: float(np.mean([rows[qid]["metrics"][m] for qid in qids])) for m in metrics}})
    stats = []
    for method in ("bm25_reranked", "dense_bm25_rrf60_reranked"):
        for metric in metrics:
            diffs = [by_method[method][q["query_id"]]["metrics"][metric] - by_method["dense_reranked"][q["query_id"]]["metrics"][metric] for q in queries]
            delta, low, high = bootstrap(diffs, n_resamples=2000, ci_level=.95, seed=42)
            stats.append({"method": method, "reference": "dense_reranked", "metric": metric,
                          "delta": delta, "ci95_low": low, "ci95_high": high})
    for name, rows in (("rankings.jsonl", rankings), ("new_pair_scores.jsonl", new_scores)):
        (out / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    write_csv(out / "summary.csv", summaries)
    write_csv(out / "paired_bootstrap.csv", stats)
    write_csv(out / "new_pair_timing.csv", timings)
    assert all(sha(Path(p)) == digest for p, digest in protected.items())
    assert all(sha(ROOT / p) == digest for p, digest in validation["protected_files"].items())
    metadata = {"protocol": protocol, "gpu": torch.cuda.get_device_name(), "cuda": torch.version.cuda,
                "versions": {name: version(name) for name in ("torch", "sentence-transformers", "transformers", "numpy")},
                "model_path": str(modelpath), "weights_sha256": weights_hash,
                "anchor_count": len(actual), "anchor_ids": anchor_ids,
                "anchor_max_abs_difference": float(np.max(np.abs(actual-anchor_expected))),
                "new_pairs_scored": len(new_scores), "archived_pairs_available": 3100,
                "load_sec": load_sec, "peak_allocated_mib": torch.cuda.max_memory_allocated() / 1024**2,
                "peak_reserved_mib": torch.cuda.max_memory_reserved() / 1024**2,
                "tf32_matmul": torch.backends.cuda.matmul.allow_tf32, "tf32_cudnn": torch.backends.cudnn.allow_tf32,
                "protected_inputs": protected, "all_protected_inputs_unchanged": True,
                "dense_baseline_155_rankings_exactly_reproduced_from_cache": True,
                "training": False, "production_code_modified": False, "oom_occurred": False,
                "whole_stack_coexistence_tested": False, "historical_run_metadata": oldmeta}
    (out / "validation.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps([r for r in summaries if r["slice"] == "all"], indent=2))
    print("PASS: historical inputs unchanged; 155 dense reranked rankings preserved; no training.")


if __name__ == "__main__":
    main()
