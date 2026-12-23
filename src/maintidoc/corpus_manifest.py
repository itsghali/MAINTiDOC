"""Final two-family corpus manifest contract and validation helpers (P7-S4 P05).

FROM PDF §2 p1 (DATA-002 / AC-001, MANDATORY): exactly two equipment families.
Owner choice (CHG-0490): ``SAN_2000`` and ``SEARCHLINE_EXCEL``.
FROM PDF §2 p2: documents without redistribution authorization are marked
``"local use only, not redistributed"``.

This module holds no document bytes and grants no access; server-side ACLs in
PostgreSQL/Qdrant remain the sole authorization authority.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

SCHEMA_REVISION = "corpus-manifest-v1"
FINAL_FAMILIES = ("SAN_2000", "SEARCHLINE_EXCEL")
LEGACY_VALIDATION_TAGS = (
    "validation_honeywell_ffm",
    "honeywell_ffm_validation",
    "local_maintenance_validation",
)
REDISTRIBUTION_LOCAL_ONLY = "local use only, not redistributed"
DEFAULT_PAGE_CAP = 50
OWNER_AUTHORIZATION_DECISION = (
    "SAN-LAB 2000 : document pédagogique fictif créé pour le projet, usage local uniquement. "
    "Searchline Excel MAN0530, Honeywell FFM, Series 3000 MkII, MK V : usage local uniquement, non redistribués."
)

# Canonical SHA-256 -> final corpus assignment for the owner's Corpus B manuals.
ACTIVE_CORPUS_SPECS: dict[str, dict[str, Any]] = {
    "caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9": {
        "document_id": "ui-caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9",
        "family": "SAN_2000",
        "equipment_type": "SAN_2000",
        "max_pages_override": None,
        "title": "MAINTiDOC / SAN-LAB 2000 — Manuel de Maintenance d'un Système SAN (Projet Intégrateur)",
        "models": ["SAN-LAB-2000"],
        "language": "fr",
        "equipment_ids_p03": ["SAN-LAB-2000"],
        "p03_open_tickets": ["DEMO-SAN-T1"],
        "catalogue_ids_p04": ["SAN-LAB-2000"],
        "path": "data/benchmarks/maintenance/imports/caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9.pdf",
        "source_authorization_ref": (
            "Owner decision 2026-12-23 (CHG-0496): « SAN-LAB 2000 : document pédagogique fictif "
            "créé pour le projet, usage local uniquement. »"
        ),
        "legacy_equipment_types": ["local_maintenance_validation"],
    },
    "33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94": {
        "document_id": "ui-33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94",
        "family": "SEARCHLINE_EXCEL",
        "equipment_type": "SEARCHLINE_EXCEL",
        "max_pages_override": 110,
        "title": "Searchline Excel — Détecteurs de gaz infrarouges — Manuel Technique (MAN0530 Issue 12 FR)",
        "manufacturer": "Honeywell Analytics",
        "manual_reference": "MAN0530",
        "manual_version": "12",
        "manual_issue_label": "10/12",
        "manual_product_reference": "2104M0506",
        "models": ["Searchline Excel"],
        "language": "fr",
        "equipment_ids_p03": ["DEMO-GAZ-001", "DEMO-GAZ-002"],
        "p03_open_tickets": ["DEMO-GAZ-T1"],
        "catalogue_ids_p04": ["DEMO-GAZ-001"],
        "path": "data/benchmarks/maintenance/11065_Searchline Excel_Tech Handbook_MAN0530_Issue12_1012_FR.pdf",
        "source_authorization_ref": (
            "Owner decision 2026-12-23 (CHG-0496): « Searchline Excel MAN0530, Honeywell FFM, "
            "Series 3000 MkII, MK V : usage local uniquement, non redistribués. » (CHG-0084 registration)"
        ),
        "legacy_equipment_types": ["local_maintenance_validation"],
    },
}

EXCLUDED_CORPUS_SPECS: dict[str, dict[str, Any]] = {
    "eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391": {
        "document_id": "ui-eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391",
        "title": "Honeywell 5400, 7600 & RU6500 Series Full Face Masks — Instruction Manual (Rev A)",
        "historical_family": "HONEYWELL_FFM_PPE",
        "path": "data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf",
        "exclusion_reason": "outside_two_final_families (PPE respirator; not SAN_2000 or SEARCHLINE_EXCEL)",
        "exclusion_method": "server_side_acl_block (s3_document_policy.blocked=true); index and objects retained",
        "legacy_equipment_types": [
            "local_maintenance_validation",
            "validation_honeywell_ffm",
            "honeywell_ffm_validation",
        ],
        "legacy_catalogue_ids_p04": [
            "DEMO-MASQUE-5400",
            "DEMO-MASQUE-7600",
            "DEMO-MASQUE-RU6500",
        ],
        "source_authorization_ref": (
            "Owner decision 2026-12-23 (CHG-0496): « Searchline Excel MAN0530, Honeywell FFM, "
            "Series 3000 MkII, MK V : usage local uniquement, non redistribués. » (Phase 1 S1-S4 evaluation)"
        ),
    },
    "c370dbd7c16a6471a3c5f9f561645d6882f19e467ddf25a32f86fc95b2cfac30": {
        "document_id": "ui-c370dbd7c16a6471a3c5f9f561645d6882f19e467ddf25a32f86fc95b2cfac30",
        "title": "Series 3000 MkII Gas Detector — Technical Manual (MAN0878 V8 1115 EMEA)",
        "historical_family": "SERIES_3000_MKII",
        "path": "data/benchmarks/maintenance/imports/c370dbd7c16a6471a3c5f9f561645d6882f19e467ddf25a32f86fc95b2cfac30.pdf",
        "exclusion_reason": "outside_two_final_families (Series 3000 MkII gas detector; not SAN_2000 or SEARCHLINE_EXCEL)",
        "exclusion_method": "server_side_acl_block (s3_document_policy.blocked=true); index and objects retained",
        "legacy_equipment_types": ["local_maintenance_validation"],
        "legacy_catalogue_ids_p04": [],
        "source_authorization_ref": (
            "Owner decision 2026-12-23 (CHG-0496): « Searchline Excel MAN0530, Honeywell FFM, "
            "Series 3000 MkII, MK V : usage local uniquement, non redistribués. » (2026-12-13 import)"
        ),
    },
    "b10aef12d4925774e79a3a58816a939ef322a045050ab4808d97de54f2237839": {
        "document_id": None,
        "title": "Honeywell MK V Line Maintenance Manual (Manualslib copy)",
        "historical_family": "HONEYWELL_MK_V_UNREGISTERED",
        "path": "data/benchmarks/maintenance/5cb2d9.pdf",
        "exclusion_reason": "outside_two_final_families and unregistered (never ingested or indexed)",
        "exclusion_method": "not_ingested (kept untouched on disk)",
        "legacy_equipment_types": [],
        "legacy_catalogue_ids_p04": [],
        "source_authorization_ref": (
            "Owner decision 2026-12-23 (CHG-0496): « Searchline Excel MAN0530, Honeywell FFM, "
            "Series 3000 MkII, MK V : usage local uniquement, non redistribués. » (unregistered on disk)"
        ),
    },
}

DEFAULT_MANIFEST_PATH = Path("data/corpus/CORPUS_MANIFEST.json")


def is_final_family(value: str | None) -> bool:
    return isinstance(value, str) and value in FINAL_FAMILIES


def equipment_type_for_document(document: dict[str, Any]) -> str | None:
    """Return the final equipment_type code for an active corpus document, or None."""
    sha = document.get("sha256")
    if sha in ACTIVE_CORPUS_SPECS:
        return ACTIVE_CORPUS_SPECS[sha]["equipment_type"]
    explicit = document.get("equipment_type")
    if is_final_family(explicit):
        return explicit
    return None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: Path | str = DEFAULT_MANIFEST_PATH) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_manifest(
    manifest: dict[str, Any],
    *,
    repo_root: Path | None = None,
    verify_hashes: bool = True,
) -> list[str]:
    """Validate structural and provenance invariants of CORPUS_MANIFEST.json.

    Returns a list of error strings (empty means valid).
    """
    errors: list[str] = []
    if manifest.get("schema_revision") != SCHEMA_REVISION:
        errors.append(f"unexpected schema_revision: {manifest.get('schema_revision')!r}")

    families = manifest.get("families")
    if tuple(families or ()) != FINAL_FAMILIES:
        errors.append(f"families must be exactly {list(FINAL_FAMILIES)}, got {families!r}")

    active = manifest.get("active_documents")
    if not isinstance(active, list) or not active:
        errors.append("active_documents must be a non-empty list")
        return errors

    seen_sha: set[str] = set()
    active_families: set[str] = set()
    required_fields = (
        "sha256",
        "title",
        "family",
        "equipment_type",
        "models",
        "language",
        "pages",
        "source_authorization_ref",
        "redistribution_status",
        "pii_check",
        "index",
    )
    for idx, doc in enumerate(active):
        label = f"active_documents[{idx}]"
        for field in required_fields:
            if field not in doc:
                errors.append(f"{label} missing field {field!r}")
        sha = doc.get("sha256", "")
        if not isinstance(sha, str) or len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
            errors.append(f"{label} invalid sha256: {sha!r}")
        elif sha in seen_sha:
            errors.append(f"{label} duplicate sha256: {sha}")
        seen_sha.add(sha)

        family = doc.get("family")
        eq_type = doc.get("equipment_type")
        if family not in FINAL_FAMILIES:
            errors.append(f"{label} family {family!r} not in {FINAL_FAMILIES}")
        else:
            active_families.add(family)
        if eq_type not in FINAL_FAMILIES:
            errors.append(f"{label} equipment_type {eq_type!r} not in {FINAL_FAMILIES}")
        if eq_type in LEGACY_VALIDATION_TAGS:
            errors.append(f"{label} still uses legacy validation tag {eq_type!r}")
        if family != eq_type:
            errors.append(f"{label} family {family!r} != equipment_type {eq_type!r}")

        pages = doc.get("pages") or {}
        if pages.get("indexed") != pages.get("total"):
            errors.append(f"{label} silent truncation or incomplete index: {pages}")
        if pages.get("truncated") is not False:
            errors.append(f"{label} truncated flag must be False")
        if pages.get("default_cap") != DEFAULT_PAGE_CAP:
            errors.append(f"{label} default_cap must be {DEFAULT_PAGE_CAP}")
        if pages.get("total", 0) > DEFAULT_PAGE_CAP:
            override = pages.get("max_pages_override")
            if not pages.get("explicit_override") or type(override) is not int or override < pages.get("total", 0):
                errors.append(f"{label} exceeds default page cap without valid explicit max_pages_override >= total")

        redistribution = doc.get("redistribution_status")
        if redistribution != REDISTRIBUTION_LOCAL_ONLY and not doc.get("redistribution_authorization_ref"):
            errors.append(f"{label} lacks redistribution authorization reference")

        if not doc.get("equipment_ids_p03"):
            errors.append(f"{label} missing equipment_ids_p03 alignment")

        if "bytes" in doc or "content" in doc:
            errors.append(f"{label} must not contain document bytes or content")

        if verify_hashes and repo_root is not None and doc.get("path"):
            file_path = (repo_root / doc["path"]).resolve()
            if not file_path.is_file():
                errors.append(f"{label} missing file on disk: {doc['path']}")
            else:
                actual_sha = sha256_file(file_path)
                if actual_sha != sha:
                    errors.append(f"{label} sha256 mismatch: expected {sha}, got {actual_sha}")

    if active_families != set(FINAL_FAMILIES):
        errors.append(f"active families mismatch: got {sorted(active_families)}, expected {list(FINAL_FAMILIES)}")

    # Ensure no excluded document leaks into active_documents.
    excluded = manifest.get("excluded_documents") or []
    for idx, doc in enumerate(excluded):
        sha = doc.get("sha256")
        if sha in seen_sha:
            errors.append(f"excluded_documents[{idx}] sha256 {sha} also appears in active_documents")
        if verify_hashes and repo_root is not None and doc.get("path"):
            file_path = (repo_root / doc["path"]).resolve()
            if file_path.is_file():
                actual_sha = sha256_file(file_path)
                if actual_sha != sha:
                    errors.append(f"excluded_documents[{idx}] sha256 mismatch: expected {sha}, got {actual_sha}")

    encoder = manifest.get("visual_encoder") or {}
    if not encoder.get("actual_indexing_encoder"):
        errors.append("visual_encoder.actual_indexing_encoder missing")
    if not encoder.get("actual_query_text_encoder"):
        errors.append("visual_encoder.actual_query_text_encoder missing")

    return errors
