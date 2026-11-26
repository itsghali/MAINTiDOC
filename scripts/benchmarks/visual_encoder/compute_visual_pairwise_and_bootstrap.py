import json
import os
import numpy as np
import pandas as pd

RESULTS_DIR = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder\results"
QUERY_LEVEL_PATH = os.path.join(RESULTS_DIR, "query_level_results.json")
BOOTSTRAP_OUTPUT = os.path.join(RESULTS_DIR, "bootstrap_results.json")
PAIRWISE_OUTPUT = os.path.join(RESULTS_DIR, "pairwise_results.json")
FAILURES_OUTPUT = os.path.join(RESULTS_DIR, "failure_cases.jsonl")

def run_analysis():
    with open(QUERY_LEVEL_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Top two candidates: clip-multilingual-v1 (A) vs clip-vit-base-patch32 (B)
    res_A = {r["query_id"]: r for r in data["clip-multilingual-v1"]}
    res_B = {r["query_id"]: r for r in data["clip-vit-base-patch32"]}
    query_ids = sorted(list(res_A.keys()))
    n_queries = len(query_ids)
    print(f"Loaded {n_queries} queries for pairwise analysis.")

    # =========================================================================
    # 1. Pairwise Query-by-Query Analysis
    # =========================================================================
    metrics = ["Recall@1", "Recall@5", "Hit@1", "Hit@5", "nDCG@5", "MRR@10"]
    pairwise_stats = {}

    for m in metrics:
        a_wins = 0
        b_wins = 0
        ties = 0
        both_zero = 0
        
        for qid in query_ids:
            val_a = res_A[qid][m]
            val_b = res_B[qid][m]
            
            if val_a == 0.0 and val_b == 0.0:
                both_zero += 1
                ties += 1
            elif abs(val_a - val_b) < 1e-6:
                ties += 1
            elif val_a > val_b:
                a_wins += 1
            else:
                b_wins += 1

        pairwise_stats[m] = {
            "candidate_A": "clip-ViT-B-32-multilingual-v1",
            "candidate_B": "openai/clip-vit-base-patch32",
            "A_wins": a_wins,
            "B_wins": b_wins,
            "ties": ties,
            "both_zero": both_zero,
            "total_queries": n_queries,
            "win_rate_A_vs_B": a_wins / (a_wins + b_wins) if (a_wins + b_wins) > 0 else 0.5
        }

    print("\n=== PAIRWISE ANALYSIS (clip-multilingual-v1 vs openai/clip-vit-base-patch32) ===")
    for m, s in pairwise_stats.items():
        print(f"  {m:9s}: A wins={s['A_wins']:2d}, B wins={s['B_wins']:2d}, Ties={s['ties']:2d} (Both Zero={s['both_zero']:2d}) -> A Win Rate: {s['win_rate_A_vs_B']*100:.1f}%")

    with open(PAIRWISE_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(pairwise_stats, f, indent=2, ensure_ascii=False)

    # =========================================================================
    # 2. Paired Query-Level Bootstrap (1000+ resamples, seed=42)
    # =========================================================================
    np.random.seed(42)
    n_bootstraps = 2000
    bootstrap_results = {}

    for m in metrics:
        vals_A = np.array([res_A[qid][m] for qid in query_ids])
        vals_B = np.array([res_B[qid][m] for qid in query_ids])
        diffs = vals_A - vals_B
        observed_delta = float(np.mean(diffs))

        # Bootstrap resampling of paired differences
        boot_means = []
        for _ in range(n_bootstraps):
            sample_idx = np.random.randint(0, n_queries, size=n_queries)
            boot_means.append(np.mean(diffs[sample_idx]))

        ci_lower = float(np.percentile(boot_means, 2.5))
        ci_upper = float(np.percentile(boot_means, 97.5))
        p_val = float(np.mean(np.array(boot_means) <= 0.0))

        bootstrap_results[m] = {
            "metric": m,
            "mean_A": float(np.mean(vals_A)),
            "mean_B": float(np.mean(vals_B)),
            "delta_mean": observed_delta,
            "ci_95_lower": ci_lower,
            "ci_95_upper": ci_upper,
            "p_value_one_tailed": p_val,
            "statistically_significant_p05": ci_lower > 0.0,
            "resamples": n_bootstraps,
            "seed": 42
        }

    print("\n=== PAIRED BOOTSTRAP RESULTS (95% CI on Delta = A - B) ===")
    for m, b in bootstrap_results.items():
        sig_str = "SIGNIFICANT (p < 0.05)" if b["statistically_significant_p05"] else "NOT SIGNIFICANT"
        print(f"  {m:9s}: Delta = {b['delta_mean']:+.4f} [95% CI: {b['ci_95_lower']:+.4f}, {b['ci_95_upper']:+.4f}] -> {sig_str}")

    with open(BOOTSTRAP_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(bootstrap_results, f, indent=2, ensure_ascii=False)

    # =========================================================================
    # 3. Failure Cases Analysis
    # =========================================================================
    failures = []
    for qid in query_ids:
        rA = res_A[qid]
        rB = res_B[qid]
        
        # Categorize failure when Hit@5 is 0 or Hit@1 is 0
        if rA["Hit@5"] == 0.0 or rA["Hit@1"] == 0.0:
            cause = "unknown"
            cat = rA["category"]
            txt = rA["query_text"].lower()
            
            if "80840" in txt or "rp770016" in txt or "54002" in txt or "770017" in txt:
                cause = "technical_label_dependence (Part numbers unreadable by pure visual embedding)"
            elif rA["linguistic_group"] == "FR_to_EN" and rA["Hit@5"] == 0.0:
                cause = "cross_lingual_semantic_gap (French terminology mismatch with visual concept)"
            elif cat == "distractor_discrimination":
                cause = "visual_similarity_confusion (Near-duplicate schematics or similar LED panels)"
            elif "joint" in txt or "o-ring" in txt or "rainure" in txt:
                cause = "fine_spatial_detail_failure (Small visual feature below patch resolution)"
            elif cat == "procedure":
                cause = "procedural_plate_complexity (Multiple subfigures on single plate)"
            else:
                cause = "semantic_abstraction_gap (Abstract technical query vs raw visual features)"

            failures.append({
                "query_id": qid,
                "query_text": rA["query_text"],
                "query_language": rA["query_language"],
                "category": rA["category"],
                "document": rA["document"],
                "linguistic_group": rA["linguistic_group"],
                "clip_multi_hit1": rA["Hit@1"],
                "clip_multi_hit5": rA["Hit@5"],
                "clip_multi_top1": rA["top1_id"],
                "clip_openai_hit1": rB["Hit@1"],
                "clip_openai_hit5": rB["Hit@5"],
                "clip_openai_top1": rB["top1_id"],
                "failure_classification": cause,
                "candidate_mitigation": "OCR-assisted hybrid retrieval (TBD / FUTURE BENCHMARK)" if "part" in cause or "label" in cause else "Textual caption embedding fusion or multi-vector representation (TBD / MULTIMODAL DESIGN)"
            })

    print(f"\nIdentified {len(failures)} failure/suboptimal queries for analysis. Writing to {FAILURES_OUTPUT}...")
    with open(FAILURES_OUTPUT, "w", encoding="utf-8") as f:
        for fail in failures:
            f.write(json.dumps(fail, ensure_ascii=False) + "\n")

    print("Pairwise, Bootstrap, and Failure Analysis completed successfully!")

if __name__ == "__main__":
    run_analysis()

