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
