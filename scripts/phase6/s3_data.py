"""Load and audit source-bound data for the P6-S3 corrective experiment."""

from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path
from statistics import mean, median

import pymupdf

from maintidoc.retrieval_evaluation import ranking_metrics
from s2_catalogue import compatible_negative, honeywell_entries, text_blocks


ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "data/phase6/s2/dataset-v2"
OUTPUT = ROOT / "data/phase6/s3"
BASELINE = ROOT / "data/phase6/s2/dataset-v2-baseline-cuda-20261203T110848553134Z.json"
CLOSURE = ROOT / "data/phase6/s2/closure-approval.json"
SOURCES = {"train": "honeywell_rev_a", "validation": "searchline_fr", "test": "series_3000"}
METHODS = ("bm25", "dense", "rrf")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_verified(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f"Checksum changed: {path.name}")
    return json.loads(raw)


def frozen_inputs():
    opening = json.loads((OUTPUT / "opening-approval.json").read_bytes())
    closure = read_verified(CLOSURE, opening["previous_sprint_closure_sha256"])
    hashes = closure["evidence_sha256"]
    manifest_path = DATASET / "manifest.json"
    manifest = read_verified(manifest_path, hashes[manifest_path.relative_to(ROOT).as_posix()])
    archived = read_verified(BASELINE, hashes[BASELINE.relative_to(ROOT).as_posix()])
    require(archived["status"] == "COMPLETE" and archived["partition_files"] == manifest["partitions"]
            and archived["manifest_sha256"] == hashes[manifest_path.relative_to(ROOT).as_posix()],
            "Frozen baseline and manifest disagree")
    return manifest, archived


def source_path(manifest, split):
    source = SOURCES[split]
    entry = manifest["sources"][source]
    require(manifest["split_by_source"][source] == split, f"Unexpected source assignment for {split}")
    path = (ROOT / entry["path"]).resolve(strict=True)
    if split == "train":
        authorization = json.loads((OUTPUT / "training-authorization.json").read_bytes())
        opening = json.loads((OUTPUT / "opening-approval.json").read_bytes())
        authorized = authorization["authorized_source"]
        require(opening["adaptation_source_use_confirmed"] is True
                and authorization["status"] == "CONFIRMED" and authorization["sprint"] == "P6-S3"
                and authorization["authorized_use"] == "TRAINING" and authorized["source_id"] == source
                and authorized["path"] == entry["path"] and authorized["sha256"] == entry["sha256"],
                "Training source is outside the documented authorization")
    require(digest(path) == entry["sha256"], f"{split}: PDF checksum changed")
    return path


def load_split(manifest, split):
    entry = manifest["partitions"][split]
    raw = (DATASET / entry["file"]).read_bytes()
    require(sha256(raw).hexdigest() == entry["sha256"], f"{split}: partition checksum changed")
    rows, corpus, cases, pages = [], {}, {}, {}
    with pymupdf.open(source_path(manifest, split)) as pdf:
        for line in raw.splitlines():
            row = json.loads(line)
            require(row["split"] == split, f"Unexpected split for {row['id']}")
            case = cases.setdefault(row["question"], {"id": row["id"], "inputs": {
                "question": row["question"], "query_language": row["question_language"],
                "document_language": row["positive"]["language"]}, "outputs": {"relevance": {}},
                "metadata": {"split": split, "family": row["family"],
                             "category": "catalogue" if row["review"] == "CATALOGUE_VERIFIED" else "free_form"}})
            for field, uid_field in (("positive", "positive_id"), ("hard_negative", "negative_id")):
                ref = row[field]
                require(ref["source"] == SOURCES[split]
                        and ref["source_sha256"] == manifest["sources"][SOURCES[split]]["sha256"],
                        f"Unexpected passage source for {row['id']}")
                if ref["page"] not in pages:
                    pages[ref["page"]] = text_blocks(pdf, ref["page"])
                passage = pages[ref["page"]][ref["block"]]
                if "start" in ref:
                    passage = passage[ref["start"]:ref["end"]]
                require(sha256(passage.encode("utf-8")).hexdigest() == ref["text_sha256"],
                        f"Changed {field} passage for {row['id']}")
                uid = f"{ref['source']}@{ref['source_sha256']}:{ref['text_sha256']}"
                row[uid_field] = uid
                corpus[uid] = passage
                qrels = case["outputs"]["relevance"]
                require(qrels.setdefault(uid, ref["grade"]) == ref["grade"], f"Conflicting labels for {row['id']}")
            require(row["positive"]["grade"] > 0 and row["hard_negative"]["grade"] == 0,
                    f"Unexpected pair labels for {row['id']}")
            rows.append(row)
    require(len(rows) == entry["triplets"], f"{split}: unexpected pair count")
    return rows, list(cases.values()), corpus


def candidate_pools(cases, partition):
    require(cases == partition["questions"], "Archived questions or labels changed")
    rankings = partition["predictions"]
    return {case["id"]: sorted({uid for method in METHODS for uid in rankings[method][case["id"]]["ranking"]})
            for case in cases}


def candidate_recall(partition):
    cases = partition["questions"]
    pools = candidate_pools(cases, partition)
    predictions = partition["predictions"]
    recall = Counter()
    misses = []
    for case in cases:
        uid = case["id"]
        relevant = {key for key, grade in case["outputs"]["relevance"].items() if grade > 0}
        require(bool(relevant), f"Missing relevant judgments for {uid}")
        for method in METHODS:
            for k in (5, 10):
                recall[f"{method}@{k}"] += len(relevant.intersection(predictions[method][uid]["ranking"][:k])) / len(relevant)
        recall["union_of_top10"] += len(relevant.intersection(pools[uid])) / len(relevant)
        if not relevant.intersection(pools[uid]):
            misses.append(uid)
    return {"n": len(cases), "recall": {key: value / len(cases) for key, value in recall.items()},
            "no_relevant_in_union": misses}


def mrr_at_10(cases, predictions):
    values = [ranking_metrics(predictions[case["id"]]["ranking"][:10], case["outputs"]["relevance"])["mrr"]
              for case in cases]
    return mean(value for value in values if value is not None)


def audit():
    manifest, archived = frozen_inputs()
    rows, cases, corpus = load_split(manifest, "train")
    pairs = {(row["question"].casefold(), row["positive_id"], row["negative_id"]) for row in rows}
    explicit_anchors = [row for row in rows if row["review"] == "CATALOGUE_VERIFIED"]
    answer_in_negative = [row["id"] for row in explicit_anchors
                          if row["answer_anchor"].casefold() in corpus[row["negative_id"]].casefold()]
    case_ids = {case["inputs"]["question"]: case["id"] for case in cases}
    predictions = archived["partitions"]["train"]["predictions"]
    gaps = []
    for row in rows:
        scores = {uid: value for method in METHODS
                  for uid, value in predictions[f"{method}_reranked"][case_ids[row["question"]]]["scores"].items()}
        if row["positive_id"] in scores and row["negative_id"] in scores:
            gaps.append(scores[row["positive_id"]] - scores[row["negative_id"]])

    with pymupdf.open(source_path(manifest, "train")) as pdf:
        entries = honeywell_entries(pdf)
        blocks = sum(len(text_blocks(pdf, page)) for page in range(1, len(pdf) + 1))
    counts = Counter(item.key for item in entries)
    eligible = [item for item in entries if counts[item.key] == 1
                and item.key not in manifest["catalogue"]["omitted_keys"]
                and item.page not in manifest["excluded_labeled_pages"][SOURCES["train"]]]
    eligible_by_key = {entry.key: entry for entry in eligible}
    label_mismatches = []
    for row in explicit_anchors:
        positive = eligible_by_key[row["positive"]["catalogue_key"]]
        negative = eligible_by_key[row["hard_negative"]["catalogue_key"]]
        if not (compatible_negative(positive, negative) and positive.description == row["expected_answer"]
                and positive.text == corpus[row["positive_id"]] and negative.text == corpus[row["negative_id"]]):
            label_mismatches.append(row["id"])
    possible = sum(compatible_negative(positive, negative) for positive in eligible for negative in eligible)
    return {"status": "STATIC_AUDIT_COMPLETE", "candidate_recall": {
        split: candidate_recall(partition) for split, partition in archived["partitions"].items()},
        "training": {"pairs": len(rows), "exact_duplicates": len(rows) - len(pairs), "questions": len(cases),
                     "question_languages": dict(Counter(row["question_language"] for row in rows)),
                     "positive_pages": dict(Counter(row["positive"]["page"] for row in rows)),
                     "review_types": dict(Counter(row["review"] for row in rows)),
                     "catalogue_anchor_in_negative": answer_in_negative,
                     "catalogue_label_mismatches": label_mismatches,
                     "archived_score_gap": {"covered": len(gaps), "wrong_or_tied": sum(x <= 0 for x in gaps),
                                            "median_positive_minus_negative": median(gaps) if gaps else None}},
        "expansion": {"pdf_text_blocks_including_language_and_layout_repetitions": blocks,
                      "eligible_catalogue_entries": len(eligible), "compatible_catalogue_pairs": possible,
                      "compatible_pairs_beyond_frozen_catalogue_pairs": possible - len(explicit_anchors),
                      "new_free_form_pairs_validated": 0}}
