"""Publish the owner's local Honeywell review copy from verified S4 evidence."""
from datetime import datetime
import json
from pathlib import Path
import uuid
from zoneinfo import ZoneInfo

from presentation_data import ROOT, SOURCE, SOURCE_SHA, BUNDLE, EVIDENCE, counts, digest


def prepare():
    folder = ROOT / "data/phase1/s4/final02"
    destination = ROOT / BUNDLE
    if destination.exists() or destination.with_suffix(".sha256").exists():
        raise RuntimeError("Export exists; preserve it instead of overwriting.")
    record = json.loads((folder / "backup.json").read_text(encoding="utf-8"))
    archive = Path(record["directory"])
    raw_manifest = (archive / "manifest.json").read_bytes()
    if digest(raw_manifest) != record["manifest_sha256"]:
        raise RuntimeError("Backup manifest integrity failed.")
    backup = json.loads(raw_manifest)
    for relative, expected in backup["files"].items():
        target = (archive / relative).resolve()
        if not target.is_relative_to(archive.resolve()) or digest(target.read_bytes()) != expected:
            raise RuntimeError("Backup file integrity failed.")
    metadata = json.loads((archive / "metadata.json").read_text(encoding="utf-8"))
    index = json.loads((folder / "initial-index.json").read_text(encoding="utf-8"))
    snapshot_index = next(r for r in metadata["s2_index_runs"] if r["index_id"] == index["index_id"])
    if snapshot_index["manifest"] != index or snapshot_index["status"] != "ACTIVE":
        raise RuntimeError("Backup and index evidence differ.")
    document = next(d for d in metadata["s1_documents"] if d["document_id"] == index["document_id"])
    if document["source_sha256"] != SOURCE_SHA or digest((ROOT / SOURCE).read_bytes()) != SOURCE_SHA:
        raise RuntimeError("Only the authorized Honeywell source is supported.")
    elements = []
    fields = ("document_id", "version", "generation_id", "page", "element_id", "element_type",
              "equipment_type", "authorized_groups", "text", "bbox", "extraction_method",
              "asset_sha256", "source_sha256", "cells")
    for row in metadata["s1_elements"]:
        if row["generation_id"] != index["extraction_generation"]:
            continue
        original = row["metadata"]
        e = {key: original[key] for key in fields if key in original}
        kind = "text" if e["element_type"] in ("paragraph", "table", "ocr_text") else "visual"
        collection = "maintidoc_text_chunks" if kind == "text" else "maintidoc_visual_assets"
        canonical = json.dumps([collection, index["index_id"], e["element_id"]],
                               sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, canonical))
        e.update(kind=kind, point_id=point_id, vector_sha256=index["vectors"][kind][point_id])
        elements.append(e)
    total = counts(elements)
    if (total != {"pages": 76, "paragraphs": 1453, "tables": 4, "figures": 108,
                  "elements": 1641, "text": 1457, "visual": 184}
        or any(e["source_sha256"] != SOURCE_SHA for e in elements)):
        raise RuntimeError("Unexpected extraction/index correspondence.")
    summary = json.loads((folder / "final-summary-complete.json").read_text(encoding="utf-8"))
    approval = json.loads((folder / "human-approval.json").read_text(encoding="utf-8"))
    for relative, expected in approval["verified_sha256"].items():
        if digest((ROOT / relative).read_bytes()) != expected:
            raise RuntimeError("Reviewed evidence has changed.")
    if approval["status"] != "APPROVED" or summary["effective_scenarios"] != 77:
        raise RuntimeError("Review evidence does not match.")
    bundle = dict(schema=1, exported_at=datetime.now(ZoneInfo("Africa/Casablanca")).isoformat(),
                  recorded_date="2026-11-03", source_sha256=SOURCE_SHA,
                  source_name=Path(SOURCE).name, index_id=index["index_id"],
                  document_id=index["document_id"], version=index["version"],
                  counts=total, elements=elements, models=index["models"]["config"],
                  evidence_sha256={p: digest((ROOT / p).read_bytes()) for p in EVIDENCE},
                  export_authority="Owner-authorized local professor review; no public redistribution",
                  backup_manifest_sha256=record["manifest_sha256"],
                  backup_metadata_sha256=digest((archive / "metadata.json").read_bytes()))
    destination.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(bundle, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    with destination.open("xb") as output:
        output.write(raw)
    with destination.with_suffix(".sha256").open("x", encoding="utf-8") as output:
        output.write(digest(raw) + "\n")
    print("Presentation export verified: 76 pages, 1641 elements, 1457 text / 184 visual points.")


if __name__ == "__main__":
    prepare()
