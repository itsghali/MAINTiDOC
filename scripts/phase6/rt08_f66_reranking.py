"""Experimental reranking budget evaluation."""

import ast
import inspect
import json
import math
import statistics
import time

from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import rt08_eval as evaluator

ROOT = Path("data/phase6/s4")

MAPPING = ROOT / "rt08-f64b-20261213T000214846778Z"
BASELINE = ROOT / "rt08-f64c-20261213T001846370258Z"
MULTILINGUAL = ROOT / "rt08-f65-multilingual-20261213T012306177287Z"
RANKING = ROOT / "rt08-f65-final-ranking-20261213T012340039241Z"


def load(path):
    return [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]


questions = load(MAPPING / "questions.jsonl")

corpus = {
    row["id"]: row
    for row in load(MAPPING / "corpus.jsonl")
}

rankings = defaultdict(dict)

for prefix, directory in (
    ("base", BASELINE),
    ("multi", MULTILINGUAL),
    ("rrf", RANKING),
):
    for row in load(directory / "rankings.jsonl"):
        rankings[row["id"]][
            prefix + ":" + row["method"]
        ] = row["ids"]


def unique(ids):
    return list(dict.fromkeys(ids))


def rank(ids, positives):
    return next(
        (
            i for i, cid in enumerate(ids, 1)
            if cid in positives
        ),
        None
    )


# Discover the existing verified worker context manager.
source = inspect.getsource(evaluator)
tree = ast.parse(source)

factories = []

for node in tree.body:
    if not isinstance(node, ast.FunctionDef):
        continue

    segment = ast.get_source_segment(source, node) or ""

    if (
        "verify_weights()" in segment
        and "yield call" in segment
        and "app.worker(" in segment
    ):
        factories.append(node.name)

if len(factories) != 1:
    raise RuntimeError(
        f"Cannot uniquely resolve worker factory: {factories}"
    )

factory = getattr(evaluator, factories[0])
signature = inspect.signature(factory)

print("Worker factory:", factories[0], signature, flush=True)

# Resolve the existing archived model manifest.
# Fail closed if the required archive cannot be identified.

archive_candidates = []

for path in (
    ROOT.parent / "s2"
).rglob("*.json"):

    if path.stat().st_size > 20_000_000:
        continue

    try:
        obj = json.loads(
            path.read_text(encoding="utf-8-sig")
        )
    except (ValueError, UnicodeError):
        continue

    if not isinstance(obj, dict):
        continue

    embedding = obj.get("models", {}).get("embedding", {})

    if isinstance(embedding, dict) and embedding.get("sha256"):
        archive_candidates.append((path, obj))

# Prefer the exact archive referenced by the evaluator.
archive = None

for name, value in vars(evaluator).items():
    if isinstance(value, Path) and value.is_file():
        if value.suffix != ".json":
            continue

        try:
            obj = json.loads(value.read_bytes())
        except (ValueError, OSError):
            continue

        if not isinstance(obj, dict):
            continue

        embedding = obj.get("models", {}).get("embedding", {})

        if isinstance(embedding, dict) and embedding.get("sha256"):
            archive = obj
            print("Archive:", value, flush=True)
            break

if archive is None:
    if len(archive_candidates) != 1:
        print("Archive candidates:")
        for path, _ in archive_candidates:
            print(path)

        raise RuntimeError(
            "Archive identity is ambiguous. "
            "Inspect the original evaluator entry point."
        )

    path, archive = archive_candidates[0]
    print("Archive:", path, flush=True)


stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%dT%H%M%S%fZ"
)

output = ROOT / f"rt08-f66-reranking-{stamp}"

# Only explicitly supported factory arguments are accepted.
arguments = {}

for name, parameter in signature.parameters.items():

    if name == "archive":
        arguments[name] = archive

    elif name in ("output", "out"):
        arguments[name] = output

    elif name == "enabled":
        arguments[name] = True

    elif parameter.default is inspect.Parameter.empty:
        raise RuntimeError(
            f"Unsupported required worker argument: {name}"
        )

output.mkdir(parents=True, exist_ok=False)

general = [
    q for q in questions
    if q["question_type"] == "general"
]

results = []
timings = []


def record(q, method, ids):
    positives = set(q["positive_ids"])

    row = {
        "id": q["id"],
        "split": q["split"],
        "question_type": q["question_type"],
        "method": method,
        "rank": rank(ids, positives),
        "candidate_count": len(ids),
        "ids": ids,
    }

    results.append(row)

    with (output / "rankings.jsonl").open(
        "a", encoding="utf-8"
    ) as handle:
        handle.write(json.dumps(row) + "\n")


with factory(**arguments) as call:

    for index, q in enumerate(general, 1):

        qid = q["id"]
        methods = rankings[qid]

        hybrid = methods["base:hybrid"]
        constrained = methods["base:constrained"]
        rrf = methods["rrf:RRF_lexical"]

        full = unique(
            rrf + methods["multi:D_combined"]
        )

        record(q, "R0_hybrid", hybrid)
        record(q, "R1_constrained", constrained)
        record(q, "R2_rrf", rrf)

        # Deduplicate identical passage representations.
        texts = unique([
            corpus[cid]["context"]
            for cid in full
        ])

        scores = {}
        started = time.perf_counter()

        # Bounded requests avoid exceeding worker limits.
        for start in range(0, len(texts), 40):

            batch = texts[start:start + 40]

            result = call(q["question"], batch)
            values = result["scores"]

            if len(values) != len(batch):
                raise RuntimeError("Score count mismatch")

            for text, value in zip(batch, values):
                value = float(value)

                if not math.isfinite(value):
                    raise RuntimeError("Invalid reranker score")

                scores[text] = value

        elapsed = time.perf_counter() - started

        def rerank(ids):
            return sorted(
                ids,
                key=lambda cid: -scores[
                    corpus[cid]["context"]
                ]
            )

        record(q, "R3_top10", rerank(rrf[:10]))
        record(q, "R4_top20", rerank(rrf[:20]))
        record(q, "R5_top40", rerank(rrf[:40]))
        record(q, "R6_full", rerank(full))

        timing = {
            "id": qid,
            "unique_pairs": len(texts),
            "elapsed_seconds": elapsed,
            "first_request": index == 1,
        }

        timings.append(timing)

        with (output / "timings.jsonl").open(
            "a", encoding="utf-8"
        ) as handle:
            handle.write(json.dumps(timing) + "\n")

        with (output / "scores.jsonl").open(
            "a", encoding="utf-8"
        ) as handle:
            handle.write(json.dumps({
                "id": qid,
                "scores": {
                    cid: scores[corpus[cid]["context"]]
                    for cid in full
                }
            }) + "\n")

        print(
            f"[{index}/{len(general)}] "
            f"{qid} "
            f"pairs={len(texts)} "
            f"time={elapsed:.2f}s",
            flush=True
        )


# Retrospective conditional policy:
# catalogue labels are used for evaluation only.

names = (
    "R0_hybrid",
    "R1_constrained",
    "R2_rrf",
    "R3_top10",
    "R4_top20",
    "R5_top40",
    "R6_full",
)

for q in questions:
    if q["question_type"] != "catalogue":
        continue

    for method in names:
        record(
            q,
            method,
            rankings[q["id"]]["base:hybrid"]
        )


def summarize(rows):
    n = len(rows)

    return {
        "n": n,
        "hit_at_1": sum(
            r["rank"] == 1 for r in rows
        ) / n,
        "hit_at_5": sum(
            r["rank"] is not None
            and r["rank"] <= 5
            for r in rows
        ) / n,
        "hit_at_20": sum(
            r["rank"] is not None
            and r["rank"] <= 20
            for r in rows
        ) / n,
        "mrr_at_20": sum(
            1 / r["rank"]
            if r["rank"] is not None
            and r["rank"] <= 20
            else 0
            for r in rows
        ) / n,
    }


summary = {}

for group in (
    "all",
    "general",
    "general_train",
    "general_validation",
    "general_test",
):
    print("\nGROUP:", group)
    summary[group] = {}

    for method in names:

        rows = [
            r for r in results
            if r["method"] == method
            and (
                group == "all"
                or (
                    r["question_type"] == "general"
                    and (
                        group == "general"
                        or group == "general_" + r["split"]
                    )
                )
            )
        ]

        m = summarize(rows)
        summary[group][method] = m

        print(
            f"{method:18s} "
            f"H@1={m['hit_at_1']:.2%} "
            f"H@5={m['hit_at_5']:.2%} "
            f"H@20={m['hit_at_20']:.2%} "
            f"MRR20={m['mrr_at_20']:.4f}"
        )


warm = [
    row["elapsed_seconds"]
    for row in timings
    if not row["first_request"]
]

summary["timing"] = {
    "scope": "Full unique candidate scoring only",
    "first_request_seconds": timings[0]["elapsed_seconds"],
    "warm_median_seconds": statistics.median(warm),
    "warm_p95_seconds": sorted(warm)[
        math.ceil(0.95 * len(warm)) - 1
    ],
    "warm_max_seconds": max(warm),
    "total_unique_pairs": sum(
        row["unique_pairs"] for row in timings
    ),
}

print("\n=== TIMING ===")
print(json.dumps(summary["timing"], indent=2))

(output / "summary.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("\nEvidence:", output)
print("=== F6.6 COMPLETE ===")
