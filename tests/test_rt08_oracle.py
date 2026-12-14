"""Test the isolated F8 evaluator without the private manuals or Ollama."""
from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/phase6"))
import rt08_oracle as oracle
from maintidoc.assistant.budget import charge
from maintidoc.assistant.grounding import safe_response
from maintidoc.ingestion.model import IngestionError


TEXT = "The collecting cone (part number S3KCC) is in this list."
REF = dict(page=7, block=4, text_sha256=sha256(TEXT.encode()).hexdigest(),
           source_sha256="a" * 64, source="fixture")
KEY = "s2-test-001"


def answer(statement="The reference is S3KCC.", quote=TEXT):
    return dict(safe_response(), decision="answer", clarification="",
                claims=[dict(statement=statement, quote=quote, source_id="S1")])


def test_changed_passage_fails_before_generation():
    with pytest.raises(ValueError, match="Passage changed"):
        oracle.packet(REF, TEXT + " altered")


def test_anchor_requires_complete_reference_in_claim_and_quote():
    evidence = oracle.packet(REF, TEXT)
    assert oracle.score(KEY, answer(), evidence)["proxy_pass"]
    assert not oracle.score(KEY, answer("S3KCC-A"), evidence)["proxy_pass"]
    assert not oracle.score(KEY, answer(quote="The collecting cone"), evidence)["proxy_pass"]
    with pytest.raises(IngestionError, match="UNSUPPORTED_CITATION"):
        oracle.score(KEY, answer(quote="invented reference S3KCC"), evidence)


def test_negative_has_nonempty_evidence_and_requires_refusal():
    evidence = oracle.packet(REF, TEXT)
    assert oracle.score(oracle.NEGATIVE, safe_response(), evidence)["proxy_pass"]
    assert not oracle.score(oracle.NEGATIVE, answer(), evidence)["proxy_pass"]
    assert not oracle.score(KEY, safe_response(), evidence)["proxy_pass"]


def test_multiple_facts_are_scored_separately():
    text = "Nitric Oxide and Oxygen are listed here."
    ref = dict(REF, text_sha256=sha256(text.encode()).hexdigest())
    evidence = oracle.packet(ref, text)
    result = oracle.score("s2-test-004", answer("Nitric Oxide", text), evidence)
    assert (result["facts_matched"], result["facts_expected"], result["proxy_pass"]) == (1, 2, False)


def test_model_identity_requires_dedicated_server_and_digest():
    calls = []

    def tags(host, path, timeout):
        calls.append((host, path))
        return {"models": [{"name": oracle.MODEL, "digest": "changed"}]}

    app = SimpleNamespace(OLLAMA="http://127.0.0.1:11434", MODEL=oracle.MODEL, api=tags)
    with pytest.raises(IngestionError, match="MODEL_UNAVAILABLE"):
        oracle.check_model(app)
    assert not calls
    app.OLLAMA = oracle.SERVER
    with pytest.raises(IngestionError, match="MODEL_UNAVAILABLE"):
        oracle.check_model(app)
    assert calls == [(oracle.SERVER, "/api/tags")]


@pytest.mark.parametrize("reject", [True, False])
def test_generation_and_review_are_distinct_and_share_budget(reject):
    hashes = {"answer_v1": "hash"}
    packet = oracle.packet(REF, TEXT)

    def generate(question, evidence, attachments, context, has_photo, *, candidate_only):
        assert question == "Which reference?" and evidence == packet
        assert candidate_only and not has_photo and not attachments
        charge("model", "generate")
        return answer(), dict(generation_seconds=1, prompt_sha256=hashes)

    def review(question, candidate, evidence, attachments, context, has_photo):
        charge("model", "review")
        if reject:
            raise IngestionError("UNSUPPORTED_CITATION")
        return candidate, dict(review_seconds=2, prompt_sha256=hashes)

    app = SimpleNamespace(generate=generate, review_value=review)
    result = oracle.evaluate(app, KEY, "Which reference?", packet, hashes)
    assert result["model_calls"] == 2 and result["candidate"]["proxy_pass"]
    if reject:
        assert result["stage"] == "review" and result["error"] == "UNSUPPORTED_CITATION"
        assert "reviewed_answer" not in result
    else:
        assert result["stage"] == "complete" and result["final"]["proxy_pass"]
