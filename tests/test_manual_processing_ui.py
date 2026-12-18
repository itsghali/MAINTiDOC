"""Regressions for selecting an imported source without showing another manual."""
from pathlib import Path
import sys

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/phase1"))
import manual_processing as processing
from manual_import import ManualImportError
from maintidoc.ingestion.model import IngestionError


@pytest.fixture
def source():
    return next(d for d in processing.documents() if d["pages"] == 110)


@pytest.mark.requires_local_assets(kind="manuals")
def test_new_source_does_not_show_reference_manual_points(source, monkeypatch):
    monkeypatch.setattr(processing, "state", lambda *args, **kwargs: None)
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    at.selectbox(key="active_manual").set_value(source["sha256"]).run()
    assert not at.exception
    at.checkbox(key="show_document_details").check().run()
    assert at.number_input(key="page_number").max == 110
    assert len(at.metric) == 0 and len(at.dataframe) == 0
    assert any("Ce manuel est sélectionné" in item.value for item in at.info)


@pytest.mark.requires_local_assets(kind="manuals")
def test_current_source_failure_does_not_fall_back_to_old_export(source, monkeypatch):
    def unavailable(*args, **kwargs):
        raise IngestionError("STORAGE_UNAVAILABLE")
    monkeypatch.setattr(processing, "load_live", unavailable)
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30)
    at.session_state["active_manual"] = source["sha256"]
    at.run()
    at.selectbox(key="active_manual").set_value(source["sha256"]).run()
    at.checkbox(key="show_document_details").check().run()
    assert not at.exception and len(at.metric) == 0
    assert any("résultats d’un autre manuel" in item.value for item in at.error)


@pytest.mark.requires_local_assets(kind="manuals")
def test_processing_action_receives_the_selected_source(source, monkeypatch):
    calls = []
    def run(document, with_index=True):
        calls.append((document["sha256"], with_index))
        return {"status": "INDEXED"}
    monkeypatch.setattr(processing, "process", run)
    monkeypatch.setattr(processing, "state", lambda *args, **kwargs: None)
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    at.selectbox(key="active_manual").set_value(source["sha256"]).run()
    next(b for b in at.button if b.label == "Réessayer la préparation du manuel").click().run()
    assert not at.exception
    assert calls == [(source["sha256"], True)]


@pytest.mark.requires_local_assets(kind="manuals")
def test_action_uses_registry_pages_instead_of_caller_metadata(source):
    caller = dict(source, pages=1, path="../incorrect.pdf")
    current = processing.current_document(caller)
    assert current["pages"] == 110 and current["path"] == source["path"]


def test_processing_state_path_cannot_escape_workspace(tmp_path):
    with pytest.raises(ManualImportError, match="INVALID_CATALOGUE"):
        processing.job_directory({"sha256": "../outside"}, tmp_path)


@pytest.mark.requires_local_assets(kind="manuals")
def test_current_reference_view_never_substitutes_historical_evidence(monkeypatch):
    def unavailable(*args, **kwargs):
        raise IngestionError("STORAGE_UNAVAILABLE")
    monkeypatch.setattr(processing, "load_live", unavailable)
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception
    assert not at.metric
    from presentation_data import SOURCE_SHA
    at.selectbox(key="active_manual").set_value(SOURCE_SHA).run()
    at.checkbox(key="show_document_details").check().run()
    assert [m.value for m in at.metric[:4]] == ["76", "1 641", "1 457", "184"]
    at.radio(key="reference_view").set_value("Traitement local actuel").run()
    assert not at.exception and len(at.metric) == 0
    assert any("résultats d’un autre manuel" in item.value for item in at.error)
