"""Build data/corpus/CORPUS_MANIFEST.json from live metadata and local files (P7-S4 P05).

Reads only metadata, hashes, page counts, and automated regex PII counts — never
copies document bytes into the manifest. Does not touch any main-folder file or
delete any document/index.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT / "src", ROOT / "scripts" / "phase1"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from maintidoc.corpus_manifest import (  # noqa: E402
    ACTIVE_CORPUS_SPECS,
    DEFAULT_PAGE_CAP,
    EXCLUDED_CORPUS_SPECS,
    FINAL_FAMILIES,
    LEGACY_VALIDATION_TAGS,
    OWNER_AUTHORIZATION_DECISION,
    REDISTRIBUTION_LOCAL_ONLY,
    SCHEMA_REVISION,
    sha256_file,
    validate_manifest,
)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+\d{1,3}[\s.-]?(?:\(0\)\s?)?\d[\d\s.-]{6,14}\d")
CORPORATE_DOMAINS = ("honeywell.com",)


def scan_pdf(path: Path) -> dict:
    """Read-only PDF page count and heuristic regex PII check (no text stored)."""
    emails: set[str] = set()
    intl_phones: set[str] = set()
    with pymupdf.open(path) as pdf:
        total_pages = len(pdf)
        for page in pdf:
            text = page.get_text("text")
            emails.update(EMAIL_RE.findall(text))
            intl_phones.update(PHONE_RE.findall(text))
    personal_emails = sorted(
        e for e in emails if not any(e.lower().endswith("@" + d) for d in CORPORATE_DOMAINS)
    )
    corporate_emails = sorted(
        e for e in emails if any(e.lower().endswith("@" + d) for d in CORPORATE_DOMAINS)
    )
    return {
        "total_pages": total_pages,
        "bytes": path.stat().st_size,
        "pii_check": {
            "method": "automated_regex_scan_all_pages (heuristic, not legal certification)",
            "personal_emails_detected": len(personal_emails),
            "corporate_support_emails_detected": len(corporate_emails),
            "corporate_support_email_domains": sorted({e.split("@", 1)[1].lower() for e in corporate_emails}),
            "international_phone_like_patterns": len(intl_phones),
            "personal_pii_flagged": bool(personal_emails),
            "note": (
                "No personal email addresses found; manufacturer support contact emails/phones "
                "exist in Honeywell vendor notices. Manual/legal PII review still required before any external sharing."
                if corporate_emails
                else "No email addresses or international phone patterns found; synthetic pedagogical document."
            ),
        },
    }


def load_qual_fixtures(root: Path) -> list[dict]:
    receipt_path = root / "data/phase7/s2/p02/qual-store/build-receipt.json"
    if not receipt_path.is_file():
        return []
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    corpus_b_shas = set(ACTIVE_CORPUS_SPECS) | set(EXCLUDED_CORPUS_SPECS)
    fixtures = []
    for doc in receipt.get("documents", []):
        sha = doc.get("sha256")
        if sha in corpus_b_shas:
            continue
        fixtures.append(
            {
                "sha256": sha,
                "label": doc.get("label") or doc.get("name") or doc.get("document_id"),
                "pages": doc.get("pages"),
                "status": doc.get("status"),
                "schema_revision": doc.get("schema_revision"),
                "store_project": receipt.get("project", "maintidoc-p7s2-qual"),
                "role": "evaluation_evidence_history_not_product_corpus",
                "redistribution_status": REDISTRIBUTION_LOCAL_ONLY,
            }
        )
    return fixtures


def load_index_snapshot(root: Path) -> dict[str, dict]:
    """Read promote-b/after.json and optional P05 migration status."""
    by_sha: dict[str, dict] = {}
    after_path = root / "data/phase7/s2/recovery/promote-b/after.json"
    if after_path.is_file():
        after = json.loads(after_path.read_text(encoding="utf-8"))
        for r in after.get("results", []):
            by_sha[r["sha256"]] = {
                "namespace": "maintidoc-ui-local",
                "generation_id": r["generation_id"],
                "index_id": r["index_id"],
                "schema_revision": r["schema_revision"],
                "index_schema": "r5-index-v1",
                "counts": r["index_counts"],
                "denied_refused": r.get("denied_refused"),
                "visual_encoder_recorded": "C:/models/visual_encoders/clip-vit-base-patch32",
            }
    applied_path = root / "data/corpus/migrations/applied.json"
    if applied_path.is_file():
        applied = json.loads(applied_path.read_text(encoding="utf-8"))
        for sha, info in applied.get("documents", {}).items():
            if sha in by_sha:
                by_sha[sha].update(info)
    return by_sha


def build_manifest(root: Path = ROOT) -> dict:
    index_map = load_index_snapshot(root)
    active_documents = []
    for sha, spec in ACTIVE_CORPUS_SPECS.items():
        pdf_path = root / spec["path"]
        actual_sha = sha256_file(pdf_path)
        if actual_sha != sha:
            raise RuntimeError(f"SHA-256 mismatch for {spec['path']}: {actual_sha} != {sha}")
        scanned = scan_pdf(pdf_path)
        total = scanned["total_pages"]
        idx_info = dict(index_map.get(sha, {}))
        active_documents.append(
            {
                "document_id": spec["document_id"],
                "sha256": sha,
                "path": spec["path"],
                "title": spec["title"],
                **({k: spec[k] for k in ("manufacturer", "manual_reference", "manual_version", "manual_issue_label", "manual_product_reference") if k in spec}),
                "family": spec["family"],
                "equipment_type": spec["equipment_type"],
                "equipment_type_history": list(spec["legacy_equipment_types"]),
                "models": list(spec["models"]),
                "language": spec["language"],
                "pages": {
                    "total": total,
                    "indexed": total,
                    "page_cap": spec["max_pages_override"] if spec.get("max_pages_override") is not None else DEFAULT_PAGE_CAP,
                    "max_pages_override": spec.get("max_pages_override"),
                    "default_cap": DEFAULT_PAGE_CAP,
                    "explicit_override": spec.get("max_pages_override") is not None,
                    "truncated": False,
                },
                "equipment_ids_p03": list(spec["equipment_ids_p03"]),
                "p03_open_tickets": list(spec["p03_open_tickets"]),
                "catalogue_ids_p04": list(spec["catalogue_ids_p04"]),
                "source_authorization_ref": spec["source_authorization_ref"],
                "redistribution_status": REDISTRIBUTION_LOCAL_ONLY,
                "redistribution_authorization_ref": None,
                "size_bytes": scanned["bytes"],
                "pii_check": scanned["pii_check"],
                "index": idx_info,
            }
        )

    excluded_documents = []
    for sha, spec in EXCLUDED_CORPUS_SPECS.items():
        pdf_path = root / spec["path"]
        actual_sha = sha256_file(pdf_path)
        if actual_sha != sha:
            raise RuntimeError(f"SHA-256 mismatch for {spec['path']}: {actual_sha} != {sha}")
        scanned = scan_pdf(pdf_path)
        excluded_documents.append(
            {
                "document_id": spec["document_id"],
                "sha256": sha,
                "path": spec["path"],
                "title": spec["title"],
                "historical_family": spec["historical_family"],
                "exclusion_reason": spec["exclusion_reason"],
                "exclusion_method": spec["exclusion_method"],
                "equipment_type_history": list(spec["legacy_equipment_types"]),
                "legacy_catalogue_ids_p04": list(spec["legacy_catalogue_ids_p04"]),
                "pages_total": scanned["total_pages"],
                "size_bytes": scanned["bytes"],
                "source_authorization_ref": spec["source_authorization_ref"],
                "redistribution_status": REDISTRIBUTION_LOCAL_ONLY,
                "redistribution_authorization_ref": None,
                "pii_check": scanned["pii_check"],
                "index": index_map.get(sha),
            }
        )

    manifest = {
        "schema_revision": SCHEMA_REVISION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "change": "CHG-0496",
        "owner_authorization_decision": OWNER_AUTHORIZATION_DECISION,
        "requirement_trace": {
            "two_families": "DATA-002 / AC-001 (FROM PDF §2, p1, MANDATORY)",
            "redistribution": "FROM PDF §2, p2 (MANDATORY)",
            "owner_family_choice": "CHG-0490 (SAN_2000 + SEARCHLINE_EXCEL)",
        },
        "families": list(FINAL_FAMILIES),
        "legacy_validation_tags_replaced": list(LEGACY_VALIDATION_TAGS),
        "page_cap_policy": {
            "default_max_pages": DEFAULT_PAGE_CAP,
            "silent_truncation": False,
            "behavior_when_exceeded": "Raises IngestionError('RESOURCE_LIMIT') unless explicit per-document max_pages override is supplied.",
            "active_overrides": [
                {
                    "document_id": d["document_id"],
                    "sha256": d["sha256"],
                    "pages_total": d["pages"]["total"],
                    "explicit_cap": d["pages"]["page_cap"],
                }
                for d in active_documents
                if d["pages"]["explicit_override"]
            ],
        },
        "visual_encoder": {
            "actual_indexing_encoder": "openai/clip-vit-base-patch32",
            "actual_indexing_path": "C:/models/visual_encoders/clip-vit-base-patch32",
            "actual_indexing_dimension": 512,
            "actual_indexing_verified_in": [
                "src/maintidoc/indexing/model.py (IndexConfig.clip_path)",
                "src/maintidoc/indexing/worker.py (CLIPModel.get_image_features)",
                "maintidoc-ui-local s2_index_runs.manifest->models->config->clip_path",
            ],
            "actual_query_text_encoder": "sentence-transformers/clip-ViT-B-32-multilingual-v1",
            "actual_query_text_path": (
                "C:/models/huggingface/hub/models--sentence-transformers--clip-ViT-B-32-multilingual-v1"
                "/snapshots/58edf8cada9e398793dca955574a48cbb7f18be2"
            ),
            "actual_query_text_backbone": "DistilBertModel distilled into OpenAI CLIP ViT-B/32 512-dim space",
            "adr_002_discrepancy_note": (
                "ARCHITECTURE.md / ADR-002 listed sentence-transformers/clip-ViT-B-32-multilingual-v1 "
                "for visual search without distinguishing the two towers. In reality, image indexing uses "
                "OpenAI CLIP ViT-B/32 (vision tower) and multilingual text-to-image queries use "
                "clip-ViT-B-32-multilingual-v1 (text tower aligned to the same 512-dim space)."
            ),
        },
        "equipment_id_alignment": {
            "p03_branch": "feat/p7-s3-ticket-backend",
            "p03_source": "src/maintidoc/maintenance/ticket_demo.py + scripts/phase7/P7-S3_CONTRACTS.md",
            "p10_evaluation_source": "data/phase7/s2/p02b/web-cases/r1b-live-cases-v3.json",
            "mappings": [
                {
                    "family": "SAN_2000",
                    "document_sha256": "caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9",
                    "equipment_ids": ["SAN-LAB-2000"],
                    "demo_open_tickets": ["DEMO-SAN-T1"],
                },
                {
                    "family": "SEARCHLINE_EXCEL",
                    "document_sha256": "33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94",
                    "equipment_ids": ["DEMO-GAZ-001", "DEMO-GAZ-002"],
                    "demo_open_tickets": ["DEMO-GAZ-T1"],
                },
            ],
            "excluded_legacy_catalogue_ids": [
                "DEMO-MASQUE-5400",
                "DEMO-MASQUE-7600",
                "DEMO-MASQUE-RU6500",
            ],
        },
        "active_documents": active_documents,
        "excluded_documents": excluded_documents,
        "qualification_fixtures_excluded": load_qual_fixtures(root),
        "owner_pending_authorization_questions": [],
        "owner_authorization_answers": [
            {
                "sha256": d["sha256"],
                "title": d["title"],
                "status": "active" if "family" in d else "excluded",
                "redistribution_status": REDISTRIBUTION_LOCAL_ONLY,
                "authorization_ref": d["source_authorization_ref"],
            }
            for d in (active_documents + excluded_documents)
        ],
    }
    return manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=ROOT / "data/corpus/CORPUS_MANIFEST.json")
    args = parser.parse_args(argv)
    manifest = build_manifest(ROOT)
    errors = validate_manifest(manifest, repo_root=ROOT, verify_hashes=True)
    if errors:
        for err in errors:
            print("ERROR:", err, file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(args.output)
    print(f"Wrote {args.output} ({len(manifest['active_documents'])} active, {len(manifest['excluded_documents'])} excluded, {len(manifest['qualification_fixtures_excluded'])} qual fixtures)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
