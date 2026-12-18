"""Synthetic regression checks for the isolated P6-S4 retrieval replay."""

from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/phase6"))
import rt08_eval as ev


def sample():
    def row(text, parent=None, reference=None):
        return dict(text=text, context="Unit A " + text, reference=reference,
                    page=1, source_sha256="hash", parent_id=parent,
                    kind="catalogue" if parent else "general")
    return {
        "p": row("other text about catalogue entries"),
        "a": row("ZR4-A lens", "p", "ZR4-A"),
        "b": row("ZR4-B lens cover", "p", "ZR4-B"),
    }


def test_representations_of_one_location_count_once_and_unmapped_is_zero():
    rank = ev.first(["a", "p"], ["p", "a"])
    rows = [dict(method="m", split="train", question_type="catalogue",
                 rank=r, mapped=bool(r), latency_ms=1) for r in (rank, 0)]
    result = ev.summarize(rows, 20)["all"]["m"]
    assert result["mapped"]["recall@5"] == 1
    assert result["full"]["recall@5"] == result["full"]["ndcg@5"] == .5
    assert result["full"]["mrr@20"] == .5


def test_rank_feature_preserves_hyphens_and_ambiguity():
    ref = {"zr4-a": {"a"}, "zr4-b": {"b"}}
    assert ev.resolve("ZR4-A?", ref, set(), {})[0] == {"a"}
    for phrase in ("ZR4-AB", "ZR4-A-1", "ZR4-A and ZR4-B"):
        assert not ev.resolve(phrase, ref, set(), {})[0]
    assert ev.prioritize(["b", "p"], {"a", "b"}) == ["b", "a", "p"]


def test_pack_deduplicates_overlapping_parents_but_preserves_siblings():
    corpus = sample()
    assert ev.evidence_ids(["a", "p", "b"], corpus, "dedup") == ["a", "b"]
    assert ev.evidence_ids(["b", "a"], corpus, "expand") == ["b", "p", "a"]
    assert ev.pack(["a"], corpus, "adaptive") == [("a", "ZR4-A lens")]


def test_location_does_not_imply_answer_survives_packing():
    corpus = sample()
    corpus["p"]["text"] = "a " * 800 + "needle"
    q = {"positive_ids": ["p"], "answer_anchor": "needle"}
    score = ev.context_check(["p"], corpus, q, "top5")
    assert score["location"] and score["anchor_eligible"]
    assert not score["anchor"] and not score["whole_span"] and score["truncated"] == 1
    q["positive"] = dict(start=0, end=40)
    assert ev.context_check(["p"], corpus, q, "top5")["whole_span"]


def test_inference_is_independent_of_labels_and_constrained_reranking_keeps_code():
    def fake(text, texts=None):
        if texts is not None:
            return {"scores": list(range(len(texts)))}
        return {"text": [1] + [0] * 1023}
    q = dict(id="q", split="train", question_type="catalogue", question="ZR4-A lens?",
             positive_ids=["a"], answer_anchor="lens")
    summary, rows, _, _ = ev.evaluate(sample(), [q], fake)
    _, other, _, _ = ev.evaluate(sample(), [dict(q, positive_ids=["b"], answer_anchor="cover")], fake)
    rankings = {r["method"]: r["ids"] for r in rows}
    assert rankings == {r["method"]: r["ids"] for r in other}
    assert rankings["constrained"][0] == "a" != rankings["reranked"][0]
    assert rankings["v2"] == rankings["constrained"]
    assert summary["v2"]["incorrect_rate"] is None


def test_cross_page_parent_fails_before_selection():
    corpus = sample()
    corpus["a"]["page"] = 2
    with pytest.raises(ValueError, match="Cross-source parent"):
        ev.validate(corpus, [], dict(sources={"doc": {"sha256": "hash"}}, partitions={}))
