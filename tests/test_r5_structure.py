from dataclasses import replace
from pathlib import Path
import sys

import pymupdf
import pytest

from maintidoc.chunk_representation import STRUCTURE_POLICY, embedding_text
from maintidoc.ingestion.model import Config, IngestionError
from maintidoc.ingestion.structure import SCHEMA, expand_context, native_units, split_repeated_tables
from maintidoc.ingestion.worker import extract

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/phase7/recovery"))
from r5_fixtures import make_fixtures


@pytest.fixture
def inputs(tmp_path):
    return make_fixtures(tmp_path)


def candidate():
    return Config(schema_revision=SCHEMA, enhanced_layout=True, structural_catalogue_rows=True)


def test_structural_profile_requires_layout():
    with pytest.raises(IngestionError, match="INVALID_CONFIG"):
        replace(candidate(), enhanced_layout=False).validate()


def test_column_order_table_rows_and_banners(inputs):
    pages = extract(inputs["mx"], candidate())["elements"]
    text = sorted([e for e in pages if e.get("reading_order") is not None and e["page"] == 1],
                  key=lambda e: e["reading_order"])
    assert text[0]["chunk_kind"] == "banner"
    assert next(i for i, e in enumerate(text) if e["text"].startswith("2. Record")) < next(
        i for i, e in enumerate(text) if e["text"].startswith("MX-42")
    )
    rows = [e for e in pages if e.get("chunk_kind") == "table_row"]
    connector = next(row for row in rows if "REF-4107" in row["text"])
    assert connector["cells"] == ["Connector", "REF-4107", "MX-41"]
    assert connector["table_header"] == ["Component", "Reference", "Model"]
    assert connector["table_parent_id"] != connector["element_id"]
    assert "REF-4108" not in connector["text"]
    rendered = embedding_text(connector, STRUCTURE_POLICY)
    assert rendered.endswith(connector["text"])
    assert "Columns: Component | Reference | Model" in rendered
    steps = {e["step_number"]: e for e in pages if e.get("step_number")}
    assert steps[2]["next_element_id"] == steps[3]["element_id"]
    assert steps[1]["procedure_id"] == steps[3]["procedure_id"]


def test_inline_steps_and_original_identifier():
    paragraph = "1. Inspect non-standard REF-8227. 2. Retain 7 mm. 3. Note exceptions."
    line = {"spans": [{"text": paragraph, "size": 12}], "bbox": [40, 100, 300, 112]}
    block = {"type": 0, "bbox": line["bbox"], "lines": [line]}
    chunks = list(native_units([block], [], [0, 0, 500, 600], 1, 32))
    assert "".join(text for text, _, _ in chunks) == paragraph
    assert [item["step_number"] for _, _, item in chunks if item["step_number"]] == [1, 2, 3]
    assert chunks[1][2]["chunk_kind"] == "paragraph_continuation"
    assert any("REF-8227" in text for text, _, _ in chunks)


def test_rotated_coordinates_and_selective_ocr(inputs, monkeypatch):
    calls = []

    def ocr(image, config):
        calls.append(image)
        return {"pages": [{"blocks": [{"lines": [{
            "words": [{"value": "HX-917"}, {"value": "2,5 mm"}],
            "geometry": [[.1, .2], [.4, .25]],
        }]}]}]}, {"device": "fixture"}

    monkeypatch.setattr("maintidoc.ingestion.worker.ocr_image", ocr)
    report = extract(inputs["hx"], candidate())
    assert len(calls) == 1
    assert report["extraction"]["ocr"][0]["page"] == 3
    bride = next(e for e in report["elements"] if e.get("chunk_kind") == "table_row"
                 and "HX-815" in e["text"])
    assert bride["cells"] == ["Bride", "HX-815", "24"]
    with pymupdf.open(inputs["hx"]) as doc:
        rect = pymupdf.Rect(bride["bbox"]) * doc[1].derotation_matrix
        assert "HX-815" in doc[1].get_textbox(rect)
    tables = sorted((e for e in report["elements"] if e.get("chunk_kind") == "structured_table"),
                    key=lambda e: e["page"])
    assert tables[1]["table_series_id"] == tables[0]["table_series_id"]


def test_repeated_catalogue_headers_and_rows_are_independent():
    labels = ["Item", "Reference", "Description"] * 2
    rows = [labels, ["1", "AB-234", "Stem", "4", "AB-657", "Seal"]]
    boxes = [[[20 + 65 * i, 90 + 20 * j, 60 + 65 * i, 100 + 20 * j]
              for i in range(6)] for j in range(2)]
    table = dict(cells=rows, bbox=[20, 90, 385, 120], cell_bboxes=boxes, header_names=labels)
    panels = split_repeated_tables([table])
    assert [panel["cells"][1] for panel in panels] == [rows[1][:3], rows[1][3:]]
    assert all(panel["physical_table_bbox"] == table["bbox"] for panel in panels)


def test_context_expansion_bound_and_binding():
    binding = dict(document_id="d", version="v", generation_id="g", source_sha256="s",
                   authorized_groups=["allowed"])
    before = dict(binding, element_id="before", reading_order=1, page=1, text="Prerequisite")
    seed = dict(binding, element_id="seed", reading_order=2, page=1, text="Procedure",
                previous_element_id="before", next_element_id="after")
    after = dict(binding, element_id="after", reading_order=3, page=2, text="Continuation")
    wrong = dict(after, authorized_groups=["denied"])
    assert [e["element_id"] for e in expand_context(seed, [before, wrong])] == ["before", "seed"]
    assert [e["element_id"] for e in expand_context(seed, [before, after], max_items=3)] == [
        "before", "seed", "after"
    ]
    assert expand_context(seed, [before, after], max_chars=10) == [seed]
