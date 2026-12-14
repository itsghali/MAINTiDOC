"""Offline candidate coverage replay. No model inference."""

import json
from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime, timezone

ROOT = Path("data/phase6/s4")

MAPPING = ROOT / "rt08-f64b-20261213T000214846778Z"
BASELINE = ROOT / "rt08-f64c-20261213T001846370258Z"


def load_jsonl(path):
    return [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]


corpus = {
    row["id"]: row
    for row in load_jsonl(MAPPING / "corpus.jsonl")
}

questions = load_jsonl(MAPPING / "questions.jsonl")

rankings = defaultdict(dict)

for row in load_jsonl(BASELINE / "rankings.jsonl"):
    rankings[row["id"]][row["method"]] = row["ids"]


def unique(ids):
    return list(dict.fromkeys(ids))


def neighbors(cid):
    row = corpus[cid]

    if row.get("kind") != "general":
        return []

    block = row.get("block")

    if not isinstance(block, int):
        return []

    result = []

    for offset in (-1, 1):
        nid = (
            f"{row['source']}:"
            f"{row['page']}:"
            f"{block + offset}"
        )

        candidate = corpus.get(nid)

        if candidate is None:
            continue

        if candidate.get("kind") != "general":
            continue

        if candidate["source_sha256"] != row["source_sha256"]:
            continue

        result.append(nid)

    return result


def expand(ids, top=5):
    extra = []

    for cid in ids[:top]:
        extra.extend(neighbors(cid))

    return unique(ids + extra)


def larger_pool(methods):
    # Preserve the existing hybrid order.
    # Recover candidates discarded by the final cutoff.
    return unique(
        methods["hybrid"]
        + methods["dense"]
        + methods["contextual"]
    )


def first_rank(ids, positives):
    return next(
        (
            i for i, cid in enumerate(ids, 1)
            if cid in positives
        ),
        None
    )


results = []

for q in questions:
    qid = q["id"]
    methods = rankings[qid]

    required = {"hybrid", "dense", "contextual"}

    if not required.issubset(methods):
        raise RuntimeError(
            f"Missing rankings for {qid}"
        )

    baseline = methods["hybrid"]
    pool = larger_pool(methods)

    candidates = {
        "A_baseline": baseline,
        "B_neighbors": expand(baseline),
        "C_larger_pool": pool,
        "D_combined": expand(pool),
    }

    positives = set(q["positive_ids"])

    for method, ids in candidates.items():
        results.append({
            "id": qid,
            "question_type": q["question_type"],
            "method": method,
            "rank": first_rank(ids, positives),
            "candidate_count": len(ids),
            "ids": ids,
        })


def summarize(rows):
    n = len(rows)

    return {
        "n": n,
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
        "candidate_coverage": sum(
            r["rank"] is not None
            for r in rows
        ) / n,
        "mean_candidates": sum(
            r["candidate_count"] for r in rows
        ) / n,
    }


summary = {}

for group in ("all", "general", "catalogue"):
    summary[group] = {}

    print(f"\n=== {group.upper()} ===")

    for method in (
        "A_baseline",
        "B_neighbors",
        "C_larger_pool",
        "D_combined",
    ):
        selected = [
            r for r in results
            if r["method"] == method
            and (
                group == "all"
                or r["question_type"] == group
            )
        ]

        metrics = summarize(selected)
        summary[group][method] = metrics

        print(
            f"{method:16s} "
            f"Hit@20={metrics['hit_at_20']:.2%} "
            f"Coverage={metrics['candidate_coverage']:.2%} "
            f"Mean candidates={metrics['mean_candidates']:.1f}"
        )


print("\n=== RECOVERED BASELINE FAILURES ===")

by_question = defaultdict(dict)

for row in results:
    by_question[row["id"]][row["method"]] = row

for qid, methods in sorted(by_question.items()):
    if methods["A_baseline"]["rank"] is not None:
        continue

    print(
        qid,
        {
            method: row["rank"]
            for method, row in methods.items()
        }
    )


stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%dT%H%M%S%fZ"
)

output = ROOT / f"rt08-f65-replay-{stamp}"
output.mkdir(parents=True, exist_ok=False)

(output / "summary.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

with (output / "rankings.jsonl").open(
    "w", encoding="utf-8"
) as handle:
    for row in results:
        handle.write(json.dumps(row) + "\n")

print("\nEvidence:", output)
print("=== REPLAY COMPLETE ===")
