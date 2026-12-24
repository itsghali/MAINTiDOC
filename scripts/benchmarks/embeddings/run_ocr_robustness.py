import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import sys
import json
import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer

# Apply safe torch.load patch
_orig_torch_load = torch.load
def _safe_torch_load(*args, **kwargs):
    kwargs["weights_only"] = False
    return _orig_torch_load(*args, **kwargs)
torch.load = _safe_torch_load

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
DATA_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "hon_ia_ppe_132074")
OCR_OUTPUTS_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "ocr", "outputs", "doctr")
RESULTS_DIR = os.path.join(DATA_DIR, "results")

CORPUS_PATH = os.path.join(DATA_DIR, "corpus_units.jsonl")
OCR_CORPUS_PATH = os.path.join(DATA_DIR, "corpus_units_ocr.jsonl")
QUERIES_PATH = os.path.join(DATA_DIR, "queries.jsonl")

CANDIDATES = [
    {
        "slug": "bge-m3",
        "name": "BAAI/bge-m3",
        "path": str(MODEL_ROOT / "embeddings/bge-m3"),
        "dim": 1024,
        "query_prefix": "",
        "doc_prefix": "",
    },
    {
        "slug": "multilingual-e5-base",
        "name": "intfloat/multilingual-e5-base",
        "path": str(MODEL_ROOT / "embeddings/multilingual-e5-base"),
        "dim": 768,
        "query_prefix": "query: ",
        "doc_prefix": "passage: ",
    },
    {
        "slug": "paraphrase-multilingual-mpnet-base-v2",
        "name": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
        "path": str(MODEL_ROOT / "embeddings/paraphrase-multilingual-mpnet-base-v2"),
        "dim": 768,
        "query_prefix": "",
        "doc_prefix": "",
    },
    {
        "slug": "paraphrase-multilingual-MiniLM-L12-v2",
        "name": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "path": str(MODEL_ROOT / "embeddings/paraphrase-multilingual-MiniLM-L12-v2"),
        "dim": 384,
        "query_prefix": "",
        "doc_prefix": "",
    }
]

def build_ocr_corpus():
    with open(CORPUS_PATH, "r", encoding="utf-8") as f:
        corpus = [json.loads(line) for line in f if line.strip()]

    # Load available docTR OCR texts for pages
    ocr_page_texts = {}
    for fname in os.listdir(OCR_OUTPUTS_DIR):
        if fname.startswith("hon_page_") and fname.endswith("_clean.json"):
            # e.g. hon_page_39_clean.json -> page 39
            parts = fname.split("_")
            p_num = int(parts[2])
            with open(os.path.join(OCR_OUTPUTS_DIR, fname), "r", encoding="utf-8") as f:
                d = json.load(f)
                ocr_page_texts[p_num] = d.get("text", "")

    print(f"Loaded docTR OCR text for {len(ocr_page_texts)} pages: {sorted(list(ocr_page_texts.keys()))}")

    ocr_corpus = []
    replaced_count = 0
    for u in corpus:
        p = u["page"]
        new_u = dict(u)
        if p in ocr_page_texts and ocr_page_texts[p].strip():
            # Replace text with OCR extracted text for this page
            new_u["text"] = ocr_page_texts[p]
            new_u["text_source"] = "docTR_1.1.0_GPU"
            replaced_count += 1
        else:
            new_u["text_source"] = "native_pdf"
        ocr_corpus.append(new_u)

    with open(OCR_CORPUS_PATH, "w", encoding="utf-8") as f:
        for u in ocr_corpus:
            f.write(json.dumps(u, ensure_ascii=False) + "\n")

    print(f"OCR corpus created: {len(ocr_corpus)} units ({replaced_count} units replaced with docTR OCR text).")
    print(f"Saved to: {OCR_CORPUS_PATH}")
    return ocr_corpus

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

def evaluate_ocr_robustness(target_slug=None):
    if target_slug is None and len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            if arg.startswith("--slug="):
                target_slug = arg.split("=")[1]
            elif arg == "--slug" and sys.argv.index(arg) + 1 < len(sys.argv):
                target_slug = sys.argv[sys.argv.index(arg) + 1]

    print("=" * 70)
    print("TRACK B — OCR-DERIVED RETRIEVAL ROBUSTNESS BENCHMARK")
    if target_slug:
        print(f"Targeting single candidate: {target_slug}")
    print("=" * 70)
    ocr_corpus = build_ocr_corpus()
    with open(QUERIES_PATH, "r", encoding="utf-8") as f:
        queries = [json.loads(line) for line in f if line.strip()]

    # Load baseline Track A clean metrics
    clean_metrics_path = os.path.join(RESULTS_DIR, "metrics.csv")
    clean_df = pd.read_csv(clean_metrics_path) if os.path.exists(clean_metrics_path) else None

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU unavailable; OCR robustness benchmark stopped to prevent CPU fallback. CUDA required.")
    device = "cuda"
    print(f"CUDA inference device: {torch.cuda.get_device_name()} (Default CUDA runtime device)")
    ocr_records = []

    candidates_to_run = [c for c in CANDIDATES if (target_slug is None or c["slug"] == target_slug)]

    for candidate in candidates_to_run:
        slug = candidate["slug"]
        has_safetensors = os.path.exists(os.path.join(candidate["path"], "model.safetensors"))
        has_bin = os.path.exists(os.path.join(candidate["path"], "pytorch_model.bin"))
        if not (has_safetensors or has_bin):
            print(f"Skipping {slug}: weights not yet available")
            continue

        print(f"\nEvaluating Track B OCR robustness for {candidate['name']} ({slug})...")
        model = SentenceTransformer(candidate["path"], device=device)
        if model.device.type != "cuda":
            raise RuntimeError(f"{candidate['name']} loaded on {model.device}, expected CUDA device")

        corpus_texts = [candidate["doc_prefix"] + u["text"] for u in ocr_corpus]
        corpus_emb = model.encode(corpus_texts, batch_size=32, show_progress_bar=False, normalize_embeddings=True)

        query_texts = [candidate["query_prefix"] + q["query_text"] for q in queries]
        query_emb = model.encode(query_texts, batch_size=32, show_progress_bar=False, normalize_embeddings=True)

        sim_matrix = query_emb @ corpus_emb.T
        query_results = []
        for q_idx, q in enumerate(queries):
            gt = q["relevant_units"]
            relevant_ids = set(gt.keys())
            scores = sim_matrix[q_idx]
            ranked_indices = np.argsort(-scores)
            retrieved_ids = [ocr_corpus[idx]["unit_id"] for idx in ranked_indices]

            top5 = retrieved_ids[:5]
            hit5 = 1.0 if any(uid in relevant_ids for uid in top5) else 0.0
            ndcg5 = compute_ndcg(retrieved_ids, gt, 5)

            rr_10 = 0.0
            for rank, uid in enumerate(retrieved_ids[:10], 1):
                if uid in relevant_ids:
                    rr_10 = 1.0 / rank
                    break

            query_results.append({
                "recall@5": hit5,
                "ndcg@5": ndcg5,
                "mrr@10": rr_10
            })

        rec5 = float(np.mean([r["recall@5"] for r in query_results]))
        ndcg5 = float(np.mean([r["ndcg@5"] for r in query_results]))
        mrr10 = float(np.mean([r["mrr@10"] for r in query_results]))

        # Look up clean baseline
        clean_rec5 = None
        clean_ndcg5 = None
        clean_mrr10 = None
        if clean_df is not None and slug in clean_df["model_slug"].values:
            row = clean_df[clean_df["model_slug"] == slug].iloc[0]
            clean_rec5 = float(row["recall@5"])
            clean_ndcg5 = float(row["ndcg@5"])
            clean_mrr10 = float(row["mrr@10"])

        delta_rec5 = (rec5 - clean_rec5) if clean_rec5 is not None else 0.0
        delta_ndcg5 = (ndcg5 - clean_ndcg5) if clean_ndcg5 is not None else 0.0
        delta_mrr10 = (mrr10 - clean_mrr10) if clean_mrr10 is not None else 0.0

        ocr_records.append({
            "model_slug": slug,
            "track_a_recall@5": clean_rec5,
            "track_b_ocr_recall@5": round(rec5, 4),
            "delta_recall@5": round(delta_rec5, 4),
            "track_a_ndcg@5": clean_ndcg5,
            "track_b_ocr_ndcg@5": round(ndcg5, 4),
            "delta_ndcg@5": round(delta_ndcg5, 4),
            "track_a_mrr@10": clean_mrr10,
            "track_b_ocr_mrr@10": round(mrr10, 4),
            "delta_mrr@10": round(delta_mrr10, 4)
        })

        del model
        if "cuda" in device:
            torch.cuda.empty_cache()

    out_csv = os.path.join(RESULTS_DIR, "ocr_robustness_metrics.csv")
    if os.path.exists(out_csv) and ocr_records:
        try:
            df_old = pd.read_csv(out_csv)
            new_slugs = [r["model_slug"] for r in ocr_records]
            df_old = df_old[~df_old["model_slug"].isin(new_slugs)]
            df_ocr = pd.concat([df_old, pd.DataFrame(ocr_records)], ignore_index=True)
        except Exception as e:
            print(f"Warning merging ocr_robustness_metrics.csv: {e}")
            df_ocr = pd.DataFrame(ocr_records)
    else:
        df_ocr = pd.DataFrame(ocr_records)
    df_ocr.to_csv(out_csv, index=False)
    print("\n" + "=" * 70)
    print("TRACK B OCR ROBUSTNESS RESULTS:")
    print("=" * 70)
    print(df_ocr.to_string(index=False))

if __name__ == "__main__":
    evaluate_ocr_robustness()

