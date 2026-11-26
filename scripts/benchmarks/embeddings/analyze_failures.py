import os
import json
from collections import Counter

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
RESULTS_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "hon_ia_ppe_132074", "results")
FAILURES_PATH = os.path.join(RESULTS_DIR, "failure_cases.jsonl")

def analyze_failures():
    if not os.path.exists(FAILURES_PATH):
        print(f"File not found: {FAILURES_PATH}")
        return

    with open(FAILURES_PATH, "r", encoding="utf-8") as f:
        failures = [json.loads(line) for line in f if line.strip()]

    models = sorted(list(set(f["model"] for f in failures)))
    print(f"Total failure records: {len(failures)} across models: {models}\n")

    for model in models:
        m_failures = [f for f in failures if f["model"] == model]
        print(f"==================================================")
        print(f"FAILURE ANALYSIS FOR MODEL: {model} ({len(m_failures)} failures at Recall@5)")
        print(f"==================================================")
        
        cat_counts = Counter(f["query_category"] for f in m_failures)
        lang_counts = Counter(f["query_language"] for f in m_failures)
        print(f"Failures by category: {dict(cat_counts)}")
        print(f"Failures by language: {dict(lang_counts)}")
        print("\nRepresentative Failures (up to 5):")
        for i, f in enumerate(m_failures[:5], 1):
            qid = f["query_id"]
            cat = f["query_category"]
            lang = f["query_language"]
            q_text = f["query_text"]
            expected = f["expected_units"]
            exp_pages = f["expected_pages"]
            top1 = f["retrieved_top_5"][0]
            print(f"  {i}. Query {qid} ({cat}, {lang}): '{q_text}'")
            print(f"     Expected: {expected} (Pages: {exp_pages})")
            print(f"     Retrieved top-1: {top1['unit_id']} (Page {top1['page']}, Score: {top1['score']:.4f}, Section: '{top1['section']}')")
            
            # Diagnose failure cause
            reason = "semantic_mismatch"
            if cat == "J_cross_lingual":
                reason = "cross_lingual_language_barrier"
            elif cat == "G_technical_acronym":
                reason = "technical_token_exact_match_failure"
            elif cat == "H_component_id" and any(c.isdigit() for c in q_text):
                reason = "numeric_part_number_dense_collision"
            elif cat == "B_paraphrased_factual":
                reason = "paraphrase_semantic_gap"
            print(f"     Diagnosed cause: {reason}\n")

if __name__ == "__main__":
    analyze_failures()

