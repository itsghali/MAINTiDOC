"""Recheck the P6-S2 triplets against the three local PDFs and the partition manifest."""

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import unicodedata

import pymupdf

from run_s2_lexical_pilot import ROOT, load_pages
from run_s2_passage_pilot import load_passages
from run_s2_reranker_pilot import read_baseline
from s2_catalogue import catalogue_question, compatible_negative, gather_entries, text_blocks
from verify_s1 import find_near_duplicates, require, token_windows, valid_partitions


SEED_DATASET = ROOT / "data/phase6/s2/dataset-v1"
DEFAULT_DATASET = ROOT / "data/phase6/s2/dataset-v2"


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def tokens(text):
    return tuple(re.findall(r"[^\W_]+", normalize(text)))


def lexical_overlap(blocks, partitions):
    windows = {split: {window for words in data for window in token_windows(words, 16)} for split, data in blocks.items()}
    return {f"{left}/{right}": {
        "shared_16_token_windows": len(windows[left] & windows[right]),
        "near_duplicate_block_pairs": len(find_near_duplicates(
            {w: pages for w, pages in blocks[left].items() if len(w) >= 16},
            {w: pages for w, pages in blocks[right].items() if len(w) >= 16})),
    } for left, right in combinations(partitions, 2)}


def verify(directory):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    sources, _ = load_pages()
    require(manifest["sources"] == sources, "Source inventory mismatch")
    assignments, groups = manifest["split_by_source"], manifest["group_by_source"]
    partitions = manifest["partitions"]
    require(set(assignments) == set(groups) == set(sources) and valid_partitions(assignments, groups),
            "Invalid family assignments")
    require(set(partitions) == set(assignments.values()), "Partition manifest mismatch")

    pilot, _, _ = load_passages()
    page_pilot = read_baseline()
    seen_questions = {tokens(row["question"]) for row in pilot["triplets"]}
    seen_questions.update(tokens(row["inputs"]["question"]) for row in page_pilot["dataset"])
    excluded = {key: set(pages) for key, pages in manifest["excluded_labeled_pages"].items()}
    for row in pilot["triplets"]:
        for ref in (row["positive"], row["hard_negative"]):
            require(ref["page"] in excluded[ref["source"]], "Missing annotation pilot exclusion")
    for row in page_pilot["dataset"]:
        for target in row["outputs"]["relevance"]:
            source = target.split("@", 1)[0]
            require(int(target.rsplit(":p", 1)[1]) in excluded[source], "Missing page pilot exclusion")

    seen_ids, counts, blocks = set(), {}, defaultdict(dict)
    catalogue_queries, catalogue_pairs, review_counts = {}, set(), Counter()
    unique_by_split = {}
    with ExitStack() as stack:
        pdfs = {source: stack.enter_context(pymupdf.open(ROOT / entry["path"])) for source, entry in sources.items()}
        catalogue = {(entry.source, entry.key): entry for entry in gather_entries(pdfs)} if manifest.get("catalogue") else {}

        def resolve(ref, split):
            source, page = ref["source"], ref["page"]
            require(assignments.get(source) == split and ref["source_sha256"] == sources[source]["sha256"],
                    "Passage source or partition mismatch")
            require(1 <= page <= len(pdfs[source]) and page not in excluded[source], "Invalid or excluded passage page")
            text = text_blocks(pdfs[source], page).get(ref["block"], "")
            if "start" in ref:
                require(0 <= ref["start"] < ref["end"] <= len(text), "Invalid catalogue row offsets")
                text = text[ref["start"]:ref["end"]]
            require(text and sha256(text.encode("utf-8")).hexdigest() == ref["text_sha256"], "Passage checksum mismatch")
            blocks[split].setdefault(tokens(text), set()).add(page)
            return normalize(text)

        for split, entry in partitions.items():
            require(entry["file"] == f"{split}.jsonl", "Unexpected partition filename")
            raw = (directory / entry["file"]).read_bytes()
            require(sha256(raw).hexdigest() == entry["sha256"], "Partition checksum mismatch")
            rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
            languages = Counter(row["question_language"] for row in rows)
            require(len(rows) == entry["triplets"] and dict(languages) == entry["question_languages"], "Partition counts mismatch")
            for row in rows:
                positive, negative = row["positive"], row["hard_negative"]
                cid, question = row["id"], tokens(row["question"])
                require(cid not in seen_ids and question, "Duplicate ID or empty question")
                seen_ids.add(cid)
                require(row["split"] == split and groups[positive["source"]] == groups[negative["source"]] == row["family"],
                        f"{cid}: family mismatch")
                require(positive["grade"] == 2 and negative["grade"] == 0
                        and bool(row["expected_answer"].strip()) and bool(row["negative_judgment"].strip()), f"{cid}: bad judgment")
                if row["review"] == "CATALOGUE_VERIFIED":
                    pos_entry = catalogue[positive["source"], positive["catalogue_key"]]
                    neg_entry = catalogue[negative["source"], negative["catalogue_key"]]
                    require(pos_entry.reference(positive["source_sha256"], 2) == positive
                            and neg_entry.reference(negative["source_sha256"], 0) == negative
                            and compatible_negative(pos_entry, neg_entry), f"{cid}: invalid catalogue pair")
                    query_id = (split, pos_entry.source, pos_entry.key)
                    pair = query_id, neg_entry.key
                    require(question not in seen_questions and catalogue_queries.setdefault(question, query_id) == query_id
                            and pair not in catalogue_pairs and row["question"] == catalogue_question(pos_entry)
                            and row["expected_answer"] == pos_entry.description
                            and row["question_language"] == pos_entry.language, f"{cid}: invalid catalogue label or duplicate pair")
                    catalogue_pairs.add(pair)
                else:
                    require(row["review"] == "SOURCE_REVIEWED" and question not in seen_questions
                            and question not in catalogue_queries, f"{cid}: repeated or unreviewed question")
                    seen_questions.add(question)
                review_counts[row["review"]] += 1
                pos_text, neg_text = resolve(positive, split), resolve(negative, split)
                anchor = normalize(row["answer_anchor"])
                require(anchor and anchor in pos_text and anchor not in neg_text, f"{cid}: invalid answer anchor")
            counts[split] = len(rows)
            unique_by_split[split] = len({tokens(row["question"]) for row in rows})

    overlap = lexical_overlap(blocks, partitions)
    require(overlap == manifest["lexical_overlap_between_partitions"]
            and not any(value for pair in overlap.values() for value in pair.values()), "Cross-partition lexical overlap")

    total = sum(counts.values())
    minimum = manifest["target_triplets"]["min"]
    require(total == manifest.get("verified_triplets", manifest["source_reviewed_triplets"])
            and review_counts["SOURCE_REVIEWED"] == manifest["source_reviewed_triplets"]
            and max(0, minimum - total) == manifest["remaining_to_minimum"],
            "Dataset total or shortfall mismatch")
    if catalogue:
        require(dict(review_counts) == manifest["review_breakdown"] and unique_by_split == manifest["unique_questions_by_partition"],
                "Catalogue review or question totals mismatch")
    return {"partition_counts": counts, "unique_questions": unique_by_split, "verified_triplets": total,
            "review_breakdown": dict(review_counts), "remaining_to_minimum": max(0, minimum - total),
            "lexical_overlap": overlap, "within_target_volume": minimum <= total <= manifest["target_triplets"]["max"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    print(json.dumps(verify(parser.parse_args().dataset), indent=2))
