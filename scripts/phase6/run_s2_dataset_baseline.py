"""Evaluate the frozen P6-S2 dataset with BM25, BGE-M3, RRF and paired reranking."""

import argparse
from contextlib import ExitStack, closing
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import sqlite3
from subprocess import TimeoutExpired
from time import perf_counter

import numpy as np
import pymupdf

from maintidoc.retrieval_evaluation import compare, evaluate
from run_s2_lexical_pilot import ROOT, fts_query, require
from run_s2_reranker_pilot import (
    MODEL_PATH, MODEL_REVISION, MODEL_SHA256, OUTPUT_DIR, RUNTIME, run_cuda_worker, verify_weights, weights_digest,
)
from run_s2_retrieval_pilot import BGE_BATCH_SIZE, BGE_MAX_LENGTH, BGE_PATH, RRF_K, embed, retrieve
from s2_catalogue import text_blocks
from verify_s2_dataset import DEFAULT_DATASET, verify


CUTOFF = 10
METHODS = ("bm25", "dense", "rrf")


def load_benchmark(directory):
    raw = (directory / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    verified = verify(directory)
    require(verified["within_target_volume"], "Dataset volume outside the specification range")
    datasets, corpora, refs = {}, {}, {}
    with ExitStack() as stack:
        pdfs = {source: stack.enter_context(pymupdf.open(ROOT / entry["path"]))
                for source, entry in manifest["sources"].items()}
        page_cache = {}
        for split, entry in manifest["partitions"].items():
            data = (directory / entry["file"]).read_bytes()
            require(sha256(data).hexdigest() == entry["sha256"], f"{split}: partition changed")
            grouped, texts = {}, {}
            for line in data.splitlines():
                row = json.loads(line)
                positive = row["positive"]
                case = grouped.setdefault(row["question"], {
                    "id": row["id"], "inputs": {"question": row["question"], "query_language": row["question_language"],
                                                "document_language": positive["language"]},
                    "outputs": {"relevance": {}}, "metadata": {"split": split, "family": row["family"],
                                "category": "catalogue" if row["review"] == "CATALOGUE_VERIFIED" else "free_form"},
                })
                for field in ("positive", "hard_negative"):
                    ref = row[field]
                    source, page = ref["source"], ref["page"]
                    key = (source, page)
                    if key not in page_cache:
                        page_cache[key] = text_blocks(pdfs[source], page)
                    body = page_cache[key][ref["block"]]
                    if "start" in ref:
                        body = body[ref["start"]:ref["end"]]
                    require(sha256(body.encode()).hexdigest() == ref["text_sha256"], "Passage changed")
                    uid = f"{source}@{ref['source_sha256']}:{ref['text_sha256']}"
                    texts[uid] = body
                    refs.setdefault(uid, {k: v for k, v in ref.items() if k != "grade"})
                    qrels = case["outputs"]["relevance"]
                    require(qrels.setdefault(uid, ref["grade"]) == ref["grade"], "Conflicting passage judgments")
            datasets[split] = list(grouped.values())
            corpora[split] = dict(sorted(texts.items()))
    require({split: len(rows) for split, rows in datasets.items()} == verified["unique_questions"],
            "Unexpected counts after grouping by question")
    return datasets, corpora, {"manifest_sha256": sha256(raw).hexdigest(), "sources": manifest["sources"],
                               "partition_files": manifest["partitions"], "dataset_checks": verified, "passages": refs}


def lexical_rankings(cases, texts):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE VIRTUAL TABLE passages USING fts5(id UNINDEXED, body, tokenize='unicode61 remove_diacritics 2')")
        db.executemany("INSERT INTO passages VALUES (?, ?)", texts.items())
        predictions = {}
        for case in cases:
            query = fts_query(case["inputs"]["question"])
            require(bool(query), f"{case['id']}: no searchable terms")
            start = perf_counter()
            hits = db.execute("SELECT id, -bm25(passages) FROM passages WHERE passages MATCH ? "
                              "ORDER BY bm25(passages), id LIMIT ?", (query, CUTOFF)).fetchall()
            predictions[case["id"]] = dict(ranking=[uid for uid, _ in hits], scores=dict(hits),
                                          latency_ms=(perf_counter() - start) * 1000)
        return predictions


def rerank(runtime, split, cases, texts, predictions, worker=run_cuda_worker):
    pools = {case["id"]: sorted({uid for method in METHODS
                               for uid in predictions[method][case["id"]]["ranking"]}) for case in cases}
    queries = [dict(id=case["id"], question=case["inputs"]["question"],
                    texts=[texts[uid] for uid in pools[case["id"]]]) for case in cases if pools[case["id"]]]
    request = dict(path=str(MODEL_PATH), versions=runtime["versions"], queries=queries)
    responses = worker(runtime, [request], [str(Path(__file__).with_name("score_s2_baseline.py"))],
                       f"{split} reranking for {sum(map(len, pools.values()))} unique query/passage pairs")
    require(len(responses) == 1, "Unexpected reranker response count")
    result = responses[0]
    require(result["execution"]["cpu_fallback"] is False and result["execution"]["device"], "Reranker CUDA required")
    require([row["id"] for row in result["rows"]] == [row["id"] for row in queries], "Reranker question order changed")

    by_case = {}
    for row in result["rows"]:
        ids, values = pools[row["id"]], row["scores"]
        require(len(ids) == len(values) and all(type(v) in (int, float) and math.isfinite(v) for v in values),
                "Invalid reranker scores")
        require(type(row["seconds"]) in (int, float) and math.isfinite(row["seconds"]) and row["seconds"] >= 0,
                "Invalid reranker latency")
        by_case[row["id"]] = (dict(zip(ids, values, strict=True)), row["seconds"] * 1000)

    for method in METHODS:
        ranked = {}
        for cid, initial in predictions[method].items():
            pool = initial["ranking"]
            scores, latency_ms = by_case.get(cid, ({}, 0.0))
            ranked[cid] = dict(ranking=sorted(pool, key=lambda uid: -scores[uid]), input_ranking=pool,
                               scores={uid: scores[uid] for uid in pool}, latency_ms=latency_ms if pool else 0.0)
        predictions[f"{method}_reranked"] = ranked
    return {**result["execution"], "pairs": sum(map(len, pools.values()))}


def summarize(cases, predictions):
    evaluations = {method: evaluate(cases, rows) for method, rows in predictions.items()}
    categories = {}
    for category in ("catalogue", "free_form"):
        selected = [case for case in cases if case["metadata"]["category"] == category]
        categories[category] = {method: evaluate(selected, {case["id"]: rows[case["id"]] for case in selected})["global_metrics"]
                                for method, rows in predictions.items()}
    deltas = {method: compare(evaluations[method], evaluations[f"{method}_reranked"])
              for method in METHODS if f"{method}_reranked" in evaluations}
    return dict(evaluations=evaluations, categories=categories, paired_reranking_deltas=deltas)


def run(directory, runtime=None, embedding_sha=None):
    datasets, corpora, evidence = load_benchmark(directory)
    report = dict(sprint="P6-S2", status="COMPLETE" if runtime is not None else "LEXICAL_MEASURED",
                  scope="Unique judged passages within each document-family split; one vote per distinct question",
                  relevance="Unjudged passages are scored as zero gain; labels cover the annotated triplets",
                  cutoff=CUTOFF, rrf_k=RRF_K, **evidence, partitions={})
    if runtime is not None:
        report["models"] = {"embedding": {"id": "BAAI/bge-m3", "sha256": embedding_sha,
                                          "max_length": BGE_MAX_LENGTH, "batch_size": BGE_BATCH_SIZE},
                            "reranker": {"id": "BAAI/bge-reranker-v2-m3", "revision": MODEL_REVISION,
                                         "sha256": MODEL_SHA256, "max_length": 1024, "batch_size": 4},
                            "runtime_versions": runtime["versions"]}
    report["latency_scope"] = {"bm25": "FTS5 search", "dense": "cosine search on precomputed vectors",
                               "rrf": "fusion only", "reranked": "CUDA time for the candidate union per question; model load recorded separately"}
    for split, cases in datasets.items():
        texts = corpora[split]
        predictions = {"bm25": lexical_rankings(cases, texts)}
        partition = dict(corpus_size=len(texts), questions=cases, predictions=predictions)
        if runtime is not None:
            result = embed(runtime, [*texts.values(), *(case["inputs"]["question"] for case in cases)])
            require(result["execution"]["cpu_fallback"] is False and result["execution"]["device"], "Embedding CUDA required")
            vectors = np.asarray(result["vectors"], dtype=np.float32)
            predictions["dense"], predictions["rrf"] = retrieve(cases, list(texts), vectors, predictions["bm25"], CUTOFF)
            partition["embedding_execution"] = result["execution"]
            partition["reranker_execution"] = rerank(runtime, split, cases, texts, predictions)
        partition.update(summarize(cases, predictions))
        report["partitions"][split] = partition
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--runtime", type=Path, default=RUNTIME)
    parser.add_argument("--lexical-only", action="store_true")
    args = parser.parse_args()
    try:
        runtime, digest = None, None
        if not args.lexical_only:
            digest = weights_digest(BGE_PATH)
            verify_weights()
            runtime = json.loads(args.runtime.read_text(encoding="utf-8"))
        report = run(args.dataset, runtime, digest)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        label = "lexical" if args.lexical_only else "cuda"
        path = OUTPUT_DIR / f"dataset-v2-baseline-{label}-{stamp}.json"
        serialized = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        with path.open("x", encoding="utf-8") as output:
            output.write(serialized)
    except TimeoutExpired:
        parser.exit(1, "P6-S2 baseline failed: CUDA worker timed out after 10 minutes.\n")
    except (OSError, ValueError, KeyError, sqlite3.Error) as error:
        parser.exit(1, f"P6-S2 baseline failed: {error}\n")
    for split, partition in report["partitions"].items():
        for name, evaluation in partition["evaluations"].items():
            result = evaluation["global_metrics"]
            values = result["metrics"]
            print(f"{split:10} {name:15} n={result['n']:3} R@5={values['recall5']:.3f} "
                  f"nDCG@5={values['ndcg5']:.3f} MRR@10={values['mrr']:.3f}")
    print(f"Report: {path}")


if __name__ == "__main__":
    main()
