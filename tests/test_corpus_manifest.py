"""Tests for P7-S4 P05 final two-family corpus manifest, page cap, tags, and CLIP encoder."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "phase1"))

from maintidoc.corpus_manifest import (  # noqa: E402
    ACTIVE_CORPUS_SPECS,
    DEFAULT_PAGE_CAP,
    FINAL_FAMILIES,
    LEGACY_VALIDATION_TAGS,
    REDISTRIBUTION_LOCAL_ONLY,
    equipment_type_for_document,
    load_manifest,
    validate_manifest,
)
from maintidoc.indexing.model import IndexConfig  # noqa: E402
from maintidoc.ingestion.model import Config, DEFAULT_MAX_PAGES, IngestionError  # noqa: E402
import manual_processing  # noqa: E402

MANIFEST_PATH = ROOT / "data" / "corpus" / "CORPUS_MANIFEST.json"


def _require_manifest():
    if not MANIFEST_PATH.is_file():
        pytest.skip("data/corpus/CORPUS_MANIFEST.json not generated in this checkout")
    return load_manifest(MANIFEST_PATH)


def test_final_families_are_exactly_two():
    assert FINAL_FAMILIES == ("SAN_2000", "SEARCHLINE_EXCEL")
    assert len(FINAL_FAMILIES) == 2
    assert len(ACTIVE_CORPUS_SPECS) == 2
    assert {spec["family"] for spec in ACTIVE_CORPUS_SPECS.values()} == set(FINAL_FAMILIES)


def test_default_page_cap_is_50_and_searchline_requires_explicit_override():
    assert DEFAULT_PAGE_CAP == 50
    assert DEFAULT_MAX_PAGES == 50
    assert Config().max_pages == 50

    san_cap, san_override = manual_processing.resolve_page_cap({"pages": 9})
    assert (san_cap, san_override) == (50, False)

    # 50 pages fits the default cap without override.
    assert manual_processing.resolve_page_cap({"pages": 50}) == (50, False)

    # 51 pages without an explicit max_pages_override MUST be refused (no auto-allow).
    with pytest.raises(IngestionError) as exc_no_override:
        manual_processing.resolve_page_cap({"pages": 51})
    assert exc_no_override.value.code == "RESOURCE_LIMIT"

    # 51 pages WITH an explicit max_pages_override is accepted.
    assert manual_processing.resolve_page_cap({"pages": 51, "max_pages_override": 51}) == (51, True)
    assert manual_processing.resolve_page_cap({"pages": 51, "max_pages_override": 60}) == (60, True)

    # Override below page count MUST be refused.
    with pytest.raises(IngestionError) as exc_too_low:
        manual_processing.resolve_page_cap({"pages": 51, "max_pages_override": 50})
    assert exc_too_low.value.code == "RESOURCE_LIMIT"

    # Searchline (110 pages) without override MUST be refused; with explicit 110 accepted.
    with pytest.raises(IngestionError) as exc_sl:
        manual_processing.resolve_page_cap({"pages": 110})
    assert exc_sl.value.code == "RESOURCE_LIMIT"
    assert manual_processing.resolve_page_cap({"pages": 110, "max_pages_override": 110}) == (110, True)

    # Non-integer / boolean overrides MUST be refused.
    for bad_override in (True, False, "110", 0, -5):
        with pytest.raises(IngestionError) as exc_bad:
            manual_processing.resolve_page_cap({"pages": 51, "max_pages_override": bad_override})
        assert exc_bad.value.code in ("RESOURCE_LIMIT", "INVALID_CONFIG")

    with pytest.raises(IngestionError) as exc_zero:
        manual_processing.resolve_page_cap({"pages": 0})
    assert exc_zero.value.code == "INVALID_PDF"


def test_searchline_explicit_override_and_owner_authorizations_recorded():
    manifest = _require_manifest()
    by_family = {d["family"]: d for d in manifest["active_documents"]}
    assert by_family["SEARCHLINE_EXCEL"]["pages"]["max_pages_override"] == 110
    assert by_family["SEARCHLINE_EXCEL"]["pages"]["explicit_override"] is True
    assert by_family["SAN_2000"]["pages"]["max_pages_override"] is None
    assert by_family["SAN_2000"]["pages"]["explicit_override"] is False

    # Owner authorization answers (2026-12-23) recorded verbatim.
    auth_note = manifest["owner_authorization_decision"]
    assert "SAN-LAB 2000 : document pédagogique fictif créé pour le projet, usage local uniquement." in auth_note
    assert "usage local uniquement, non redistribués" in auth_note
    assert by_family["SAN_2000"]["redistribution_status"] == REDISTRIBUTION_LOCAL_ONLY
    assert by_family["SEARCHLINE_EXCEL"]["redistribution_status"] == REDISTRIBUTION_LOCAL_ONLY


def test_equipment_type_replaces_legacy_validation_tags():
    for sha, spec in ACTIVE_CORPUS_SPECS.items():
        assigned = equipment_type_for_document(
            {"sha256": sha, "equipment_type": "local_maintenance_validation"}
        )
        assert assigned == spec["equipment_type"]
        assert assigned in FINAL_FAMILIES
        assert assigned not in LEGACY_VALIDATION_TAGS
        assert "local_maintenance_validation" in spec["legacy_equipment_types"]

    assert equipment_type_for_document({"sha256": "0" * 64, "equipment_type": "validation_honeywell_ffm"}) is None
    assert equipment_type_for_document({"sha256": "0" * 64, "equipment_type": "local_maintenance_validation"}) is None


def test_actual_visual_indexing_encoder_is_openai_clip_vit_b32():
    cfg = IndexConfig()
    assert cfg.clip_path.endswith("visual_encoders/clip-vit-base-patch32")


def test_manifest_validates_two_families_hashes_alignment_and_no_bytes():
    manifest = _require_manifest()
    errors = validate_manifest(manifest, repo_root=ROOT, verify_hashes=True)
    assert errors == [], errors

    assert manifest["families"] == ["SAN_2000", "SEARCHLINE_EXCEL"]
    assert len(manifest["active_documents"]) == 2
    by_family = {d["family"]: d for d in manifest["active_documents"]}
    assert set(by_family) == {"SAN_2000", "SEARCHLINE_EXCEL"}

    # Page cap explicitness
    assert by_family["SAN_2000"]["pages"]["total"] == 9
    assert by_family["SAN_2000"]["pages"]["indexed"] == 9
    assert by_family["SAN_2000"]["pages"]["explicit_override"] is False
    assert by_family["SEARCHLINE_EXCEL"]["pages"]["total"] == 110
    assert by_family["SEARCHLINE_EXCEL"]["pages"]["indexed"] == 110
    assert by_family["SEARCHLINE_EXCEL"]["pages"]["explicit_override"] is True

    # Equipment ID alignment with P03 demo DB
    assert by_family["SAN_2000"]["equipment_ids_p03"] == ["SAN-LAB-2000"]
    assert by_family["SEARCHLINE_EXCEL"]["equipment_ids_p03"] == ["DEMO-GAZ-001", "DEMO-GAZ-002"]

    # Redistribution label and legacy history
    for doc in manifest["active_documents"]:
        assert doc["redistribution_status"] == REDISTRIBUTION_LOCAL_ONLY
        assert doc["equipment_type"] not in LEGACY_VALIDATION_TAGS
        assert "local_maintenance_validation" in doc["equipment_type_history"]
        assert "bytes" not in doc and "content" not in doc

    # Excluded out-of-family documents retained as evidence history
    excluded_shas = {d["sha256"] for d in manifest["excluded_documents"]}
    assert "eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391" in excluded_shas  # Honeywell FFM
    assert "c370dbd7c16a6471a3c5f9f561645d6882f19e467ddf25a32f86fc95b2cfac30" in excluded_shas  # Series 3000 MkII
    assert "b10aef12d4925774e79a3a58816a939ef322a045050ab4808d97de54f2237839" in excluded_shas  # MK V unregistered
    assert len(manifest["qualification_fixtures_excluded"]) == 13

    # Visual encoder honesty
    ve = manifest["visual_encoder"]
    assert ve["actual_indexing_encoder"] == "openai/clip-vit-base-patch32"
    assert ve["actual_query_text_encoder"] == "sentence-transformers/clip-ViT-B-32-multilingual-v1"


def test_validator_rejects_third_family_legacy_tag_and_silent_truncation():
    manifest = _require_manifest()

    bad_family = deepcopy(manifest)
    bad_family["families"].append("SERIES_3000_MKII")
    assert any("families must be exactly" in e for e in validate_manifest(bad_family, verify_hashes=False))

    bad_tag = deepcopy(manifest)
    bad_tag["active_documents"][0]["equipment_type"] = "local_maintenance_validation"
    assert any("legacy validation tag" in e for e in validate_manifest(bad_tag, verify_hashes=False))

    bad_trunc = deepcopy(manifest)
    bad_trunc["active_documents"][1]["pages"]["indexed"] = 50
    assert any("silent truncation" in e for e in validate_manifest(bad_trunc, verify_hashes=False))

    bad_bytes = deepcopy(manifest)
    bad_bytes["active_documents"][0]["bytes"] = b"raw-pdf"
    assert any("document bytes" in e for e in validate_manifest(bad_bytes, verify_hashes=False))

    bad_leak = deepcopy(manifest)
    bad_leak["excluded_documents"][0]["sha256"] = bad_leak["active_documents"][0]["sha256"]
    assert any("also appears in active_documents" in e for e in validate_manifest(bad_leak, verify_hashes=False))
