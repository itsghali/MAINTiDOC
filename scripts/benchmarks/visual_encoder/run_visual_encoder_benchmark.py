import os
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import sys
import json
import time
import math
import numpy as np
import pandas as pd
import torch
from PIL import Image
from transformers import AutoProcessor, AutoModel, CLIPProcessor, CLIPModel
from sentence_transformers import SentenceTransformer

# Verify GPU
assert torch.cuda.is_available(), "FATAL: GPU_UNAVAILABLE. CUDA must be available for MAINTiDOC benchmarks."
DEVICE = "cuda"

DATA_DIR = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder"
ASSETS_DIR = os.path.join(DATA_DIR, "assets")
MANIFEST_PATH = os.path.join(DATA_DIR, "visual_assets.jsonl")
QUERIES_PATH = os.path.join(DATA_DIR, "queries.jsonl")
GROUND_TRUTH_PATH = os.path.join(DATA_DIR, "ground_truth.jsonl")
RESULTS_DIR = os.path.join(DATA_DIR, "results")
RANKINGS_DIR = os.path.join(RESULTS_DIR, "rankings")

os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(RANKINGS_DIR, exist_ok=True)

# Candidate definitions
CANDIDATES = [
    {
        "id": "clip-multilingual-v1",
        "name": "clip-ViT-B-32-multilingual-v1",
        "provenance": "FROM PDF / CANDIDATE",
        "dimension": 512,
        "resolution": 224,
        "similarity": "Cosine",
        "type": "multilingual_clip",
        "text_path": str(MODEL_ROOT / "huggingface/hub/models--sentence-transformers--clip-ViT-B-32-multilingual-v1/snapshots/58edf8cada9e398793dca955574a48cbb7f18be2"),
        "vision_path": str(MODEL_ROOT / "visual_encoders/clip-vit-base-patch32")
    },
    {
        "id": "clip-vit-base-patch32",
        "name": "openai/clip-vit-base-patch32",
        "provenance": "CANDIDATE (Classic Unilingual Baseline)",
        "dimension": 512,
        "resolution": 224,
        "similarity": "Cosine",
        "type": "openai_clip",
        "model_path": str(MODEL_ROOT / "visual_encoders/clip-vit-base-patch32")
    },
    {
        "id": "siglip-base-patch16-256",
        "name": "google/siglip-base-patch16-256",
        "provenance": "CANDIDATE (Google SigLIP Base)",
        "dimension": 768,
        "resolution": 256,
        "similarity": "Cosine",
        "type": "siglip",
        "model_path": str(MODEL_ROOT / "visual_encoders/siglip-base-patch16-256")
    },
    {
        "id": "siglip-base-patch16-384",
        "name": "google/siglip-base-patch16-384",
        "provenance": "CANDIDATE (Google SigLIP High-Res)",
        "dimension": 768,
        "resolution": 384,
        "similarity": "Cosine",
        "type": "siglip",
        "model_path": str(MODEL_ROOT / "visual_encoders/siglip-base-patch16-384")
    }
]

def load_data():
    visual_assets = []
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                visual_assets.append(json.loads(line))

    queries = []
    with open(QUERIES_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                queries.append(json.loads(line))

    ground_truth = {}
    with open(GROUND_TRUTH_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                gt = json.loads(line)
                ground_truth[gt["query_id"]] = gt

    return visual_assets, queries, ground_truth

def compute_ndcg_at_k(ranked_visual_ids, rel_dict, k=5):
    # DCG
    dcg = 0.0
    for i, v_id in enumerate(ranked_visual_ids[:k]):
        rel = rel_dict.get(v_id, 0)
        dcg += (math.pow(2, rel) - 1.0) / math.log2(i + 2)

    # IDCG
    ideal_rels = sorted([g for g in rel_dict.values() if g > 0], reverse=True)[:k]
    if not ideal_rels:
        return 0.0
    idcg = 0.0
    for i, rel in enumerate(ideal_rels):
        idcg += (math.pow(2, rel) - 1.0) / math.log2(i + 2)

    return dcg / idcg if idcg > 0 else 0.0

def extract_tensor(out):
    if hasattr(out, "pooler_output") and out.pooler_output is not None:
        return out.pooler_output
    elif hasattr(out, "image_embeds") and out.image_embeds is not None:
        return out.image_embeds
    elif hasattr(out, "text_embeds") and out.text_embeds is not None:
        return out.text_embeds
    elif isinstance(out, torch.Tensor):
        return out
    return out[0]

def evaluate_model(candidate, visual_assets, queries, ground_truth):
    cid = candidate["id"]
    cname = candidate["name"]
    print(f"\n========================================================")
    print(f"BENCHMARKING: {cname} ({cid})")
    print(f"========================================================")

    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    t_load_start = time.perf_counter()

    # Model loader
    if candidate["type"] == "multilingual_clip":
        text_model = SentenceTransformer(candidate["text_path"], device=DEVICE)
        vision_model = CLIPModel.from_pretrained(candidate["vision_path"], weights_only=False).to(DEVICE)
        processor = CLIPProcessor.from_pretrained(candidate["vision_path"])
        vision_model.eval()

        def encode_images(pil_images):
            inputs = processor(images=pil_images, return_tensors="pt").to(DEVICE)
            with torch.no_grad():
                out = vision_model.get_image_features(**inputs)
                feats = extract_tensor(out)
                feats = feats / feats.norm(dim=-1, keepdim=True)
            return feats.cpu().numpy()

        def encode_text(text_list):
            emb = text_model.encode(text_list, convert_to_tensor=True, device=DEVICE)
            emb = emb / emb.norm(dim=-1, keepdim=True)
            return emb.cpu().numpy()

    elif candidate["type"] == "openai_clip":
        clip_model = CLIPModel.from_pretrained(candidate["model_path"], weights_only=False).to(DEVICE)
        processor = CLIPProcessor.from_pretrained(candidate["model_path"])
        clip_model.eval()

        def encode_images(pil_images):
            inputs = processor(images=pil_images, return_tensors="pt").to(DEVICE)
            with torch.no_grad():
                out = clip_model.get_image_features(**inputs)
                feats = extract_tensor(out)
                feats = feats / feats.norm(dim=-1, keepdim=True)
            return feats.cpu().numpy()

        def encode_text(text_list):
            inputs = processor(text=text_list, return_tensors="pt", padding=True, truncation=True).to(DEVICE)
            with torch.no_grad():
                out = clip_model.get_text_features(**inputs)
                feats = extract_tensor(out)
                feats = feats / feats.norm(dim=-1, keepdim=True)
            return feats.cpu().numpy()

    elif candidate["type"] == "siglip":
        siglip_model = AutoModel.from_pretrained(candidate["model_path"]).to(DEVICE)
        processor = AutoProcessor.from_pretrained(candidate["model_path"])
        siglip_model.eval()

        def encode_images(pil_images):
            inputs = processor(images=pil_images, return_tensors="pt").to(DEVICE)
            with torch.no_grad():
                out = siglip_model.get_image_features(**inputs)
                feats = extract_tensor(out)
                feats = feats / feats.norm(dim=-1, keepdim=True)
            return feats.cpu().numpy()

        def encode_text(text_list):
            inputs = processor(text=text_list, return_tensors="pt", padding=True, truncation=True).to(DEVICE)
            with torch.no_grad():
                out = siglip_model.get_text_features(**inputs)
                feats = extract_tensor(out)
                feats = feats / feats.norm(dim=-1, keepdim=True)
            return feats.cpu().numpy()

    t_load = time.perf_counter() - t_load_start
    print(f"Loaded {cname} in {t_load:.2f}s")

    # Warmup
    print("Running GPU warmup...")
    dummy_img = Image.new("RGB", (candidate["resolution"], candidate["resolution"]), (120, 120, 120))
    for _ in range(3):
        encode_images([dummy_img])
        encode_text(["Warmup query sentence for MAINTiDOC benchmark."])
    torch.cuda.synchronize()

    # Encode all 44 visual assets
    print(f"Encoding {len(visual_assets)} visual assets on GPU...")
    pil_images = []
    v_ids = []
    for va in visual_assets:
        img_path = os.path.join(r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC", va["file_path"])
        img = Image.open(img_path).convert("RGB")
        pil_images.append(img)
        v_ids.append(va["visual_id"])

    t_img_start = time.perf_counter()
    # Batch encode images
    batch_size = 16
    img_embeddings_list = []
    for b_idx in range(0, len(pil_images), batch_size):
        b_imgs = pil_images[b_idx:b_idx+batch_size]
        emb_batch = encode_images(b_imgs)
        img_embeddings_list.append(emb_batch)
    torch.cuda.synchronize()
    t_img = time.perf_counter() - t_img_start
    img_embeddings = np.vstack(img_embeddings_list)
    img_throughput = len(visual_assets) / t_img
    print(f"Encoded {len(visual_assets)} images in {t_img:.3f}s ({img_throughput:.2f} img/s). Shape: {img_embeddings.shape}")

    # Encode queries & measure query latency
    print(f"Encoding {len(queries)} text queries on GPU...")
    query_latencies = []
    query_embeddings = []
    for q in queries:
        t0 = time.perf_counter()
        q_emb = encode_text([q["query_text"]])
        torch.cuda.synchronize()
        dt = (time.perf_counter() - t0) * 1000.0 # ms
        query_latencies.append(dt)
        query_embeddings.append(q_emb[0])

    query_embeddings = np.array(query_embeddings)
    lat_median = np.median(query_latencies)
    lat_p95 = np.percentile(query_latencies, 95)
    print(f"Query latency: median={lat_median:.2f} ms, p95={lat_p95:.2f} ms")

    peak_vram = torch.cuda.max_memory_allocated() / (1024 * 1024)
    print(f"Peak GPU VRAM: {peak_vram:.1f} MB")

    # Compute similarity and rankings
    # Cosine similarity matrix: Q x V
    sim_matrix = np.dot(query_embeddings, img_embeddings.T)

    query_results = []
    rankings_output = []

    for i, q in enumerate(queries):
        qid = q["query_id"]
        gt = ground_truth[qid]
        rel_dict = gt["relevant_visual_ids"]
        pos_ids = {v for v, g in rel_dict.items() if g > 0}
        n_pos = len(pos_ids)

        scores = sim_matrix[i]
        ranked_indices = np.argsort(-scores)
        ranked_v_ids = [v_ids[idx] for idx in ranked_indices]
        ranked_scores = [float(scores[idx]) for idx in ranked_indices]

        # Hit@1, Hit@5
        hit_1 = 1.0 if ranked_v_ids[0] in pos_ids else 0.0
        hit_5 = 1.0 if any(v in pos_ids for v in ranked_v_ids[:5]) else 0.0

        # Multi-label Recall@1, Recall@5
        hits_1_count = sum(1 for v in ranked_v_ids[:1] if v in pos_ids)
        hits_5_count = sum(1 for v in ranked_v_ids[:5] if v in pos_ids)
        recall_1 = hits_1_count / n_pos if n_pos > 0 else 0.0
        recall_5 = hits_5_count / n_pos if n_pos > 0 else 0.0

        # MRR@10
        mrr_10 = 0.0
        for rank, v in enumerate(ranked_v_ids[:10], 1):
            if v in pos_ids:
                mrr_10 = 1.0 / rank
                break

        # nDCG@5
        ndcg_5 = compute_ndcg_at_k(ranked_v_ids, rel_dict, k=5)

        # Cross-lingual tag
        target_doc = q["target_document"]
        qlang = q["query_language"]
        if qlang == "fr" and target_doc == "hon-ia-ppe-132074":
            ling_group = "FR_to_EN"
        elif qlang == "fr":
            ling_group = "FR_to_FR"
        else:
            ling_group = "EN_to_EN"

        rec = {
            "query_id": qid,
            "query_text": q["query_text"],
            "query_language": qlang,
            "linguistic_group": ling_group,
            "category": q["category"],
            "document": target_doc,
            "page": q["target_page"],
            "Hit@1": hit_1,
            "Hit@5": hit_5,
            "Recall@1": recall_1,
            "Recall@5": recall_5,
            "nDCG@5": ndcg_5,
            "MRR@10": mrr_10,
            "top1_id": ranked_v_ids[0],
            "top1_score": ranked_scores[0],
            "top5_ids": ranked_v_ids[:5],
            "top5_scores": ranked_scores[:5]
        }
        query_results.append(rec)

        rankings_output.append({
            "query_id": qid,
            "ranked_visual_ids": ranked_v_ids,
            "ranked_scores": ranked_scores
        })

    # Save individual rankings
    ranking_file = os.path.join(RANKINGS_DIR, f"{cid}_rankings.jsonl")
    with open(ranking_file, "w", encoding="utf-8") as f:
        for ro in rankings_output:
            f.write(json.dumps(ro) + "\n")

    # Unload models from GPU
    del encode_images
    del encode_text
    if candidate["type"] == "multilingual_clip":
        del text_model
        del vision_model
    elif candidate["type"] == "openai_clip":
        del clip_model
    elif candidate["type"] == "siglip":
        del siglip_model
    del processor
    torch.cuda.empty_cache()

    return {
        "candidate": candidate,
        "runtime": {
            "model_id": cid,
            "model_name": cname,
            "load_time_s": t_load,
            "img_encode_time_s": t_img,
            "img_throughput_img_s": img_throughput,
            "query_lat_median_ms": lat_median,
            "query_lat_p95_ms": lat_p95,
            "peak_vram_mb": peak_vram,
            "gpu_feasible": True
        },
        "query_results": query_results
    }

def main():
    visual_assets, queries, ground_truth = load_data()
    print(f"Loaded {len(visual_assets)} visual assets, {len(queries)} queries, {len(ground_truth)} GT entries.")

    all_results = []
    for cand in CANDIDATES:
        res = evaluate_model(cand, visual_assets, queries, ground_truth)
        all_results.append(res)

    # 1. Overall Metrics CSV
    overall_rows = []
    for res in all_results:
        cand = res["candidate"]
        q_res = res["query_results"]
        df_q = pd.DataFrame(q_res)
        row = {
            "model_id": cand["id"],
            "model_name": cand["name"],
            "provenance": cand["provenance"],
            "dimension": cand["dimension"],
            "resolution": cand["resolution"],
            "similarity": cand["similarity"],
            "Hit@1": df_q["Hit@1"].mean(),
            "Hit@5": df_q["Hit@5"].mean(),
            "Recall@1": df_q["Recall@1"].mean(),
            "Recall@5": df_q["Recall@5"].mean(),
            "nDCG@5": df_q["nDCG@5"].mean(),
            "MRR@10": df_q["MRR@10"].mean(),
            "count": len(df_q)
        }
        overall_rows.append(row)

    df_overall = pd.DataFrame(overall_rows)
    df_overall.to_csv(os.path.join(RESULTS_DIR, "overall_metrics.csv"), index=False)
    print("\n=== OVERALL METRICS ===")
    print(df_overall[["model_name", "Hit@1", "Recall@1", "Recall@5", "nDCG@5", "MRR@10"]].to_string())

    # 2. Per-Document Metrics CSV
    doc_rows = []
    for res in all_results:
        cand = res["candidate"]
        df_q = pd.DataFrame(res["query_results"])
        for doc_name, group in df_q.groupby("document"):
            doc_rows.append({
                "model_id": cand["id"],
                "model_name": cand["name"],
                "document": doc_name,
                "count": len(group),
                "Hit@1": group["Hit@1"].mean(),
                "Hit@5": group["Hit@5"].mean(),
                "Recall@1": group["Recall@1"].mean(),
                "Recall@5": group["Recall@5"].mean(),
                "nDCG@5": group["nDCG@5"].mean(),
                "MRR@10": group["MRR@10"].mean()
            })
    df_doc = pd.DataFrame(doc_rows)
    df_doc.to_csv(os.path.join(RESULTS_DIR, "per_document_metrics.csv"), index=False)

    # 3. Linguistic Breakdown (French vs Cross-Lingual vs English)
    ling_rows = []
    for res in all_results:
        cand = res["candidate"]
        df_q = pd.DataFrame(res["query_results"])
        
        # FR_to_FR
        fr_fr = df_q[df_q["linguistic_group"] == "FR_to_FR"]
        if len(fr_fr) > 0:
            ling_rows.append({
                "model_id": cand["id"],
                "model_name": cand["name"],
                "group": "FR_to_FR (French Q -> French Visuals)",
                "count": len(fr_fr),
                "Hit@1": fr_fr["Hit@1"].mean(),
                "Hit@5": fr_fr["Hit@5"].mean(),
                "Recall@1": fr_fr["Recall@1"].mean(),
                "Recall@5": fr_fr["Recall@5"].mean(),
                "nDCG@5": fr_fr["nDCG@5"].mean(),
                "MRR@10": fr_fr["MRR@10"].mean()
            })

        # FR_to_EN (Cross-Lingual!)
        fr_en = df_q[df_q["linguistic_group"] == "FR_to_EN"]
        if len(fr_en) > 0:
            ling_rows.append({
                "model_id": cand["id"],
                "model_name": cand["name"],
                "group": "FR_to_EN (Cross-Lingual FR Q -> EN Visuals)",
                "count": len(fr_en),
                "Hit@1": fr_en["Hit@1"].mean(),
                "Hit@5": fr_en["Hit@5"].mean(),
                "Recall@1": fr_en["Recall@1"].mean(),
                "Recall@5": fr_en["Recall@5"].mean(),
                "nDCG@5": fr_en["nDCG@5"].mean(),
                "MRR@10": fr_en["MRR@10"].mean()
            })

        # EN_to_EN
        en_en = df_q[df_q["linguistic_group"] == "EN_to_EN"]
        if len(en_en) > 0:
            ling_rows.append({
                "model_id": cand["id"],
                "model_name": cand["name"],
                "group": "EN_to_EN (Unilingual English Q -> EN Visuals)",
                "count": len(en_en),
                "Hit@1": en_en["Hit@1"].mean(),
                "Hit@5": en_en["Hit@5"].mean(),
                "Recall@1": en_en["Recall@1"].mean(),
                "Recall@5": en_en["Recall@5"].mean(),
                "nDCG@5": en_en["nDCG@5"].mean(),
                "MRR@10": en_en["MRR@10"].mean()
            })

        # Total French
        fr_total = df_q[df_q["query_language"] == "fr"]
        ling_rows.append({
            "model_id": cand["id"],
            "model_name": cand["name"],
            "group": "TOTAL_FRENCH_QUERIES",
            "count": len(fr_total),
            "Hit@1": fr_total["Hit@1"].mean(),
            "Hit@5": fr_total["Hit@5"].mean(),
            "Recall@1": fr_total["Recall@1"].mean(),
            "Recall@5": fr_total["Recall@5"].mean(),
            "nDCG@5": fr_total["nDCG@5"].mean(),
            "MRR@10": fr_total["MRR@10"].mean()
        })

    df_ling = pd.DataFrame(ling_rows)
    df_ling.to_csv(os.path.join(RESULTS_DIR, "language_metrics.csv"), index=False)
    print("\n=== LINGUISTIC / CROSS-LINGUAL METRICS ===")
    print(df_ling[["model_name", "group", "Recall@1", "Recall@5", "nDCG@5", "MRR@10"]].to_string())

    # 4. Category Metrics CSV
    cat_rows = []
    for res in all_results:
        cand = res["candidate"]
        df_q = pd.DataFrame(res["query_results"])
        for cat_name, group in df_q.groupby("category"):
            cat_rows.append({
                "model_id": cand["id"],
                "model_name": cand["name"],
                "category": cat_name,
                "count": len(group),
                "Hit@1": group["Hit@1"].mean(),
                "Hit@5": group["Hit@5"].mean(),
                "Recall@1": group["Recall@1"].mean(),
                "Recall@5": group["Recall@5"].mean(),
                "nDCG@5": group["nDCG@5"].mean(),
                "MRR@10": group["MRR@10"].mean()
            })
    df_cat = pd.DataFrame(cat_rows)
    df_cat.to_csv(os.path.join(RESULTS_DIR, "category_metrics.csv"), index=False)

    # 5. Runtime Resources CSV
    runtime_rows = [res["runtime"] for res in all_results]
    df_runtime = pd.DataFrame(runtime_rows)
    df_runtime.to_csv(os.path.join(RESULTS_DIR, "runtime_resources.csv"), index=False)
    print("\n=== RUNTIME RESOURCES ===")
    print(df_runtime[["model_name", "load_time_s", "img_throughput_img_s", "query_lat_median_ms", "query_lat_p95_ms", "peak_vram_mb"]].to_string())

    # 6. Save detailed query-level results for bootstrap & pairwise
    query_level_data = {}
    for res in all_results:
        cid = res["candidate"]["id"]
        query_level_data[cid] = res["query_results"]

    with open(os.path.join(RESULTS_DIR, "query_level_results.json"), "w", encoding="utf-8") as f:
        json.dump(query_level_data, f, ensure_ascii=False, indent=2)

    print("\nBenchmark execution completed successfully!")

if __name__ == "__main__":
    main()
