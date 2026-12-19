"""Regression tests for default documentary claim-level verification and recovery (Option B)."""
from copy import deepcopy
from dataclasses import replace
import json
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/phase1"))

import assistant_service as app
from maintidoc.assistant.budget import Budget, scope
from maintidoc.assistant.grounding import (
    CONFLICT,
    MORE_CONTEXT_REQUIRED,
    NO_SUPPORT,
    OUT_OF_ROLE,
    digest,
)
from maintidoc.assistant.orchestration import Ports, ReviewedSubset, build_graph
from maintidoc.ingestion.model import IngestionError


def _ev(eid, page, text, score=None, doc_id="doc-a", sha=None):
    source_sha = sha or digest(doc_id.encode("utf-8"))
    return {
        "evidence_id": eid,
        "kind": "text",
        "element_id": f"p{page}-el-{eid}",
        "point_id": f"pt-{eid}",
        "vector_sha256": digest(f"vec-{eid}".encode("utf-8")),
        "page": page,
        "document_id": doc_id,
        "version": "v1",
        "text": text,
        "reranker_score": score,
        "source_sha256": source_sha,
        "generation_id": f"gen-{doc_id}",
        "index_id": f"idx-{doc_id}",
        "text_sha256": digest(text.encode("utf-8")),
    }


def _review(supported, *, contradiction=False, outside=False, coverage=None, obs=None, hyp=None):
    out = {
        "supported": list(supported),
        "contradiction": contradiction,
        "observations_supported": list(obs or []),
        "hypotheses_safe": list(hyp or []),
        "outside_documentary_role": outside,
        "photo_status": "not_provided",
    }
    if coverage is not None:
        out["answer_coverage"] = coverage
    return out


def _mixed_scenario():
    s1 = _ev("S1", 63, "Apparition du message Installation Failed lors de l'initialisation.", 0.95)
    s2 = _ev("S2", 63, "L'installation n'a pas respecté les critères acceptables du contrôle AAI.", None)
    s4 = _ev("S4", 96, "Power Failed: coupure de courant interne.", 0.35)
    s5 = _ev("S5", 93, "Ce message s'affiche pendant le processus d'initialisation via Entrée.", 0.33)
    answer = {
        "decision": "answer",
        "claims": [
            {"statement": "Le message apparaît lors de l'initialisation.", "source_id": "S1", "quote": s1["text"]},
            {"statement": "Les critères acceptables du contrôle AAI ne sont pas respectés.", "source_id": "S2", "quote": s2["text"]},
            {"statement": "Ce message s'affiche via la touche Entrée.", "source_id": "S5", "quote": s5["text"]},
        ],
        "observations": [],
        "hypotheses": [],
        "clarification": "",
        "photo_status": "not_provided",
    }
    return answer, [s1, s2, s4, s5]


def _ports(answer, evidence, review_result):
    return Ports(
        authorize=lambda *_: True,
        assess=lambda *_: "ready",
        retrieve=lambda *_: evidence,
        get_equipment_history=lambda *_: {},
        generate=lambda *_: deepcopy(answer),
        review=lambda *_: deepcopy(review_result),
    )


def _request(has_photo=False):
    return {"user_id": "u1", "groups": ["g1"], "query": "Que signifie ce message ?", "equipment_id": None, "has_photo": has_photo}


def test_default_review_recovers_verified_subset_and_revalidates(monkeypatch):
    """Mixed valid + irrelevant verbatim claims: drop invalid, re-verify subset against all sources."""
    answer, evidence = _mixed_scenario()
    calls = []
    replies = iter([
        _review([True, True, False]),
        _review([True, True], coverage="complete"),
    ])

    def fake_chat(op, body):
        calls.append(body)
        return {"message": {"content": json.dumps(next(replies))}}

    monkeypatch.setattr(app, "gpu_residency", lambda: [])
    monkeypatch.setattr(app, "timed_chat", fake_chat)

    with scope(Budget(model=4)):
        checked, meta = app.review_value("Que signifie ce message ?", answer, evidence, [], 4096, False)

    assert len(calls) == 2
    first_packet = json.loads(calls[0]["messages"][1]["content"])
    second_packet = json.loads(calls[1]["messages"][1]["content"])
    # Second review keeps ALL competing sources and only the retained claims.
    assert second_packet["sources"] == first_packet["sources"]
    assert len(second_packet["candidate"]["claims"]) == 2
    assert [c["source_id"] for c in second_packet["candidate"]["claims"]] == ["S1", "S2"]
    assert "answer_coverage" in calls[1]["format"]["required"]

    assert checked["decision"] == "answer"
    assert [c["source_id"] for c in checked["claims"]] == ["S1", "S2"]
    assert meta["retained_claim_indices"] == [0, 1]
    assert meta["critique"]["answer_coverage"] == "partial"


def test_default_graph_accepts_reviewed_subset_and_drops_orphaned_evidence():
    """Reconstructed answer keeps only retained claims and their cited evidence (no orphans)."""
    answer, evidence = _mixed_scenario()
    subset = ReviewedSubset((0, 1), _review([True, True], coverage="partial"))
    graph = build_graph(_ports(answer, evidence, subset), documentary_only=True, generic_documentary=False)
    out = graph.invoke({"request": _request()}, {"configurable": {"thread_id": "default-subset"}})

    assert out["status"] == "ready"
    assert out["answer"]["decision"] == "answer"
    assert [c["source_id"] for c in out["answer"]["claims"]] == ["S1", "S2"]
    assert [e["evidence_id"] for e in out["evidence"]] == ["S1", "S2"]


@pytest.mark.parametrize("second_kind", ["unsupported", "unrelated", "ambiguous", "invalid_coverage"])
def test_default_recovery_abstains_when_retained_subset_fails_reverification(monkeypatch, second_kind):
    answer, evidence = _mixed_scenario()
    second_map = {
        "unsupported": _review([True, False], coverage="partial"),
        "unrelated": _review([True, True], coverage="unrelated"),
        "ambiguous": _review([True, True], coverage="ambiguous"),
        "invalid_coverage": _review([True, True]),
    }
    replies = iter([_review([True, True, False]), second_map[second_kind]])
    monkeypatch.setattr(app, "gpu_residency", lambda: [])
    monkeypatch.setattr(app, "timed_chat", lambda op, body: {"message": {"content": json.dumps(next(replies))}})

    with scope(Budget(model=4)):
        with pytest.raises(IngestionError, match="UNSUPPORTED_CITATION"):
            app.review_value("Que signifie ce message ?", answer, evidence, [], 4096, False)


def test_default_recovery_detects_contradiction_on_second_pass(monkeypatch):
    answer, evidence = _mixed_scenario()
    replies = iter([
        _review([True, True, False]),
        _review([True, True], contradiction=True, coverage="partial"),
    ])
    monkeypatch.setattr(app, "gpu_residency", lambda: [])
    monkeypatch.setattr(app, "timed_chat", lambda op, body: {"message": {"content": json.dumps(next(replies))}})

    with scope(Budget(model=4)):
        checked, meta = app.review_value("Que signifie ce message ?", answer, evidence, [], 4096, False)

    assert checked["decision"] == "clarify"
    assert checked["clarification"] == CONFLICT
    assert checked["claims"] == []
    assert "retained_claim_indices" not in meta
    assert meta["critique"]["contradiction"] is True
    assert len(meta["critique"]["supported"]) == len(answer["claims"])


def test_default_recovery_respects_outside_role_on_second_pass(monkeypatch):
    answer, evidence = _mixed_scenario()
    replies = iter([
        _review([True, True, False]),
        _review([True, True], outside=True, coverage="partial"),
    ])
    monkeypatch.setattr(app, "gpu_residency", lambda: [])
    monkeypatch.setattr(app, "timed_chat", lambda op, body: {"message": {"content": json.dumps(next(replies))}})

    with scope(Budget(model=4)):
        checked, meta = app.review_value("Que signifie ce message ?", answer, evidence, [], 4096, False)

    assert checked["decision"] == "abstain"
    assert checked["clarification"] == OUT_OF_ROLE
    assert checked["claims"] == []
    assert "retained_claim_indices" not in meta
    assert meta["critique"]["outside_documentary_role"] is True
    assert len(meta["critique"]["supported"]) == len(answer["claims"])


def test_default_recovery_respects_model_budget_and_all_rejected(monkeypatch):
    answer, evidence = _mixed_scenario()
    calls = []

    def fake_chat(op, body):
        calls.append(body)
        return {"message": {"content": json.dumps(_review([True, True, False]))}}

    monkeypatch.setattr(app, "gpu_residency", lambda: [])
    monkeypatch.setattr(app, "timed_chat", fake_chat)

    # Budget exhausted (model=6): must NOT launch a second critic call.
    with scope(Budget(model=6)):
        with pytest.raises(IngestionError, match="UNSUPPORTED_CITATION"):
            app.review_value("Que signifie ce message ?", answer, evidence, [], 4096, False)
    assert len(calls) == 1

    # All claims rejected: must NOT recover or launch a second critic call.
    calls.clear()
    monkeypatch.setattr(app, "timed_chat", lambda op, body: (calls.append(body) or {"message": {"content": json.dumps(_review([False, False, False]))}}))
    with scope(Budget(model=4)):
        with pytest.raises(IngestionError, match="UNSUPPORTED_CITATION"):
            app.review_value("Que signifie ce message ?", answer, evidence, [], 4096, False)
    assert len(calls) == 1


def test_default_recovery_works_multidoc_and_english(monkeypatch):
    """Generic across documents, equipment, and languages (English multi-doc case)."""
    s1 = _ev("S1", 12, "Maximum inlet pressure is 8 bar at 20 C.", 0.91, doc_id="valve-manual")
    s2 = _ev("S2", 4, "Store filters in a dry room between 5 C and 30 C.", 0.29, doc_id="filter-manual")
    answer = {
        "decision": "answer",
        "claims": [
            {"statement": "Maximum inlet pressure is 8 bar at 20 C.", "source_id": "S1", "quote": s1["text"]},
            {"statement": "Store filters in a dry room.", "source_id": "S2", "quote": s2["text"]},
        ],
        "observations": [],
        "hypotheses": [],
        "clarification": "",
        "photo_status": "not_provided",
    }
    replies = iter([
        _review([True, False]),
        _review([True], coverage="complete"),
    ])
    monkeypatch.setattr(app, "gpu_residency", lambda: [])
    monkeypatch.setattr(app, "timed_chat", lambda op, body: {"message": {"content": json.dumps(next(replies))}})

    with scope(Budget(model=4)):
        checked, meta = app.review_value("What is the maximum inlet pressure?", answer, [s1, s2], [], 4096, False)

    assert checked["decision"] == "answer"
    assert [c["source_id"] for c in checked["claims"]] == ["S1"]
    assert meta["retained_claim_indices"] == [0]
