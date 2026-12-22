"""Compare BM25, BGE-M3 and RRF, with paired reranking, on the six P6-S2 cases."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from subprocess import TimeoutExpired
from time import perf_counter

import numpy as np

from maintidoc.retrieval_evaluation import compare, evaluate
from run_s2_lexical_pilot import ROOT, load_pages, require
from run_s2_reranker_pilot import (
    BASELINE, BASELINE_SHA256, MODEL_ROOT, MODEL_REVISION, MODEL_SHA256, OUTPUT_DIR, RUNTIME,
    read_baseline, rerank_rankings, run_cuda_worker, verify_weights, weights_digest,
)


BGE_PATH = MODEL_ROOT / "embeddings/bge-m3"
BGE_MAX_LENGTH = 1024
BGE_BATCH_SIZE = 8
RRF_K = 60
BM25_RERANKED = OUTPUT_DIR / "reranker-pilot-20261203T093358344003Z.json"
BM25_RERANKED_SHA256 = "36ee2acbf54a7a1804f9fb0205f3002b24ce5ce7155914e50f1e97d0cabf46b5"


def embed(runtime, texts):
    request = dict(path=str(BGE_PATH), texts=texts, versions=runtime["versions"],
                   max_length=BGE_MAX_LENGTH, batch_size=BGE_BATCH_SIZE)
    replies = run_cuda_worker(runtime, [request], [str(Path(__file__).with_name("embed_s2_pages.py"))],
                              f"BGE-M3 encoding for {len(texts)} texts")
    require(len(replies) == 1, "Unexpected number of BGE-M3 responses")
    response = replies[0]
    require("error" not in response, f"BGE-M3 worker error: {response.get('error')}")
    return response


def fuse(dense, lexical, cutoff):
    scores = Counter()
    for ranking in (dense, lexical):
        for rank, page_id in enumerate(ranking, 1):
            scores[page_id] += 1 / (RRF_K + rank)
    ranking = sorted(scores, key=lambda page: (-scores[page], page))[:cutoff]
    return ranking, {page: scores[page] for page in ranking}


def retrieve(dataset, page_ids, vectors, bm25, cutoff):
    require(vectors.shape == (len(page_ids) + len(dataset), 1024), "Unexpected BGE-M3 vector shape")
    require(np.isfinite(vectors).all() and np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=0.01),
            "Expected finite normalized BGE-M3 vectors")
    corpus, queries = vectors[:len(page_ids)], vectors[len(page_ids):]
    dense, rrf = {}, {}
    for case, query in zip(dataset, queries, strict=True):
        case_id = case["id"]
        start = perf_counter()
        scores = corpus @ query
        ranked = sorted(range(len(page_ids)), key=lambda i: (-scores[i], page_ids[i]))[:cutoff]
        pages = [page_ids[i] for i in ranked]
        dense[case_id] = dict(ranking=pages, scores={page_ids[i]: float(scores[i]) for i in ranked},
                              latency_ms=(perf_counter() - start) * 1000)

        start = perf_counter()
        fused, fusion_scores = fuse(pages, bm25[case_id]["ranking"], cutoff)
        rrf[case_id] = dict(ranking=fused, scores=fusion_scores, latency_ms=(perf_counter() - start) * 1000)
    return dense, rrf


def run_pilot(runtime, bge_sha256):
    baseline = read_baseline()
    sources, pages = load_pages()
    require(sources == baseline["sources"], "PDF metadata differs from the archived BM25 pilot")
    dataset, bm25, cutoff = baseline["dataset"], baseline["predictions"], baseline["cutoff"]
    raw = BM25_RERANKED.read_bytes()
    require(sha256(raw).hexdigest() == BM25_RERANKED_SHA256, "Archived reranker report checksum changed")
    bm25_reranked = json.loads(raw)["predictions"]

    response = embed(runtime, [*pages.values(), *(case["inputs"]["question"] for case in dataset)])
    execution = response["execution"]
    require(execution["cpu_fallback"] is False and execution["device"], "BGE-M3 must run on CUDA")
    vectors = np.asarray(response["vectors"], dtype=np.float32)
    dense, rrf = retrieve(dataset, list(pages), vectors, bm25, cutoff)

    cases, pools = [], {}
    for method, predictions in (("dense", dense), ("rrf", rrf)):
        for case in dataset:
            case_id = case["id"]
            key = f"{method}/{case_id}"
            cases.append({**case, "id": key})
            pools[key] = predictions[case_id]
    reranked = rerank_rankings(runtime, cases, pages, pools, cutoff)
    predictions = {"bm25": bm25, "dense": dense, "rrf": rrf, "bm25_reranked": bm25_reranked}
    for method in ("dense", "rrf"):
        predictions[f"{method}_reranked"] = {
            case["id"]: reranked[f"{method}/{case['id']}"] for case in dataset
        }
    evaluations = {method: evaluate(dataset, rows) for method, rows in predictions.items()}
    for evaluation in evaluations.values():
        evaluation.pop("note")

    return dict(
        scope="development-only, three approved PDFs, one judged target page per question",
        sources=sources, dataset=dataset, cutoff=cutoff, rrf_k=RRF_K, rrf_branch_depth=cutoff,
        archived_reports={p.relative_to(ROOT).as_posix(): checksum for p, checksum in (
            (BASELINE, BASELINE_SHA256), (BM25_RERANKED, BM25_RERANKED_SHA256))},
        models={"embedding": {"id": "BAAI/bge-m3", "weights_sha256": bge_sha256,
                              "max_length": BGE_MAX_LENGTH, "batch_size": BGE_BATCH_SIZE},
                "reranker": {"id": "BAAI/bge-reranker-v2-m3", "revision": MODEL_REVISION,
                             "weights_sha256": MODEL_SHA256, "max_length": 1024, "batch_size": 4}},
        runtime_versions=runtime["versions"], embedding_execution=execution,
        latency_scope={"bm25": "archived BM25 search", "dense": "cosine ranking over precomputed vectors",
                       "rrf": "fusion of existing rankings", "reranked": "CUDA reranker stage, first call includes model load"},
        predictions=predictions, evaluations=evaluations,
        paired_reranking_deltas={method: compare(evaluations[method], evaluations[f"{method}_reranked"])
                                 for method in ("bm25", "dense", "rrf")},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, default=RUNTIME, help="Existing MAINTiDOC worker-runtime.json")
    args = parser.parse_args()
    try:
        print("[P6-S2] Verifying BGE-M3 and reranker weights under the configured model root.", flush=True)
        bge_sha256 = weights_digest(BGE_PATH)
        verify_weights()
        runtime = json.loads(args.runtime.read_text(encoding="utf-8"))
        result = run_pilot(runtime, bge_sha256)
        report = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        path = OUTPUT_DIR / f"retrieval-pilot-{stamp}.json"
        with path.open("x", encoding="utf-8") as output:
            output.write(report)
    except TimeoutExpired:
        parser.exit(1, "P6-S2 run failed: a CUDA worker timed out after 10 minutes.\n")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"P6-S2 run failed: {error}\n")
    for method, evaluation in result["evaluations"].items():
        metrics = evaluation["global_metrics"]["metrics"]
        print(f"{method:<16} Recall@5 {metrics['recall5']:.3f}  nDCG@5 {metrics['ndcg5']:.3f}  MRR@10 {metrics['mrr']:.3f}")
    for case in result["dataset"]:
        case_id = case["id"]
        target = next(iter(case["outputs"]["relevance"]))
        if target not in result["predictions"]["bm25"][case_id]["ranking"]:
            ranks = []
            for method in ("dense", "rrf"):
                ranking = result["predictions"][method][case_id]["ranking"]
                rank = ranking.index(target) + 1 if target in ranking else "outside top 10"
                ranks.append(f"{method} {rank}")
            print(f"{case_id} ({target}): {', '.join(ranks)}")
    print(f"Report: {path}")


if __name__ == "__main__":
    main()
