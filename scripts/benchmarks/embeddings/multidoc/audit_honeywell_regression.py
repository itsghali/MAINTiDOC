import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[4] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import json
import math
import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
PILOT_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "hon_ia_ppe_132074")
MULTIDOC_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "multidoc_confirmation")
MODEL_PATH = str(MODEL_ROOT / "embeddings/bge-m3")

device = torch.device("cuda")

def compute_dcg(relevances, k):
    dcg = 0.0
    for rank, rel in enumerate(relevances[:k], start=1):
        if rel > 0:
            dcg += rel / math.log2(rank + 1)
    return dcg

def eval_query(ranked_ids, targets, mode="standard"):
    # targets: {uid: grade}
    total_rel = len(targets)
    rel_at_ranks = [targets.get(uid, 0) for uid in ranked_ids]
    binary_hits = [1 if r > 0 else 0 for r in rel_at_ranks]

    sorted_ideal = sorted(targets.values(), reverse=True)
    idcg_5 = compute_dcg(sorted_ideal, 5)
    idcg_10 = compute_dcg(sorted_ideal, 10)
    dcg_5 = compute_dcg(rel_at_ranks, 5)
    dcg_10 = compute_dcg(rel_at_ranks, 10)
    ndcg_5 = (dcg_5 / idcg_5) if idcg_5 > 0 else 0.0

    hit_1 = 1.0 if sum(binary_hits[:1]) > 0 else 0.0
    hit_5 = 1.0 if sum(binary_hits[:5]) > 0 else 0.0

    # True recall vs Binary hit rate
    rec_5_true = sum(binary_hits[:5]) / total_rel if total_rel > 0 else 0.0
    rec_5_binary = 1.0 if hit_5 > 0 else 0.0

    first_hit = None
    for r, h in enumerate(binary_hits[:10], start=1):
        if h > 0:
            first_hit = r
            break
    mrr_10 = (1.0 / first_hit) if first_hit else 0.0

    return {
        "true_recall@5": rec_5_true,
        "binary_recall@5": rec_5_binary,
        "hit@5": hit_5,
        "ndcg@5": ndcg_5,
        "mrr@10": mrr_10
    }

def run_audit():
    # Load 65 queries
    with open(os.path.join(PILOT_DIR, "queries.jsonl"), "r", encoding="utf-8") as f:
        queries = [json.loads(l) for l in f if l.strip()]

    # Load 208 honeywell units
    with open(os.path.join(PILOT_DIR, "corpus_units.jsonl"), "r", encoding="utf-8") as f:
        hon_units = [json.loads(l) for l in f if l.strip()]

    # Load 234 multidoc units
    with open(os.path.join(MULTIDOC_DIR, "corpus_units.jsonl"), "r", encoding="utf-8") as f:
        multidoc_units = [json.loads(l) for l in f if l.strip()]

    print(f"Loaded {len(queries)} queries, {len(hon_units)} Honeywell units, {len(multidoc_units)} Multi-Doc units.")

    # Load BGE-M3
    model = SentenceTransformer(MODEL_PATH, device=device)

    # Encode
    hon_texts = [u["text"] for u in hon_units]
    hon_embs = model.encode(hon_texts, batch_size=16, device=device, normalize_embeddings=True, convert_to_tensor=True)

    multidoc_texts = [u["text"] for u in multidoc_units]
    multidoc_embs = model.encode(multidoc_texts, batch_size=16, device=device, normalize_embeddings=True, convert_to_tensor=True)

    q_texts = [q["query_text"] for q in queries]
    q_embs = model.encode(q_texts, batch_size=16, device=device, normalize_embeddings=True, convert_to_tensor=True)

    # Similarity
    sim_hon = torch.mm(q_embs, hon_embs.t()).cpu().numpy()
    sim_multi = torch.mm(q_embs, multidoc_embs.t()).cpu().numpy()

    hon_id_map = [u["unit_id"] for u in hon_units]
    multi_id_map = [u["unit_id"] for u in multidoc_units]
    multi_doc_map = [u.get("doc_id") or u.get("document_id") for u in multidoc_units]

    res_hon = []
    res_multi = []
    cross_doc_displacements = []

    for q_idx, q in enumerate(queries):
        qid = q["query_id"]
        targets = q["relevant_units"]

        # Honeywell-only ranking
        hon_scores = sim_hon[q_idx]
        hon_sorted = np.argsort(-hon_scores)
        hon_top = [hon_id_map[i] for i in hon_sorted]
        res_hon.append(eval_query(hon_top, targets))

        # Multi-document ranking
        multi_scores = sim_multi[q_idx]
        multi_sorted = np.argsort(-multi_scores)
        multi_top = [multi_id_map[i] for i in multi_sorted]
        multi_top_docs = [multi_doc_map[i] for i in multi_sorted]
        res_multi.append(eval_query(multi_top, targets))

        # Check if foreign document units entered top-5
        foreign_in_top5 = [
            (multi_top[i], multi_top_docs[i], float(multi_scores[multi_sorted[i]]))
            for i in range(5) if multi_top_docs[i] != "hon-ia-ppe-132074" and "hon" not in str(multi_top_docs[i]).lower()
        ]
        if foreign_in_top5:
            cross_doc_displacements.append({
                "query_id": qid,
                "query_text": q["query_text"],
                "foreign_top5": foreign_in_top5,
                "hon_hit5": res_hon[-1]["hit@5"],
                "multi_hit5": res_multi[-1]["hit@5"]
            })

    df_hon = pd.DataFrame(res_hon)
    df_multi = pd.DataFrame(res_multi)

    print("\n" + "=" * 70)
    print("CONTROLLED AUDIT: HONEYWELL-ONLY VS MULTI-DOCUMENT RETRIEVAL")
    print("=" * 70)
    print(f"Setting A: Honeywell-Only (208 candidates):")
    print(f"  Binary Recall@5 (Pilot formula / Hit@5) : {df_hon['binary_recall@5'].mean():.4f} ({df_hon['binary_recall@5'].sum():.0f}/65)")
    print(f"  True Multilabel Recall@5 (sum hits / len): {df_hon['true_recall@5'].mean():.4f}")
    print(f"  nDCG@5                                  : {df_hon['ndcg@5'].mean():.4f}")
    print(f"  MRR@10                                  : {df_hon['mrr@10'].mean():.4f}")

    print(f"\nSetting B: Multi-Document Corpus (234 candidates):")
    print(f"  Binary Recall@5 (Pilot formula / Hit@5) : {df_multi['binary_recall@5'].mean():.4f} ({df_multi['binary_recall@5'].sum():.0f}/65)")
    print(f"  True Multilabel Recall@5 (sum hits / len): {df_multi['true_recall@5'].mean():.4f}")
    print(f"  nDCG@5                                  : {df_multi['ndcg@5'].mean():.4f}")
    print(f"  MRR@10                                  : {df_multi['mrr@10'].mean():.4f}")

    delta_bin_rec = df_multi['binary_recall@5'].mean() - df_hon['binary_recall@5'].mean()
    delta_true_rec = df_multi['true_recall@5'].mean() - df_hon['true_recall@5'].mean()
    delta_ndcg = df_multi['ndcg@5'].mean() - df_hon['ndcg@5'].mean()
    delta_mrr = df_multi['mrr@10'].mean() - df_hon['mrr@10'].mean()

    print(f"\nDifferences (Setting B - Setting A):")
    print(f"  Delta Binary Recall@5 (Hit@5) : {delta_bin_rec:+.4f}")
    print(f"  Delta True Recall@5           : {delta_true_rec:+.4f}")
    print(f"  Delta nDCG@5                  : {delta_ndcg:+.4f}")
    print(f"  Delta MRR@10                  : {delta_mrr:+.4f}")

    print(f"\nCross-document displacements into top-5 for Honeywell queries: {len(cross_doc_displacements)} queries")
    for d in cross_doc_displacements:
        print(f"  Query {d['query_id']}: '{d['query_text'][:60]}...'")
        for f_uid, f_doc, f_score in d['foreign_top5']:
            print(f"    -> Displaced by {f_uid} from doc {f_doc} (score: {f_score:.4f})")

if __name__ == "__main__":
    run_audit()

