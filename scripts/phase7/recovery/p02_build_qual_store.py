"""P02 (CHG-0415): build the isolated P7-S2 qualification store (owner option (a), 2026-12-22).

Corpus = the 4 corpus-B manuals of the UI catalogue + every synthetic document
named by the frozen Phase 6 manifests (Q50: pump PA-100 / compressor CB-200;
holdout: weighing/textile/museum; cross-document: guide/register; fresh-24:
hetre-guide/heron-handbook/heron-bulletin). Everything is built with the R5
structural extraction into the separate Compose project ``maintidoc-p7s2-qual``
from a separate catalogue root (this checkout's own
``data/benchmarks/maintenance`` and ``data/presentation/live``). The owner's
``maintidoc-ui-local`` stores and catalogue are never read or written.

Source bytes must match the SHA-256 recorded in the frozen manifest's
``documents`` map (itself hash-frozen in ``r8_frozen_sources_v1.json``) or
nothing is registered. Documents, users and tickets remain fictitious / TEST_ONLY.

Usage (this checkout, stores of other projects free to keep running):

    $env:MAINTIDOC_UI_STORE_PROJECT = "maintidoc-p7s2-qual"
    $env:PYTHONPATH = "src;.;scripts/phase1"
    python scripts/phase7/recovery/p02_build_qual_store.py --fixtures <dir>
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
for entry in (ROOT / "src", ROOT / "scripts" / "phase1"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

QUAL_PROJECT = "maintidoc-p7s2-qual"
MANIFESTS = ("qualification-50-v1", "qualification-holdout-v1", "qualification-cross-document-v1",
             "qualification-i10-s5-fresh")
PHASE6 = ROOT / "data/phase6/s4"
OUT = ROOT / "data/phase7/s2/p02/qual-store"


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def frozen_documents():
    """Every document of the frozen manifests: {sha256: (cohort, key, file)}."""
    found = {}
    for cohort in MANIFESTS:
        manifest = json.loads((PHASE6 / cohort / "manifest-validated.json").read_text(encoding="utf-8"))
        for key, item in manifest["documents"].items():
            found.setdefault(item["sha256"], (cohort, key, item["file"]))
    return found


def source_bytes(sha, cohort, file, fixtures):
    for candidate in (PHASE6 / cohort / "sources" / sha / "source.pdf",
                      PHASE6 / "el-v1" / cohort / "sources" / sha / "source.pdf", fixtures / file):
        if candidate.is_file():
            raw = candidate.read_bytes()
            if hashlib.sha256(raw).hexdigest() == sha:
                return raw, candidate
    raise SystemExit(f"{cohort}:{file}: no source with the frozen SHA-256")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, required=True, help="directory holding the Q50 pump/compressor fixture PDFs")
    args = parser.parse_args(argv)
    if os.environ.get("MAINTIDOC_UI_STORE_PROJECT") != QUAL_PROJECT:
        raise SystemExit(f"set MAINTIDOC_UI_STORE_PROJECT={QUAL_PROJECT}: refusing to touch another store")
    import manual_import
    import manual_processing as active
    from maintidoc.ingestion.model import IngestionError
    if active.PROJECT != QUAL_PROJECT or not active.structural_extraction():
        raise SystemExit("qualification store must use the isolated project and structural extraction")

    present = {d["sha256"] for d in active.documents()}
    registered = []
    for sha, (cohort, key, file) in sorted(frozen_documents().items(), key=lambda kv: kv[1]):
        if sha in present:
            registered.append(dict(cohort=cohort, key=key, sha256=sha, file=file, created=False,
                                   source="corpus B catalogue"))
            continue
        raw, origin = source_bytes(sha, cohort, file, args.fixtures)
        result = manual_import.register_pdf(raw, file, True)
        registered.append(dict(cohort=cohort, key=key, sha256=sha, file=file, created=result["created"],
                               source=origin.relative_to(ROOT).as_posix()))
    active.start_services()
    results = []
    for document in active.documents():
        job = active.state(document) or {}
        if job.get("status") == "INDEXED" and job.get("namespace") == QUAL_PROJECT:
            record = job
            print(f"{document['sha256'][:12]} already indexed in {QUAL_PROJECT}", flush=True)
        else:
            print(f"building {document['sha256'][:12]} ({document.get('pages')} p) ...", flush=True)
            record = active.process(document)
        index = active.service(document)
        try:
            index._active("denied", record["index_id"])
            denied = False
        except IngestionError:
            denied = True
        manifest = record.get("ingestion_manifest") or {}
        results.append(dict(sha256=document["sha256"], label=document.get("label"), pages=document.get("pages"),
                            status=record.get("status"), namespace=record.get("namespace"),
                            generation_id=record.get("generation_id"), index_id=record.get("index_id"),
                            schema_revision=manifest.get("schema_revision"),
                            index_counts=record.get("index_counts"), denied_refused=denied))
        print(f"  -> {results[-1]['status']} schema={results[-1]['schema_revision']} denied_refused={denied}",
              flush=True)
    failed = [r for r in results if r["status"] != "INDEXED" or not r["denied_refused"]
              or r["namespace"] != QUAL_PROJECT or r["schema_revision"] != "r5-structure-v1"]
    catalogue = ROOT / "data/benchmarks/maintenance/catalogue.json"
    save(OUT / "build-receipt.json", dict(
        utc=now(), project=QUAL_PROJECT, root=str(ROOT), fixtures=registered, documents=results,
        catalogue_sha256=hashlib.sha256(catalogue.read_bytes()).hexdigest(),
        verdict="BUILT" if not failed else "CHECK_FAILED"))
    print("BUILT" if not failed else f"CHECK FAILED for {len(failed)} document(s)", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
