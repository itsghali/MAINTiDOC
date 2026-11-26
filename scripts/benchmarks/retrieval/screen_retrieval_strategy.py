"""Offline lexical/RRF screening. Reuse dense GPU results; never load a neural model.

Run from any directory with an existing numpy environment:
  python screen_retrieval_strategy.py --output-dir NEW_DIRECTORY
Historical inputs and rankings are read-only. This is not a runtime retrieval service.
"""
import argparse
import ast
import csv
import hashlib
import json
import math
import re
import sys
import time
import unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data/benchmarks/embeddings/multidoc_confirmation"
PROTOCOL = Path(__file__).with_name("strategy_screening_protocol.json")


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, rows):
    if rows:
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def load_functions(path, names, namespace):
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert len(nodes) == len(names)
    module = ast.Module(body=nodes, type_ignores=[])
    exec(compile(module, str(path), "exec"), namespace)
    return hashlib.sha256(ast.dump(module).encode()).hexdigest()


def tokenize(text):
    return re.findall(r"[^\W_]+(?:[-./][^\W_]+)*", unicodedata.normalize("NFKC", text).casefold())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    out = Path(args.output_dir).resolve()
    if out.exists():
        parser.error("Use a new output directory; existing results are never overwritten")
    config = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    protected = {PROTOCOL, Path(__file__), *DATA.rglob("*")}
    protected |= set((ROOT / "data/benchmarks/reranker/baseline").rglob("*"))
    protected |= set((ROOT / "scripts/benchmarks/reranker").glob("*.py"))
    for folder in ("src", "tests", "prompts"):
        protected |= set((ROOT / folder).rglob("*"))
    protected |= {ROOT / name for name in ("AGENTS.md", "README.md", "ARCHITECTURE.md", "Plan.md", "pyproject.toml")}
    protected |= set((ROOT / "docs").glob("*.pdf"))
    protected = sorted(p for p in protected if p.is_file() and "__pycache__" not in p.parts)
    manifest = {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in protected}
    funcs = {"math": math, "np": np}
    metric_hash = load_functions(ROOT / "scripts/benchmarks/reranker/run_reranker_benchmark.py",
                                {"compute_dcg", "evaluate_query"}, funcs)
    bootstrap_hash = load_functions(ROOT / "scripts/benchmarks/reranker/compute_reranker_statistics.py",
                                   {"paired_bootstrap"}, funcs)
    evaluate, bootstrap = funcs["evaluate_query"], funcs["paired_bootstrap"]
    units = {u["unit_id"]: u for u in read_jsonl(DATA / "corpus_units.jsonl")}
    queries = read_jsonl(DATA / "queries.jsonl")
    dense = {r["query_id"]: r for r in read_jsonl(DATA / "results/rankings_bge-m3.jsonl")}
    assert len(units) == 234 and len(queries) == len(dense) == 155
    assert len({q["query_id"] for q in queries}) == len(queries)
    assert set(dense) == {q["query_id"] for q in queries}
    assert all(set(q["relevant_units"]) <= units.keys() for q in queries)
    # The archived dense pools can only be reused for this all-authorized offline corpus.
    # ACL-specific search needs freshly filtered pools; post-filtering is not equivalent.
    t0 = time.perf_counter()
    tf = {uid: Counter(tokenize(u["text"])) for uid, u in units.items()}
    lengths = {uid: sum(counts.values()) for uid, counts in tf.items()}
    avgdl = sum(lengths.values()) / len(units)
    df = Counter(term for counts in tf.values() for term in counts)
    idf = {term: math.log1p((len(units) - count + .5) / (count + .5)) for term, count in df.items()}
    index_ms = 1000 * (time.perf_counter() - t0)
    n, budget = config["candidate_depth_per_branch"], config["final_candidate_budget"]
    k1, b, constant = config["bm25"]["k1"], config["bm25"]["b"], config["rrf"]["constant"]
    rankings, candidates, timing, complementarity = [], [], [], []
    baseline_verified = 0
    for q in queries:
        qid, targets = q["query_id"], q["relevant_units"]
        d = dense[qid]["top_20_units"]
        assert len(d) == len(set(d)) == n and set(d) <= units.keys()
        values = evaluate(d, targets)
        for metric, value in values.items():
            assert math.isclose(value, dense[qid]["metrics"][metric], abs_tol=1e-12), (qid, metric)
        baseline_verified += 1
        start = time.perf_counter()
        scores = {}
        query_terms = sorted(set(tokenize(q["query_text"])))
        for uid, counts in tf.items():
            score = 0.0
            for term in query_terms:
                freq = counts.get(term, 0)
                if freq:
                    score += idf[term] * freq * (k1 + 1) / (freq + k1 * (1 - b + b * lengths[uid] / avgdl))
            if score > 0:
                scores[uid] = score
        lex = sorted(scores, key=lambda uid: (-scores[uid], uid))[:n]
        bm25_ms = 1000 * (time.perf_counter() - start)
        start = time.perf_counter()
        fusion = Counter()
        for branch in (d, lex):
            for rank, uid in enumerate(branch, 1):
                fusion[uid] += 1 / (constant + rank)
        rrf = sorted(fusion, key=lambda uid: (-fusion[uid], uid))[:budget]
        rrf_ms = 1000 * (time.perf_counter() - start)
        timing.append({"query_id": qid, "bm25_scan_ms": bm25_ms, "rrf_ms": rrf_ms})
        pools = {"dense": d, "bm25": lex, "dense_bm25_rrf60": rrf}
        union = set(d) | set(lex)
        complementarity.append({"query_id": qid, "union_size": len(union),
                                "lexical_new_relevant": len((set(lex) - set(d)) & targets.keys()),
                                "rrf_dropped_dense_relevant": len((set(d) - set(rrf)) & targets.keys()),
                                "dense_relevant": len(set(d) & targets.keys()),
                                "union_relevant": len(union & targets.keys())})
        for method, pool in pools.items():
            assert len(pool) == len(set(pool)) <= budget and set(pool) <= units.keys()
            ranked_scores = dense[qid]["top_20_scores"] if method == "dense" else [scores[uid] if method == "bm25" else fusion[uid] for uid in pool]
            rankings.append({"query_id": qid, "method": method, "units": pool,
                             "scores": ranked_scores, "metrics": evaluate(pool, targets)})
        candidates.append({"query_id": qid, "pools": pools, "union_diagnostic_only": sorted(union)})
    out.mkdir(parents=True)
    by_method = {name: {r["query_id"]: r for r in rankings if r["method"] == name}
                 for name in ("dense", "bm25", "dense_bm25_rrf60")}
    slices = {"all": [q["query_id"] for q in queries],
              "answerable": [q["query_id"] for q in queries if q["relevant_units"]],
              "no_positive_labels": [q["query_id"] for q in queries if not q["relevant_units"]]}
    for q in queries:
        qid = q["query_id"]
        for label in ("language:" + q["query_language"], "category:" + q["query_category"], "document:" + q["doc_id"]):
            slices.setdefault(label, []).append(qid)
        targets = q["relevant_units"]
        highest = max(targets.values()) if targets else None
        langs = {units[uid]["language"] for uid, grade in targets.items() if grade == highest}
        if len(langs) == 1:
            slices.setdefault(q["query_language"].upper() + "_to_" + next(iter(langs)).upper(), []).append(qid)
    metrics = config["evaluation"]["metrics"]
    summary = []
    for method, rows in by_method.items():
        for label, qids in slices.items():
            if qids:
                summary.append({"method": method, "slice": label, "count": len(qids),
                                **{m: float(np.mean([rows[qid]["metrics"][m] for qid in qids])) for m in metrics}})
    stats = []
    for method in ("bm25", "dense_bm25_rrf60"):
        for label in ("all", "answerable"):
            qids = slices[label]
            if not qids:
                continue
            for metric in metrics:
                diffs = [by_method[method][qid]["metrics"][metric] - by_method["dense"][qid]["metrics"][metric] for qid in qids]
                delta, low, high = bootstrap(diffs, n_resamples=2000, ci_level=.95, seed=42)
                stats.append({"method": method, "reference": "dense", "slice": label, "count": len(qids),
                              "metric": metric, "delta": delta, "ci95_low": low, "ci95_high": high})
    for name, rows in (("rankings.jsonl", rankings), ("candidate_pools.jsonl", candidates)):
        (out / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    for name, rows in (("summary.csv", summary), ("paired_bootstrap.csv", stats),
                       ("lexical_timing.csv", timing), ("complementarity.csv", complementarity)):
        write_csv(out / name, rows)
    assert all(sha(ROOT / path) == digest for path, digest in manifest.items())
    validation = {"created_at": datetime.now(ZoneInfo("Africa/Casablanca")).isoformat(),
                  "python": sys.version, "numpy": np.__version__, "protocol": config,
                  "protected_files": manifest, "all_protected_files_unchanged": True,
                  "original_dense_metrics_verified": baseline_verified,
                  "metric_functions_ast_sha256": metric_hash, "bootstrap_functions_ast_sha256": bootstrap_hash,
                  "slices": slices, "bm25_index_ms": index_ms,
                  "neural_inference_executed": False, "training_executed": False,
                  "acl_integration_tested": False, "architecture_selected": False,
                  "scope_limits": "First-stage fixed protocol screening; reused evaluation set; unjudged units treated as nonrelevant; no new reranking, learned sparse, ANN, ACL or VLM test. Timings are CPU lexical scan only, not end-to-end."}
    (out / "validation.json").write_text(json.dumps(validation, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps([r for r in summary if r["slice"] == "all"], indent=2))
    print(f"PASS: {baseline_verified} archived dense metric rows verified; {len(rankings)} rankings; {len(manifest)} protected files unchanged.")


if __name__ == "__main__":
    main()
