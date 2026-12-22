"""Score the nine fixed P6-S2 development pairs with BM25 and optionally CUDA reranking."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from subprocess import TimeoutExpired

import pymupdf

from run_s2_lexical_pilot import ROOT, fts_query, load_pages, require
from run_s2_reranker_pilot import (
    MODEL_REVISION, MODEL_SHA256, OUTPUT_DIR, RUNTIME, rerank_rankings, verify_weights,
)


ANNOTATIONS = OUTPUT_DIR / "annotation-pilot-20261203.json"
ANNOTATIONS_SHA256 = "0db0e68b14dd838518e6ee3f552301fb3d9b5e91045378d7ba442cd270bcdf4d"


def load_passages():
    data = ANNOTATIONS.read_bytes()
    require(sha256(data).hexdigest() == ANNOTATIONS_SHA256, "Annotation pilot checksum changed")
    annotations = json.loads(data)
    sources, _ = load_pages()
    require(sources == annotations["sources"], "PDF metadata differs from the annotation pilot")

    triplets, texts, pairs = annotations["triplets"], {}, {}
    with ExitStack() as stack:
        pdfs = {key: stack.enter_context(pymupdf.open(ROOT / source["path"])) for key, source in sources.items()}
        for triplet in triplets:
            pair = []
            for role in ("positive", "hard_negative"):
                ref = triplet[role]
                source, page, block_id = ref["source"], ref["page"], ref["block"]
                require(source == triplet["family"] and 1 <= page <= len(pdfs[source]),
                        f"{triplet['id']}: unexpected passage source or page")
                block = next((b for b in pdfs[source][page - 1].get_text("blocks")
                              if b[5] == block_id and b[6] == 0), None)
                text = " ".join(block[4].split()) if block else ""
                require(text and sha256(text.encode("utf-8")).hexdigest() == ref["text_sha256"],
                        f"{triplet['id']}: {role} does not match the annotated passage")
                passage_id = f"{source}@{sources[source]['sha256'][:12]}:p{page:03}:b{block_id:03}"
                texts[passage_id] = text
                pair.append(passage_id)
            require(len(set(pair)) == 2, f"{triplet['id']}: pair repeats a passage")
            pairs[triplet["id"]] = tuple(pair)
    return annotations, texts, pairs


def bm25_scores(triplets, texts, pairs):
    predictions = {}
    with closing(sqlite3.connect(":memory:")) as index:
        index.execute("CREATE VIRTUAL TABLE passages USING fts5(id UNINDEXED, body, tokenize='unicode61 remove_diacritics 2')")
        index.executemany("INSERT INTO passages VALUES (?, ?)", texts.items())
        for triplet in triplets:
            case_id = triplet["id"]
            query = fts_query(triplet["question"])
            require(bool(query), f"{case_id}: no searchable terms")
            pool = pairs[case_id]
            # FTS5 BM25 is lower-is-better and returns no row for zero lexical overlap.
            matches = dict(index.execute(
                "SELECT id, -bm25(passages) FROM passages WHERE passages MATCH ? AND id IN (?, ?)",
                (query, *pool),
            ))
            scores = {pid: matches.get(pid, 0.0) for pid in pool}
            predictions[case_id] = {"ranking": sorted(pool, key=lambda pid: (-scores[pid], pid)), "scores": scores}
    return predictions


def evaluate_pairs(triplets, pairs, predictions):
    rows = []
    for triplet in triplets:
        case_id = triplet["id"]
        positive, negative = pairs[case_id]
        scores = predictions[case_id]["scores"]
        margin = scores[positive] - scores[negative]
        outcome = "positive_first" if margin > 0 else "negative_first" if margin < 0 else "tie"
        rows.append(dict(id=case_id, family=triplet["family"], positive=positive, hard_negative=negative,
                         same_page=triplet["positive"]["page"] == triplet["hard_negative"]["page"],
                         scores=scores, margin=margin, outcome=outcome))

    def summarize(group):
        counts = Counter(row["outcome"] for row in group)
        return dict(n=len(group), positive_first=counts["positive_first"], ties=counts["tie"],
                    negative_first=counts["negative_first"], strict_accuracy=counts["positive_first"] / len(group))

    return {"overall": summarize(rows), "same_page": summarize([row for row in rows if row["same_page"]]),
            "rows": rows}


def run_pilot(runtime=None):
    annotations, texts, pairs = load_passages()
    triplets = annotations["triplets"]
    bm25 = bm25_scores(triplets, texts, pairs)
    report = {"scope": annotations["usage"], "review_status": annotations["review_status"],
              "annotation_path": ANNOTATIONS.relative_to(ROOT).as_posix(), "annotation_sha256": ANNOTATIONS_SHA256,
              "sources": annotations["sources"], "candidates_per_question": 2, "judged_index_size": len(texts),
              "bm25": evaluate_pairs(triplets, pairs, bm25)}
    if runtime is not None:
        dataset = [{"id": row["id"], "inputs": {"question": row["question"]}} for row in triplets]
        reranked = rerank_rankings(runtime, dataset, texts, bm25, 2)
        report["reranker_model"] = {"id": "BAAI/bge-reranker-v2-m3", "revision": MODEL_REVISION,
                                    "weights_sha256": MODEL_SHA256, "versions": runtime["versions"]}
        report["reranker"] = evaluate_pairs(triplets, pairs, reranked)
        report["reranker_execution"] = {cid: row["execution"] for cid, row in reranked.items()}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cuda", action="store_true", help="Also score the same pairs with the local reranker")
    parser.add_argument("--runtime", type=Path, default=RUNTIME, help="Existing MAINTiDOC worker-runtime.json")
    args = parser.parse_args()
    runtime = None
    try:
        if args.cuda:
            print("[P6-S2] Verifying the reranker weights under the configured model root.", flush=True)
            verify_weights()
            runtime = json.loads(args.runtime.read_text(encoding="utf-8"))
        print("[P6-S2] Checking the 18 annotated passages and scoring the nine pairs.", flush=True)
        report = run_pilot(runtime)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        path = OUTPUT_DIR / f"passage-pilot-{stamp}.json"
        with path.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    except TimeoutExpired:
        parser.exit(1, "P6-S2 run failed: CUDA worker timed out after 10 minutes.\n")
    except (OSError, ValueError, KeyError, sqlite3.Error) as error:
        parser.exit(1, f"P6-S2 run failed: {error}\n")
    for method in ("bm25", "reranker"):
        if method in report:
            print(f"{method}: {json.dumps(report[method]['overall'])}")
    print(f"Report: {path}")


if __name__ == "__main__":
    main()
