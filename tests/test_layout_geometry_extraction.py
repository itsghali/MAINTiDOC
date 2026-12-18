"""Generic borderless-table and vector-region extraction on generated PDFs (CHG-0326).

The PDFs are synthesized here; no project manual or qualification fixture is used.
"""
import time

import pymupdf
import pytest

from maintidoc.ingestion.model import Config
from maintidoc.ingestion.page_cpu import prepare_page
from maintidoc.ingestion.table_geometry import detect_borderless_tables
from maintidoc.ingestion.vector_geometry import detect_vector_region

COLUMNS = (50, 170, 290, 410)


def _pdf(rows, pitch, drawings=False, lines=()):
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    y = 100
    for row in rows:
        for x, value in zip(COLUMNS, row):
            page.insert_text((x, y), value, fontsize=11)
        y += pitch
    for x, y_line, text in lines:
        page.insert_text((x, y_line), text, fontsize=11)
    if drawings:
        page.draw_rect(pymupdf.Rect(300, 500, 420, 600))
        page.draw_line((300, 550), (420, 550))
    return doc


TABLE = [["Unit", "Gap", "Warm-up", "Cycle"],
         ["Alpha", "11 mm", "3 s", "15 s"],
         ["Beta", "19 mm", "6 s", "22 s"],
         ["Gamma", "25 mm", "4 s", "29 s"]]


@pytest.mark.parametrize("pitch", [16, 32])  # dense rows and rows separated by a blank line
def test_borderless_table_rows_keep_their_header(pitch):
    with _pdf(TABLE, pitch) as doc:
        tables = detect_borderless_tables(doc[0].get_text("words"))
    assert len(tables) == 1
    assert tables[0]["cells"] == TABLE
    assert len(tables[0]["cell_bboxes"]) == len(TABLE)


def test_prose_with_blank_lines_is_not_a_table():
    prose = [(50, 100 + 32 * i, text) for i, text in enumerate([
        "Check the supply voltage before any intervention on the unit.",
        "Record the measured values in the maintenance register.",
        "Contact the qualified technician if the alarm persists.",
        "Keep the documentation with the equipment at all times."])]
    with _pdf([], 0, lines=prose) as doc:
        assert detect_borderless_tables(doc[0].get_text("words")) == []


def test_two_column_glossary_is_not_a_table():
    rows = [["Term", "Meaning"], ["MTBF", "Mean time between failures"],
            ["MTTR", "Mean time to repair"], ["PM", "Preventive maintenance"]]
    with _pdf(rows, 16) as doc:
        assert detect_borderless_tables(doc[0].get_text("words")) == []


def test_enhanced_layout_adds_borderless_table_only_when_enabled():
    with _pdf(TABLE, 32, drawings=True) as doc:
        legacy = prepare_page(doc, doc[0], Config(max_pages=5), time.monotonic() + 60)
        enhanced = prepare_page(doc, doc[0], Config(max_pages=5, enhanced_layout=True),
                                time.monotonic() + 60)
    assert not any(t.get("table_detection") for t in legacy["tables"])
    assert "vector_candidates" not in legacy
    borderless = [t for t in enhanced["tables"] if t.get("table_detection") == "borderless_geometry"]
    assert [t["cells"] for t in borderless] == [TABLE]
    (candidate,) = enhanced["vector_candidates"]
    assert candidate["mode"] == "REGION_CROP" and candidate["verified"] is False
    assert candidate["auto_publish"] is False and candidate["image"].startswith(b"\x89PNG")


def test_vector_region_modes():
    page = [0, 0, 600, 800]
    assert detect_vector_region([], page) is None
    small = detect_vector_region([{"bbox": [100, 100, 200, 200], "operations": 3}], page)
    assert small["mode"] == "REGION_CROP" and small["bbox"] == [98, 98, 202, 202]
    full = detect_vector_region([{"bbox": [0, 0, 600, 800], "operations": 1}], page)
    assert full["mode"] == "PAGE_FALLBACK" and full["bbox"] == page
    ignored = detect_vector_region([{"bbox": [float("nan"), 0, 1, 1], "operations": 1},
                                    {"bbox": [1, 1, 2, 2], "operations": 0}], page)
    assert ignored is None
    with pytest.raises(ValueError):
        detect_vector_region([], [0, 0, 0, 0])


def test_regional_ocr_preserves_page_evidence_and_ignores_decoration(tmp_path, monkeypatch):
    import base64
    from maintidoc.ingestion import worker
    from maintidoc.ingestion.model import digest

    with pymupdf.open() as raster:
        picture = raster.new_page(width=240, height=90)
        picture.insert_text((12, 28), "Voltage: 240 V", fontsize=15)
        picture.insert_text((12, 56), "Temperature: 65 C", fontsize=15)
        scan = picture.get_pixmap(dpi=160).tobytes("png")
        picture = raster.new_page(width=240, height=90)
        picture.draw_rect((10, 10, 200, 70), fill=(0.2, 0.5, 0.8))
        decoration = picture.get_pixmap(dpi=160).tobytes("png")

    path = tmp_path / "mixed.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=440, height=520)
        page.insert_text((30, 30), "Control cabinet measurements and instructions")
        page.insert_image((30, 80, 270, 170), stream=scan)
        page.insert_image((30, 180, 270, 270), stream=decoration)
        page.insert_text((30, 300), "Read the measurements before continuing")
        doc.save(path)

    calls = []

    def predict(png, config):
        calls.append(png)
        line = {"geometry": ((0.05, 0.16), (0.53, 0.33)), "words": [{"value": "Voltage: 240 V"}]}
        return {"pages": [{"blocks": [{"lines": [line, line]}]}]}, {}

    monkeypatch.setattr(worker, "ocr_image", predict)
    result = worker.extract(path, Config(optimized_extraction=True))
    assert len(calls) == 1
    paragraphs = [item for item in result["elements"] if item["element_type"] in {"paragraph", "ocr_text"}]
    assert [item["extraction_method"] for item in paragraphs] == ["native", "doctr", "native"]
    regional = paragraphs[1]
    assert regional["text"] == "Voltage: 240 V"
    assert regional["parent_element_id"] == result["elements"][0]["element_id"]
    assert regional["bbox"] == pytest.approx((42, 94.4, 157.2, 109.7), abs=0.6)
    assert regional["asset_sha256"] == digest(calls[0])
    assert base64.b64decode(result["artifacts"][regional["asset"]]) == calls[0]
