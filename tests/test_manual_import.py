"""PDF source import using real manuals; copies stay in pytest temp directories."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pymupdf
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/phase1"))
import manual_import as imports
from presentation_data import SOURCE

pytestmark = pytest.mark.requires_local_assets(kind="manuals")


@pytest.fixture(scope="module")
def source_pdf():
    return next((ROOT / imports.MAINTENANCE).glob("11065*.pdf")).read_bytes()


def test_real_pdf_is_saved_exactly_and_duplicate_is_a_noop(tmp_path, source_pdf):
    first = imports.register_pdf(source_pdf, "../../manual.pdf", True, tmp_path, family="SEARCHLINE_EXCEL")
    assert first["created"] and first["document"]["pages"] == 110
    assert first["document"]["original_filename"] == "manual.pdf"
    assert first["document"]["family"] == "SEARCHLINE_EXCEL"
    assert first["document"]["equipment_type"] == "SEARCHLINE_EXCEL"
    assert first["document"]["status"] == "SOURCE_REGISTERED_NOT_INGESTED_NOT_INDEXED"
    assert first["document"]["authorized_groups"] is None
    assert imports.read_registered_source(first["document"], tmp_path) == source_pdf
    catalogue = tmp_path / imports.MAINTENANCE / "catalogue.json"
    before = catalogue.read_bytes()
    second = imports.register_pdf(source_pdf, "renamed.pdf", True, tmp_path, family="SEARCHLINE_EXCEL")
    assert not second["created"] and catalogue.read_bytes() == before
    assert len(list((tmp_path / imports.MAINTENANCE / "imports").glob("*.pdf"))) == 1


def test_same_filename_preserves_both_sources_and_catalogue_history(tmp_path, source_pdf):
    first = imports.register_pdf(source_pdf, "manual.pdf", True, tmp_path, family="SEARCHLINE_EXCEL")
    catalogue = tmp_path / imports.MAINTENANCE / "catalogue.json"
    before = catalogue.read_bytes()
    other = (ROOT / SOURCE).read_bytes()
    second = imports.register_pdf(other, "manual.pdf", True, tmp_path, family="SAN_2000")
    assert first["document"]["path"] != second["document"]["path"]
    assert imports.read_registered_source(first["document"], tmp_path) == source_pdf
    assert imports.read_registered_source(second["document"], tmp_path) == other
    assert len(json.loads(catalogue.read_text(encoding="utf-8"))["documents"]) == 2
    history = list((catalogue.parent / "catalogue_history").glob("*.json"))
    assert len(history) == 1 and history[0].read_bytes() == before


def test_no_authorization_means_no_write(tmp_path, source_pdf):
    with pytest.raises(imports.ManualImportError, match="AUTHORIZATION_REQUIRED"):
        imports.register_pdf(source_pdf, "manual.pdf", False, tmp_path, family="SEARCHLINE_EXCEL")
    assert not (tmp_path / imports.MAINTENANCE).exists()


def test_missing_or_invalid_family_is_refused_server_side(tmp_path, source_pdf):
    with pytest.raises(imports.ManualImportError, match="FAMILY_REQUIRED"):
        imports.register_pdf(source_pdf, "manual.pdf", True, tmp_path)
    with pytest.raises(imports.ManualImportError, match="FAMILY_REQUIRED"):
        imports.register_pdf(source_pdf, "manual.pdf", True, tmp_path, family="")
    with pytest.raises(imports.ManualImportError, match="INVALID_FAMILY"):
        imports.register_pdf(source_pdf, "manual.pdf", True, tmp_path, family="SERIES_3000_MKII")
    assert not (tmp_path / imports.MAINTENANCE).exists()


def test_new_pdf_with_unknown_sha_accepts_explicit_family(tmp_path, source_pdf):
    from maintidoc.corpus_manifest import equipment_type_for_document
    assert equipment_type_for_document({"sha256": "a" * 64, "equipment_type": "SAN_2000"}) == "SAN_2000"
    assert equipment_type_for_document({"sha256": "b" * 64, "equipment_type": "SEARCHLINE_EXCEL"}) == "SEARCHLINE_EXCEL"
    assert equipment_type_for_document({"sha256": "c" * 64}) is None


def test_truncated_real_source_is_rejected(tmp_path, source_pdf):
    with pytest.raises(imports.ManualImportError, match="INVALID_PDF"):
        imports.register_pdf(source_pdf[:100], "manual.pdf", True, tmp_path, family="SEARCHLINE_EXCEL")
    assert not (tmp_path / imports.MAINTENANCE).exists()


def test_password_protected_copy_is_rejected(tmp_path, source_pdf):
    with pymupdf.open(stream=source_pdf, filetype="pdf") as document:
        protected = document.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256,
                                      user_pw="local-test-user", owner_pw="local-test-owner")
    with pytest.raises(imports.ManualImportError, match="INVALID_PDF"):
        imports.register_pdf(protected, "protected-control-copy.pdf", True, tmp_path, family="SEARCHLINE_EXCEL")
    assert not (tmp_path / imports.MAINTENANCE).exists()


@pytest.mark.parametrize("setting,value,error", [("MAX_BYTES", 100, "TOO_LARGE"),
                                                 ("MAX_PAGES", 100, "TOO_MANY_PAGES"),
                                                 ("MAX_RENDER_PIXELS", 1, "PAGE_TOO_LARGE")])
def test_import_bounds(tmp_path, source_pdf, monkeypatch, setting, value, error):
    monkeypatch.setattr(imports, setting, value)
    with pytest.raises(imports.ManualImportError, match=error):
        imports.register_pdf(source_pdf, "manual.pdf", True, tmp_path, family="SEARCHLINE_EXCEL")
    assert not (tmp_path / imports.MAINTENANCE).exists()


def test_corrupted_existing_source_is_not_overwritten(tmp_path, source_pdf):
    result = imports.register_pdf(source_pdf, "manual.pdf", True, tmp_path, family="SEARCHLINE_EXCEL")
    path = tmp_path / result["document"]["path"]
    path.write_bytes(source_pdf + b" ")
    with pytest.raises(imports.ManualImportError, match="SOURCE_MISMATCH"):
        imports.register_pdf(source_pdf, "manual.pdf", True, tmp_path, family="SEARCHLINE_EXCEL")
    assert path.read_bytes() == source_pdf + b" "


def test_preview_path_is_confined_to_corpus(tmp_path):
    with pytest.raises(imports.ManualImportError, match="SOURCE_MISMATCH"):
        imports.read_registered_source({"path": "../outside.pdf", "sha256": "0" * 64}, tmp_path)


def test_concurrent_import_refuses_held_catalogue_lock(tmp_path, source_pdf):
    with imports.catalogue_lock(tmp_path / imports.MAINTENANCE):
        with pytest.raises(imports.ManualImportError, match="BUSY"):
            imports.register_pdf(source_pdf, "manual.pdf", True, tmp_path, family="SEARCHLINE_EXCEL")
    assert not (tmp_path / imports.MAINTENANCE / "catalogue.json").exists()


def test_single_upload_control_requires_a_file():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception and len(at.get("file_uploader")) == 1
    at.checkbox(key="file_usage_authorized").check().run()
    assert not at.exception
    assert "last_manual_import" not in at.session_state


def test_form_submission_refuses_pdf_without_family(tmp_path, source_pdf, monkeypatch):
    import streamlit as st
    import manual_processing
    calls = []
    monkeypatch.setattr(manual_processing, "state", lambda *args, **kwargs: None)
    monkeypatch.setattr(manual_processing, "process", lambda document, with_index=True: calls.append(document) or {"status": "INDEXED"})
    upload = SimpleNamespace(name="Searchline-no-family.pdf", getvalue=lambda: source_pdf)
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    at.checkbox(key="file_usage_authorized").check().run()
    assert not at.exception
    assert not calls
    assert not (tmp_path / imports.MAINTENANCE).exists()
    assert any("famille" in item.value.lower() for item in at.error), [item.value for item in at.error]


def test_form_submission_registers_and_previews_real_pdf(tmp_path, source_pdf, monkeypatch):
    import streamlit as st
    import manual_processing
    monkeypatch.setattr(manual_processing, "state", lambda *args, **kwargs: None)
    calls = []
    monkeypatch.setattr(manual_processing, "process", lambda document, with_index=True: calls.append((document["sha256"], with_index)) or {"status": "INDEXED"})
    original_register = imports.register_pdf
    original_read = imports.read_registered_source
    upload = SimpleNamespace(name="Searchline-local-review.pdf", getvalue=lambda: source_pdf)
    # AppTest does not drive the OS chooser; inject only its UploadedFile return value.
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    monkeypatch.setattr(imports, "register_pdf", lambda raw, name, authorized, **kw: original_register(raw, name, authorized, tmp_path, **kw))
    monkeypatch.setattr(imports, "read_registered_source", lambda document: original_read(document, tmp_path))
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    at.selectbox(key="import_equipment_family").set_value("SEARCHLINE_EXCEL").run()
    # Submit the checkbox value with the form, as the browser does (one rerun).
    at.checkbox(key="file_usage_authorized").check()
    at.checkbox(key="file_usage_authorized").check().run()
    assert not at.exception
    assert any("PDF ajouté" in item.value for item in at.success), ([item.value for item in at.error], [item.value for item in at.warning])
    assert calls == [(at.session_state["last_manual_import"]["document"]["sha256"], True)]
    assert any("indexation terminées" in item.value for item in at.success)
    catalogue = tmp_path / imports.MAINTENANCE / "catalogue.json"
    before = catalogue.read_bytes()
    at.run()
    assert len(calls) == 1  # No ingestion replay on an unrelated rerun.
    assert json.loads(before)["documents"][0]["pages"] == 110
    assert json.loads(before)["documents"][0]["family"] == "SEARCHLINE_EXCEL"
    del at.session_state["last_file_attempt"]
    at.run()
    assert not at.exception and catalogue.read_bytes() == before
    assert any("déjà présent" in item.value for item in at.success)
