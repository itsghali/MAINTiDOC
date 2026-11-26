import os
import json
import numpy as np

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
DATA_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "hon_ia_ppe_132074")
RESULTS_DIR = os.path.join(DATA_DIR, "results")
QUERIES_PATH = os.path.join(DATA_DIR, "queries.jsonl")

def compute_dcg(relevances, k=5):
    relevances = relevances[:k]
    if len(relevances) == 0:
        return 0.0
    discounts = np.log2(np.arange(2, len(relevances) + 2))
    return float(np.sum((2.0 ** np.array(relevances) - 1.0) / discounts))

def compute_ndcg(retrieved_ids, gt, k=5):
    actual_rel = [gt.get(uid, 0) for uid in retrieved_ids[:k]]
    actual_dcg = compute_dcg(actual_rel, k)
    ideal_rel = sorted(gt.values(), reverse=True)[:k]
    ideal_dcg = compute_dcg(ideal_rel, k)
    if ideal_dcg == 0.0:
        return 0.0
    return actual_dcg / ideal_dcg

def main():
    with open(QUERIES_PATH, "r", encoding="utf-8") as f:
        queries = {q["query_id"]: q for q in (json.loads(line) for line in f if line.strip())}

    def load_rankings(slug):
        path = os.path.join(RESULTS_DIR, slug, "rankings.jsonl")
        with open(path, "r", encoding="utf-8") as f:
            return {r["query_id"]: [item["unit_id"] for item in r["top_5"]] for r in (json.loads(line) for line in f if line.strip())}

    bge_ranks = load_rankings("bge-m3")
    e5_ranks = load_rankings("multilingual-e5-base")
    mpnet_ranks = load_rankings("paraphrase-multilingual-mpnet-base-v2")

    print("======================================================================")
    print("PAIRWISE ANALYSIS: BAAI/bge-m3 vs intfloat/multilingual-e5-base")
    print("======================================================================")
    
    bge_wins_r5 = 0
    e5_wins_r5 = 0
    ties_r5 = 0
    both_success_r5 = 0
    both_fail_r5 = 0
    unique_bge_r5 = 0
    unique_e5_r5 = 0

    bge_wins_ndcg = 0
    e5_wins_ndcg = 0
    ties_ndcg = 0

    unique_bge_queries = []
    unique_e5_queries = []

    for qid, q in queries.items():
        gt = q["relevant_units"]
        rel_ids = set(gt.keys())

        bge_top5 = bge_ranks[qid][:5]
        e5_top5 = e5_ranks[qid][:5]

        bge_hit = 1.0 if any(uid in rel_ids for uid in bge_top5) else 0.0
        e5_hit = 1.0 if any(uid in rel_ids for uid in e5_top5) else 0.0

        bge_ndcg = compute_ndcg(bge_top5, gt, 5)
        e5_ndcg = compute_ndcg(e5_top5, gt, 5)

        if bge_hit > e5_hit:
            bge_wins_r5 += 1
            unique_bge_r5 += 1
            unique_bge_queries.append((qid, q["query_category"], q["query_language"], q["query_text"]))
        elif e5_hit > bge_hit:
            e5_wins_r5 += 1
            unique_e5_r5 += 1
            unique_e5_queries.append((qid, q["query_category"], q["query_language"], q["query_text"]))
        else:
            ties_r5 += 1
            if bge_hit == 1.0:
                both_success_r5 += 1
            else:
                both_fail_r5 += 1

        if bge_ndcg > e5_ndcg + 1e-4:
            bge_wins_ndcg += 1
        elif e5_ndcg > bge_ndcg + 1e-4:
            e5_wins_ndcg += 1
        else:
            ties_ndcg += 1

    print(f"Total evaluated queries: {len(queries)}")
    print(f"\n[Recall@5 Breakdown]")
    print(f"  BAAI/bge-m3 Wins (Unique Successes)  : {bge_wins_r5} ({bge_wins_r5/len(queries)*100:.1f}%)")
    print(f"  intfloat/multilingual-e5-base Wins   : {e5_wins_r5} ({e5_wins_r5/len(queries)*100:.1f}%)")
    print(f"  Ties                                 : {ties_r5} ({ties_r5/len(queries)*100:.1f}%)")
    print(f"    - Both succeeded                   : {both_success_r5}")
    print(f"    - Both failed                      : {both_fail_r5}")
    print(f"\n[nDCG@5 Breakdown]")
    print(f"  BAAI/bge-m3 Wins                     : {bge_wins_ndcg} ({bge_wins_ndcg/len(queries)*100:.1f}%)")
    print(f"  intfloat/multilingual-e5-base Wins   : {e5_wins_ndcg} ({e5_wins_ndcg/len(queries)*100:.1f}%)")
    print(f"  Ties                                 : {ties_ndcg} ({ties_ndcg/len(queries)*100:.1f}%)")

    print("\n--- Queries where BGE-M3 uniquely succeeded (E5 failed) [Sample up to 6] ---")
    for qid, cat, lang, text in unique_bge_queries[:6]:
        print(f"  - {qid} [{cat}, {lang}]: '{text}'")

    print("\n--- Queries where E5 uniquely succeeded (BGE-M3 failed) ---")
    for qid, cat, lang, text in unique_e5_queries:
        print(f"  - {qid} [{cat}, {lang}]: '{text}'")

if __name__ == "__main__":
    main()

