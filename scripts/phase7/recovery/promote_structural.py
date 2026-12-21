"""R10: promote the R5 structural extraction (corpus B) to the active UI corpus, or roll back.

Owner decision 2026-12-21 (« Switch active to B »). Each authorized manual of the
active ``maintidoc-ui-local`` store is re-extracted with the exact R5 arm-B
configuration and re-indexed as a NEW generation. The build activates it only after
both stores and current source authority are verified (IndexService._build). No
generation, index, vector or object is deleted: the previous index stays RETIRED
and ``--rollback`` re-verifies and re-activates it.

Usage (owner host, local stores running, MAINTiDOC web app stopped):

    $env:PYTHONPATH = "src;scripts/phase1;scripts/phase7/recovery"
    .venv/Scripts/python.exe scripts/phase7/recovery/promote_structural.py --dry-run
    .venv/Scripts/python.exe scripts/phase7/recovery/promote_structural.py
    .venv/Scripts/python.exe scripts/phase7/recovery/promote_structural.py --rollback
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
for entry in (ROOT / "src", ROOT / "scripts" / "phase1"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

import manual_processing as active  # noqa: E402
from maintidoc.ingestion.model import IngestionError  # noqa: E402

OUT = ROOT / "data" / "phase7" / "s2" / "recovery" / "promote-b"
BEFORE = OUT / "before.json"
AFTER = OUT / "after.json"


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def pointers():
    documents = active.documents()
    if not documents:
        return []
    index = active.service(documents[0])
    with index.ingestion.database.read_connection() as connection:
        rows = connection.execute(
            """SELECT a.document_id, a.index_id, r.extraction_generation
               FROM s2_active_indexes a JOIN s2_index_runs r USING (index_id)
               ORDER BY a.document_id"""
        ).fetchall()
    return [dict(row) for row in rows]


def snapshot():
    entries = []
    for document in active.documents():
        job = active.state(document) or {}
        entries.append(dict(sha256=document["sha256"], pages=document.get("pages"),
                            state=job, schema_revision=(job.get("ingestion_manifest") or {}).get("schema_revision")))
    return dict(utc=now(), documents=entries, active_pointers=pointers())


def denied_refused(document, index_id):
    """The non-member principal must still be refused on the promoted index."""
    index = active.service(document)
    try:
        index._active("denied", index_id)
    except IngestionError:
        return True
    return False


def promote(dry_run):
    if not active.structural_extraction():
        raise SystemExit("MAINTIDOC_STRUCTURAL_EXTRACTION=0: refusing to promote corpus B")
    active.start_services()
    before = snapshot()
    targets = [d for d in active.documents() if (active.state(d) or {}).get("status") == "INDEXED"]
    print(f"{len(targets)} indexed manual(s); dry_run={dry_run}", flush=True)
    for entry in before["documents"]:
        print(f"  {entry['sha256'][:12]} schema={entry['schema_revision']} index={entry['state'].get('index_id')}")
    if dry_run:
        return 0
    if BEFORE.exists():
        raise SystemExit(f"{BEFORE} exists: an earlier promotion is recorded. Roll back first or move it aside.")
    save(BEFORE, before)
    results = []
    for document in targets:
        print(f"promoting {document['sha256'][:12]} ...", flush=True)
        record = active.process(document)
        manifest = record.get("ingestion_manifest") or {}
        results.append(dict(sha256=document["sha256"], status=record.get("status"),
                            generation_id=record.get("generation_id"), index_id=record.get("index_id"),
                            schema_revision=manifest.get("schema_revision"),
                            index_counts=record.get("index_counts"),
                            denied_refused=denied_refused(document, record["index_id"])))
        print(f"  -> {results[-1]['status']} schema={results[-1]['schema_revision']} "
              f"denied_refused={results[-1]['denied_refused']}", flush=True)
    after = dict(utc=now(), results=results, active_pointers=pointers())
    save(AFTER, after)
    failed = [r for r in results if r["status"] != "INDEXED" or not r["denied_refused"]
              or r["schema_revision"] != "r5-structure-v1"]
    print("PROMOTED" if not failed else f"CHECK FAILED for {len(failed)} manual(s)", flush=True)
    return 1 if failed else 0


def rollback():
    if not BEFORE.exists():
        raise SystemExit(f"{BEFORE} not found: nothing to roll back")
    before = json.loads(BEFORE.read_text(encoding="utf-8"))
    active.start_services()
    documents = {d["sha256"]: d for d in active.documents()}
    for entry in before["documents"]:
        previous = entry["state"]
        document = documents.get(entry["sha256"])
        if document is None or not previous.get("index_id"):
            continue
        index = active.service(document)
        index.rollback(active.SUBJECT, previous["index_id"])
        directory = active.job_directory(document)
        with active.catalogue_lock(directory):
            active.publish_state(directory, previous)
        active.record_catalogue(document, active.state(document))
        print(f"restored {entry['sha256'][:12]} -> {previous['index_id']}", flush=True)
    rolled = OUT / f"before-rolled-back-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    BEFORE.replace(rolled)
    save(OUT / "rollback.json", dict(utc=now(), active_pointers=pointers(), from_record=rolled.name))
    print("ROLLED BACK", flush=True)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--rollback", action="store_true")
    args = parser.parse_args(argv)
    os.environ.setdefault("MAINTIDOC_MODEL_ROOT", "C:/models")
    return rollback() if args.rollback else promote(args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
