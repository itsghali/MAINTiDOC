"""Experimental lexical query normalization benchmark."""

import json
import re
import sqlite3
import unicodedata

from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

ROOT = Path("data/phase6/s4")
MAPPING = ROOT / "rt08-f64b-20261213T000214846778Z"
BASELINE = ROOT / "rt08-f64c-20261213T001846370258Z"


def load(path):
    return [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]


corpus = {
    r["id"]: r
    for r in load(MAPPING / "corpus.jsonl")
}

questions = load(MAPPING / "questions.jsonl")

baseline = {
    r["id"]: r["ids"]
    for r in load(BASELINE / "rankings.jsonl")
    if r["method"] == "hybrid"
}


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(
        c for c in text
        if not unicodedata.combining(c)
    )


# Experimental equipment aliases.
# No expected answers or annotated question families are used.

aliases = {
    "series 3000 mkii": "series_3000",
    "series 3000": "series_3000",
    "searchline excel": "searchline_fr",
    "ru6500": "honeywell_rev_a",
    "5400": "honeywell_rev_a",
}

stopwords = set("""
quelle quel quelles quels le la les un une des du de d
est sont dans pour par au aux et en ce cette ces
que qui quoi donne donne-t-il manuel cite citee
reference numero identifie indique
what which is are the a an of for to in on
does do should say manual part number
""".split())


def identify_scope(question):
    text = normalize(question)
    matches = []

    for alias, source in aliases.items():
        pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

        if re.search(pattern, text):
            matches.append((alias, source))

    sources = {source for _, source in matches}

    if len(sources) != 1:
        return None, text

    for alias, _ in sorted(
        matches, key=lambda x: -len(x[0])
    ):
        text = re.sub(
            r"(?<!\w)" + re.escape(alias) + r"(?!\w)",
            " ",
            text
        )

    return next(iter(sources)), text


def intent(text):
    tokens = re.findall(r"\w+", normalize(text))

    return [
        t for t in tokens
        if t not in stopwords and len(t) > 1
    ]


frequencies = Counter(
    (r["source"], normalize(r["text"]).strip())
    for r in corpus.values()
    if r["kind"] == "general"
)


def repetitive_header(row):
    text = normalize(row["text"]).strip()

    return (
        row["kind"] == "general"
        and len(text.split()) <= 12
        and frequencies[(row["source"], text)] >= 3
        and not re.search(r"\d{4,}", text)
    )


db = sqlite3.connect(":memory:")

db.execute("""
CREATE VIRTUAL TABLE documents
USING fts5(
    id UNINDEXED,
    source UNINDEXED,
    body,
    tokenize='unicode61 remove_diacritics 2'
)
""")

db.executemany(
    "INSERT INTO documents VALUES (?, ?, ?)",
    [
        (cid, row["source"], row["context"])
        for cid, row in corpus.items()
    ]
)


def search(tokens, source=None):
    if not tokens:
        return []

    expression = " OR ".join(
        '"' + token + '"'
        for token in dict.fromkeys(tokens)
    )

    sql = """
        SELECT id FROM documents
        WHERE documents MATCH ?
    """

    params = [expression]

    if source:
        sql += " AND source = ?"
        params.append(source)

    sql += " ORDER BY bm25(documents), id LIMIT 100"

    return [
        row[0]
        for row in db.execute(sql, params)
    ]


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


results = []
routing = Counter()

for q in questions:
    qid = q["id"]
    original = q["question"]

    source, stripped = identify_scope(original)
    tokens = intent(stripped)

    routing[source or "UNRESOLVED"] += 1

    raw = search(
        re.findall(r"\w+", normalize(original))
    )

    normalized = search(tokens)
    scoped = search(tokens, source)

    filtered = [
        cid for cid in scoped
        if not repetitive_header(corpus[cid])
    ]

    # Preserve baseline candidates for comparison.
    combined = unique(baseline[qid] + filtered[:20])

    methods = {
        "A_hybrid": baseline[qid],
        "B_raw_lexical": raw[:20],
        "C_normalized": normalized[:20],
        "D_scoped": scoped[:20],
        "E_header_filtered": filtered[:20],
        "F_combined_pool": combined,
    }

    positives = set(q["positive_ids"])

    for method, ids in methods.items():
        results.append({
            "id": qid,
            "question_type": q["question_type"],
            "method": method,
            "rank": rank(ids, positives),
            "scope": source,
            "tokens": tokens,
            "ids": ids,
        })


summary = {}

for group in ("all", "general", "catalogue"):
    print("\nGROUP:", group)
    summary[group] = {}

    for method in methods:
        rows = [
            r for r in results
            if r["method"] == method
            and (
                group == "all"
                or r["question_type"] == group
            )
        ]

        n = len(rows)

        metrics = {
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
            "coverage": sum(
                r["rank"] is not None
                for r in rows
            ) / n,
        }

        summary[group][method] = metrics

        print(
            f"{method:20s} "
            f"H@1={metrics['hit_at_1']:.2%} "
            f"H@5={metrics['hit_at_5']:.2%} "
            f"H@20={metrics['hit_at_20']:.2%} "
            f"Coverage={metrics['coverage']:.2%}"
        )


print("\n=== ROUTING ===")
print(dict(routing))

print("\n=== BASELINE FAILURES ===")

failed = {
    r["id"] for r in results
    if r["method"] == "A_hybrid"
    and r["rank"] is None
}

for qid in sorted(failed):
    rows = [r for r in results if r["id"] == qid]

    print("\n", qid)
    print("Scope:", rows[0]["scope"])
    print("Intent:", rows[0]["tokens"])

    for r in rows:
        print(r["method"], r["rank"])


stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%dT%H%M%S%fZ"
)

output = ROOT / f"rt08-f65-query-{stamp}"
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

db.close()

print("\nEvidence:", output)
print("=== COMPLETE ===")
