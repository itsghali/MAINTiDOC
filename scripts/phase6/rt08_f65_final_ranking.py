"""Exploratory weighted fusion replay without model inference."""

import json
from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime, timezone

ROOT = Path("data/phase6/s4")

MAPPING = ROOT / "rt08-f64b-20261213T000214846778Z"
BASELINE = ROOT / "rt08-f64c-20261213T001846370258Z"
QUERY = ROOT / "rt08-f65-query-20261213T012033442060Z"
MULTILINGUAL = ROOT / "rt08-f65-multilingual-20261213T012306177287Z"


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
    r["id"]: r
    for r in load(MAPPING / "corpus.jsonl")
}

rankings = defaultdict(dict)

for name, directory in (
    ("base", BASELINE),
    ("query", QUERY),
    ("multi", MULTILINGUAL),
):
    for row in load(directory / "rankings.jsonl"):
        rankings[row["id"]][
            name + ":" + row["method"]
        ] = row["ids"]


channels = (
    "base:hybrid",
    "base:dense",
    "query:B_raw_lexical",
    "query:D_scoped",
    "multi:C_bilingual",
)

configs = {
    "RRF_equal": (1, 1, 1, 1, 1),
    "RRF_hybrid": (3, 1, 1, 1, 1),
    "RRF_lexical": (1, 1, 1, 2, 2),
    "RRF_balanced": (2, 1, 1, 2, 2),
    "RRF_dense": (2, 2, 1, 1, 1),
}


def fuse(methods, weights, k=60):
    scores = Counter()

    for channel, weight in zip(channels, weights):
        for pos, cid in enumerate(
            methods[channel], 1
        ):
            scores[cid] += weight / (k + pos)

    return sorted(
        scores,
        key=lambda cid: (-scores[cid], cid)
    )


def neighbors(cid):
    row = corpus[cid]
    block = row.get("block")

    if (
        row["kind"] != "general"
        or not isinstance(block, int)
    ):
        return []

    result = []

    for offset in (-1, 1):
        nid = (
            f"{row['source']}:"
            f"{row['page']}:"
            f"{block + offset}"
        )

        candidate = corpus.get(nid)

        if (
            candidate
            and candidate["kind"] == "general"
            and candidate["source_sha256"]
                == row["source_sha256"]
        ):
            result.append(nid)

    return result


def pack_neighbors(ids):
    result = []

    for cid in ids[:5]:
        result.append(cid)
        result.extend(neighbors(cid))

    return list(dict.fromkeys(result))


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

    candidates = {
        "R0_hybrid": methods["base:hybrid"],
        "R0_constrained": methods["base:constrained"],
    }

    for name, weights in configs.items():
        candidates[name] = fuse(methods, weights)

    positives = set(q["positive_ids"])

    for method, ids in candidates.items():
        context = pack_neighbors(ids)

        results.append({
            "id": qid,
            "split": q["split"],
            "question_type": q["question_type"],
            "method": method,
            "rank": first_rank(ids, positives),
            "context_hit": bool(
                positives.intersection(context)
            ),
            "context_count": len(context),
            "candidate_count": len(ids),
            "ids": ids,
        })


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
        "expanded_context_coverage": sum(
            r["context_hit"] for r in rows
        ) / n,
        "mean_context_count": sum(
            r["context_count"] for r in rows
        ) / n,
    }


groups = {
    "all": lambda r: True,
    "general": lambda r: r["question_type"] == "general",
    "catalogue": lambda r: r["question_type"] == "catalogue",
    "general_train": lambda r: (
        r["question_type"] == "general"
        and r["split"] == "train"
    ),
    "general_validation": lambda r: (
        r["question_type"] == "general"
        and r["split"] == "validation"
    ),
    "general_test": lambda r: (
        r["question_type"] == "general"
        and r["split"] == "test"
    ),
}

summary = {}

method_names = [
    "R0_hybrid",
    "R0_constrained",
    *configs,
]

for group, predicate in groups.items():
    print("\nGROUP:", group)
    summary[group] = {}

    for method in method_names:
        rows = [
            r for r in results
            if r["method"] == method
            and predicate(r)
        ]

        if not rows:
            continue

        m = summarize(rows)
        summary[group][method] = m

        print(
            f"{method:18s} "
            f"n={m['n']:3d} "
            f"H@1={m['hit_at_1']:.2%} "
            f"H@5={m['hit_at_5']:.2%} "
            f"H@20={m['hit_at_20']:.2%} "
            f"MRR20={m['mrr_at_20']:.4f} "
            f"Context={m['expanded_context_coverage']:.2%}"
        )


print("\n=== ORIGINAL SIX FAILURES ===")

failed = {
    r["id"]
    for r in results
    if r["method"] == "R0_hybrid"
    and r["rank"] is None
}

for qid in sorted(failed):
    print("\n", qid)

    for row in results:
        if row["id"] == qid:
            print(
                row["method"],
                "rank:", row["rank"],
                "context:", row["context_hit"]
            )


stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%dT%H%M%S%fZ"
)

output = ROOT / f"rt08-f65-final-ranking-{stamp}"
output.mkdir(exist_ok=False)

(output / "summary.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

(output / "configurations.json").write_text(
    json.dumps(configs, indent=2),
    encoding="utf-8"
)

with (output / "rankings.jsonl").open(
    "w", encoding="utf-8"
) as handle:
    for row in results:
        handle.write(json.dumps(row) + "\n")

print("\nEvidence:", output)
print("=== FINAL RANKING REPLAY COMPLETE ===")
