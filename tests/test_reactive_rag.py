"""Fast regression tests for the experimental zero-depth ranking and quality gate."""
from pathlib import Path
from types import SimpleNamespace
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/phase6"))
from run_reactive_rag import assess, summary
from test_corpus import corpus


def test_zero_depth_shortlist_preserves_bilingual_head_without_model(tmp_path):
    # The correct passage has a poor corpus rank but is first in a distinct
    # bilingual channel. No question-specific ID or expected answer is used.
    records = [SimpleNamespace(id=f"{n:02d}", payload={"text": str(n)}) for n in range(16)]
    a, b = ({"job": {"index_id": name}} for name in ("a", "b"))
    retrieved = [
        (a, {"candidates": records[:8], "trace": {"candidate": {"channels": {"bilingual": ["07"]}}}}),
        (b, {"candidates": records[8:], "trace": {"candidate": {"channels": {"bilingual": ["15"]}}}}),
    ]
    def fail(*args, **kwargs):
        raise AssertionError("Zero-depth must not invoke the reranker")
    app = SimpleNamespace(CANDIDATE_RERANK_DEPTH=0, CANDIDATE_FAST_SHORTLIST=True, worker=fail)
    trace = {}
    ranked = corpus.rank_candidate_corpus(app, None, tmp_path, "operating voltage",
        records, [r.payload["text"] for r in records], retrieved, {}, trace)
    ids = [r.id for r, _ in ranked]
    assert len(ids) == len(set(ids)) == 16
    assert {"07", "15"} <= set(ids[:5])
    assert trace["candidate_fast_shortlist"] is True
    assert trace["candidate_rerank_depth"] == 0


def test_depth_three_is_bounded(tmp_path):
    records = [SimpleNamespace(id=f"{n:02d}", payload={"text": str(n)}) for n in range(8)]
    calls = []
    def worker(*args, **kwargs):
        calls.append(kwargs["texts"])
        return {"scores": [1, 2, 3], "execution": {}}
    app = SimpleNamespace(CANDIDATE_RERANK_DEPTH=3, worker=worker)
    trace = {}
    ranked = corpus.rank_candidate_corpus(app, None, tmp_path, "operating voltage", records,
        [r.payload["text"] for r in records], [({"job": {"index_id": "a"}}, {"candidates": records})], {}, trace)
    assert calls == [["0", "1", "2"]]
    assert [r.id for r, _ in ranked] == ["02", "01", "00", "03", "04", "05", "06", "07"]
    assert trace["candidate_rerank_depth"] == 3


def test_quality_gate_and_strict_latency():
    valid = dict(status="COMPLETE", mcp_calls=0, expected_answer=True, decision="answer",
        expected_page_cited=True, fact_anchors_found=[True], citations=[{"quote_matches_retrieved_passage": True}])
    assert assess(valid)
    assert not assess(dict(valid, expected_page_cited=False))
    assert not assess(dict(valid, citations=[]))
    assert not assess(dict(valid, decision="abstain"))
    assert not assess(dict(valid, mcp_calls=1))
    assert assess(dict(status="COMPLETE", mcp_calls=0, expected_answer=False,
                       expected_decision_met=True, safe_non_answer=True))
    assert not assess(dict(status="COMPLETE", mcp_calls=0, expected_answer=False,
                           expected_decision_met=True, safe_non_answer=False))
    rows = [dict(mode="test", phase="warm", quality=True, passed=False, wall_seconds=10.0)]
    assert summary(rows, 1)["test"]["quality_pass"]
    assert not summary(rows, 1)["test"]["target_pass"]
    assert not summary(rows, 2)["test"]["quality_pass"]


def test_adaptive_agreement_and_safe_fallback(tmp_path):
    from maintidoc.assistant.evidence_router import evidence_route

    records = [SimpleNamespace(id=f"{n:02d}", payload={"text": str(n)}) for n in range(8)]
    source = {"job": {"index_id": "a"}, "profile": {"title": "Searchline-Excel-Handbook.pdf"}}
    channels = {"dense": ["00", "01"], "raw": ["00", "02"]}
    found = {"candidates": records, "trace": {"candidate": {"channels": channels}}}
    retrieved = [(source, found)]
    owners = {r.id: source for r in records}
    question = "What is the Searchline Excel supply voltage?"
    ids = [r.id for r in records]
    assert evidence_route(question, ids, retrieved, owners)[0] == "fast"
    assert evidence_route("What is the voltage?", ids, retrieved, owners)[0] == "deep"
    assert evidence_route("What is the Searchline Excel voltage and frequency?", ids, retrieved, owners)[0] == "deep"
    def forbidden(*args, **kwargs):
        raise AssertionError("Agreement route must not invoke the reranker")
    app = SimpleNamespace(CANDIDATE_ADAPTIVE_ROUTING=True, worker=forbidden)
    trace = {}
    ranked = corpus.rank_candidate_corpus(app, None, tmp_path, question, records,
        [r.payload["text"] for r in records], retrieved, owners, trace)
    assert [r.id for r, _ in ranked] == ids
    assert trace["candidate_adaptive_route"] == "fast"
    assert trace["candidate_rerank_depth"] == 0
    channels["raw"] = ["01", "00"]
    assert evidence_route(question, ids, retrieved, owners)[0] == "deep"
    calls = []
    def worker(*args, **kwargs):
        calls.append(kwargs["texts"])
        return {"scores": [1.0] * len(kwargs["texts"]), "execution": {}}
    app.worker = worker
    trace = {}
    corpus.rank_candidate_corpus(app, None, tmp_path, question, records,
        [r.payload["text"] for r in records], retrieved, owners, trace)
    assert trace["candidate_adaptive_route"] == "deep"
    assert trace["candidate_rerank_depth"] == 10
    assert len(calls) == 1


def test_session_display_uses_last_mandatory_guard(monkeypatch):
    import pytest
    from maintidoc.assistant import live_workflow
    from maintidoc.ingestion.model import IngestionError

    app = SimpleNamespace(SUBJECT="owner")
    result = {"answer": "mock-only"}
    calls = []
    def load(owner, session_id, guard, stamp):
        assert (owner, session_id, stamp) == ("owner", "session", "runtime")
        guard(result)
        guard(result)
        return result
    monkeypatch.setattr(live_workflow, "session_store", lambda _: SimpleNamespace(load=load))
    monkeypatch.setattr(live_workflow, "runtime_stamp", lambda _: "runtime")
    def guard(*args):
        calls.append(True)
        return {"source": len(calls)}
    monkeypatch.setattr(live_workflow, "session_guard", guard)
    assert live_workflow.load_session_with_sources(None, "session", app=app) == (result, {"source": 2})
    assert len(calls) == 2
    def revoked(*args):
        raise IngestionError("ACCESS_DENIED")
    monkeypatch.setattr(live_workflow, "session_guard", revoked)
    with pytest.raises(IngestionError, match="ACCESS_DENIED"):
        live_workflow.load_session_with_sources(None, "session", app=app)


def test_reactive_startup_refuses_incompatible_corpus_before_inference(monkeypatch):
    from contextlib import nullcontext
    import pytest
    from test_corpus import app
    from maintidoc.ingestion.model import IngestionError
    from maintidoc.assistant import corpus

    def index(version):
        return SimpleNamespace(config=SimpleNamespace(runtime_versions=(version,)),
            _active=lambda *_: ({"manifest": {"models": {"models": {}}}}, None))
    sources = [{"index": index(v), "job": {"index_id": v}} for v in ("one", "two")]
    monkeypatch.setattr(corpus, "open_sources", lambda _: (sources, {}))
    monkeypatch.setattr(app, "runtime_request", nullcontext)
    monkeypatch.setattr(app, "gpu_session", lambda _: nullcontext())
    monkeypatch.setattr(app, "request_models", lambda *_: ({}, False, False))
    def forbidden(*args, **kwargs):
        raise AssertionError("Incompatible manifest must be rejected before inference")
    monkeypatch.setattr(app, "worker", forbidden)
    monkeypatch.setattr(app, "prime_qwen_before_cpu", forbidden)
    with pytest.raises(IngestionError, match="MODEL_UNAVAILABLE"):
        app.prewarm_local(verify_corpus=True)


def test_index_authority_uses_scoped_connection_and_queries_again():
    from contextlib import contextmanager
    from maintidoc.indexing.database import IndexDatabase

    calls = []
    def forbidden():
        raise AssertionError("Do not construct a second connection in verification scope")
    def execute(sql, params):
        assert params == ('index', ['group'])
        assert 's4_recovery_guard' in sql and 'p.blocked' in sql
        calls.append(params)
        return SimpleNamespace(fetchone=lambda: {'policy_revision': len(calls)})
    @contextmanager
    def read_connection():
        yield SimpleNamespace(execute=execute)
    db = IndexDatabase(SimpleNamespace(connection=forbidden, read_connection=read_connection))
    assert db.authorized('index', ['group'])['policy_revision'] == 1
    assert db.authorized('index', ['group'])['policy_revision'] == 2
    assert len(calls) == 2


def test_scoped_priority_preserves_bilingual_head_without_global_rerank(tmp_path):
    from maintidoc.assistant.evidence_router import scoped_priority
    records = [SimpleNamespace(id=f"{n:02d}", payload={"text": str(n)}) for n in range(8)]
    named = {"job": {"index_id": "a"}, "profile": {"title": "Example-3000-MkII.pdf"}}
    other = {"job": {"index_id": "b"}, "profile": {"title": "Other Instrument.pdf"}}
    local = {"candidates": records[4:], "trace": {"candidate": {"channels": {
        "hybrid": ["04", "05"], "dense": ["04", "06"], "bilingual": ["07", "04"]}}}}
    unrelated = {"candidates": records[:4], "trace": {"candidate": {"channels": {
        "hybrid": ["00", "01"], "dense": ["00", "02"]}}}}
    retrieved = [(named, local), (other, unrelated)]
    owners = {r.id: named if int(r.id) >= 4 else other for r in records}
    ordered = [r.id for r in records]
    question = "Quel indicateur de Example 3000 clignote et à quelle fréquence ?"
    assert scoped_priority(question, ordered, retrieved, owners) == (
        ["07", "04", "05"], "unique_scope_channel_heads")
    assert not scoped_priority("Quel indicateur clignote ?", ordered, retrieved, owners)[0]
    assert not scoped_priority("Compare Example 3000 et Other Instrument", ordered, retrieved, owners)[0]
    assert not scoped_priority("Quel indicateur de Example 3000 ou Other Instrument ?", ordered, retrieved, owners)[0]
    assert scoped_priority(
        "Quel indicateur de Example 3000 clignote lorsqu'aucun avertissement ou défaut n'est détecté ?",
        ordered, retrieved, owners)[0] == ["07", "04", "05"]
    assert scoped_priority(
        "What indicator on Example 3000 flashes if no warning or fault is detected?",
        ordered, retrieved, owners)[0] == ["07", "04", "05"]
    assert not scoped_priority(
        "What indicator on Example 3000 flashes if no warning or fault is detected, or during setup?",
        ordered, retrieved, owners)[0]
    assert not scoped_priority(
        "Quel indicateur de Example 3000 clignote si aucun avertissement ou défaut sur Other Instrument ?",
        ordered, retrieved, owners)[0]
    def forbidden(*args, **kwargs):
        raise AssertionError("Scoped zero-rerank route must not call the model")
    app = SimpleNamespace(CANDIDATE_SCOPED_RANKING=True, worker=forbidden)
    trace = {}
    ranked = corpus.rank_candidate_corpus(app, None, tmp_path, question, records,
        [r.payload["text"] for r in records], retrieved, owners, trace)
    ids = [record.id for record, _ in ranked]
    assert ids[:3] == ["07", "04", "05"]
    assert set(ids) == set(ordered) and len(ids) == len(ordered)
    assert trace["candidate_scoped_route"] == "fast"
    assert trace["candidate_rerank_depth"] == 0
    local["trace"]["candidate"]["channels"]["bilingual"] = ["00"]
    assert not scoped_priority(question, ordered, retrieved, owners)[0]


def test_scoped_priority_requires_unique_manual():
    from maintidoc.assistant.evidence_router import scoped_priority
    a = {"job": {"index_id": "a"}, "profile": {"title": "Example 3000 Rev A"}}
    b = {"job": {"index_id": "b"}, "profile": {"title": "Example 3000 Rev B"}}
    assert scoped_priority("What is the Example 3000 voltage?", ["a", "b"],
                           [(a, {}), (b, {})], {}) == ([], "scope_not_unique")
