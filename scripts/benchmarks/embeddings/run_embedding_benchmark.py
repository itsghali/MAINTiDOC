import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import sys
import time
import json
import psutil
import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

# Apply safe torch.load patch for legacy pytorch checkpoints in PyTorch 2.6+
_orig_torch_load = torch.load
def _safe_torch_load(*args, **kwargs):
    kwargs["weights_only"] = False
    return _orig_torch_load(*args, **kwargs)
torch.load = _safe_torch_load

# Seed
np.random.seed(42)
torch.manual_seed(42)

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
DATA_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "hon_ia_ppe_132074")
RESULTS_DIR = os.path.join(DATA_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

CORPUS_PATH = os.path.join(DATA_DIR, "corpus_units.jsonl")
QUERIES_PATH = os.path.join(DATA_DIR, "queries.jsonl")

CANDIDATES = [
    {
        "slug": "bge-m3",
        "name": "BAAI/bge-m3",
        "path": str(MODEL_ROOT / "embeddings/bge-m3"),
        "dim": 1024,
        "max_seq_length": 8192,
        "query_prefix": "",
        "doc_prefix": "",
        "norm": "L2",
        "similarity": "Cosine",
        "params_m": 567
    },
    {
        "slug": "multilingual-e5-base",
        "name": "intfloat/multilingual-e5-base",
        "path": str(MODEL_ROOT / "embeddings/multilingual-e5-base"),
        "dim": 768,
        "max_seq_length": 512,
        "query_prefix": "query: ",
        "doc_prefix": "passage: ",
        "norm": "L2",
        "similarity": "Cosine",
        "params_m": 278
    },
    {
        "slug": "paraphrase-multilingual-mpnet-base-v2",
        "name": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
        "path": str(MODEL_ROOT / "embeddings/paraphrase-multilingual-mpnet-base-v2"),
        "dim": 768,
        "max_seq_length": 128,
        "query_prefix": "",
        "doc_prefix": "",
        "norm": "L2",
        "similarity": "Cosine",
        "params_m": 278
    },
    {
        "slug": "paraphrase-multilingual-MiniLM-L12-v2",
        "name": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "path": str(MODEL_ROOT / "embeddings/paraphrase-multilingual-MiniLM-L12-v2"),
        "dim": 384,
        "max_seq_length": 128,
        "query_prefix": "",
        "doc_prefix": "",
        "norm": "L2",
        "similarity": "Cosine",
        "params_m": 118
    }
]

def load_data():
    with open(CORPUS_PATH, "r", encoding="utf-8") as f:
        corpus = [json.loads(line) for line in f if line.strip()]
    with open(QUERIES_PATH, "r", encoding="utf-8") as f:
        queries = [json.loads(line) for line in f if line.strip()]
    return corpus, queries

def compute_dcg(relevances, k):
    relevances = relevances[:k]
    if len(relevances) == 0:
        return 0.0
    discounts = np.log2(np.arange(2, len(relevances) + 2))
    return float(np.sum((2.0 ** np.array(relevances) - 1.0) / discounts))

def compute_ndcg(retrieved_unit_ids, ground_truth, k):
    actual_rel = [ground_truth.get(uid, 0) for uid in retrieved_unit_ids[:k]]
    actual_dcg = compute_dcg(actual_rel, k)
    ideal_rel = sorted(ground_truth.values(), reverse=True)[:k]
    ideal_dcg = compute_dcg(ideal_rel, k)
    if ideal_dcg == 0.0:
        return 0.0
    return actual_dcg / ideal_dcg

def compute_metrics_for_query(retrieved_unit_ids, ground_truth):
    relevant_ids = set(ground_truth.keys())
    metrics = {}
    for k in [1, 3, 5, 10]:
        top_k = retrieved_unit_ids[:k]
        hit = any(uid in relevant_ids for uid in top_k)
        metrics[f"recall@{k}"] = 1.0 if hit else 0.0
    for k in [5, 10]:
        metrics[f"ndcg@{k}"] = compute_ndcg(retrieved_unit_ids, ground_truth, k)
    rr_5 = 0.0
    rr_10 = 0.0
    for rank, uid in enumerate(retrieved_unit_ids[:10], 1):
        if uid in relevant_ids:
            if rank <= 5 and rr_5 == 0.0:
                rr_5 = 1.0 / rank
            if rr_10 == 0.0:
                rr_10 = 1.0 / rank
            break
    metrics["mrr@5"] = rr_5
    metrics["mrr@10"] = rr_10
    return metrics

def bootstrap_ci(values, n_resamples=1000, alpha=0.05):
    arr = np.array(values)
    n = len(arr)
    boot_means = []
    for _ in range(n_resamples):
        sample = np.random.choice(arr, size=n, replace=True)
        boot_means.append(np.mean(sample))
    low = np.percentile(boot_means, 100 * (alpha / 2))
    high = np.percentile(boot_means, 100 * (1 - alpha / 2))
    return float(np.mean(arr)), float(low), float(high)

def test_qdrant_compatibility(model_name, dim, corpus, corpus_embeddings, queries, query_embeddings):
    print(f"  [Qdrant Test] Initializing temporary in-memory Qdrant collection for {model_name}...")
    client = QdrantClient(":memory:")
    col_name = f"benchmark_{model_name.replace('/', '_').replace('-', '_').lower()}"
    client.create_collection(
        collection_name=col_name,
        vectors_config=qmodels.VectorParams(size=dim, distance=qmodels.Distance.COSINE)
    )
    points = []
    for idx, (doc, vec) in enumerate(zip(corpus, corpus_embeddings)):
        points.append(qmodels.PointStruct(
            id=idx,
            vector=vec.tolist(),
            payload={"unit_id": doc["unit_id"], "page": doc["page"], "section": doc["section"]}
        ))
    client.upsert(collection_name=col_name, points=points)
    all_matched = True
    for q_idx in range(min(5, len(queries))):
        q_vec = query_embeddings[q_idx].tolist()
        res = client.query_points(
            collection_name=col_name,
            query=q_vec,
            limit=5
        ).points
        qdrant_top1 = res[0].payload["unit_id"]
        sims = query_embeddings[q_idx] @ corpus_embeddings.T
        matrix_top1 = corpus[np.argmax(sims)]["unit_id"]
        if qdrant_top1 != matrix_top1:
            all_matched = False
            print(f"    Mismatch on Qdrant query {q_idx}: Qdrant={qdrant_top1}, Matrix={matrix_top1}")
    print(f"  [Qdrant Test] Result: {'PASSED (Exact match verified)' if all_matched else 'WARNING (Discrepancy observed)'}")
    return all_matched

def profile_device(candidate, device, corpus, queries):
    device_name = "GPU" if "cuda" in device else "CPU"
    print(f"\n--- Profiling {candidate['name']} on {device_name} ({device}) ---")
    process = psutil.Process()
    ram_before = process.memory_info().rss / (1024 * 1024)
    if "cuda" in device:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    
    t0 = time.time()
    model = SentenceTransformer(candidate["path"], device=device)
    if "cuda" in device and model.device.type != "cuda":
        raise RuntimeError(f"{candidate['name']} loaded on {model.device}, expected CUDA device")
    elif "cuda" not in device and model.device.type == "cuda":
        raise RuntimeError(f"{candidate['name']} loaded on {model.device}, expected CPU device")
    load_time = time.time() - t0
    
    ram_after = process.memory_info().rss / (1024 * 1024)
    vram_peak = (torch.cuda.max_memory_allocated() / (1024 * 1024)) if "cuda" in device else 0.0
    
    corpus_texts = [candidate["doc_prefix"] + u["text"] for u in corpus]
    t0 = time.time()
    corpus_embeddings = model.encode(
        corpus_texts,
        batch_size=32 if "cuda" in device else 16,
        show_progress_bar=False,
        normalize_embeddings=True
    )
    corpus_encode_time = time.time() - t0
    corpus_throughput = len(corpus) / max(corpus_encode_time, 0.001)
    
    dummy_queries = [candidate["query_prefix"] + "test query instruction"] * 5
    model.encode(dummy_queries, show_progress_bar=False, normalize_embeddings=True)
    
    query_latencies = []
    query_embeddings = []
    retrieval_latencies = []
    
    raw_query_texts = [q["query_text"] for q in queries]
    prefixed_queries = [candidate["query_prefix"] + t for t in raw_query_texts]
    
    for q_text in prefixed_queries:
        t_start = time.perf_counter()
        q_emb = model.encode([q_text], show_progress_bar=False, normalize_embeddings=True)[0]
        q_lat = (time.perf_counter() - t_start) * 1000.0
        query_latencies.append(q_lat)
        query_embeddings.append(q_emb)
        
        t_r_start = time.perf_counter()
        _ = q_emb @ corpus_embeddings.T
        r_lat = (time.perf_counter() - t_r_start) * 1000.0
        retrieval_latencies.append(r_lat)
        
    query_embeddings = np.array(query_embeddings)
    median_q_lat = float(np.median(query_latencies))
    p95_q_lat = float(np.percentile(query_latencies, 95))
    median_r_lat = float(np.median(retrieval_latencies))
    p95_r_lat = float(np.percentile(retrieval_latencies, 95))
    peak_ram = process.memory_info().rss / (1024 * 1024)
    if "cuda" in device:
        vram_peak = torch.cuda.max_memory_allocated() / (1024 * 1024)
        
    del model
    if "cuda" in device:
        torch.cuda.empty_cache()
        
    return {
        "device": device_name,
        "load_time_s": round(load_time, 3),
        "corpus_encode_time_s": round(corpus_encode_time, 3),
        "corpus_throughput_units_per_s": round(corpus_throughput, 2),
        "query_latency_median_ms": round(median_q_lat, 2),
        "query_latency_p95_ms": round(p95_q_lat, 2),
        "retrieval_latency_median_ms": round(median_r_lat, 3),
        "retrieval_latency_p95_ms": round(p95_r_lat, 3),
        "peak_ram_mb": round(peak_ram, 1),
        "peak_vram_mb": round(vram_peak, 1),
        "corpus_embeddings": corpus_embeddings,
        "query_embeddings": query_embeddings
    }

def run_benchmark(target_slug=None):
    include_cpu = False
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            if arg.startswith("--slug="):
                target_slug = arg.split("=")[1]
            elif arg == "--slug" and sys.argv.index(arg) + 1 < len(sys.argv):
                target_slug = sys.argv[sys.argv.index(arg) + 1]
            elif arg == "--include-cpu":
                include_cpu = True

    print("=" * 70)
    print("MAINTiDOC TEXT EMBEDDING BENCHMARK EXECUTION (FULL GPU MODE)")
    if target_slug:
        print(f"Targeting single candidate: {target_slug}")
    print("=" * 70)
    corpus, queries = load_data()
    print(f"Loaded corpus: {len(corpus)} units")
    print(f"Loaded queries: {len(queries)} verified queries")
    has_gpu = torch.cuda.is_available()
    print(f"GPU Available: {has_gpu}")
    if not has_gpu:
        raise RuntimeError("CUDA GPU unavailable; benchmark stopped to prevent CPU-only results. CUDA required.")
    print(f"CUDA Device: {torch.cuda.get_device_name()} (Default CUDA runtime device, {torch.cuda.get_device_properties(torch.cuda.current_device()).total_memory / (1024**3):.2f} GB)")
    if include_cpu:
        print("Note: Optional CPU profiling enabled via --include-cpu flag (deferred experimental baseline).")
    else:
        print("STRICT EMBEDDING GPU POLICY: Embedding inference executes on default CUDA device. Automatic CPU fallback is DISABLED.")

    global_metrics_records = []
    category_metrics_records = []
    resource_records = []
    all_failure_cases = []

    candidates_to_run = [c for c in CANDIDATES if (target_slug is None or c["slug"] == target_slug)]

    for candidate in candidates_to_run:
        slug = candidate["slug"]
        print(f"\n=======================================================")
        print(f"BENCHMARKING CANDIDATE: {candidate['name']} ({slug})")
        print(f"=======================================================")
        
        has_safetensors = os.path.exists(os.path.join(candidate["path"], "model.safetensors"))
        has_bin = os.path.exists(os.path.join(candidate["path"], "pytorch_model.bin"))
        if not (has_safetensors or has_bin):
            print(f"SKIPPING {slug}: weights not yet available in {candidate['path']}")
            continue

        gpu_profile = None
        try:
            gpu_profile = profile_device(candidate, "cuda", corpus, queries)
        except Exception as e:
            raise RuntimeError(f"GPU benchmark failed for {slug}; refusing CPU fallback") from e

        cpu_profile = None
        if include_cpu:
            try:
                cpu_profile = profile_device(candidate, "cpu", corpus, queries)
            except Exception as e:
                print(f"CPU Benchmark failed for {slug}: {e}")
                cpu_profile = {"device": "CPU", "error": str(e)}

        primary_profile = gpu_profile
        corpus_emb = primary_profile["corpus_embeddings"]
        query_emb = primary_profile["query_embeddings"]
        
        qdrant_ok = test_qdrant_compatibility(
            candidate["name"], candidate["dim"], corpus, corpus_emb, queries, query_emb
        )
        
        print(f"  Evaluating exact similarity search for {len(queries)} queries...")
        sim_matrix = query_emb @ corpus_emb.T
        query_results = []
        model_failures = []
        rankings_dump = []
        
        for q_idx, q in enumerate(queries):
            qid = q["query_id"]
            scores = sim_matrix[q_idx]
            ranked_indices = np.argsort(-scores)
            retrieved_ids = [corpus[idx]["unit_id"] for idx in ranked_indices]
            
            gt = q["relevant_units"]
            metrics = compute_metrics_for_query(retrieved_ids, gt)
            metrics["query_id"] = qid
            metrics["query_language"] = q["query_language"]
            metrics["query_category"] = q["query_category"]
            query_results.append(metrics)
            
            rankings_dump.append({
                "query_id": qid,
                "top_5": [
                    {
                        "rank": r + 1,
                        "unit_id": retrieved_ids[r],
                        "page": corpus[ranked_indices[r]]["page"],
                        "section": corpus[ranked_indices[r]]["section"],
                        "score": float(scores[ranked_indices[r]]),
                        "is_relevant": retrieved_ids[r] in gt
                    }
                    for r in range(5)
                ]
            })
            
            if metrics["recall@5"] == 0.0:
                model_failures.append({
                    "model": slug,
                    "query_id": qid,
                    "query_text": q["query_text"],
                    "query_language": q["query_language"],
                    "query_category": q["query_category"],
                    "expected_units": list(gt.keys()),
                    "expected_pages": q["relevant_pages"],
                    "retrieved_top_5": [
                        {
                            "unit_id": retrieved_ids[r],
                            "page": corpus[ranked_indices[r]]["page"],
                            "section": corpus[ranked_indices[r]]["section"],
                            "score": float(scores[ranked_indices[r]])
                        }
                        for r in range(5)
                    ]
                })

        all_failure_cases.extend(model_failures)
        model_res_dir = os.path.join(RESULTS_DIR, slug)
        os.makedirs(model_res_dir, exist_ok=True)
        with open(os.path.join(model_res_dir, "rankings.jsonl"), "w", encoding="utf-8") as f:
            for r in rankings_dump:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                
        rec5_vals = [r["recall@5"] for r in query_results]
        ndcg5_vals = [r["ndcg@5"] for r in query_results]
        mrr10_vals = [r["mrr@10"] for r in query_results]
        
        rec5_mean, rec5_lo, rec5_hi = bootstrap_ci(rec5_vals)
        ndcg5_mean, ndcg5_lo, ndcg5_hi = bootstrap_ci(ndcg5_vals)
        mrr10_mean, mrr10_lo, mrr10_hi = bootstrap_ci(mrr10_vals)
        
        rec1_mean = float(np.mean([r["recall@1"] for r in query_results]))
        rec3_mean = float(np.mean([r["recall@3"] for r in query_results]))
        rec10_mean = float(np.mean([r["recall@10"] for r in query_results]))
        mrr5_mean = float(np.mean([r["mrr@5"] for r in query_results]))
        ndcg10_mean = float(np.mean([r["ndcg@10"] for r in query_results]))
        
        fr_results = [r for r in query_results if r["query_language"] == "fr"]
        en_results = [r for r in query_results if r["query_language"] == "en"]
        xl_results = [r for r in query_results if r["query_category"] == "J_cross_lingual"]
        
        fr_rec5 = float(np.mean([r["recall@5"] for r in fr_results])) if fr_results else 0.0
        fr_ndcg5 = float(np.mean([r["ndcg@5"] for r in fr_results])) if fr_results else 0.0
        fr_mrr10 = float(np.mean([r["mrr@10"] for r in fr_results])) if fr_results else 0.0

        en_rec5 = float(np.mean([r["recall@5"] for r in en_results])) if en_results else 0.0
        en_ndcg5 = float(np.mean([r["ndcg@5"] for r in en_results])) if en_results else 0.0
        en_mrr10 = float(np.mean([r["mrr@10"] for r in en_results])) if en_results else 0.0

        xl_rec5 = float(np.mean([r["recall@5"] for r in xl_results])) if xl_results else 0.0
        xl_ndcg5 = float(np.mean([r["ndcg@5"] for r in xl_results])) if xl_results else 0.0
        xl_mrr10 = float(np.mean([r["mrr@10"] for r in xl_results])) if xl_results else 0.0

        global_record = {
            "model_slug": slug,
            "model_name": candidate["name"],
            "dim": candidate["dim"],
            "params_m": candidate["params_m"],
            "recall@5": round(rec5_mean, 4),
            "recall@5_ci95": f"[{rec5_lo:.4f}, {rec5_hi:.4f}]",
            "ndcg@5": round(ndcg5_mean, 4),
            "ndcg@5_ci95": f"[{ndcg5_lo:.4f}, {ndcg5_hi:.4f}]",
            "mrr@10": round(mrr10_mean, 4),
            "mrr@10_ci95": f"[{mrr10_lo:.4f}, {mrr10_hi:.4f}]",
            "recall@1": round(rec1_mean, 4),
            "recall@3": round(rec3_mean, 4),
            "recall@10": round(rec10_mean, 4),
            "mrr@5": round(mrr5_mean, 4),
            "ndcg@10": round(ndcg10_mean, 4),
            "fr_recall@5": round(fr_rec5, 4),
            "fr_ndcg@5": round(fr_ndcg5, 4),
            "fr_mrr@10": round(fr_mrr10, 4),
            "en_recall@5": round(en_rec5, 4),
            "cross_lingual_recall@5": round(xl_rec5, 4),
            "cross_lingual_ndcg@5": round(xl_ndcg5, 4),
            "qdrant_compatible": qdrant_ok,
            "recall@5_failures_count": len(model_failures)
        }
        global_metrics_records.append(global_record)
        
        categories = sorted(list(set(q["query_category"] for q in queries)))
        for cat in categories:
            cat_res = [r for r in query_results if r["query_category"] == cat]
            if cat_res:
                category_metrics_records.append({
                    "model_slug": slug,
                    "category": cat,
                    "count": len(cat_res),
                    "recall@5": round(float(np.mean([r["recall@5"] for r in cat_res])), 4),
                    "ndcg@5": round(float(np.mean([r["ndcg@5"] for r in cat_res])), 4),
                    "mrr@10": round(float(np.mean([r["mrr@10"] for r in cat_res])), 4)
                })

        raw_vector_bytes = len(corpus) * candidate["dim"] * 4
        resource_records.append({
            "model_slug": slug,
            "dim": candidate["dim"],
            "raw_corpus_vector_kb": round(raw_vector_bytes / 1024, 2),
            "vector_10k_mb": round((10000 * candidate["dim"] * 4) / (1024 * 1024), 2),
            "cpu_load_time_s": cpu_profile.get("load_time_s") if cpu_profile else None,
            "cpu_corpus_encode_s": cpu_profile.get("corpus_encode_time_s") if cpu_profile else None,
            "cpu_query_median_ms": cpu_profile.get("query_latency_median_ms") if cpu_profile else None,
            "cpu_query_p95_ms": cpu_profile.get("query_latency_p95_ms") if cpu_profile else None,
            "cpu_peak_ram_mb": cpu_profile.get("peak_ram_mb") if cpu_profile else None,
            "gpu_load_time_s": gpu_profile.get("load_time_s") if gpu_profile else None,
            "gpu_corpus_encode_s": gpu_profile.get("corpus_encode_time_s") if gpu_profile else None,
            "gpu_query_median_ms": gpu_profile.get("query_latency_median_ms") if gpu_profile else None,
            "gpu_query_p95_ms": gpu_profile.get("query_latency_p95_ms") if gpu_profile else None,
            "gpu_peak_vram_mb": gpu_profile.get("peak_vram_mb") if gpu_profile else None
        })

    # Merge with existing results if available
    metrics_csv = os.path.join(RESULTS_DIR, "metrics.csv")
    if os.path.exists(metrics_csv) and global_metrics_records:
        try:
            df_old = pd.read_csv(metrics_csv)
            new_slugs = [r["model_slug"] for r in global_metrics_records]
            df_old = df_old[~df_old["model_slug"].isin(new_slugs)]
            df_merged = pd.concat([df_old, pd.DataFrame(global_metrics_records)], ignore_index=True)
            df_merged.to_csv(metrics_csv, index=False)
        except Exception as e:
            print(f"Warning merging metrics.csv: {e}")
            pd.DataFrame(global_metrics_records).to_csv(metrics_csv, index=False)
    else:
        pd.DataFrame(global_metrics_records).to_csv(metrics_csv, index=False)

    cat_csv = os.path.join(RESULTS_DIR, "metrics_by_category.csv")
    if os.path.exists(cat_csv) and category_metrics_records:
        try:
            df_old_cat = pd.read_csv(cat_csv)
            new_slugs = list(set(r["model_slug"] for r in category_metrics_records))
            df_old_cat = df_old_cat[~df_old_cat["model_slug"].isin(new_slugs)]
            df_merged_cat = pd.concat([df_old_cat, pd.DataFrame(category_metrics_records)], ignore_index=True)
            df_merged_cat.to_csv(cat_csv, index=False)
        except Exception as e:
            print(f"Warning merging metrics_by_category.csv: {e}")
            pd.DataFrame(category_metrics_records).to_csv(cat_csv, index=False)
    else:
        pd.DataFrame(category_metrics_records).to_csv(cat_csv, index=False)

    res_csv = os.path.join(RESULTS_DIR, "resource_metrics.csv")
    if os.path.exists(res_csv) and resource_records:
        try:
            df_old_res = pd.read_csv(res_csv)
            new_slugs = [r["model_slug"] for r in resource_records]
            df_old_res = df_old_res[~df_old_res["model_slug"].isin(new_slugs)]
            df_merged_res = pd.concat([df_old_res, pd.DataFrame(resource_records)], ignore_index=True)
            df_merged_res.to_csv(res_csv, index=False)
        except Exception as e:
            print(f"Warning merging resource_metrics.csv: {e}")
            pd.DataFrame(resource_records).to_csv(res_csv, index=False)
    else:
        pd.DataFrame(resource_records).to_csv(res_csv, index=False)

    fc_path = os.path.join(RESULTS_DIR, "failure_cases.jsonl")
    existing_fcs = []
    if os.path.exists(fc_path):
        try:
            with open(fc_path, "r", encoding="utf-8") as f:
                existing_fcs = [json.loads(line) for line in f if line.strip()]
            new_slugs = set(fc["candidate_slug"] for fc in all_failure_cases)
            existing_fcs = [fc for fc in existing_fcs if fc.get("candidate_slug") not in new_slugs]
        except Exception as e:
            print(f"Warning reading existing failure cases: {e}")
    all_combined_fcs = existing_fcs + all_failure_cases
    with open(fc_path, "w", encoding="utf-8") as f:
        for fc in all_combined_fcs:
            f.write(json.dumps(fc, ensure_ascii=False) + "\n")

    print("\n" + "=" * 70)
    print("BENCHMARK COMPLETED SUCCESSFULLY!")
    print("=" * 70)
    if global_metrics_records:
        df_summary = pd.DataFrame(global_metrics_records)[
            ["model_slug", "dim", "recall@5", "ndcg@5", "mrr@10", "fr_recall@5", "cross_lingual_recall@5", "recall@5_failures_count"]
        ]
        print(df_summary.to_string(index=False))

if __name__ == "__main__":
    run_benchmark()
