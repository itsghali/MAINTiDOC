"""Build the 800-triplet P6-S2 dataset from the reviewed seed and the fixed manuals."""

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path

import pymupdf

from run_s2_lexical_pilot import ROOT
from s2_catalogue import catalogue_question, compatible_negative, gather_entries, similarity, text_blocks
from verify_s2_dataset import DEFAULT_DATASET, SEED_DATASET, lexical_overlap, tokens, verify
from verify_s1 import require


TARGETS = {"train": 200, "validation": 350, "test": 250}
MAX_NEGATIVES = 8
OMIT = {"125481", "02104-N-4061", "S3KRMK", "S3KNS2"}  # Unclear description or a fact already used in a pilot/seed.


def choose_pairs(entries, count):
    # Cover each eligible question before adding a second negative to any question.
    choices = []
    for entry in entries:
        compatible = [other for other in entries if compatible_negative(entry, other)]
        compatible.sort(key=lambda other: (similarity(entry, other), other.key), reverse=True)
        choices.append((entry, compatible[:MAX_NEGATIVES]))
    pairs = [(entry, negatives[rank]) for rank in range(MAX_NEGATIVES)
             for entry, negatives in choices if rank < len(negatives)]
    require(len(pairs) >= count, f"Only {len(pairs)} catalogue pairs available for a requested {count}")
    return pairs[:count]


def build(output):
    verify(SEED_DATASET)
    seed = (SEED_DATASET / "manifest.json").read_bytes()
    manifest = json.loads(seed)
    editions = manifest["sources"]
    batch = {split: [json.loads(line) for line in (SEED_DATASET / meta["file"]).read_bytes().splitlines()]
             for split, meta in manifest["partitions"].items()}

    passage_words = defaultdict(dict)
    with ExitStack() as stack:
        pdfs = {source: stack.enter_context(pymupdf.open(ROOT / meta["path"])) for source, meta in editions.items()}
        entries = gather_entries(pdfs)
        for source, split in manifest["split_by_source"].items():
            excluded = set(manifest["excluded_labeled_pages"][source])
            pool = [entry for entry in entries if entry.source == source and entry.page not in excluded and entry.key not in OMIT]
            digest = editions[source]["sha256"]
            for pos, neg in choose_pairs(pool, TARGETS[split] - len(batch[split])):
                batch[split].append(dict(
                    id=f"s2-{split}-{len(batch[split])+1:03}", split=split, family=manifest["group_by_source"][source],
                    question=catalogue_question(pos), question_language=pos.language, expected_answer=pos.description,
                    positive=pos.reference(digest, 2), hard_negative=neg.reference(digest, 0), answer_anchor=pos.key,
                    negative_judgment=f"Different reference in the {pos.group} list: {neg.key}.",
                    review="CATALOGUE_VERIFIED", reviewer="deterministic_catalogue_row_check",
                ))

        for split, rows in batch.items():
            for row in rows:
                for field in ("positive", "hard_negative"):
                    ref = row[field]
                    text = text_blocks(pdfs[ref["source"]], ref["page"])[ref["block"]]
                    if "start" in ref:
                        text = text[ref["start"]:ref["end"]]
                    passage_words[split].setdefault(tokens(text), set()).add(ref["page"])

    overlap = lexical_overlap(passage_words, batch)
    require(not any(value for pair in overlap.values() for value in pair.values()), "Lexical overlap across partitions")
    total = sum(len(rows) for rows in batch.values())
    unique = {split: len({tokens(row["question"]) for row in rows}) for split, rows in batch.items()}
    manifest.update(revision="v2", status="VOLUME_MET_PENDING_HUMAN_REVIEW", verified_triplets=total,
                    unique_questions_by_partition=unique, remaining_to_minimum=max(0, 800 - total),
                    review_breakdown=dict(Counter(row["review"] for rows in batch.values() for row in rows)),
                    lexical_overlap_between_partitions=overlap,
                    seed_manifest_sha256=sha256(seed).hexdigest(),
                    catalogue={"max_negatives_per_question": MAX_NEGATIVES, "omitted_keys": sorted(OMIT),
                               "candidate_filter": "Same ordering list, different reference and description, lexical or identifier similarity",
                               "question_counting": "Distinct questions use one positive and can have multiple verified negatives"})
    manifest["passage_locator"] += "; catalogue references also select a half-open character span within the collapsed block"
    manifest["limitations"] = [
        "One document family per partition",
        "Catalogue examples are verified against the table structure and share questions across distinct negatives",
        "The ordering tables dominate the larger dataset; use per-question and per-category reporting for later evaluation",
        "Lexical overlap checks do not establish absence of semantic, translated, or historical exposure",
        "P6-S2 remains open for the human review and final baseline",
    ]
    output.mkdir(exist_ok=False)
    for split, rows in batch.items():
        filename = f"{split}.jsonl"
        raw = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode("utf-8")
        (output / filename).write_bytes(raw)
        manifest["partitions"][split] = dict(file=filename, sha256=sha256(raw).hexdigest(), triplets=len(rows),
                                            question_languages=dict(Counter(row["question_language"] for row in rows)))
    (output / "manifest.json").write_bytes((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return verify(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_DATASET)
    print(json.dumps(build(parser.parse_args().output), indent=2))
