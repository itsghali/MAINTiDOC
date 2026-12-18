from copy import deepcopy
from types import SimpleNamespace

import pytest

from maintidoc.ingestion.model import IngestionError
from maintidoc.assistant.reference_guard import (
    validate_reference_claims, build_catalogue_rows,
    stated_reference, row_reference
)


RAW = "7\n54005\nLens"


def evidence():
    return [{
        "evidence_id": "S1",
        "kind": "text",
        "element_id": "row-1",
        "page": 18,
        "text": RAW,
        "section_anchor": {"page": 18, "text": "5400"}
    }]


def answer(statement):
    return {
        "decision": "answer",
        "claims": [{
            "statement": statement,
            "source_id": "S1",
            "quote": RAW
        }]
    }


@pytest.mark.parametrize("statement", [
    "The part number for the lens is 54005.",
    "The part number for the lens of the 5400 respirator is 54005.",
    "La reference constructeur de la lentille est 54005.",
])
def test_correct_reference(statement):
    assert validate_reference_claims(
        answer(statement), evidence(), {"S1": RAW}
    ) == ["S1"]


@pytest.mark.parametrize("reference", [
    "80836A", "7", "5400", "540050"
])
def test_wrong_reference(reference):
    with pytest.raises(IngestionError) as error:
        validate_reference_claims(
            answer("The part number for the lens is " + reference),
            evidence(), {"S1": RAW}
        )

    assert error.value.code == "UNSUPPORTED_CITATION"


def test_reference_not_in_quote():
    value = answer("The part number for the lens is 54005.")
    value["claims"][0]["quote"] = "Lens"

    with pytest.raises(IngestionError):
        validate_reference_claims(value, evidence(), {"S1": RAW})


def test_unrecognized_grammar_is_not_bypass():
    with pytest.raises(IngestionError):
        validate_reference_claims(
            answer("54005 is the lens part number."),
            evidence(), {"S1": RAW}
        )


def test_multiple_claims_are_checked():
    value = answer("The part number for the lens is 54005.")
    second = deepcopy(value["claims"][0])
    second["statement"] = "The part number for the lens is 80836A."
    value["claims"].append(second)

    with pytest.raises(IngestionError):
        validate_reference_claims(value, evidence(), {"S1": RAW})


def test_reference_without_catalogue_authority():
    with pytest.raises(IngestionError):
        validate_reference_claims(
            answer("The part number for the lens is 54005."),
            evidence(), {}
        )


def test_authenticated_catalogue_mapping():
    source = {
        **evidence()[0],
        "chunk_kind": "catalogue_record"
    }

    chosen = [(SimpleNamespace(payload=deepcopy(source)), 1.0)]

    assert build_catalogue_rows(
        evidence(), [source], chosen
    ) == {"S1": RAW}


def test_forged_chunk_kind():
    source = {
        **evidence()[0],
        "chunk_kind": "paragraph"
    }

    forged = {
        **source,
        "chunk_kind": "catalogue_record"
    }

    with pytest.raises(IngestionError):
        build_catalogue_rows(
            evidence(), [source],
            [(SimpleNamespace(payload=forged), 1.0)]
        )


def test_forged_section():
    source = {
        **evidence()[0],
        "chunk_kind": "catalogue_record"
    }

    packet = evidence()
    packet[0]["section_anchor"]["text"] = "7600"

    with pytest.raises(IngestionError):
        build_catalogue_rows(
            packet, [source],
            [(SimpleNamespace(payload=source), 1.0)]
        )


def test_non_catalogue_text_not_promoted():
    source = {
        **evidence()[0],
        "chunk_kind": "paragraph"
    }

    assert build_catalogue_rows(
        evidence(), [source],
        [(SimpleNamespace(payload=source), 1.0)]
    ) == {}


def test_malformed_row():
    assert row_reference("7\nLens") is None
