import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
os.environ["HF_HOME"] = str(MODEL_ROOT / "huggingface")
os.environ["HF_HUB_CACHE"] = str(MODEL_ROOT / "huggingface/hub")
os.environ["SENTENCE_TRANSFORMERS_HOME"] = str(MODEL_ROOT / "sentence-transformers")
import gc
import time
import json
import math
import argparse
from pathlib import Path
from importlib.metadata import version
import numpy as np
import pandas as pd
import torch
from sentence_transformers import CrossEncoder

# ---------------------------------------------------------
# Mandatory GPU Enforcement
# ---------------------------------------------------------
assert torch.cuda.is_available(), "CUDA is REQUIRED! CPU execution is strictly forbidden."
device = torch.device("cuda")
gpu_name = torch.cuda.get_device_name(device)
print(f"[GPU ENFORCEMENT] Device: {device} ({gpu_name})")
print(f"[GPU ENFORCEMENT] Total VRAM: {torch.cuda.get_device_properties(device).total_memory / (1024**3):.2f} GB")

# ---------------------------------------------------------
# Path Definitions
# ---------------------------------------------------------
BASE_DIR = str(Path(__file__).resolve().parents[3])
EMB_BENCH_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "multidoc_confirmation")
CORPUS_PATH = os.path.join(EMB_BENCH_DIR, "corpus_units.jsonl")
QUERIES_PATH = os.path.join(EMB_BENCH_DIR, "queries.jsonl")
DOCS_PATH = os.path.join(EMB_BENCH_DIR, "documents.json")
BGE_M3_RANKINGS_PATH = os.path.join(EMB_BENCH_DIR, "results", "rankings_bge-m3.jsonl")

OUTPUT_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "reranker", "baseline", "results")

# ---------------------------------------------------------
# Candidate Rerankers
# ---------------------------------------------------------
CANDIDATES = [
    {
        "id": "no_reranker",
        "slug": "no_reranker",
        "name": "No Reranker (BGE-M3 baseline)",
        "type": "baseline",
        "path": None,
        "batch_size": 0
    },
    {
        "id": "cross-encoder/ms-marco-MiniLM-L-6-v2",
        "slug": "ms-marco-MiniLM-L-6-v2",
        "name": "MS-MARCO-MiniLM-L-6-v2 (English Baseline)",
        "type": "cross-encoder",
        "path": str(MODEL_ROOT / "rerankers/ms-marco-MiniLM-L-6-v2"),
        "batch_size": 32
    },
    {
        "id": "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
        "slug": "mmarco-mMiniLMv2-L12-H384-v1",
        "name": "mMARCO-mMiniLMv2-L12-H384-v1 (Multilingual)",
        "type": "cross-encoder",
        "path": str(MODEL_ROOT / "huggingface/hub/models--cross-encoder--mmarco-mMiniLMv2-L12-H384-v1/snapshots/1427fd652930e4ba29e8149678df786c240d8825"),
        "batch_size": 32
    },
    {
        "id": "BAAI/bge-reranker-base",
        "slug": "bge-reranker-base",
        "name": "BGE-Reranker-Base (Chinese / English)",
        "type": "cross-encoder",
        "path": str(MODEL_ROOT / "rerankers/bge-reranker-base"),
        "batch_size": 32
    },
    {
        "id": "BAAI/bge-reranker-v2-m3",
        "slug": "bge-reranker-v2-m3",
        "name": "BGE-Reranker-v2-m3 (Multilingual)",
        "type": "cross-encoder",
        "path": str(MODEL_ROOT / "huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"),
        "batch_size": 8
    }
]

parser = argparse.ArgumentParser(description="GPU-only reranker benchmark; --only avoids rerunning stored methods.")
parser.add_argument("--only", choices=[c["slug"] for c in CANDIDATES], required=True)
parser.add_argument("--model-path", help="Pinned local model snapshot")
parser.add_argument("--batch-size", type=int)
parser.add_argument("--output-dir", required=True, help="New output directory; existing results are never overwritten")
args = parser.parse_args()
CANDIDATES = [c for c in CANDIDATES if c["slug"] == args.only]
if args.model_path:
    CANDIDATES[0]["path"] = args.model_path
model_root = MODEL_ROOT.resolve()
for candidate in CANDIDATES:
    if candidate["path"] is not None:
        supplied_path = Path(candidate["path"]).absolute()
        resolved_path = supplied_path.resolve()
        if not supplied_path.is_relative_to(model_root) or not resolved_path.is_relative_to(model_root):
            parser.error(f"Model files must be addressed and physically stored under {model_root}")
        if not resolved_path.is_dir():
            parser.error(f"Local model missing under {model_root}: {resolved_path}")
        candidate["path"] = str(resolved_path)
if args.batch_size is not None:
    if args.batch_size < 1:
        parser.error("batch size must be positive")
    CANDIDATES[0]["batch_size"] = args.batch_size
OUTPUT_DIR = str(Path(args.output_dir).resolve())
if Path(OUTPUT_DIR).exists() and any(Path(OUTPUT_DIR).iterdir()):
    parser.error("Output directory must be empty; preserve existing measurements")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------------------------------------------------------
# Load Corpus and Queries
# ---------------------------------------------------------
with open(DOCS_PATH, "r", encoding="utf-8") as f:
    DOCS = json.load(f)

corpus_units = {}
with open(CORPUS_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            u = json.loads(line)
            corpus_units[u["unit_id"]] = u

queries = []
with open(QUERIES_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            queries.append(json.loads(line))

# Load BGE-M3 stage 1 candidate pools
bge_m3_candidates = {}
with open(BGE_M3_RANKINGS_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            r = json.loads(line)
            bge_m3_candidates[r["query_id"]] = {
                "top_20_units": r["top_20_units"],
                "top_20_scores": r["top_20_scores"]
            }

print(f"[DATASET] Loaded {len(corpus_units)} corpus units, {len(queries)} queries.")
print(f"[STAGE 1] Loaded {len(bge_m3_candidates)} BGE-M3 candidate pools (depth N=20).")

# ---------------------------------------------------------
# Evaluation Metric Functions
# ---------------------------------------------------------
def compute_dcg(relevances, k):
    dcg = 0.0
    for rank, rel in enumerate(relevances[:k], start=1):
        if rel > 0:
            dcg += rel / math.log2(rank + 1)
    return dcg

def evaluate_query(ranked_unit_ids, target_dict):
    """
    Computes per-query IR metrics for ranked unit list.
    target_dict: {unit_id: relevance_grade (1 or 2)}
    """
    if not target_dict:
        return {
            "recall@1": 1.0 if len(ranked_unit_ids) == 0 else 0.0,
            "recall@3": 1.0 if len(ranked_unit_ids) == 0 else 0.0,
            "recall@5": 1.0 if len(ranked_unit_ids) == 0 else 0.0,
            "recall@10": 1.0 if len(ranked_unit_ids) == 0 else 0.0,
            "recall@20": 1.0 if len(ranked_unit_ids) == 0 else 0.0,
            "mrr@5": 0.0,
            "mrr@10": 0.0,
            "ndcg@5": 0.0,
            "ndcg@10": 0.0,
            "hit@1": 0.0,
            "hit@5": 0.0,
            "precision@1": 0.0,
            "precision@5": 0.0,
            "map@10": 0.0
        }

    total_relevant = len(target_dict)
    sorted_ideal = sorted(target_dict.values(), reverse=True)
    idcg_5 = compute_dcg(sorted_ideal, 5)
    idcg_10 = compute_dcg(sorted_ideal, 10)

    rel_at_ranks = [target_dict.get(uid, 0) for uid in ranked_unit_ids]
    binary_hits = [1 if r > 0 else 0 for r in rel_at_ranks]

    rec_1 = sum(binary_hits[:1]) / total_relevant
    rec_3 = sum(binary_hits[:3]) / total_relevant
    rec_5 = sum(binary_hits[:5]) / total_relevant
    rec_10 = sum(binary_hits[:10]) / total_relevant
    rec_20 = sum(binary_hits[:20]) / total_relevant

    first_hit_rank = None
    for r, h in enumerate(binary_hits[:10], start=1):
        if h > 0:
            first_hit_rank = r
            break
    mrr_5 = (1.0 / first_hit_rank) if (first_hit_rank and first_hit_rank <= 5) else 0.0
    mrr_10 = (1.0 / first_hit_rank) if first_hit_rank else 0.0

    dcg_5 = compute_dcg(rel_at_ranks, 5)
    dcg_10 = compute_dcg(rel_at_ranks, 10)
    ndcg_5 = (dcg_5 / idcg_5) if idcg_5 > 0 else 0.0
    ndcg_10 = (dcg_10 / idcg_10) if idcg_10 > 0 else 0.0

    p_1 = sum(binary_hits[:1]) / 1.0
    p_5 = sum(binary_hits[:5]) / 5.0
    hit_1 = 1.0 if sum(binary_hits[:1]) > 0 else 0.0
    hit_5 = 1.0 if sum(binary_hits[:5]) > 0 else 0.0

    cum_hits = 0
    prec_sum = 0.0
    for r, h in enumerate(binary_hits[:10], start=1):
        if h > 0:
            cum_hits += 1
            prec_sum += cum_hits / r
    map_10 = (prec_sum / min(total_relevant, 10)) if total_relevant > 0 else 0.0

    return {
        "recall@1": rec_1,
        "recall@3": rec_3,
        "recall@5": rec_5,
        "recall@10": rec_10,
        "recall@20": rec_20,
        "mrr@5": mrr_5,
        "mrr@10": mrr_10,
        "ndcg@5": ndcg_5,
        "ndcg@10": ndcg_10,
        "hit@1": hit_1,
        "hit@5": hit_5,
        "precision@1": p_1,
        "precision@5": p_5,
        "map@10": map_10
    }

# ---------------------------------------------------------
# Run Benchmark
# ---------------------------------------------------------
all_summary_metrics = []
all_per_doc_metrics = []
all_lang_metrics = []
all_cat_metrics = []
all_runtimes = []

for c in CANDIDATES:
    print("\n" + "=" * 70, flush=True)
    print(f"BENCHMARKING RERANKER: {c['name']} ({c['id']})", flush=True)
    print("=" * 70, flush=True)

    gc.collect()
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats(device)
    initial_vram = torch.cuda.memory_allocated(device) / (1024 ** 2)

    rankings_output = []
    per_query_latencies = []
    total_pairs_scored = 0
    oom_retries = []
    initial_batch_size = c["batch_size"]

    if c["type"] == "baseline":
        # No reranker: keep original BGE-M3 candidate order
        load_time_sec = 0.0
        peak_vram_mb = initial_vram
        t0_bench = time.perf_counter()

        for q in queries:
            qid = q["query_id"]
            cand_info = bge_m3_candidates[qid]
            top_units = cand_info["top_20_units"]
            top_scores = cand_info["top_20_scores"]

            q_metrics = evaluate_query(top_units, q.get("relevant_units", {}))
            q_metrics.update({
                "query_id": qid,
                "doc_id": q["doc_id"],
                "query_language": q["query_language"],
                "query_category": q["query_category"]
            })

            rankings_output.append({
                "query_id": qid,
                "model": c["slug"],
                "top_20_units": top_units,
                "top_20_scores": top_scores,
                "metrics": q_metrics
            })
            per_query_latencies.append(0.0)

        t1_bench = time.perf_counter()
        total_eval_time = t1_bench - t0_bench

    else:
        # CrossEncoder Reranker
        torch.cuda.synchronize()
        t0_load = time.perf_counter()
        model = CrossEncoder(c["path"], device=device, local_files_only=True)
        assert all(p.device.type == "cuda" for p in model.model.parameters()), "CPU offload forbidden"
        torch.cuda.synchronize()
        t1_load = time.perf_counter()
        load_time_sec = t1_load - t0_load
        print(f"  [LOAD] Model loaded to {device} in {load_time_sec:.2f} s", flush=True)

        # Warmup with 2 dummy pairs
        _ = model.predict([["Warmup query", "Warmup passage"]], show_progress_bar=False)
        torch.cuda.synchronize()

        t0_bench = time.perf_counter()
        for q in queries:
            qid = q["query_id"]
            q_text = q["query_text"]
            cand_info = bge_m3_candidates[qid]
            cand_units = cand_info["top_20_units"]

            # Form pairs: (query_text, passage_text)
            pairs = [[q_text, corpus_units[uid]["text"]] for uid in cand_units]
            total_pairs_scored += len(pairs)

            torch.cuda.synchronize()
            t0_q = time.perf_counter()
            while True:
                try:
                    scores = model.predict(pairs, batch_size=c["batch_size"], show_progress_bar=False)
                    break
                except torch.cuda.OutOfMemoryError:
                    if c["batch_size"] <= 1:
                        raise
                    c["batch_size"] = max(1, c["batch_size"] // 2)
                    oom_retries.append({"query_id": qid, "retry_batch_size": c["batch_size"]})
                    gc.collect()
                    torch.cuda.empty_cache()
                    torch.cuda.synchronize()
                    print(f"  [OOM] Retrying {qid} with batch size {c['batch_size']}", flush=True)
                    t0_q = time.perf_counter()
            torch.cuda.synchronize()
            t1_q = time.perf_counter()
            per_query_latencies.append((t1_q - t0_q) * 1000.0)  # ms

            # Sort candidate units descending by reranker score
            scored_candidates = list(zip(cand_units, scores.tolist()))
            scored_candidates.sort(key=lambda x: x[1], reverse=True)
            reranked_units = [x[0] for x in scored_candidates]
            reranked_scores = [x[1] for x in scored_candidates]

            q_metrics = evaluate_query(reranked_units, q.get("relevant_units", {}))
            q_metrics.update({
                "query_id": qid,
                "doc_id": q["doc_id"],
                "query_language": q["query_language"],
                "query_category": q["query_category"]
            })

            rankings_output.append({
                "query_id": qid,
                "model": c["slug"],
                "top_20_units": reranked_units,
                "top_20_scores": reranked_scores,
                "metrics": q_metrics
            })
            if len(rankings_output) % 25 == 0:
                print(f"  [PROGRESS] {len(rankings_output)}/{len(queries)} queries", flush=True)

        t1_bench = time.perf_counter()
        total_eval_time = t1_bench - t0_bench
        peak_vram_mb = torch.cuda.max_memory_allocated(device) / (1024 ** 2)

    # Save rankings
    rankings_file = os.path.join(OUTPUT_DIR, f"rankings_{c['slug']}.jsonl")
    with open(rankings_file, "w", encoding="utf-8") as f:
        for r in rankings_output:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Aggregate metrics
    df_metrics = pd.DataFrame([r["metrics"] for r in rankings_output])
    
    # Overall summary
    mean_summary = {
        "model": c["name"],
        "slug": c["slug"],
        "ndcg@5": df_metrics["ndcg@5"].mean(),
        "mrr@10": df_metrics["mrr@10"].mean(),
        "recall@5": df_metrics["recall@5"].mean(),
        "hit@1": df_metrics["hit@1"].mean(),
        "hit@5": df_metrics["hit@5"].mean(),
        "recall@1": df_metrics["recall@1"].mean(),
        "map@10": df_metrics["map@10"].mean(),
        "recall@10": df_metrics["recall@10"].mean(),
        "recall@20": df_metrics["recall@20"].mean(),
        "precision@1": df_metrics["precision@1"].mean(),
        "precision@5": df_metrics["precision@5"].mean()
    }
    all_summary_metrics.append(mean_summary)

    # Per-document summary
    per_doc = df_metrics.groupby("doc_id").agg({
        "ndcg@5": "mean",
        "mrr@10": "mean",
        "recall@5": "mean",
        "hit@1": "mean",
        "hit@5": "mean",
        "recall@1": "mean",
        "map@10": "mean"
    }).reset_index()
    per_doc["model"] = c["slug"]
    all_per_doc_metrics.append(per_doc)

    # Per-language summary
    per_lang = df_metrics.groupby("query_language").agg({
        "ndcg@5": "mean",
        "mrr@10": "mean",
        "recall@5": "mean",
        "hit@1": "mean",
        "hit@5": "mean",
        "recall@1": "mean",
        "map@10": "mean"
    }).reset_index()
    per_lang["model"] = c["slug"]
    all_lang_metrics.append(per_lang)

    # Per-category summary
    per_cat = df_metrics.groupby("query_category").agg({
        "ndcg@5": "mean",
        "mrr@10": "mean",
        "recall@5": "mean",
        "hit@1": "mean",
        "hit@5": "mean",
        "recall@1": "mean",
        "map@10": "mean"
    }).reset_index()
    per_cat["model"] = c["slug"]
    all_cat_metrics.append(per_cat)

    # Runtime resources
    lat_arr = np.array(per_query_latencies)
    runtime_info = {
        "model": c["name"],
        "slug": c["slug"],
        "model_type": c["type"],
        "load_time_sec": load_time_sec,
        "total_eval_time_sec": total_eval_time,
        "total_pairs_scored": total_pairs_scored,
        "throughput_pairs_per_sec": (total_pairs_scored / total_eval_time) if total_eval_time > 0 else 0.0,
        "latency_p50_ms": float(np.percentile(lat_arr, 50)) if len(lat_arr) > 0 else 0.0,
        "latency_p95_ms": float(np.percentile(lat_arr, 95)) if len(lat_arr) > 0 else 0.0,
        "latency_p99_ms": float(np.percentile(lat_arr, 99)) if len(lat_arr) > 0 else 0.0,
        "latency_mean_ms": float(np.mean(lat_arr)) if len(lat_arr) > 0 else 0.0,
        "latency_std_ms": float(np.std(lat_arr)) if len(lat_arr) > 0 else 0.0,
        "peak_vram_mb": peak_vram_mb,
        "final_batch_size": c["batch_size"],
        "gpu_name": gpu_name,
        "torch_version": torch.__version__,
        "model_path": c["path"],
        "model_dtype": str(next(model.model.parameters()).dtype) if c["type"] != "baseline" else "n/a",
        "max_length": model.max_length if c["type"] != "baseline" else None
    }
    all_runtimes.append(runtime_info)
    with open(os.path.join(OUTPUT_DIR, "run_metadata.json"), "w", encoding="utf-8") as f:
        json.dump({
            "model_id": c["id"], "gpu": gpu_name,
            "cuda_available": torch.cuda.is_available(),
            "total_vram_bytes": torch.cuda.get_device_properties(device).total_memory,
            "initial_batch_size": initial_batch_size, "oom_retries": oom_retries,
            "candidate_depth": 20, "evaluation_k": 5,
            "query_count": len(queries), "pair_count": total_pairs_scored,
            "versions": {name: version(name) for name in ["torch", "sentence-transformers", "transformers", "numpy", "pandas"]},
            "model_parameters": sum(p.numel() for p in model.model.parameters()) if c["type"] != "baseline" else None,
            "peak_reserved_vram_mib": torch.cuda.max_memory_reserved(device) / (1024 ** 2),
            "tf32_matmul": torch.backends.cuda.matmul.allow_tf32,
            "tf32_cudnn": torch.backends.cudnn.allow_tf32,
            "runtime": runtime_info
        }, f, indent=2)
    pd.DataFrame({"query_id": [q["query_id"] for q in queries],
                  "latency_ms": per_query_latencies}).to_csv(os.path.join(OUTPUT_DIR, "query_latencies.csv"), index=False)

    print(f"  [RESULTS] nDCG@5: {mean_summary['ndcg@5']:.4f} | MRR@10: {mean_summary['mrr@10']:.4f} | Recall@5: {mean_summary['recall@5']:.4f} | Hit@1: {mean_summary['hit@1']:.4f}")
    if c["type"] != "baseline":
        print(f"  [SPEED] Latency: p50={runtime_info['latency_p50_ms']:.1f}ms, p95={runtime_info['latency_p95_ms']:.1f}ms | Throughput={runtime_info['throughput_pairs_per_sec']:.1f} pairs/s | Peak VRAM={peak_vram_mb:.1f} MB", flush=True)

    # Free memory
    if c["type"] != "baseline":
        del model
    gc.collect()
    torch.cuda.empty_cache()

# ---------------------------------------------------------
# Save All Aggregate CSVs
# ---------------------------------------------------------
df_summary = pd.DataFrame(all_summary_metrics)
df_summary.to_csv(os.path.join(OUTPUT_DIR, "metrics.csv"), index=False)

df_per_doc = pd.concat(all_per_doc_metrics, ignore_index=True)
df_per_doc.to_csv(os.path.join(OUTPUT_DIR, "per_document_metrics.csv"), index=False)

df_lang = pd.concat(all_lang_metrics, ignore_index=True)
df_lang.to_csv(os.path.join(OUTPUT_DIR, "language_metrics.csv"), index=False)

df_cat = pd.concat(all_cat_metrics, ignore_index=True)
df_cat.to_csv(os.path.join(OUTPUT_DIR, "category_metrics.csv"), index=False)

df_runtime = pd.DataFrame(all_runtimes)
df_runtime.to_csv(os.path.join(OUTPUT_DIR, "runtime_resources.csv"), index=False)

print("\n" + "=" * 70)
print("BENCHMARK EXECUTION COMPLETE!")
print(f"Summary metrics saved to: {os.path.join(OUTPUT_DIR, 'metrics.csv')}")
print(f"Runtime resources saved to: {os.path.join(OUTPUT_DIR, 'runtime_resources.csv')}")
print("=" * 70)

