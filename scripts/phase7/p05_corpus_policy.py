"""P7-S4 P05: exclude out-of-family documents, migrate equipment_type tags, and roll back.

Reuses the local ``maintidoc-ui-local`` store conventions from R10
(``scripts/phase7/recovery/promote_structural.py``). Non-destructive:
- Never deletes any document, generation, index run, Qdrant vector, or MinIO object.
- Documents outside SAN_2000 and SEARCHLINE_EXCEL are excluded via server-side ACL
  (``s3_document_policy.blocked = true``) while staying preserved as evidence history.
- Active documents replace ``local_maintenance_validation`` with final ``equipment_type``
  codes (``SAN_2000`` / ``SEARCHLINE_EXCEL``), recording old values in the additive
  ``p05_equipment_type_history`` table and in the manifest/catalogue history fields.
- Full ``--rollback`` restores the exact pre-migration tags and ACL flags.

Usage:
    $env:PYTHONPATH = "src;scripts/phase1"
    .venv/Scripts/python.exe scripts/phase7/p05_corpus_policy.py --dry-run
    .venv/Scripts/python.exe scripts/phase7/p05_corpus_policy.py --apply
    .venv/Scripts/python.exe scripts/phase7/p05_corpus_policy.py --rollback
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT / "src", ROOT / "scripts" / "phase1"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

import manual_processing as active  # noqa: E402
from maintidoc.corpus_manifest import (  # noqa: E402
    ACTIVE_CORPUS_SPECS,
    EXCLUDED_CORPUS_SPECS,
    FINAL_FAMILIES,
    REDISTRIBUTION_LOCAL_ONLY,
)
from maintidoc.indexing.vectors import COLLECTIONS  # noqa: E402
from maintidoc.ingestion.model import DEFAULT_MAX_PAGES, IngestionError  # noqa: E402

MIGRATION_DIR = ROOT / "data" / "corpus" / "migrations"
BEFORE_FILE = MIGRATION_DIR / "before.json"
APPLIED_FILE = MIGRATION_DIR / "applied.json"
CATALOGUE_BACKUP_FILE = MIGRATION_DIR / "catalogue.before.json"

HISTORY_DDL = """
CREATE TABLE IF NOT EXISTS p05_equipment_type_history (
    document_id text NOT NULL,
    version text NOT NULL,
    old_equipment_type text NOT NULL,
    new_equipment_type text NOT NULL,
    reason text NOT NULL,
    migrated_at text NOT NULL,
    PRIMARY KEY (document_id, version, migrated_at)
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def _documents_by_sha() -> dict[str, dict]:
    return {d["sha256"]: d for d in active.documents(ROOT)}


def _db_snapshot(index) -> dict:
    with index.ingestion.database.read_connection() as c:
        docs = [
            dict(r)
            for r in c.execute(
                "SELECT document_id, version, source_sha256, equipment_type, authorized_groups "
                "FROM s1_documents ORDER BY document_id"
            ).fetchall()
        ]
        policies = [
            dict(r)
            for r in c.execute(
                "SELECT document_id, blocked, revision FROM s3_document_policy ORDER BY document_id"
            ).fetchall()
        ]
        pointers = [
            dict(r)
            for r in c.execute(
                "SELECT a.document_id, a.index_id, r.extraction_generation, r.status "
                "FROM s2_active_indexes a JOIN s2_index_runs r USING (index_id) "
                "ORDER BY a.document_id"
            ).fetchall()
        ]
    return {"utc": now(), "namespace": active.PROJECT, "documents": docs, "policies": policies, "active_pointers": pointers}


def _record_history(db, document_id: str, version: str, old_type: str, new_type: str, reason: str) -> None:
    with db.connection() as c:
        c.execute(
            "INSERT INTO p05_equipment_type_history VALUES (%s,%s,%s,%s,%s,%s)",
            (document_id, version, old_type, new_type, reason, now()),
        )


def _set_equipment_type(index, document_id: str, new_equipment_type: str, reason: str, *, allow_legacy: bool = False) -> dict:
    """Atomically migrate equipment_type across Postgres and Qdrant with fail-closed block."""
    from psycopg.types.json import Jsonb
    from qdrant_client import models

    if not allow_legacy and new_equipment_type not in FINAL_FAMILIES:
        raise IngestionError("INVALID_METADATA")

    db = index.ingestion.database
    with db.lock("maintenance", shared=True), db.lock("document:" + document_id):
        with db.connection() as c:
            rows = c.execute(
                "SELECT document_id, version, equipment_type FROM s1_documents WHERE document_id=%s",
                (document_id,),
            ).fetchall()
            if not rows:
                raise IngestionError("CONSISTENCY_FAILED")
            old_types = {r["version"]: r["equipment_type"] for r in rows}
            # Block document durably before mutating any payload.
            c.execute(
                "INSERT INTO s3_document_policy VALUES (%s,true,1) "
                "ON CONFLICT(document_id) DO UPDATE SET blocked=true, revision=s3_document_policy.revision+1",
                (document_id,),
            )

        with db.connection() as c:
            c.execute(
                "UPDATE s1_documents SET equipment_type=%s WHERE document_id=%s",
                (new_equipment_type, document_id),
            )
            c.execute(
                "UPDATE s1_elements SET metadata=jsonb_set(metadata,'{equipment_type}',%s) "
                "WHERE generation_id IN (SELECT generation_id FROM s1_generations WHERE document_id=%s)",
                (Jsonb(new_equipment_type), document_id),
            )
            runs = c.execute(
                "SELECT index_id, extraction_generation, status, manifest FROM s2_index_runs WHERE document_id=%s",
                (document_id,),
            ).fetchall()

        verified_objects = set()
        for run in runs:
            filt = models.Filter(
                must=[models.FieldCondition(key="index_id", match=models.MatchValue(value=run["index_id"]))]
            )
            for kind in COLLECTIONS:
                index.vectors.set_payload(kind, {"equipment_type": new_equipment_type}, filt)
            if run["status"] in ("ACTIVE", "RETIRED"):
                report = {"elements": db.elements(run["extraction_generation"])}
                for kind, (col_name, _) in COLLECTIONS.items():
                    index._records(active.SUBJECT, kind, run["index_id"], run["manifest"], report)
                    count = index.vectors.client.count(col_name, count_filter=filt, exact=True).count
                    if count != run["manifest"]["counts"][kind]:
                        raise IngestionError("CONSISTENCY_FAILED")
                with db.connection() as c:
                    src = c.execute(
                        "SELECT g.source_key, d.source_sha256 FROM s1_generations g "
                        "JOIN s1_documents d USING(document_id, version) WHERE generation_id=%s",
                        (run["extraction_generation"],),
                    ).fetchone()
                assets = [(src["source_key"], src["source_sha256"])] + [
                    (e["object_key"], e["asset_sha256"]) for e in report["elements"]
                ]
                for key, sha in assets:
                    if (key, sha) not in verified_objects:
                        index.ingestion.objects.get(key, sha)
                        verified_objects.add((key, sha))

        for version, old_type in old_types.items():
            if old_type != new_equipment_type:
                _record_history(db, document_id, version, old_type, new_equipment_type, reason)

        with db.connection() as c:
            c.execute("UPDATE s3_document_policy SET blocked=false WHERE document_id=%s", (document_id,))
            policy = c.execute(
                "SELECT blocked, revision FROM s3_document_policy WHERE document_id=%s", (document_id,)
            ).fetchone()
    return {
        "document_id": document_id,
        "old_equipment_types": old_types,
        "new_equipment_type": new_equipment_type,
        "blocked": policy["blocked"],
        "policy_revision": policy["revision"],
        "runs_verified": len(runs),
    }


def _update_catalogue_file(catalogue_path: Path, *, save_backup: bool) -> None:
    raw = catalogue_path.read_bytes()
    if save_backup and not CATALOGUE_BACKUP_FILE.exists():
        CATALOGUE_BACKUP_FILE.parent.mkdir(parents=True, exist_ok=True)
        CATALOGUE_BACKUP_FILE.write_bytes(raw)
    catalogue = json.loads(raw.decode("utf-8"))
    for entry in catalogue["documents"]:
        sha = entry["sha256"]
        old_tag = entry.get("equipment_type")
        history = list(entry.get("equipment_type_history") or [])
        if old_tag and old_tag not in history and old_tag not in FINAL_FAMILIES:
            history.append(old_tag)
        if sha in ACTIVE_CORPUS_SPECS:
            spec = ACTIVE_CORPUS_SPECS[sha]
            override = spec.get("max_pages_override")
            entry.update(
                family=spec["family"],
                equipment_type=spec["equipment_type"],
                equipment_type_history=history,
                equipment_ids_p03=list(spec["equipment_ids_p03"]),
                corpus_status="ACTIVE_FINAL_CORPUS",
                default_page_cap=DEFAULT_MAX_PAGES,
                max_pages_override=override,
                page_cap_override=override is not None,
                source_authorization_ref=spec["source_authorization_ref"],
                redistribution_status=REDISTRIBUTION_LOCAL_ONLY,
                authorization_status="Fixed local owner demonstration profile; final P05 family tag applied.",
            )
        elif sha in EXCLUDED_CORPUS_SPECS:
            spec = EXCLUDED_CORPUS_SPECS[sha]
            for leg in spec["legacy_equipment_types"]:
                if leg not in history:
                    history.append(leg)
            entry.update(
                corpus_status="EXCLUDED_EVIDENCE_HISTORY",
                exclusion_reason=spec["exclusion_reason"],
                exclusion_method=spec["exclusion_method"],
                equipment_type_history=history,
                source_authorization_ref=spec["source_authorization_ref"],
                redistribution_status=REDISTRIBUTION_LOCAL_ONLY,
            )
    catalogue["updated_at"] = now()
    catalogue["change"] = "CHG-0492"
    tmp = catalogue_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(catalogue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(catalogue_path)


def _check_access_refused(index, subject: str, index_id: str) -> bool:
    try:
        index._active(subject, index_id)
    except IngestionError as err:
        return err.code == "ACCESS_DENIED"
    return False


def dry_run() -> int:
    docs = _documents_by_sha()
    sample = next(iter(docs.values()))
    active.start_services()
    index = active.service(sample)
    snap = _db_snapshot(index)
    print(f"DRY RUN on namespace={snap['namespace']} ({len(snap['documents'])} DB docs)")
    policies = {p["document_id"]: p for p in snap["policies"]}
    for d in snap["documents"]:
        sha = d["source_sha256"]
        pol = policies.get(d["document_id"], {})
        if sha in ACTIVE_CORPUS_SPECS:
            action = f"MIGRATE equipment_type {d['equipment_type']} -> {ACTIVE_CORPUS_SPECS[sha]['equipment_type']}"
        elif sha in EXCLUDED_CORPUS_SPECS:
            action = "EXCLUDE via s3_document_policy.blocked=true (retain all data)"
        else:
            action = "UNKNOWN (manual review required)"
        print(f"  {sha[:12]} eq={d['equipment_type']} blocked={pol.get('blocked')} rev={pol.get('revision')} | {action}")
    return 0


def apply() -> int:
    if BEFORE_FILE.exists():
        raise SystemExit(f"{BEFORE_FILE} already exists: roll back first or archive it.")
    docs = _documents_by_sha()
    sample = next(iter(docs.values()))
    active.start_services()
    index = active.service(sample)
    with index.ingestion.database.connection() as c:
        c.execute(HISTORY_DDL)
    before = _db_snapshot(index)
    save_json(BEFORE_FILE, before)
    pointers = {p["document_id"]: p["index_id"] for p in before["active_pointers"]}
    results: dict[str, dict] = {}

    for sha, spec in EXCLUDED_CORPUS_SPECS.items():
        doc_id = spec.get("document_id")
        if not doc_id or sha not in docs:
            continue
        doc_index = active.service(docs[sha])
        res = doc_index.change_access(active.SUBJECT, doc_id, [])
        assert res["blocked"] is True
        old_row = next(d for d in before["documents"] if d["document_id"] == doc_id)
        _record_history(
            doc_index.ingestion.database,
            doc_id,
            old_row["version"],
            old_row["equipment_type"],
            old_row["equipment_type"],
            "p05_exclude_outside_two_final_families (blocked=true, retained as evidence history)",
        )
        owner_refused = _check_access_refused(doc_index, active.SUBJECT, pointers[doc_id])
        denied_refused = _check_access_refused(doc_index, "denied", pointers[doc_id])
        with doc_index.ingestion.database.read_connection() as c:
            pol = c.execute(
                "SELECT blocked, revision FROM s3_document_policy WHERE document_id=%s", (doc_id,)
            ).fetchone()
        if not owner_refused or not denied_refused or not pol["blocked"]:
            raise RuntimeError(f"Exclusion verification failed for {sha[:12]}")
        results[sha] = {
            "corpus_status": "EXCLUDED_EVIDENCE_HISTORY",
            "blocked": True,
            "policy_revision": pol["revision"],
            "owner_refused": owner_refused,
            "denied_refused": denied_refused,
            "data_deleted": False,
        }
        print(f"EXCLUDED {sha[:12]} blocked=True owner_refused={owner_refused} denied_refused={denied_refused}")

    for sha, spec in ACTIVE_CORPUS_SPECS.items():
        if sha not in docs:
            raise RuntimeError(f"Active corpus document missing from catalogue: {sha}")
        doc_index = active.service(docs[sha])
        mig = _set_equipment_type(
            doc_index,
            spec["document_id"],
            spec["equipment_type"],
            "p05_replace_validation_tag_with_final_family",
        )
        owner_row, _ = doc_index._active(active.SUBJECT, pointers[spec["document_id"]])
        denied_refused = _check_access_refused(doc_index, "denied", pointers[spec["document_id"]])
        if not denied_refused or owner_row["index_id"] != pointers[spec["document_id"]]:
            raise RuntimeError(f"Active verification failed for {sha[:12]}")
        results[sha] = {
            "corpus_status": "ACTIVE_FINAL_CORPUS",
            "equipment_type": spec["equipment_type"],
            "old_equipment_types": mig["old_equipment_types"],
            "blocked": mig["blocked"],
            "policy_revision": mig["policy_revision"],
            "runs_verified": mig["runs_verified"],
            "denied_refused": denied_refused,
        }
        print(f"MIGRATED {sha[:12]} -> {spec['equipment_type']} runs_verified={mig['runs_verified']} denied_refused={denied_refused}")

    # Verify corpus.open_sources() sees strictly the 2 final families!
    from maintidoc.assistant import corpus
    from types import SimpleNamespace
    probe_app = SimpleNamespace(
        SUBJECT=active.SUBJECT,
        documents=lambda: active.documents(ROOT),
        current_document=lambda d: active.current_document(d, ROOT),
        state=lambda d: (dict(status="INDEXED", index_id=d["processing"]["index_id"],
                              generation_id=d["processing"]["generation_id"])
                         if d.get("processing", {}).get("index_id") else None),
        service=active.service,
        ready_service=active.ready_service,
        CANDIDATE_PARALLEL_SOURCE_READS=False,
    )
    sources, status = corpus.open_sources(probe_app, start_stores=False)
    active_shas = sorted(s["document"]["sha256"] for s in sources)
    expected_shas = sorted(ACTIVE_CORPUS_SPECS)
    if active_shas != expected_shas or status["excluded"] != 2:
        raise RuntimeError(f"open_sources mismatch: shas={active_shas} expected={expected_shas} status={status}")
    print(f"VERIFIED open_sources: indexed={status['indexed']} excluded={status['excluded']} families={sorted(ACTIVE_CORPUS_SPECS[s]['family'] for s in active_shas)}")

    catalogue_path = ROOT / "data" / "benchmarks" / "maintenance" / "catalogue.json"
    _update_catalogue_file(catalogue_path, save_backup=True)

    applied = {
        "utc": now(),
        "namespace": active.PROJECT,
        "open_sources_status": status,
        "documents": results,
        "before_record": str(BEFORE_FILE.relative_to(ROOT)),
    }
    save_json(APPLIED_FILE, applied)
    print("APPLIED")
    return 0


def rollback() -> int:
    if not BEFORE_FILE.exists():
        raise SystemExit(f"{BEFORE_FILE} not found: nothing to roll back.")
    before = json.loads(BEFORE_FILE.read_text(encoding="utf-8"))
    docs = _documents_by_sha()
    sample = next(iter(docs.values()))
    active.start_services()
    prev_policies = {p["document_id"]: p for p in before["policies"]}
    pointers = {p["document_id"]: p["index_id"] for p in before["active_pointers"]}

    for d in before["documents"]:
        sha = d["source_sha256"]
        doc_id = d["document_id"]
        doc_index = active.service(docs[sha])
        prev_pol = prev_policies.get(doc_id, {"blocked": False})
        if sha in ACTIVE_CORPUS_SPECS:
            _set_equipment_type(
                doc_index,
                doc_id,
                d["equipment_type"],
                "p05_rollback_to_pre_migration_equipment_type",
                allow_legacy=True,
            )
        if not prev_pol.get("blocked", False):
            doc_index.change_access(active.SUBJECT, doc_id, d["authorized_groups"])
            _record_history(
                doc_index.ingestion.database,
                doc_id,
                d["version"],
                "EXCLUDED_OR_MIGRATED",
                d["equipment_type"],
                "p05_rollback_restore_acl",
            )
        row, _ = doc_index._active(active.SUBJECT, pointers[doc_id])
        assert row["index_id"] == pointers[doc_id]
        print(f"RESTORED {sha[:12]} eq={d['equipment_type']} blocked={prev_pol.get('blocked', False)}")

    catalogue_path = ROOT / "data" / "benchmarks" / "maintenance" / "catalogue.json"
    if CATALOGUE_BACKUP_FILE.exists():
        catalogue_path.write_bytes(CATALOGUE_BACKUP_FILE.read_bytes())

    from maintidoc.assistant import corpus
    from types import SimpleNamespace
    probe_app = SimpleNamespace(
        SUBJECT=active.SUBJECT,
        documents=lambda: active.documents(ROOT),
        current_document=lambda d: active.current_document(d, ROOT),
        state=lambda d: (dict(status="INDEXED", index_id=d["processing"]["index_id"],
                              generation_id=d["processing"]["generation_id"])
                         if d.get("processing", {}).get("index_id") else None),
        service=active.service,
        ready_service=active.ready_service,
        CANDIDATE_PARALLEL_SOURCE_READS=False,
    )
    sources, status = corpus.open_sources(probe_app, start_stores=False)
    print(f"ROLLBACK open_sources: indexed={status['indexed']} excluded={status['excluded']}")
    archived = MIGRATION_DIR / f"before-rolled-back-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    BEFORE_FILE.replace(archived)
    if APPLIED_FILE.exists():
        APPLIED_FILE.replace(MIGRATION_DIR / f"applied-rolled-back-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json")
    save_json(
        MIGRATION_DIR / "rollback-verified.json",
        {
            "utc": now(),
            "namespace": active.PROJECT,
            "open_sources_status": status,
            "from_record": archived.name,
            "all_four_restored": status["indexed"] == 4 and status["excluded"] == 0,
        },
    )
    print("ROLLED BACK")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--rollback", action="store_true")
    args = parser.parse_args(argv)
    os.environ.setdefault("MAINTIDOC_MODEL_ROOT", "C:/models")
    if args.dry_run:
        return dry_run()
    if args.apply:
        return apply()
    return rollback()


if __name__ == "__main__":
    raise SystemExit(main())
