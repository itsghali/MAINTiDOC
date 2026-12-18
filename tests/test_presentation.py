"""Presentation-only interactions and fail-closed source/evidence checks."""
import json
from pathlib import Path
import shutil
import sys

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/phase1"))
from presentation_data import SOURCE_SHA, BUNDLE, EVIDENCE, SOURCE, PresentationError, digest, extracted_figure, load_bundle

pytestmark = pytest.mark.requires_local_assets(kind="manuals")


@pytest.fixture
def publication(tmp_path):
    for relative in [BUNDLE, str(Path(BUNDLE).with_suffix(".sha256")), SOURCE, *EVIDENCE]:
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, destination)
    return tmp_path


@pytest.mark.parametrize("target,error", [(BUNDLE, "ALTERED_EXPORT"),
                                          (SOURCE, "ALTERED_SOURCE"),
                                          (EVIDENCE[2], "ALTERED_EVIDENCE")])
def test_altered_publication_is_not_displayed(publication, target, error):
    with (publication / target).open("ab") as file:
        file.write(b" ")
    with pytest.raises(PresentationError, match=error):
        load_bundle(publication)


def test_missing_publication_has_preparation_message(tmp_path):
    with pytest.raises(PresentationError, match="MISSING_EXPORT"):
        load_bundle(tmp_path)


def test_cross_generation_point_is_rejected_even_with_updated_export_checksum(publication):
    path = publication / BUNDLE
    value = json.loads(path.read_text(encoding="utf-8"))
    value["elements"][0]["point_id"] = "another-generation"
    path.write_text(json.dumps(value), encoding="utf-8")
    path.with_suffix(".sha256").write_text(digest(path.read_bytes()), encoding="utf-8")
    with pytest.raises(PresentationError, match="ALTERED_EXPORT"):
        load_bundle(publication)


def test_single_page_explores_source_table_image_and_matching_index():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    at.selectbox(key="active_manual").set_value(SOURCE_SHA).run()
    at.checkbox(key="show_document_details").check().run()
    assert not at.exception
    assert "MaintiDoc" in [title.value for title in at.title]
    assert [m.value for m in at.metric[:4]] == ["76", "1 641", "1 457", "184"]
    assert at.selectbox(key="element_type").value == "paragraph"
    assert at.dataframe[-1].value.iloc[0]["Dimension"] == 1024
    at.selectbox(key="element_type").set_value("table").run()
    at.selectbox(key="page_number").set_value(7).run()
    assert not at.exception
    assert at.dataframe[-1].value.iloc[0]["Page"] == 7
    bundle, _ = load_bundle()
    figure_page = next(e["page"] for e in bundle["elements"] if e["element_type"] == "figure")
    at.selectbox(key="element_type").set_value("figure").run()
    at.selectbox(key="page_number").set_value(figure_page).run()
    assert not at.exception
    assert at.dataframe[-1].value.iloc[0]["Dimension"] == 512
    assert at.dataframe[-1].value.iloc[0]["Collection"] == "maintidoc_visual_assets"
    at.selectbox(key="element_type").set_value("paragraph").run()
    at.selectbox(key="page_number").set_value(1).run()
    assert not at.exception
    assert at.dataframe[-1].value.iloc[0]["Page"] == 1
    assert at.dataframe[-1].value.iloc[0]["Dimension"] == 1024
    assert sum(title.value == "MaintiDoc" for title in at.title) == 1


def test_project_sidebar_and_lexical_inventory_filter():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception
    assert not at.metric and not at.dataframe
    assert not at.sidebar.subheader and not at.sidebar.slider and not at.sidebar.text_input
    assert not any('Configuration du projet' in h.value for h in at.sidebar.subheader)
    at.selectbox(key="active_manual").set_value(SOURCE_SHA).run()
    at.checkbox(key="show_document_details").check().run()
    at.text_input(key="inventory_filter").set_value("p7-table-111").run()
    assert not at.exception
    table = at.dataframe[0].value
    assert len(table) == 1 and table.iloc[0]["Élément"] == "p7-table-111"
    at.text_input(key="inventory_filter").set_value("no-such-inventory-entry-20261105").run()
    assert not at.exception
    assert any("Aucun élément" in message.value for message in at.info)


def test_type_selection_spans_all_pages_and_moves_to_matching_pages():
    bundle, _ = load_bundle()
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception
    at.selectbox(key="active_manual").set_value(SOURCE_SHA).run()
    at.checkbox(key="show_document_details").check().run()
    assert at.selectbox(key="page_number").value == 1
    at.selectbox(key="page_number").set_value(19).run()
    assert "Tableau (4)" in at.selectbox(key="element_type").options
    assert "Image extraite (108)" in at.selectbox(key="element_type").options
    for kind, dimension in [("table", 1024), ("figure", 512), ("page", 512)]:
        at.selectbox(key="element_type").set_value(kind).run()
        pages = sorted({e["page"] for e in bundle["elements"] if e["element_type"] == kind})
        assert not at.exception
        assert at.selectbox(key="page_number").options == [f"Page {page}" for page in pages]
        assert at.selectbox(key="page_number").value == pages[0]
        at.selectbox(key="page_number").set_value(pages[-1]).run()
        assert not at.exception
        row = at.dataframe[-1].value.iloc[0]
        assert row["Page"] == pages[-1] and row["Dimension"] == dimension


def test_displayed_embedded_image_is_the_original_extracted_asset():
    bundle, source = load_bundle()
    element = next(e for e in bundle["elements"] if e["element_type"] == "figure")
    raw = extracted_figure(source, element["page"], element["asset_sha256"])
    assert digest(raw) == element["asset_sha256"]
    with pytest.raises(PresentationError, match="INVALID_EXPORT"):
        extracted_figure(source, element["page"], "0" * 64)
