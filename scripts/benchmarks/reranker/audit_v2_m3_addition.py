"""Audit a targeted GPU run against immutable stored baseline rankings; no model inference."""
import ast
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data/benchmarks/embeddings/multidoc_confirmation"
BASE = ROOT / "data/benchmarks/reranker/baseline"
OUT = BASE / "v2_m3_audit"
NEW = BASE / "v2_m3_addition"
OLD = BASE / "results"
SLUGS = ["no_reranker", "ms-marco-MiniLM-L-6-v2", "bge-reranker-base",
         "bge-reranker-v2-m3", "mmarco-mMiniLMv2-L12-H384-v1"]


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_functions(path, names, namespace):
    # Reuse the exact original functions without importing its inference side effects.
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert len(selected) == len(names)
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(path), "exec"), namespace)
    return hashlib.sha256(ast.dump(ast.Module(body=selected, type_ignores=[])).encode()).hexdigest()


def main():
    manifest = json.loads((OUT / "inputs_manifest.json").read_text())
    for rel, expected in manifest.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == expected, f"Protected input changed: {rel}"
    ns = {"math": math, "np": np}
    metric_hash = load_functions(Path(__file__).with_name("run_reranker_benchmark.py"),
                                 {"compute_dcg", "evaluate_query"}, ns)
    bootstrap_hash = load_functions(Path(__file__).with_name("compute_reranker_statistics.py"),
                                    {"paired_bootstrap"}, ns)
    queries = read_jsonl(DATA / "queries.jsonl")
    units = {x["unit_id"]: x for x in read_jsonl(DATA / "corpus_units.jsonl")}
    ids = [q["query_id"] for q in queries]
    assert len(ids) == len(set(ids)) == 155 and len(units) == 234
    pools = {x["query_id"]: x for x in read_jsonl(DATA / "results/rankings_bge-m3.jsonl")}
    rankings, summaries, runtimes = {}, [], []
    for slug in SLUGS:
        directory = NEW if slug == "bge-reranker-v2-m3" else OLD
        rows = read_jsonl(directory / f"rankings_{slug}.jsonl")
        assert len(rows) == 155
        by_id = {r["query_id"]: r for r in rows}
        assert set(by_id) == set(ids)
        for q in queries:
            r = by_id[q["query_id"]]
            for key in ["query_id", "doc_id", "query_language", "query_category"]:
                assert r["metrics"][key] == q[key]
            cand = r["top_20_units"]
            pool = pools[q["query_id"]]["top_20_units"]
            assert len(cand) == len(set(cand)) == len(pool) == 20
            assert set(cand) == set(pool)
            if slug == "no_reranker":
                assert cand == pool
            expected = ns["evaluate_query"](cand, q.get("relevant_units", {}))
            for name, value in expected.items():
                assert abs(value - r["metrics"][name]) < 1e-12, (slug, q["query_id"], name)
        frame = pd.DataFrame([by_id[qid]["metrics"] for qid in ids])
        summary = {"slug": slug, **frame.select_dtypes("number").mean().to_dict()}
        original = pd.read_csv(directory / "metrics.csv").set_index("slug").loc[slug]
        for metric in ["ndcg@5", "mrr@10", "recall@5", "hit@1", "map@10"]:
            assert abs(summary[metric] - original[metric]) < 1e-12
        summaries.append(summary)
        runtime = pd.read_csv(directory / "runtime_resources.csv")
        # Correct display metadata in the new comparison; raw historical files stay immutable.
        runtime.loc[runtime["slug"] == "bge-reranker-base", "model"] = "BGE-Reranker-Base (Chinese / English)"
        runtimes.append(runtime[runtime["slug"] == slug])
        rankings[slug] = by_id
    pd.DataFrame(summaries).to_csv(OUT / "comparison_metrics.csv", index=False)
    pd.concat(runtimes, ignore_index=True).to_csv(OUT / "comparison_runtime.csv", index=False)

    slices = {"French": [], "FR_to_FR": [], "FR_to_EN": [], "English": [],
              "EN_to_FR": [], "J_cross_lingual_all_directions": []}
    for q in queries:
        lang = q["query_language"]
        slices["French" if lang == "fr" else "English"].append(q["query_id"])
        targets = q.get("relevant_units", {})
        # Direction based on highest-grade relevant passages, not all J queries.
        highest = max(targets.values()) if targets else None
        target_langs = {units[uid]["language"] for uid, grade in targets.items() if grade == highest}
        if lang == "fr" and target_langs == {"fr"}:
            slices["FR_to_FR"].append(q["query_id"])
        if lang == "fr" and target_langs == {"en"}:
            slices["FR_to_EN"].append(q["query_id"])
        if lang == "en" and target_langs == {"fr"}:
            slices["EN_to_FR"].append(q["query_id"])
        if q["query_category"] == "J_cross_lingual":
            slices["J_cross_lingual_all_directions"].append(q["query_id"])
    language_rows = []
    for slug in SLUGS:
        for name, qids in slices.items():
            language_rows.append({"slug": slug, "slice": name, "count": len(qids),
                                  **{metric: float(np.mean([rankings[slug][qid]["metrics"][metric] for qid in qids]))
                                     for metric in ["ndcg@5", "mrr@10", "recall@5", "hit@1", "map@10"]}})
    pd.DataFrame(language_rows).to_csv(OUT / "language_direction_metrics.csv", index=False)
    (OUT / "slice_membership.json").write_text(json.dumps(slices, indent=2), encoding="utf-8")
    stats = []
    new_slug = "bge-reranker-v2-m3"
    for other in SLUGS:
        if other == new_slug:
            continue
        for metric in ["ndcg@5", "mrr@10"]:
            diffs = [rankings[new_slug][qid]["metrics"][metric] - rankings[other][qid]["metrics"][metric] for qid in ids]
            delta, low, high = ns["paired_bootstrap"](diffs, n_resamples=2000, ci_level=0.95, seed=42)
            stats.append({"model_a": new_slug, "model_b": other, "metric": metric,
                          "delta": delta, "ci_95_lower": low, "ci_95_upper": high,
                          "resamples": 2000, "seed": 42})
    pd.DataFrame(stats).to_csv(OUT / "paired_bootstrap_v2_m3.csv", index=False)
    failures = []
    for q in queries:
        qid = q["query_id"]
        delta = rankings[new_slug][qid]["metrics"]["ndcg@5"] - rankings["no_reranker"][qid]["metrics"]["ndcg@5"]
        failures.append({"query_id": qid, "query_text": q["query_text"], "query_language": q["query_language"],
                         "query_category": q["query_category"], "delta_ndcg5": delta,
                         "baseline_top5": rankings["no_reranker"][qid]["top_20_units"][:5],
                         "v2_m3_top5": rankings[new_slug][qid]["top_20_units"][:5]})
    failures.sort(key=lambda x: x["delta_ndcg5"])
    (OUT / "v2_m3_failure_cases.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in failures), encoding="utf-8")
    docs = json.loads((DATA / "documents.json").read_text(encoding="utf-8"))
    for d in docs:
        assert d["unit_count"] == sum(u["doc_id"] == d["document_id"] for u in units.values())
    audit = {"protected_files_unchanged": len(manifest), "queries": len(ids), "units": len(units),
             "unit_counts": dict(Counter(u["doc_id"] for u in units.values())),
             "query_language_counts": dict(Counter(q["query_language"] for q in queries)),
             "documents": docs, "metric_functions_ast_sha256": metric_hash,
             "bootstrap_function_ast_sha256": bootstrap_hash,
             "all_stored_metrics_verified": True, "all_candidate_pools_verified": True,
             "training_performed": False, "production_code_modified": False}
    (OUT / "validation.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(pd.DataFrame(summaries)[["slug", "ndcg@5", "mrr@10", "recall@5", "hit@1", "map@10"]].to_string(index=False))
    print(pd.DataFrame(language_rows)[["slug", "slice", "count", "ndcg@5"]].to_string(index=False))
    print(pd.DataFrame(stats).to_string(index=False))
    print(f"PASS: {len(manifest)} protected files unchanged; 775 rankings and metrics verified.")


if __name__ == "__main__":
    main()
