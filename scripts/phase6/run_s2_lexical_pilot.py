"""Run the local, page-level P6-S2 development baseline on the three selected manuals."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import time

import pymupdf

from maintidoc.retrieval_evaluation import evaluate
from verify_s1 import PILOT, PILOT_PATHS, ROOT, SERIES_3000, SERIES_3000_HASH, file_hash, require


CASES = (
    ("searchline_fr", 12, "Quelles fixations permettent d'ajuster l'alignement du Searchline Excel ?", "fixations réglables"),
    ("searchline_fr", 56, "Où est décrit le nettoyage périodique du détecteur Searchline Excel ?", "inspection et nettoyage"),
    ("honeywell_rev_a", 11, "Quels contrôles d'étanchéité à pression positive et négative sont décrits pour le respirateur ?", "positive pressure user seal check"),
    ("honeywell_rev_a", 16, "Où ranger le masque Honeywell après nettoyage pour le protéger des contaminants ?", "respirator storage bag"),
    ("series_3000", 22, "Quelles commandes magnétiques entourent l'afficheur LCD du Series 3000 MkII ?", "magnetic user interface switches"),
    ("series_3000", 28, "Quelle section du Series 3000 MkII traite de la durée de vie du détecteur ?", "detector operational life"),
)
LANGUAGES = {"searchline_fr": "fr", "honeywell_rev_a": "en", "series_3000": "en"}
QUERY_STOPWORDS = frozenset("a après au aux d dans de des du est et la le les l où pour que quel quelle quelles quels sont un une".split())


def fts_query(question):
    terms = dict.fromkeys(re.findall(r"[^\W_]+", question.casefold()))
    return " OR ".join(f'"{term}"' for term in terms if term not in QUERY_STOPWORDS)


def load_pages():
    manifest = json.loads(PILOT.read_text(encoding="utf-8"))
    sources = {
        key: (PILOT_PATHS[key], manifest["sources"][key]["sha256"], manifest["sources"][key]["pages"])
        for key in ("searchline_fr", "honeywell_rev_a")
    }
    sources["series_3000"] = (SERIES_3000, SERIES_3000_HASH, 43)

    records, reference_text = {}, {}
    for key, (path, digest, expected_pages) in sources.items():
        require(file_hash(path) == digest, f"{key}: unexpected PDF SHA-256")
        with pymupdf.open(path) as pdf:
            require(len(pdf) == expected_pages, f"{key}: unexpected page count")
            pages = [" ".join(page.get_text().split()) for page in pdf]
        rows = [(f"{key}@{digest[:12]}:p{n:03}", text) for n, text in enumerate(pages, 1) if text]
        reference_text.update(rows)
        records[key] = {"path": path.relative_to(ROOT).as_posix(), "sha256": digest,
                        "pages": expected_pages, "indexed_pages": len(rows)}
    return records, reference_text


def run_pilot():
    records, reference_text = load_pages()
    dataset, predictions = [], {}
    with closing(sqlite3.connect(":memory:")) as index:
        index.execute("CREATE VIRTUAL TABLE page_text USING fts5(id UNINDEXED, body, tokenize='unicode61 remove_diacritics 2')")
        index.executemany("INSERT INTO page_text VALUES (?, ?)", reference_text.items())

        for n, (key, page, question, marker) in enumerate(CASES, 1):
            case_id = f"P6-S2-DEV-{n:02}"
            relevant = f"{key}@{records[key]['sha256'][:12]}:p{page:03}"
            require(marker.casefold() in reference_text.get(relevant, "").casefold(),
                    f"{case_id}: relevance marker missing from reference page")
            query = fts_query(question)
            require(bool(query), f"{case_id}: no searchable terms")
            dataset.append({"id": case_id, "inputs": {"question": question, "query_language": "fr",
                                                      "document_language": LANGUAGES[key]},
                            "outputs": {"relevance": {relevant: 2}},
                            "metadata": {"family": key, "split": "development"}})
            start = time.perf_counter()
            hits = index.execute("SELECT id FROM page_text WHERE page_text MATCH ? ORDER BY bm25(page_text), id LIMIT 10", (query,))
            ranking = [row[0] for row in hits]
            predictions[case_id] = {"ranking": ranking, "latency_ms": (time.perf_counter() - start) * 1000}

    report = evaluate(dataset, predictions)
    report.pop("note")
    return {"scope": "development-only page-level lexical pilot; one judged target page per question",
            "method": "SQLite FTS5 BM25", "cutoff": 10, "sources": records,
            "dataset": dataset, "predictions": predictions, "evaluation": report}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_pilot()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps(result["evaluation"]["global_metrics"], indent=2))
