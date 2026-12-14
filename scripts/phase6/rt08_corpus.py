"""RT08-F6.4b. Local, read-only S2 source audit and isolated text retrieval snapshot.

No production corpus or database is accessed. The export is for the owner only.
Block offsets use S2's collapsed whitespace convention. Never put qrels in the index.
"""
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
S2 = ROOT / "data/phase6/s2/dataset-v2"
S4 = ROOT / "data/phase6/s4"
ATOMS = S4 / "i03-s3-rt08-f5-c23-b24-materialized-20261212T221406741987Z/materialized-candidates.json"
CONTEXT = S4 / "rt08-f5-c4-abc-preparation-20261212T230558168393Z/dataset-C.json"
MAINT = ROOT / "data/benchmarks/maintenance"
SAN = "caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def checked(path, expected):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == expected, f"Digest mismatch: {path.name}")
    return raw


def inventory(sources):
    catalog = json.loads((MAINT / "catalogue.json").read_bytes())["documents"]
    selected = {s["sha256"] for s in sources.values()} | {SAN}
    result = {}
    for doc in catalog:
        key = doc["sha256"]
        if key not in selected:
            continue
        state_path = ROOT / "data/presentation/live" / key / "state.json"
        state = json.loads(state_path.read_bytes())
        generation = doc["processing"]["generation_id"]
        check(key not in result and state["status"] == "INDEXED"
              and state["authorized_groups"] == doc["authorized_groups"] == ["local_owner_demo"]
              and state["index_id"] == doc["processing"]["index_id"]
              and state["index_counts"] == doc["processing"]["index_counts"]
              and state["ingestion_manifest"]["source_sha256"] == state["source_sha256"] == key
              and state["ingestion_manifest"]["generation_id"] == state["generation_id"] == generation,
              "Inconsistent local generation or owner scope")
        relative = Path(doc["path"])
        check((ROOT / relative).resolve().is_relative_to(MAINT.resolve()), "Invalid catalogue path")
        checked(ROOT / relative, key)
        result[key] = dict(label=doc["label"], path=relative.as_posix(), generation_id=generation,
                           index_id=state["index_id"], recorded_counts=state["index_counts"],
                           state_sha256=sha256(state_path.read_bytes()).hexdigest())
    check(SAN in result, "Missing SAN source")
    return result


def blocks(pdfs, sources, metrics):
    rows = {}
    for source, pdf in pdfs.items():
        key = sources[source]["sha256"]
        generation = f"native-blocks-v1:{pymupdf.__version__}:{key}"
        images, tables = {}, {}
        for page in pdf:
            number = page.number + 1
            images[number] = len(page.get_image_info())
            tables[number] = len(page.find_tables().tables)
            for *_, raw, block, kind in page.get_text("blocks"):
                text = " ".join(raw.split())
                if kind or not text:
                    continue
                locator = (source, number, block)
                check(locator not in rows, "Duplicate PDF block")
                rows[locator] = dict(id=f"{source}:{number}:{block}", source=source, source_sha256=key,
                                     page=number, block=block, text=text, context=text, kind="general",
                                     parent_id=None, generation_id=generation, text_sha256=digest(text))
        metrics[source] = dict(source_sha256=key, pages=len(pdf), generation_id=generation,
                               image_occurrences=sum(images.values()), native_table_candidates=sum(tables.values()),
                               images_by_page={p:n for p,n in images.items() if n},
                               table_candidates_by_page={p:n for p,n in tables.items() if n})
    return rows


def spans(page_rows, text):
    """Find unique contiguous evidence, allowing only whitespace and discretionary hyphens."""
    joined = " ".join(row["text"] for row in page_rows)
    needle = " ".join(text.split())
    matches = list(re.finditer(re.escape(needle), joined))
    if not matches:
        # Retain the actual raw positions even across PDF line-break hyphenation.
        clean, positions = [], []
        for m in re.finditer(r"\u00ad |.", joined):
            if m.group() != "\u00ad ":
                clean.append(m.group())
                positions.append(m.start())
        found = list(re.finditer(re.escape(needle), "".join(clean)))
        if len(found) != 1:
            return []
        start, stop = positions[found[0].start()], positions[found[0].end() - 1] + 1
    elif len(matches) == 1:
        start, stop = matches[0].span()
    else:
        return []
    offset, parts = 0, []
    for row in page_rows:
        end = offset + len(row["text"])
        if offset < stop and start < end:
            parts.append((row["id"], max(start - offset, 0), min(stop, end) - offset))
        offset = end + 1
    return parts


def children(parents, sources, states, entries, summary):
    raw = json.loads(checked(ATOMS, "93af449ec0f0c2c8d010ebf428596d00207c6a048dc5b1a235ffbaca632ae12a"))
    contexts = json.loads(checked(CONTEXT, "045a8e4d5e868874b37372bd11dfce7aa46f075c297f5430a0cc99b09992859c"))
    by_hash = {meta["sha256"]: key for key, meta in sources.items()}
    pages = defaultdict(list)
    for (source, page, _), parent in parents.items():
        pages[source, page].append(parent)
    rows, covered, counts, skipped = [], set(), Counter(), []
    for atom, ctx in zip(raw, contexts, strict=True):
        record = ctx["source_record"]
        key = record["source_sha256"]
        check(record == atom["experimental_record"] and key == atom["document_sha256"] == ctx["document_sha256"]
              and record["generation_id"] == states[key]["generation_id"]
              and record["authorized_groups"] == ["local_owner_demo"], "Atomic provenance mismatch")
        counts[key] += 1
        if key not in by_hash:
            check(key == SAN, "Unexpected atomic source")
            continue
        source, page = by_hash[key], record["page"]
        reference = atom["parsed_record_corrected"]["reference"]
        check(reference in record["text"].split(), "Unexpected atomic reference")
        parts = spans(pages[source, page], record["text"])
        if not parts:
            skipped.append(ctx["candidate_id"])
            continue
        rows.append(dict(id=ctx["candidate_id"], source=source, source_sha256=key, page=page,
                         text=record["text"], context=ctx["embedding_text"], reference=reference,
                         kind="atomic", parent_id=parts[0][0], spans=parts, source_record=record,
                         generation_id=record["generation_id"], text_sha256=digest(record["text"])))
        covered.add((*parts[0], reference))
    for entry in entries:
        parent = parents[entry.source, entry.page, entry.block]
        span = (parent["id"], entry.start, entry.end)
        check(parent["text"][entry.start:entry.end] == entry.text, "Catalogue span drift")
        if (*span, entry.key) in covered:
            continue
        rows.append(dict(id=f'{parent["id"]}:{entry.start}:{entry.end}', source=entry.source,
                         source_sha256=parent["source_sha256"], page=entry.page, reference=entry.key,
                         kind="catalogue", parent_id=parent["id"], spans=[span], text=entry.text,
                         context=f"Section : {entry.group}\n{entry.text}", generation_id=parent["generation_id"],
                         text_sha256=digest(entry.text)))
    summary.update(atomic_inventory=counts, excluded_non_s2=counts[SAN],
                   unresolved_atomic_ids=skipped, multi_block_atomic=sum(len(r["spans"]) > 1 for r in rows))
    return rows


def resolve(label, parents, child_spans):
    parent = parents.get((label["source"], label["page"], label["block"]))
    if not parent or label["source_sha256"] != parent["source_sha256"]:
        return []
    start, end = label.get("start", 0), label.get("end", len(parent["text"]))
    if not (0 <= start < end <= len(parent["text"])) or digest(parent["text"][start:end]) != label["text_sha256"]:
        return []
    return [parent["id"], *child_spans.get((parent["id"], start, end), [])]


def map_questions(manifest, parents, children, summary):
    child_spans = defaultdict(list)
    for row in children:
        child_spans[tuple(row["spans"][0])].append(row["id"])
    questions = {}
    coverage = {}
    for split, info in manifest["partitions"].items():
        lines = checked(S2 / info["file"], info["sha256"]).decode("utf-8").splitlines()
        check(len(lines) == info["triplets"], "Incomplete dataset")
        negative_count = 0
        for line in lines:
            row = json.loads(line)
            positive = row["positive"]
            source = positive["source"]
            check(row["split"] == split == manifest["split_by_source"][source]
                  and row["family"] == manifest["group_by_source"][source]
                  and row["hard_negative"]["source"] == source, "Split or family inconsistency")
            negative_count += bool(resolve(row["hard_negative"], parents, child_spans))
            key = split, row["question"]
            if key in questions:
                check(all(questions[key][k] == row[k] for k in ("positive", "answer_anchor", "expected_answer")),
                      "Conflicting duplicate question labels")
                questions[key]["triplet_ids"].append(row["id"])
                continue
            ids = resolve(positive, parents, child_spans)
            questions[key] = dict(**{k: row[k] for k in ("id", "question", "split", "family", "question_language",
                                                        "expected_answer", "answer_anchor", "positive", "review")},
                                  triplet_ids=[row["id"]], positive_ids=ids, source=source,
                                  question_type="catalogue" if "catalogue_key" in positive else "general",
                                  source_sha256=positive["source_sha256"], page=positive["page"])
        group = [r for (s, _), r in questions.items() if s == split]
        check(len(group) == manifest["unique_questions_by_partition"][split], "Question count mismatch")
        coverage[split] = dict(questions=len(group), mapped=sum(bool(r["positive_ids"]) for r in group),
                               with_child=sum(len(r["positive_ids"]) > 1 for r in group),
                               hard_negatives_verified=negative_count, triplets=len(lines))
    summary.update(coverage=coverage, unmapped=[r["id"] for r in questions.values() if not r["positive_ids"]],
                   ambiguous_children=[r["id"] for r in questions.values() if len(r["positive_ids"]) > 2])
    return list(questions.values())


def main():
    sys.path.insert(0, str(ROOT / "src"))
    from s2_catalogue import gather_entries

    manifest = json.loads(checked(S2 / "manifest.json", "bb87016fbd3e1905dd3e0a1bb7ef208e411f0b21ccda2a5ab9eaf0cbfa947bff"))
    sources = manifest["sources"]
    states = inventory(sources)
    summary = dict(scope="Local S2 three-edition evaluation only. No production index read or written.",
                   annotation_review=manifest["status"], recorded_indexes=states, native_inventory={},
                   pymupdf=pymupdf.__version__, script_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    with ExitStack() as stack:
        pdfs = {}
        for source, meta in sources.items():
            raw = checked(ROOT / meta["path"], meta["sha256"])
            pdfs[source] = stack.enter_context(pymupdf.open(stream=raw, filetype="pdf"))
            check(len(pdfs[source]) == meta["pages"], "Unexpected PDF page count")
        parents = blocks(pdfs, sources, summary["native_inventory"])
        atoms = children(parents, sources, states, gather_entries(pdfs), summary)
    rows = list(parents.values()) + atoms
    check(len({row["id"] for row in rows}) == len(rows), "Duplicate corpus id")
    for source, metrics in summary["native_inventory"].items():
        metrics["chunks"] = Counter(r["kind"] for r in rows if r["source"] == source)
    questions = map_questions(manifest, parents, atoms, summary)
    summary["chunks"] = Counter(r["kind"] for r in rows)
    summary["questions"] = len(questions)
    output = S4 / datetime.now(timezone.utc).strftime("rt08-f64b-%Y%m%dT%H%M%S%fZ")
    output.mkdir()
    for name, data in (("corpus", rows), ("questions", questions)):
        raw = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in data).encode("utf-8")
        summary[name + "_sha256"] = sha256(raw).hexdigest()
        (output / f"{name}.jsonl").write_bytes(raw)
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(output)
    print(summary["chunks"], summary["coverage"], summary["unmapped"], summary["ambiguous_children"])


if __name__ == "__main__":
    main()
