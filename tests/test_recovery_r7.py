"""Negative controls for the recovery evidence-review boundary."""

import pytest
import json
import sys
from pathlib import Path

from maintidoc.assistant.grounding import (
    CONFLICT,
    NO_SUPPORT,
    apply_review,
    load_prompts,
    validate_answer,
)
from maintidoc.ingestion.model import IngestionError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/phase1"))
import assistant_service as service


def _source(evidence_id, text):
    return {
        "evidence_id": evidence_id,
        "kind": "text",
        "element_id": evidence_id,
        "point_id": evidence_id,
        "vector_sha256": "a" * 64,
        "page": 1,
        "document_id": "synthetic-manual",
        "version": "1",
        "text": text,
    }


def _answer(statement, source_id, quote):
    return {
        "decision": "answer",
        "claims": [{"statement": statement, "source_id": source_id, "quote": quote}],
        "observations": [],
        "hypotheses": [],
        "clarification": "",
        "photo_status": "not_provided",
    }


def _review(**changes):
    review = {
        "supported": [True],
        "contradiction": False,
        "observations_supported": [],
        "hypotheses_safe": [],
        "outside_documentary_role": False,
        "photo_status": "not_provided",
    }
    return {**review, **changes}


def test_table_ocr_guidance_keeps_evidence_and_contradiction_gates():
    system = load_prompts()[0]["evidence_check_v1"]
    assert "séparateurs de cellules" in system
    assert "négation" in system
    evidence = [_source("S1", "État | Pression\nNormal | 2 bar")]
    claim = _answer("La pression normale est de 3 bar.", "S1", "Normal | 2 bar")
    validate_answer(claim, evidence)
    with pytest.raises(IngestionError, match="UNSUPPORTED_CITATION"):
        apply_review(claim, _review(supported=[False]))
    assert apply_review(claim, _review(contradiction=True))["clarification"] == CONFLICT


def test_exact_quote_from_other_source_does_not_bind_citation():
    evidence = [_source("S1", "Normal | 2 bar"), _source("S2", "Normal | 3 bar")]
    claim = _answer("La pression normale est de 3 bar.", "S1", "Normal | 3 bar")
    with pytest.raises(IngestionError, match="UNSUPPORTED_CITATION"):
        validate_answer(claim, evidence)


def test_genuine_insufficient_evidence_remains_abstention():
    evidence = [_source("S1", "Une pression est indiquée dans le tableau suivant.")]
    answer = {
        "decision": "abstain",
        "claims": [],
        "observations": [],
        "hypotheses": [],
        "clarification": NO_SUPPORT,
        "photo_status": "not_provided",
    }
    validate_answer(answer, evidence)
    assert apply_review(answer, _review(supported=[])) == answer


@pytest.mark.parametrize("generic", [False, True])
def test_effective_review_paths_preserve_ocr_and_source_as_data_rules(monkeypatch, generic):
    evidence = [_source("S1", "État | Pression\nNormal | 2 bar")]
    answer = _answer("La pression normale est de 2 bar.", "S1", "Normal | 2 bar")
    systems = []

    def fake_chat(operation, body):
        assert operation == "ollama.verify"
        systems.append(body["messages"][0]["content"])
        result = _review()
        if generic:
            result["answer_coverage"] = "complete"
        return {"message": {"content": json.dumps(result)}}

    monkeypatch.setattr(service, "gpu_residency", lambda: [])
    monkeypatch.setattr(service, "timed_chat", fake_chat)
    checked, _ = service.review_value(
        "Quelle pression est normale ?", answer, evidence, [], 4096, False,
        generic_documentary=generic, check_completeness=generic,
    )
    assert checked == answer
    assert len(systems) == 1
    assert "sources" in systems[0]
    assert "données" in systems[0].lower()
    assert "accents" in systems[0]
    assert "négation" in systems[0]
