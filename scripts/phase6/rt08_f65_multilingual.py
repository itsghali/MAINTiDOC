"""Experimental bilingual lexical retrieval evaluation."""

import json
import re
import sqlite3
import unicodedata

from pathlib import Path
from collections import defaultdict
from datetime import datetime, timezone

ROOT = Path("data/phase6/s4")

MAPPING = ROOT / "rt08-f64b-20261213T000214846778Z"
QUERY = ROOT / "rt08-f65-query-20261213T012033442060Z"
COMBINED = ROOT / "rt08-f65-combined-20261213T012110119298Z"


def load(path):
    return [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(
        c for c in text
        if not unicodedata.combining(c)
    )


corpus = {
    r["id"]: r
    for r in load(MAPPING / "corpus.jsonl")
}

questions = load(MAPPING / "questions.jsonl")

previous = defaultdict(dict)

for directory in (QUERY, COMBINED):
    for row in load(directory / "rankings.jsonl"):
        previous[row["id"]][row["method"]] = row


# Experimental general-purpose maintenance vocabulary.
# No expected answers, part codes or relevance labels.

pairs = [
    ("joint torique", "o ring"),
    ("joint", "gasket seal"),
    ("connecteur", "connector"),
    ("cartouche", "cartridge"),
    ("cone collecteur", "collecting cone"),
    ("qualite", "quality"),
    ("management", "management"),
    ("garantie", "warranty"),
    ("norme", "standard"),
    ("immunite", "immunity"),
    ("radioelectrique", "radio electromagnetic"),
    ("detecteur", "detector"),
    ("capteur", "sensor"),
    ("emetteur", "transmitter"),
    ("recepteur", "receiver"),
    ("boitier", "housing enclosure"),
    ("alimentation", "power supply"),
    ("tension", "voltage"),
    ("courant", "current"),
    ("puits de courant", "current sink"),
    ("source de courant", "current source"),
    ("longue portee", "long range"),
    ("courte portee", "short range"),
    ("installation", "installation mounting"),
    ("emplacement", "location placement"),
    ("entretien", "maintenance servicing"),
    ("nettoyage", "cleaning"),
    ("remplacement", "replacement"),
    ("panne", "fault failure"),
    ("erreur", "error fault"),
    ("etancheite", "sealing"),
    ("soupape", "valve"),
    ("vis", "screw"),
    ("lentille", "lens"),
    ("masque", "facepiece mask"),
    ("filtre", "filter"),
    ("pression", "pressure"),
    ("temperature", "temperature"),
    ("humidite", "humidity"),
    ("etalonnage", "calibration"),
    ("certification", "certification approval"),
    ("avertissement", "warning"),
    ("securite", "safety"),
    ("inspection", "inspection"),
    ("diagnostic", "diagnostics"),
    ("memoire", "memory"),
    ("lecture", "read"),
    ("ecriture", "write"),
    ("piece", "part component"),
    ("systeme", "system"),
    ("couvercle", "cover"),
    ("protection", "protection"),
    ("assemblage", "assembly"),
    ("demontage", "disassembly"),
]


def expand(tokens, language):
    original = " ".join(tokens)
    additions = []

    for french, english in pairs:
        if language == "fr":
            source, target = french, english
        elif language == "en":
            source, target = english, french
        else:
            continue

        pattern = (
            r"(?<!\w)"
            + re.escape(source)
            + r"(?!\w)"
        )

        if re.search(pattern, original):
            additions.extend(target.split())

    return list(dict.fromkeys(tokens + additions))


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


def search(tokens, source):
    tokens = [
        t for t in dict.fromkeys(tokens)
        if re.fullmatch(r"\w+", t)
    ]

    if not tokens:
        return []

    expression = " OR ".join(
        '"' + token + '"'
        for token in tokens
    )

    sql = """
        SELECT id FROM documents
        WHERE documents MATCH ?
    """

    params = [expression]

    if source:
        sql += " AND source = ?"
        params.append(source)

    sql += " ORDER BY bm25(documents), id LIMIT 20"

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

for q in questions:
    qid = q["id"]
    old = previous[qid]

    scoped = old["D_scoped"]

    tokens = scoped["tokens"]
    source = scoped["scope"]

    language = q["question_language"]

    expanded = expand(tokens, language)

    bilingual = search(expanded, source)

    methods = {
        "A_hybrid": old["baseline"]["ids"],
        "B_normalized": scoped["ids"],
        "C_bilingual": bilingual,
        "D_combined": unique(
            old["combined"]["ids"] + bilingual
        ),
    }

    positives = set(q["positive_ids"])

    evidence_language = q["positive"].get("language")

    for method, ids in methods.items():
        results.append({
            "id": qid,
            "method": method,
            "question_type": q["question_type"],
            "question_language": language,
            "evidence_language": evidence_language,
            "cross_language": (
                language != evidence_language
            ),
            "rank": rank(ids, positives),
            "candidate_count": len(ids),
            "tokens": tokens,
            "expanded_tokens": expanded,
            "ids": ids,
        })


groups = {
    "all": lambda r: True,
    "general": lambda r: r["question_type"] == "general",
    "catalogue": lambda r: r["question_type"] == "catalogue",
    "cross_language": lambda r: r["cross_language"],
    "fr_to_en": lambda r: (
        r["question_language"] == "fr"
        and r["evidence_language"] == "en"
    ),
}

summary = {}

for group, predicate in groups.items():
    print("\nGROUP:", group)
    summary[group] = {}

    for method in methods:
        rows = [
            r for r in results
            if r["method"] == method
            and predicate(r)
        ]

        n = len(rows)

        if not n:
            continue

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
            "mean_candidates": sum(
                r["candidate_count"]
                for r in rows
            ) / n,
        }

        summary[group][method] = metrics

        print(
            f"{method:16s} "
            f"n={n:3d} "
            f"H@1={metrics['hit_at_1']:.2%} "
            f"H@5={metrics['hit_at_5']:.2%} "
            f"H@20={metrics['hit_at_20']:.2%} "
            f"Coverage={metrics['coverage']:.2%} "
            f"Candidates={metrics['mean_candidates']:.1f}"
        )


print("\n=== ORIGINAL SIX FAILURES ===")

failed = {
    r["id"]
    for r in results
    if r["method"] == "A_hybrid"
    and r["rank"] is None
}

for qid in sorted(failed):
    rows = [
        r for r in results
        if r["id"] == qid
    ]

    print("\n", qid)
    print("Original:", rows[0]["tokens"])
    print("Expanded:", rows[0]["expanded_tokens"])

    for row in rows:
        print(row["method"], row["rank"])


print("\n=== REMAINING FAILURES ===")

for row in results:
    if (
        row["method"] == "D_combined"
        and row["rank"] is None
    ):
        print(row["id"])


stamp = datetime.now(timezone.utc).strftime(
    "%Y%m%dT%H%M%S%fZ"
)

output = ROOT / f"rt08-f65-multilingual-{stamp}"
output.mkdir(exist_ok=False)

(output / "summary.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

(output / "vocabulary.json").write_text(
    json.dumps(pairs, indent=2),
    encoding="utf-8"
)

with (output / "rankings.jsonl").open(
    "w", encoding="utf-8"
) as handle:
    for row in results:
        handle.write(json.dumps(row) + "\n")

db.close()

print("\nEvidence:", output)
print("=== MULTILINGUAL TEST COMPLETE ===")
