from copy import deepcopy

import pytest

from maintidoc.chunk_representation import (
    embedding_text,
    RAW_POLICY,
    CANDIDATE_POLICY,
)


def record():
    return {
        "element_type": "paragraph",
        "chunk_kind": "catalogue_record",
        "page": 55,
        "text": "7\n54005\nLentille",
        "normalized_text": "7\n54005\nLentille",
        "section_anchor": {"page": 55, "text": "5400"},
        "authorized_groups": ["fixture_a"],
        "source_element_id": "parent-1",
        "parent_char_start": 0,
        "parent_char_end": 16,
    }


def test_raw_default():
    e = record()
    assert embedding_text(e) == e["text"]


def test_catalogue_context():
    e = record()
    assert embedding_text(e, CANDIDATE_POLICY) == (
        "Section : 5400\n7\n54005\nLentille"
    )


def test_source_immutability():
    e = record()
    before = deepcopy(e)
    embedding_text(e, CANDIDATE_POLICY)
    assert e == before


def test_cross_page_context_not_added():
    e = record()
    e["section_anchor"]["page"] = 54
    assert embedding_text(e, CANDIDATE_POLICY) == e["text"]


def test_non_catalogue_context_not_added():
    e = record()
    e.pop("chunk_kind")
    assert embedding_text(e, CANDIDATE_POLICY) == e["text"]


@pytest.mark.parametrize("anchor", [None, {}, {"text": ""}])
def test_missing_context(anchor):
    e = record()
    e["section_anchor"] = anchor
    assert embedding_text(e, CANDIDATE_POLICY) == e["text"]


def test_normalization():
    e = {
        "text": "Pression : 5\u00a0bar",
        "normalized_text": "Pression : 5 bar",
    }
    assert embedding_text(e, CANDIDATE_POLICY) == (
        "Pression : 5 bar"
    )
    assert embedding_text(e, RAW_POLICY) == e["text"]


def test_invalid_normalization_refused():
    e = record()
    e["normalized_text"] = "WRONG REFERENCE"

    with pytest.raises(ValueError, match="INVALID_NORMALIZED_TEXT"):
        embedding_text(e, CANDIDATE_POLICY)


def test_table_preserved():
    e = {
        "element_type": "table",
        "text": "Pression | 5 bar",
        "table_quality": {
            "status": "REVIEW_REQUIRED",
            "verified": False,
        },
    }
    before = deepcopy(e)
    assert embedding_text(e, CANDIDATE_POLICY) == e["text"]
    assert e == before


def test_ocr_quality_preserved():
    e = {
        "element_type": "ocr_text",
        "text": "Reference : 54005",
        "ocr_quality": "UNVERIFIED_OCR",
    }
    before = deepcopy(e)
    assert embedding_text(e, CANDIDATE_POLICY) == e["text"]
    assert e == before


def test_unknown_policy_refused():
    with pytest.raises(ValueError, match="UNKNOWN_CHUNK_POLICY"):
        embedding_text(record(), "unknown")


def test_deterministic():
    e = record()
    assert embedding_text(e, CANDIDATE_POLICY) == (
        embedding_text(deepcopy(e), CANDIDATE_POLICY)
    )
