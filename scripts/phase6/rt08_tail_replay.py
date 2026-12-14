"""Reorder the saved F6.6 top ten and retain the rest of the ranked list."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from maintidoc.assistant.candidate_ranking import (
    discovery_pool, lexical_tokens, rerank_prefix, route_question, weighted_rrf,
)
from rt08_eval import context_check, first, summarize

S4 = ROOT / "data/phase6/s4"
MAPPING = S4 / "rt08-f64b-20261213T000214846778Z"
BASELINE = S4 / "rt08-f64c-20261213T001846370258Z"
MULTILINGUAL = S4 / "rt08-f65-multilingual-20261213T012306177287Z"
LEXICAL = S4 / "rt08-f65-query-20261213T012033442060Z"
RRF = S4 / "rt08-f65-final-ranking-20261213T012340039241Z"
SCORES = S4 / "rt08-f66-reranking-20261213T012534068961Z"


def load(path, hashes):
    raw = path.read_bytes()
    hashes[str(path.relative_to(ROOT))] = sha256(raw).hexdigest()
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def label_free_route(question, references):
    aliases = {
        "ru6500": {"honeywell_rev_a"},
        "honeywell full facepiece": {"honeywell_rev_a"},
        "searchline excel": {"searchline_fr"},
        "series 3000": {"series_3000"},
    }
    return route_question(question, references, aliases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", type=int, default=0, metavar="REPETITIONS",
                        help="measure real CPU reranking for 0/5/10/20 candidates")
    args = parser.parse_args()
    if not 0 <= args.measure <= 20:
        parser.error("--measure must be between 0 and 20")
    hashes = {}
    questions = load(MAPPING / "questions.jsonl", hashes)
    corpus = {r["id"]: r for r in load(MAPPING / "corpus.jsonl", hashes)}
    manifest = json.loads((MAPPING / "summary.json").read_bytes())
    for name in ("questions", "corpus"):
        if hashes[str((MAPPING / (name + ".jsonl")).relative_to(ROOT))] != manifest[name + "_sha256"]:
            raise ValueError("Mapping checksum mismatch")
    texts = {cid: r["context"] for cid, r in corpus.items()}
    rankings = {}
    for tag, directory in (("base", BASELINE), ("fusion", RRF), ("pool", MULTILINGUAL), ("lexical", LEXICAL),
                           ("reranker", SCORES)):
        for row in load(directory / "rankings.jsonl", hashes):
            key = (tag, row["id"], row["method"])
            if key in rankings or not set(row["ids"]) <= corpus.keys():
                raise ValueError("Invalid saved ranking")
            rankings[key] = row["ids"]

    scores = {r["id"]: r["scores"] for r in load(SCORES / "scores.jsonl", hashes)}
    if set(scores) != {q["id"] for q in questions if q["question_type"] == "general"}:
        raise ValueError("Saved score coverage mismatch")

    references = defaultdict(set)
    for row in corpus.values():
        if row.get("reference"):
            tokens = lexical_tokens(row["reference"])
            if len(tokens) == 1:
                references[tokens[0]].add(row["source"])

    outcomes, rows, routes, context_rows = [], [], Counter(), []
    workloads = {}
    for q in questions:
        qid = q["id"]
        positives = set(q["positive_ids"])
        baseline = rankings["base", qid, "hybrid"]
        pool = rankings["pool", qid, "D_combined"]
        route = label_free_route(q["question"], references)
        routes[q["question_type"], route] += 1
        # Historical categories select the retrospective comparison only.
        # Real router coverage is reported separately because F6.6 lacks catalogue scores.
        if qid in scores:
            channels = {
                "hybrid": baseline, "dense": rankings["base", qid, "dense"],
                "raw": rankings["lexical", qid, "B_raw_lexical"],
                "normalized": rankings["lexical", qid, "D_scoped"],
                "bilingual": rankings["pool", qid, "C_bilingual"],
            }
            lexical = weighted_rrf(channels, dict(hybrid=1, dense=1, raw=1, normalized=2, bilingual=2))
            if lexical != rankings["fusion", qid, "RRF_lexical"]:
                raise ValueError("Weighted fusion does not match the archived result")
            full = discovery_pool(lexical, pool)
            by_text = {texts[cid]: value for cid, value in scores[qid].items()}
            if set(full) != set(scores[qid]):
                raise ValueError("Score pool mismatch")
            top10 = rerank_prefix(lexical, texts, lambda batch: [by_text[t] for t in batch])
            if top10[:10] != rankings["reranker", qid, "R3_top10"]:
                raise ValueError("Top 10 replay does not match the archived result")
            constrained = rankings["base", qid, "constrained"]
            workloads.setdefault(q["family"], (qid, q["question"], lexical))
            context_rows.append(dict(id=qid, policies={
                policy: context_check(top10, corpus, q, policy)
                for policy in ("top5", "expand", "dedup", "adaptive")
            }))
        else:
            lexical = top10 = constrained = baseline
            full = discovery_pool(baseline, pool)

        for method, ids in (("hybrid", baseline), ("constrained_conditional", constrained),
                            ("rrf_conditional", lexical), ("top10_with_tail", top10)):
            rows.append(dict(id=qid, method=method, split=q["split"],
                             question_type=q["question_type"], rank=first(ids, positives),
                             ids=ids, mapped=bool(positives), latency_ms=0))
        outcomes.append(dict(
            id=qid, route=route, question_type=q["question_type"], language=q["question_language"],
            evidence_language=q["positive"]["language"], family=q["family"],
            top10_rank=first(top10, positives), baseline_rank=first(baseline, positives),
            rrf_rank=first(lexical, positives), complete_pool=full,
            pool_rank=first(full, positives),
        ))

    report = summarize(rows, 20)
    for group in report.values():
        for result in group.values():
            result.pop("latency_ms")  # Replay without inference cannot measure reranking latency.
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = S4 / f"rt08-tail-{stamp}"
    out.mkdir()
    summary = dict(retrieval=report, input_sha256=hashes,
                   routing={f"{label}:{route}": count for (label, route), count in routes.items()},
                   misses=[r["id"] for r in outcomes if r["question_type"] == "general"
                           and (not r["top10_rank"] or r["top10_rank"] > 20)],
                   scope="Historical category-conditioned replay. No independent validation.",
                   rank_promotion="Top ten reordered; remaining order and discovery pool retained.")
    summary["context"] = {
        policy: {field: sum(r["policies"][policy][field] for r in context_rows)
                 for field in ("whole_span", "anchor", "truncated")}
        for policy in ("top5", "expand", "dedup", "adaptive")
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    for name, entries in (("rankings", rows), ("decisions", outcomes), ("contexts", context_rows)):
        with (out / f"{name}.jsonl").open("x", encoding="utf-8") as file:
            for row in entries:
                print(json.dumps(row), file=file)
    print(out, flush=True)
    for method, metrics in report["general"].items():
        print(method, metrics["full"], flush=True)
    if args.measure:
        measure(out, workloads, texts, args.measure)


def measure(out, workloads, texts, repetitions):
    from time import perf_counter
    from rt08_eval import cpu_models, distribution, historical

    archive, _ = historical()
    samples = []
    with (out / "cpu-timings.jsonl").open("x", encoding="utf-8") as log:
        try:
            with cpu_models(archive, out, enabled=True) as call:
                _, question, ranking = next(iter(workloads.values()))
                start = perf_counter()
                result = call(question, [texts[ranking[0]]])
                print(json.dumps(dict(mode="first_call", wall_s=perf_counter() - start,
                                      execution=result["execution"])), file=log, flush=True)
                for family, (qid, question, ranking) in workloads.items():
                    for rep in range(repetitions):
                        for limit in (0, 5, 10, 20):
                            batch = list(dict.fromkeys(texts[cid] for cid in ranking[:limit]))
                            start = perf_counter()
                            execution = call(question, batch)["execution"] if batch else {}
                            row = dict(id=qid, family=family, repetition=rep + 1, limit=limit,
                                       pairs=len(batch), wall_s=perf_counter() - start, execution=execution)
                            print(json.dumps(row), file=log, flush=True)
                            samples.append(row)
        except (OSError, RuntimeError, ValueError) as error:
            print(json.dumps(dict(status="BLOCKED_OR_FAILED", error_class=type(error).__name__)),
                  file=log, flush=True)
            raise
    report = {limit: distribution([r["wall_s"] for r in samples if r["limit"] == limit])
              for limit in (0, 5, 10, 20)}
    (out / "cpu-latency-summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
