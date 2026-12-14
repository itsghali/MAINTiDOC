from copy import deepcopy

import pytest

from maintidoc.assistant.rerank_representation import reranker_text
from maintidoc.ingestion.model import IngestionError


@pytest.fixture
def element():
    return {
        "element_type": "paragraph",
        "chunk_kind": "catalogue_record",
        "page": 55,
        "text": "7\n54005\nLentille",
        "normalized_text": "7\n54005\nLentille",
        "section_anchor": {"page": 55, "text": "5400"}
    }


@pytest.fixture
def contextual():
    return {
        "config": {
            "schema_revision": "s2-context-v1",
            "representation_policy": "catalogue-context-v1"
        }
    }


@pytest.fixture
def profile():
    return {
        "title": "Honeywell",
        "excerpts": [{"text": "Respiratory protection"}]
    }


def test_legacy_raw_unchanged(element):
    assert reranker_text(element, {"config": {}}) == element["text"]


def test_legacy_corpus_unchanged(element, profile):
    assert reranker_text(
        element, {"config": {}}, profile
    ) == (
        "Honeywell\nRespiratory protection\n"
        "PASSAGE ORIGINAL:\n" + element["text"]
    )


def test_contextual_policy(element, contextual):
    assert reranker_text(element, contextual) == (
        "Section : 5400\n" + element["text"]
    )


def test_contextual_avoids_long_profile(
    element, contextual, profile
):
    assert reranker_text(
        element, contextual, profile
    ) == reranker_text(element, contextual)


def test_original_payload_preserved(element, contextual):
    before = deepcopy(element)

    reranker_text(element, contextual)

    assert element == before


def test_cross_page_context_not_added(element, contextual):
    element["section_anchor"]["page"] = 54

    assert reranker_text(
        element, contextual
    ) == element["text"]


def test_unknown_policy_refused(element):
    with pytest.raises(IngestionError, match="INVALID_CONFIG"):
        reranker_text(element, {
            "config": {
                "schema_revision": "s2-context-v1",
                "representation_policy": "unknown"
            }
        })


def test_missing_context_policy_refused(element):
    with pytest.raises(IngestionError, match="INVALID_CONFIG"):
        reranker_text(element, {
            "config": {
                "schema_revision": "s2-context-v1"
            }
        })


def test_invalid_normalization_refused(element, contextual):
    element["normalized_text"] = "incorrect reference"

    with pytest.raises(
        IngestionError, match="CONSISTENCY_FAILED"
    ):
        reranker_text(element, contextual)
