"""Verify current isolated index records and map frozen claims to extracted/indexed evidence."""
import argparse
from collections import Counter
import os
from pathlib import Path
import re
from time import perf_counter
from types import SimpleNamespace
import unicodedata

import pymupdf

from run_p6s4_qualification import BASE, FLAGS, processing, qualification_ports, read, sha, write


def normalize(value):
    chars = unicodedata.normalize("NFKD", value).encode("ascii", errors="ignore").decode()
    return " ".join(re.findall(r"\w+", chars.casefold()))


def main():
    from maintidoc.ingestion import IngestionError

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=BASE)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify-ocr-anchors", action="store_true",
                        help="Match a raster-only page against verified OCR elements and indexed text")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    directory = args.directory.resolve()
    os.environ.update(FLAGS)
    indexed = read(directory / "corpus-index.json")
    path = directory / "manifest-validated.json"
    manifest_hash = sha(path.read_bytes())
    manifest = read(path)
    if (manifest_hash != (directory / "manifest-validated.sha256").read_text().strip()
            or manifest["parent_sha256"] != sha((directory / "manifest.json").read_bytes())
            or indexed["manifest_sha256"] != manifest["parent_sha256"]):
        raise ValueError("QUALIFICATION_MANIFEST_MISMATCH")
    identity = SimpleNamespace(subject="qualification-auditor", groups=frozenset({indexed["authorization_group"]}))
    started = perf_counter()
    records = {}
    reports = {}
    inventory = {}
    with qualification_ports():
        adapter = processing(manifest, indexed, identity, directory)
        for document in adapter.documents():
            digest = document["sha256"]
            job = adapter.state(document)
            service = adapter.service(document)
            row, _ = service._active(identity.subject, job["index_id"])
            _, report = service._source(identity.subject, job["generation_id"])
            service._verify(identity.subject, job["index_id"], row["manifest"], report, verify_objects=True)
            reports[digest] = report["elements"]
            records[digest] = {kind: [p.payload for p in service.read(identity.subject, job["index_id"], kind)]
                               for kind in ("text", "visual")}
            inventory[digest] = {
                "elements": len(reports[digest]), "types": Counter(e["element_type"] for e in reports[digest]),
                "indexed": {kind: len(items) for kind, items in records[digest].items()}, "integrity": "PASS"}
            print(document["original_filename"], inventory[digest]["indexed"], flush=True)
        other = SimpleNamespace(subject="qualification-outside-group", groups=frozenset({"qualification_other"}))
        forbidden = processing(manifest, indexed, other, directory)
        document = forbidden.documents()[0]
        service = forbidden.service(document)
        job = forbidden.state(document)
        denied = []
        for operation, read_foreign in (
                ("read_index", lambda: service.read(other.subject, job["index_id"], "text")),
                ("read_original", lambda: service.ingestion.source(other.subject, job["generation_id"]))):
            try:
                read_foreign()
            except IngestionError as exc:
                if exc.code != "ACCESS_DENIED":
                    raise
                denied.append(operation)
            else:
                raise ValueError(f"CROSS_GROUP_READ_NOT_DENIED:{operation}")
    proof = {}
    for case in manifest["cases"]:
        verified = []
        for ev in case["evidence"]:
            digest = manifest["documents"][ev["document"]]["sha256"]
            page = ev["page"]
            elements = [e for e in reports[digest] if e["page"] == page]
            text = [e for e in records[digest]["text"] if e["page"] == page]
            visual = [e for e in records[digest]["visual"] if e["page"] == page]
            gold = normalize(ev.get("quote", ""))
            anchor_type = ev['kind']
            with pymupdf.open(directory / "sources" / digest / "source.pdf") as pdf:
                if len(pdf) != manifest["documents"][ev["document"]]["pages"] or not 1 <= page <= len(pdf):
                    raise ValueError(f"Bad physical page for {case['id']}")
                original = pdf[page - 1]
                native = normalize(original.get_text())
                if ev["kind"] == "text" and (not gold or gold not in native):
                    raster = args.verify_ocr_anchors and not native and bool(original.get_images())
                    ocr = any(item['element_type']=='ocr_text' and gold in normalize(item.get('text',''))
                              for item in elements) if gold and raster else False
                    if not ocr or not any(gold in normalize(item.get('text','')) for item in text):
                        raise ValueError(f"Unverified text anchor for {case['id']}")
                    anchor_type = 'ocr'
                if ev["kind"] == "visual" and not (original.get_images() or original.get_drawings()):
                    raise ValueError(f"No visual asset for {case['id']}")
            verified.append({
                "truth": ev,
                "anchor_type": anchor_type,
                "source_sha256": digest,
                "page_elements": dict(Counter(e["element_type"] for e in elements)),
                "extraction_matches": [e["element_id"] for e in elements if gold and gold in normalize(e.get("text") or "")],
                "index_matches": [e["element_id"] for e in text if gold and gold in normalize(e.get("text") or "")],
                "visual_page_elements": [e["element_id"] for e in visual],
                "indexed_text_on_page": [{"id": e["element_id"], "text": e["text"]} for e in text],
            })
        proof[case["id"]] = verified
    write(args.output, dict(elapsed_seconds=perf_counter() - started, manifest_sha256=manifest_hash,
                            index_manifest_sha256=sha((directory / "corpus-index.json").read_bytes()),
                            inventory=inventory, evidence=proof,
                            cross_group_refusals=dict(source_sha256=document["sha256"], operations=denied)))


if __name__ == "__main__":
    main()
