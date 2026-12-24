import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[4] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import gc
import time
import json
import math
import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer

# ---------------------------------------------------------
# Mandatory GPU Enforcement
# ---------------------------------------------------------
assert torch.cuda.is_available(), "CUDA is REQUIRED! CPU fallback is strictly disabled."
device = torch.device("cuda")
gpu_name = torch.cuda.get_device_name(device)
print(f"[GPU CHECK] Using device: {device} ({gpu_name})")

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
BENCH_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "multidoc_confirmation")
CORPUS_PATH = os.path.join(BENCH_DIR, "corpus_units.jsonl")
QUERIES_PATH = os.path.join(BENCH_DIR, "queries.jsonl")
DOCS_PATH = os.path.join(BENCH_DIR, "documents.json")
RESULTS_DIR = os.path.join(BENCH_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

# ---------------------------------------------------------
# Candidate Models Definition
# ---------------------------------------------------------
CANDIDATES = [
    {
        "id": "BAAI/bge-m3",
        "slug": "bge-m3",
        "path": str(MODEL_ROOT / "embeddings/bge-m3"),
        "name": "BGE-M3 (BAAI)",
        "passage_prefix": "",
        "query_prefix": "",
        "batch_size": 16
    },
    {
        "id": "intfloat/multilingual-e5-base",
        "slug": "multilingual-e5-base",
        "path": str(MODEL_ROOT / "embeddings/multilingual-e5-base"),
        "name": "Multilingual-E5-Base (Microsoft/Intfloat)",
        "passage_prefix": "passage: ",
        "query_prefix": "query: ",
        "batch_size": 32
    },
    {
        "id": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
        "slug": "paraphrase-multilingual-mpnet-base-v2",
        "path": str(MODEL_ROOT / "embeddings/paraphrase-multilingual-mpnet-base-v2"),
        "name": "Paraphrase-Multilingual-MPNet-Base-v2 (S-Transformers)",
        "passage_prefix": "",
        "query_prefix": "",
        "batch_size": 32
    },
    {
        "id": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "slug": "paraphrase-multilingual-MiniLM-L12-v2",
        "path": str(MODEL_ROOT / "embeddings/paraphrase-multilingual-MiniLM-L12-v2"),
        "name": "Paraphrase-Multilingual-MiniLM-L12-v2 (S-Transformers)",
        "passage_prefix": "",
        "query_prefix": "",
        "batch_size": 64
    }
]

# ---------------------------------------------------------
# Load Dataset
# ---------------------------------------------------------
with open(DOCS_PATH, "r", encoding="utf-8") as f:
    DOCS = json.load(f)

corpus_units = []
with open(CORPUS_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            corpus_units.append(json.loads(line))

queries = []
with open(QUERIES_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            queries.append(json.loads(line))

print(f"[DATASET] Loaded {len(corpus_units)} corpus units and {len(queries)} evaluation queries.")

unit_id_to_idx = {u["unit_id"]: i for i, u in enumerate(corpus_units)}
idx_to_unit_id = {i: u["unit_id"] for i, u in enumerate(corpus_units)}
unit_id_to_doc = {u["unit_id"]: u["doc_id"] for u in corpus_units}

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
        # Negative / abstention query: no target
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

    # Hits and relevance at ranks
    rel_at_ranks = [target_dict.get(uid, 0) for uid in ranked_unit_ids]
    binary_hits = [1 if r > 0 else 0 for r in rel_at_ranks]

    # Recalls
    rec_1 = sum(binary_hits[:1]) / total_relevant
    rec_3 = sum(binary_hits[:3]) / total_relevant
    rec_5 = sum(binary_hits[:5]) / total_relevant
    rec_10 = sum(binary_hits[:10]) / total_relevant
    rec_20 = sum(binary_hits[:20]) / total_relevant

    # MRR
    first_hit_rank = None
    for r, h in enumerate(binary_hits[:10], start=1):
        if h > 0:
            first_hit_rank = r
            break
    mrr_5 = (1.0 / first_hit_rank) if (first_hit_rank and first_hit_rank <= 5) else 0.0
    mrr_10 = (1.0 / first_hit_rank) if first_hit_rank else 0.0

    # nDCG
    dcg_5 = compute_dcg(rel_at_ranks, 5)
    dcg_10 = compute_dcg(rel_at_ranks, 10)
    ndcg_5 = (dcg_5 / idcg_5) if idcg_5 > 0 else 0.0
    ndcg_10 = (dcg_10 / idcg_10) if idcg_10 > 0 else 0.0

    # Precision & HitRate
    p_1 = sum(binary_hits[:1]) / 1.0
    p_5 = sum(binary_hits[:5]) / 5.0
    hit_1 = 1.0 if sum(binary_hits[:1]) > 0 else 0.0
    hit_5 = 1.0 if sum(binary_hits[:5]) > 0 else 0.0

    # MAP@10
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
# Run Benchmark for Each Candidate
# ---------------------------------------------------------
all_candidate_metrics = []
all_per_doc_metrics = []
all_lang_metrics = []
all_cat_metrics = []
all_runtimes = []
candidate_per_query_scores = {}
candidate_rankings = {}

corpus_texts = [u["text"] for u in corpus_units]
query_texts = [q["query_text"] for q in queries]

for c in CANDIDATES:
    print("\n" + "=" * 70, flush=True)
    print(f"BENCHMARKING CANDIDATE: {c['name']} ({c['id']})", flush=True)
    print(f"  Loading weights from: {c['path']}", flush=True)
    print("=" * 70, flush=True)

    # Force VRAM clean
    gc.collect()
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats(device)
    initial_vram = torch.cuda.memory_allocated(device) / (1024 ** 2)

    torch.cuda.synchronize()
    t0_load = time.perf_counter()
    model = SentenceTransformer(c["path"], device=device)
    torch.cuda.synchronize()
    t1_load = time.perf_counter()
    load_time_sec = t1_load - t0_load
    print(f"  [LOAD] Model loaded to {device} in {load_time_sec:.2f} s", flush=True)

    # Encode Corpus
    formatted_corpus = [f"{c['passage_prefix']}{txt}" for txt in corpus_texts]
    torch.cuda.synchronize()
    t0_enc_corpus = time.perf_counter()
    corpus_embeddings = model.encode(
        formatted_corpus,
        batch_size=c["batch_size"],
        device=device,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_tensor=True
    )
    torch.cuda.synchronize()
    t1_enc_corpus = time.perf_counter()
    corpus_time_sec = t1_enc_corpus - t0_enc_corpus
    corpus_throughput = len(corpus_texts) / corpus_time_sec
    print(f"  [CORPUS] Encoded {len(corpus_texts)} units in {corpus_time_sec:.3f} s ({corpus_throughput:.1f} units/s)", flush=True)

    # Encode Queries (measure per-query latencies)
    formatted_queries = [f"{c['query_prefix']}{txt}" for txt in query_texts]
    query_latencies = []
    query_embeddings_list = []
    
    # Warmup
    _ = model.encode(formatted_queries[:2], device=device, normalize_embeddings=True, show_progress_bar=False)

    torch.cuda.synchronize()
    t0_all_queries = time.perf_counter()
    for q_text in formatted_queries:
        torch.cuda.synchronize()
        t0_q = time.perf_counter()
        q_emb = model.encode(
            [q_text],
            device=device,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_tensor=True
        )
        torch.cuda.synchronize()
        t1_q = time.perf_counter()
        query_latencies.append((t1_q - t0_q) * 1000.0) # in ms
        query_embeddings_list.append(q_emb)
    t1_all_queries = time.perf_counter()

    query_embeddings = torch.cat(query_embeddings_list, dim=0)
    total_query_time = t1_all_queries - t0_all_queries
    q_lat_median = float(np.median(query_latencies))
    q_lat_p95 = float(np.percentile(query_latencies, 95))
    q_throughput = len(queries) / total_query_time
    print(f"  [QUERIES] Encoded {len(queries)} queries. Median: {q_lat_median:.2f} ms | p95: {q_lat_p95:.2f} ms | Throughput: {q_throughput:.1f} q/s", flush=True)

    # Peak VRAM
    peak_vram_mb = torch.cuda.max_memory_allocated(device) / (1024 ** 2)
    print(f"  [VRAM] Peak VRAM allocated: {peak_vram_mb:.1f} MB", flush=True)

    # Exact Dense Retrieval: Cosine similarity
    # similarity: [num_queries, num_corpus_units]
    sim_matrix = torch.mm(query_embeddings, corpus_embeddings.t()).cpu().numpy()

    # Per-query evaluation and ranking persistence
    rankings_output = []
    query_eval_results = []

    for q_idx, q in enumerate(queries):
        qid = q["query_id"]
        target_dict = q["relevant_units"]
        scores = sim_matrix[q_idx]
        sorted_indices = np.argsort(-scores)
        top_unit_ids = [idx_to_unit_id[idx] for idx in sorted_indices]
        top_scores = [float(scores[idx]) for idx in sorted_indices[:20]]

        eval_res = evaluate_query(top_unit_ids, target_dict)
        eval_res["query_id"] = qid
        eval_res["doc_id"] = q.get("doc_id", "unknown")
        eval_res["query_language"] = q["query_language"]
        eval_res["query_category"] = q["query_category"]
        query_eval_results.append(eval_res)

        rankings_output.append({
            "query_id": qid,
            "model": c["slug"],
            "top_20_units": top_unit_ids[:20],
            "top_20_scores": top_scores,
            "metrics": eval_res
        })

    candidate_per_query_scores[c["slug"]] = query_eval_results
    candidate_rankings[c["slug"]] = rankings_output

    # Save rankings jsonl
    rank_file = os.path.join(RESULTS_DIR, f"rankings_{c['slug']}.jsonl")
    with open(rank_file, "w", encoding="utf-8") as f:
        for r in rankings_output:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Micro Aggregations (Overall 155 queries)
    df_q = pd.DataFrame(query_eval_results)
    metric_cols = ["recall@1", "recall@3", "recall@5", "recall@10", "recall@20",
                   "mrr@5", "mrr@10", "ndcg@5", "ndcg@10", "hit@1", "hit@5", "precision@1", "precision@5", "map@10"]
    overall_mean = df_q[metric_cols].mean().to_dict()
    overall_mean["candidate_id"] = c["id"]
    overall_mean["slug"] = c["slug"]
    overall_mean["model_name"] = c["name"]
    overall_mean["query_count"] = len(queries)
    all_candidate_metrics.append(overall_mean)

    print(f"  [METRICS - OVERALL] Recall@5: {overall_mean['recall@5']:.4f} | nDCG@5: {overall_mean['ndcg@5']:.4f} | MRR@10: {overall_mean['mrr@10']:.4f} | Hit@5: {overall_mean['hit@5']:.4f}", flush=True)

    # Per-Document Aggregations
    for doc_id, g in df_q.groupby("doc_id"):
        doc_mean = g[metric_cols].mean().to_dict()
        doc_mean["candidate_id"] = c["id"]
        doc_mean["slug"] = c["slug"]
        doc_mean["doc_id"] = doc_id
        doc_mean["query_count"] = len(g)
        all_per_doc_metrics.append(doc_mean)

    # Language Aggregations
    for lang, g in df_q.groupby("query_language"):
        l_mean = g[metric_cols].mean().to_dict()
        l_mean["candidate_id"] = c["id"]
        l_mean["slug"] = c["slug"]
        l_mean["language"] = lang
        l_mean["query_count"] = len(g)
        all_lang_metrics.append(l_mean)

    # Category Aggregations
    for cat, g in df_q.groupby("query_category"):
        cat_mean = g[metric_cols].mean().to_dict()
        cat_mean["candidate_id"] = c["id"]
        cat_mean["slug"] = c["slug"]
        cat_mean["category"] = cat
        cat_mean["query_count"] = len(g)
        all_cat_metrics.append(cat_mean)

    # Runtime Record
    all_runtimes.append({
        "candidate_id": c["id"],
        "slug": c["slug"],
        "load_time_sec": round(load_time_sec, 3),
        "corpus_encode_time_sec": round(corpus_time_sec, 3),
        "corpus_throughput_units_per_sec": round(corpus_throughput, 1),
        "query_latency_median_ms": round(q_lat_median, 2),
        "query_latency_p95_ms": round(q_lat_p95, 2),
        "query_throughput_qps": round(q_throughput, 1),
        "peak_vram_mb": round(peak_vram_mb, 1)
    })

    # Cleanup candidate
    del model, corpus_embeddings, query_embeddings, sim_matrix
    gc.collect()
    torch.cuda.empty_cache()

# ---------------------------------------------------------
# Save CSVs
# ---------------------------------------------------------
df_overall = pd.DataFrame(all_candidate_metrics)
df_overall.to_csv(os.path.join(RESULTS_DIR, "overall_metrics.csv"), index=False)

df_per_doc = pd.DataFrame(all_per_doc_metrics)
df_per_doc.to_csv(os.path.join(RESULTS_DIR, "per_document_metrics.csv"), index=False)

df_lang = pd.DataFrame(all_lang_metrics)
df_lang.to_csv(os.path.join(RESULTS_DIR, "language_metrics.csv"), index=False)

df_cat = pd.DataFrame(all_cat_metrics)
df_cat.to_csv(os.path.join(RESULTS_DIR, "category_metrics.csv"), index=False)

df_runtimes = pd.DataFrame(all_runtimes)
df_runtimes.to_csv(os.path.join(RESULTS_DIR, "runtime_resources.csv"), index=False)

print("\n[OK] CSV metrics saved to results directory.")

# ---------------------------------------------------------
# Paired Bootstrap Confidence Intervals (BGE-M3 vs E5)
# ---------------------------------------------------------
print("\n" + "=" * 70)
print("COMPUTING PAIRED BOOTSTRAP CONFIDENCE INTERVALS (BGE-M3 vs Multilingual-E5)")
print("=" * 70)

bge_scores = pd.DataFrame(candidate_per_query_scores["bge-m3"])
e5_scores = pd.DataFrame(candidate_per_query_scores["multilingual-e5-base"])

bootstrap_results = {}
n_resamples = 1000
rng = np.random.default_rng(seed=42)
n_q = len(queries)

for metric in ["recall@5", "ndcg@5", "mrr@10", "hit@5"]:
    diffs = bge_scores[metric].values - e5_scores[metric].values
    obs_diff = float(np.mean(diffs))
    
    boot_diffs = []
    for _ in range(n_resamples):
        sample_idx = rng.choice(n_q, size=n_q, replace=True)
        boot_diffs.append(np.mean(diffs[sample_idx]))
    
    ci_lower = float(np.percentile(boot_diffs, 2.5))
    ci_upper = float(np.percentile(boot_diffs, 97.5))
    
    # Two-sided empirical p-value for H0: diff == 0
    p_val = float(2.0 * min(np.mean(np.array(boot_diffs) <= 0), np.mean(np.array(boot_diffs) >= 0)))
    
    bootstrap_results[metric] = {
        "observed_diff": round(obs_diff, 4),
        "ci_95_lower": round(ci_lower, 4),
        "ci_95_upper": round(ci_upper, 4),
        "p_value": round(p_val, 4),
        "statistically_significant": bool(ci_lower > 0 or ci_upper < 0)
    }
    print(f"  Delta {metric}: {obs_diff:+.4f} (95% CI: [{ci_lower:+.4f}, {ci_upper:+.4f}], p={p_val:.4f}, sig={bootstrap_results[metric]['statistically_significant']})")

with open(os.path.join(RESULTS_DIR, "bootstrap_significance.json"), "w", encoding="utf-8") as f:
    json.dump(bootstrap_results, f, indent=2)

# ---------------------------------------------------------
# Pairwise Win/Tie/Loss Analysis
# ---------------------------------------------------------
print("\n" + "=" * 70)
print("PAIRWISE QUERY-BY-QUERY ANALYSIS (BGE-M3 vs Multilingual-E5)")
print("=" * 70)

pairwise_stats = {}
for target_metric in ["recall@5", "ndcg@5"]:
    diffs = bge_scores[target_metric].values - e5_scores[target_metric].values
    bge_val = bge_scores[target_metric].values
    e5_val = e5_scores[target_metric].values

    wins = int(np.sum(diffs > 1e-4))
    losses = int(np.sum(diffs < -1e-4))
    ties = int(np.sum(np.abs(diffs) <= 1e-4))
    both_perfect = int(np.sum((bge_val >= 0.99) & (e5_val >= 0.99)))
    both_zero = int(np.sum((bge_val < 1e-4) & (e5_val < 1e-4)))

    pairwise_stats[target_metric] = {
        "bge_wins": wins,
        "e5_wins": losses,
        "ties": ties,
        "both_perfect": both_perfect,
        "both_zero": both_zero
    }
    print(f"  {target_metric}: BGE Wins: {wins} | E5 Wins: {losses} | Ties: {ties} (Both 1.0: {both_perfect}, Both 0.0: {both_zero})")

# Per-document win/tie breakdown for Recall@5
pairwise_per_doc = {}
for doc_id in DOCS:
    did = doc_id["document_id"]
    mask = (bge_scores["doc_id"] == did).values
    d_diff = (bge_scores["recall@5"].values - e5_scores["recall@5"].values)[mask]
    pairwise_per_doc[did] = {
        "query_count": int(np.sum(mask)),
        "bge_wins": int(np.sum(d_diff > 1e-4)),
        "e5_wins": int(np.sum(d_diff < -1e-4)),
        "ties": int(np.sum(np.abs(d_diff) <= 1e-4))
    }
    print(f"  Doc {did}: BGE Wins: {pairwise_per_doc[did]['bge_wins']} | E5 Wins: {pairwise_per_doc[did]['e5_wins']} | Ties: {pairwise_per_doc[did]['ties']}")

pairwise_payload = {
    "overall": pairwise_stats,
    "per_document": pairwise_per_doc
}
with open(os.path.join(RESULTS_DIR, "pairwise_analysis.json"), "w", encoding="utf-8") as f:
    json.dump(pairwise_payload, f, indent=2)

# ---------------------------------------------------------
# Failure Cases Extraction
# ---------------------------------------------------------
failure_cases = []
for q_idx, q in enumerate(queries):
    qid = q["query_id"]
    target_dict = q["relevant_units"]
    if not target_dict:
        continue # negative queries handled separately
    b_rec5 = float(bge_scores.iloc[q_idx]["recall@5"])
    e_rec5 = float(e5_scores.iloc[q_idx]["recall@5"])
    
    # If either failed or both failed
    if b_rec5 == 0.0 or e_rec5 == 0.0:
        bge_top5 = candidate_rankings["bge-m3"][q_idx]["top_20_units"][:5]
        e5_top5 = candidate_rankings["multilingual-e5-base"][q_idx]["top_20_units"][:5]
        failure_cases.append({
            "query_id": qid,
            "doc_id": q.get("doc_id"),
            "query_text": q["query_text"],
            "query_language": q["query_language"],
            "query_category": q["query_category"],
            "targets": target_dict,
            "bge_recall@5": b_rec5,
            "e5_recall@5": e_rec5,
            "bge_top5": bge_top5,
            "e5_top5": e5_top5,
            "verification_notes": q.get("verification_notes", "")
        })

print(f"\n[FAILURES] Extracted {len(failure_cases)} query failure instances across candidates.")
with open(os.path.join(RESULTS_DIR, "failure_cases.json"), "w", encoding="utf-8") as f:
    json.dump(failure_cases, f, ensure_ascii=False, indent=2)

print("\n" + "=" * 70)
print("BENCHMARK EXECUTION COMPLETED SUCCESSFULLY!")
print("=" * 70)

