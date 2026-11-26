import os
import json
import numpy as np
import pandas as pd

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
RESULTS_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "reranker", "baseline", "results")
QUERIES_PATH = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "multidoc_confirmation", "queries.jsonl")

MODELS = [
    {"slug": "no_reranker", "name": "No Reranker (BGE-M3)"},
    {"slug": "ms-marco-MiniLM-L-6-v2", "name": "ms-marco-MiniLM-L-6-v2"},
    {"slug": "mmarco-mMiniLMv2-L12-H384-v1", "name": "mmarco-mMiniLMv2-L12-H384-v1"},
    {"slug": "bge-reranker-base", "name": "bge-reranker-base"}
]

# Load queries metadata
queries_meta = {}
with open(QUERIES_PATH, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            q = json.loads(line)
            queries_meta[q["query_id"]] = q

# Load per-query rankings and metrics
model_data = {}
for m in MODELS:
    file_path = os.path.join(RESULTS_DIR, f"rankings_{m['slug']}.jsonl")
    data = {}
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                item = json.loads(line)
                data[item["query_id"]] = item
    model_data[m["slug"]] = data

query_ids = list(queries_meta.keys())
n_queries = len(query_ids)
print(f"[STATISTICS] Loaded metrics for {n_queries} queries across {len(MODELS)} models.")

# ---------------------------------------------------------
# Paired Bootstrap Function
# ---------------------------------------------------------
def paired_bootstrap(diffs, n_resamples=2000, ci_level=0.95, seed=42):
    rng = np.random.default_rng(seed)
    diffs = np.array(diffs)
    mean_diff = float(np.mean(diffs))
    
    boot_means = []
    n = len(diffs)
    for _ in range(n_resamples):
        sample = rng.choice(diffs, size=n, replace=True)
        boot_means.append(np.mean(sample))
        
    alpha = (1.0 - ci_level) / 2.0
    ci_lower = float(np.percentile(boot_means, 100 * alpha))
    ci_upper = float(np.percentile(boot_means, 100 * (1 - alpha)))
    
    return mean_diff, ci_lower, ci_upper

# ---------------------------------------------------------
# 1. Compare Rerankers against Baseline (no_reranker)
# ---------------------------------------------------------
metrics_to_test = ["ndcg@5", "mrr@10", "recall@5", "hit@1"]
stat_rows = []

baseline_slug = "no_reranker"
for m in MODELS:
    if m["slug"] == baseline_slug:
        continue
    
    cand_slug = m["slug"]
    for metric in metrics_to_test:
        diffs = []
        for qid in query_ids:
            score_cand = model_data[cand_slug][qid]["metrics"][metric]
            score_base = model_data[baseline_slug][qid]["metrics"][metric]
            diffs.append(score_cand - score_base)
            
        mean_diff, ci_l, ci_u = paired_bootstrap(diffs, n_resamples=2000, seed=42)
        stat_rows.append({
            "model_a": m["name"],
            "model_b": "No Reranker",
            "metric": metric,
            "mean_a": float(np.mean([model_data[cand_slug][qid]["metrics"][metric] for qid in query_ids])),
            "mean_b": float(np.mean([model_data[baseline_slug][qid]["metrics"][metric] for qid in query_ids])),
            "delta": mean_diff,
            "ci_95_lower": ci_l,
            "ci_95_upper": ci_u,
            "significant_95": "YES" if (ci_l > 0 or ci_u < 0) else "NO"
        })

# Pairwise comparisons between rerankers
pairs_to_test = [
    ("bge-reranker-base", "mmarco-mMiniLMv2-L12-H384-v1"),
    ("bge-reranker-base", "ms-marco-MiniLM-L-6-v2"),
    ("mmarco-mMiniLMv2-L12-H384-v1", "ms-marco-MiniLM-L-6-v2")
]

for slug_a, slug_b in pairs_to_test:
    name_a = next(x["name"] for x in MODELS if x["slug"] == slug_a)
    name_b = next(x["name"] for x in MODELS if x["slug"] == slug_b)
    for metric in ["ndcg@5", "mrr@10"]:
        diffs = []
        for qid in query_ids:
            score_a = model_data[slug_a][qid]["metrics"][metric]
            score_b = model_data[slug_b][qid]["metrics"][metric]
            diffs.append(score_a - score_b)
            
        mean_diff, ci_l, ci_u = paired_bootstrap(diffs, n_resamples=2000, seed=42)
        stat_rows.append({
            "model_a": name_a,
            "model_b": name_b,
            "metric": metric,
            "mean_a": float(np.mean([model_data[slug_a][qid]["metrics"][metric] for qid in query_ids])),
            "mean_b": float(np.mean([model_data[slug_b][qid]["metrics"][metric] for qid in query_ids])),
            "delta": mean_diff,
            "ci_95_lower": ci_l,
            "ci_95_upper": ci_u,
            "significant_95": "YES" if (ci_l > 0 or ci_u < 0) else "NO"
        })

df_stats = pd.DataFrame(stat_rows)
df_stats.to_csv(os.path.join(RESULTS_DIR, "statistical_significance.csv"), index=False)
print(f"[STATISTICS] Saved statistical significance to {os.path.join(RESULTS_DIR, 'statistical_significance.csv')}")

# ---------------------------------------------------------
# 2. Pairwise Win / Loss / Tie Matrix
# ---------------------------------------------------------
win_loss_rows = []
all_slugs = [m["slug"] for m in MODELS]
threshold = 0.001

for slug_a in all_slugs:
    name_a = next(x["name"] for x in MODELS if x["slug"] == slug_a)
    for slug_b in all_slugs:
        if slug_a == slug_b:
            continue
        name_b = next(x["name"] for x in MODELS if x["slug"] == slug_b)
        
        wins = 0
        losses = 0
        ties = 0
        
        for qid in query_ids:
            score_a = model_data[slug_a][qid]["metrics"]["ndcg@5"]
            score_b = model_data[slug_b][qid]["metrics"]["ndcg@5"]
            diff = score_a - score_b
            if diff > threshold:
                wins += 1
            elif diff < -threshold:
                losses += 1
            else:
                ties += 1
                
        win_loss_rows.append({
            "model_a": name_a,
            "model_b": name_b,
            "metric": "ndcg@5",
            "wins": wins,
            "losses": losses,
            "ties": ties,
            "total_queries": n_queries,
            "win_rate_pct": (wins / n_queries) * 100.0,
            "loss_rate_pct": (losses / n_queries) * 100.0,
            "tie_rate_pct": (ties / n_queries) * 100.0
        })

df_win_loss = pd.DataFrame(win_loss_rows)
df_win_loss.to_csv(os.path.join(RESULTS_DIR, "pairwise_win_loss.csv"), index=False)
print(f"[STATISTICS] Saved pairwise win/loss to {os.path.join(RESULTS_DIR, 'pairwise_win_loss.csv')}")

# ---------------------------------------------------------
# 3. Failure & Degradation Inspection (Focus on Best Model vs Baseline)
# ---------------------------------------------------------
best_model_slug = "bge-reranker-base"
failure_cases = []

for qid in query_ids:
    q_meta = queries_meta[qid]
    base_m = model_data[baseline_slug][qid]["metrics"]
    best_m = model_data[best_model_slug][qid]["metrics"]
    
    delta_ndcg = best_m["ndcg@5"] - base_m["ndcg@5"]
    delta_mrr = best_m["mrr@10"] - base_m["mrr@10"]
    delta_recall = best_m["recall@5"] - base_m["recall@5"]
    
    case_type = "tie"
    if delta_ndcg > 0.001:
        case_type = "improved"
    elif delta_ndcg < -0.001:
        case_type = "degraded"
        
    failure_cases.append({
        "query_id": qid,
        "case_type": case_type,
        "query_text": q_meta["query_text"],
        "query_language": q_meta["query_language"],
        "query_category": q_meta["query_category"],
        "doc_id": q_meta["doc_id"],
        "relevant_units": q_meta.get("relevant_units", {}),
        "baseline_ndcg5": base_m["ndcg@5"],
        "reranker_ndcg5": best_m["ndcg@5"],
        "delta_ndcg5": delta_ndcg,
        "baseline_mrr10": base_m["mrr@10"],
        "reranker_mrr10": best_m["mrr@10"],
        "delta_mrr10": delta_mrr,
        "baseline_top5": model_data[baseline_slug][qid]["top_20_units"][:5],
        "reranker_top5": model_data[best_model_slug][qid]["top_20_units"][:5],
        "verification_notes": q_meta.get("verification_notes", "")
    })

# Sort by delta_ndcg ascending so worst degradations are first
failure_cases.sort(key=lambda x: x["delta_ndcg5"])

with open(os.path.join(RESULTS_DIR, "failure_cases.jsonl"), "w", encoding="utf-8") as f:
    for case in failure_cases:
        f.write(json.dumps(case, ensure_ascii=False) + "\n")

print(f"[STATISTICS] Saved {len(failure_cases)} query comparisons to {os.path.join(RESULTS_DIR, 'failure_cases.jsonl')}")
degraded = sum(1 for c in failure_cases if c["case_type"] == "degraded")
improved = sum(1 for c in failure_cases if c["case_type"] == "improved")
ties = sum(1 for c in failure_cases if c["case_type"] == "tie")
print(f"[SUMMARY] Improved: {improved} | Degraded: {degraded} | Tied: {ties}")

