"""Local source-mapping controls. No benchmark data or models needed."""
import json

import pytest

from scripts.phase6.rt08_corpus import checked, digest, map_questions, resolve, spans


def test_multiblock_offsets_and_line_breaks():
    page = [{"id": "a", "text": "prefix 1 R-4 co\u00ad ver"},
            {"id": "b", "text": "(pack) other"}]
    assert spans(page, "1\nR-4\ncover (pack)") == [("a", 7, len(page[0]["text"])), ("b", 0, 6)]
    assert spans(page, "1 R-4 case") == []


def test_duplicate_spans_not_inferred():
    page = [{"id": "a", "text": "cover cover"}]
    assert spans(page, "cover") == []


def test_strict_source_and_passage_binding():
    label = dict(source="manual", source_sha256="h", page=3, block=0, start=2, end=5,
                 text_sha256=digest("R-4"))
    parents = {("manual", 3, 0): dict(id="p", text="1 R-4 cover", source_sha256="h")}
    links = {("p", 2, 5): ["child"], ("p", 0, 5): ["wrong"]}
    assert resolve(label, parents, links) == ["p", "child"]
    for change in (dict(source_sha256="other"), dict(start=-1), dict(page=1), dict(block=1),
                   dict(text_sha256=digest("R-3")), dict(end=6), dict(end=99)):
        assert resolve(label | change, parents, links) == []


def test_manifest_drift_refused(tmp_path):
    path = tmp_path / "input"
    path.write_bytes(b"new")
    with pytest.raises(ValueError, match="Digest mismatch"):
        checked(path, digest("original"))


def test_keep_unmapped_questions_and_reject_conflicting_labels(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.phase6.rt08_corpus.S2", tmp_path)
    label = dict(source="m", source_sha256="h", page=1, block=2, text_sha256=digest("row"))
    first = dict(id="1", split="test", question="Q", family="f", question_language="en",
                 expected_answer="A", answer_anchor="x", positive=label, hard_negative=label,
                 review="pending")
    manifest = dict(split_by_source={"m": "test"}, group_by_source={"m": "f"},
                    unique_questions_by_partition={"test": 1})

    def run(answer):
        text = "\n".join(map(json.dumps, (first, first | dict(id="2", expected_answer=answer))))
        (tmp_path / "test.jsonl").write_bytes(text.encode())
        manifest["partitions"] = {"test": dict(file="test.jsonl", sha256=digest(text), triplets=2)}
        summary = {}
        rows = map_questions(manifest, {}, [], summary)
        assert len(rows) == 1 and rows[0]["triplet_ids"] == ["1", "2"]
        assert rows[0]["positive_ids"] == [] and summary["unmapped"] == ["1"]

    run("A")
    with pytest.raises(ValueError, match="Conflicting"):
        run("B")
