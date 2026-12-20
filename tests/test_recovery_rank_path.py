"""Exercise the web shortlist on controlled authorized pools, without model calls."""
import json
from types import SimpleNamespace

from maintidoc.assistant.candidate_ranking import scoped_attribute_rows
from maintidoc.assistant.corpus import _capture_recovery_ranks, rank_candidate_corpus
from maintidoc.observability import track_passages


def _pool():
    ids, records, owners, retrieved = [], {}, {}, []
    for i in range(4):
        iid = f"index-{i}"
        source = {"profile": {"description": f"Manual for ZX-T {100+i}"},
                  "job": {"index_id": iid}}
        texts = [f"Equipment ID\nZX-T-{100+i}", "Title", "Contents", "Index",
                 "What pressure is allowed?", "Pressure | 8 bar", "Pressure | 8 bar"]
        local = []
        for j, text in enumerate(texts):
            cid = f"{i}-{j}"
            ids.append(cid)
            owners[cid] = source
            records[cid] = SimpleNamespace(id=cid, payload={"text": text, "index_id": iid,
                                                            "element_id": cid, "page": j+1})
            local.append(records[cid])
        retrieved.append((source, {"candidates": local}))
    return ids, records, owners, retrieved


def test_only_unique_scope_and_attribute_match_can_reserve_rows():
    ids, records, owners, _ = _pool()
    find = lambda query: scoped_attribute_rows(query, ids, records, owners)
    assert find("What pressure for ZX-T 101?") == ["1-5"]
    assert find("What pressure for ZX-T-101?") == ["1-5"]
    assert not find("Pressure for ZX-T 100 and ZX-T 101?")
    assert not find("Pressure for ZX-T 10?")
    assert not find("Compare pressure for ZX-T 101")
    assert not find("Voltage for ZX-T 101?")
    assert not find("What pressure?")
    owners["2-0"]["profile"]["description"] = "Also ZX-T 101"
    assert not find("What pressure for ZX-T 101?")


def test_experiment_scores_deep_row_preserving_tail_and_global_leaders():
    ids, records, owners, retrieved = _pool()
    batches = []

    def worker(*args, texts, **kwargs):
        batches.append(texts)
        return {"execution": {}, "scores": [float("pressure" in s.lower()) for s in texts]}

    def run(enabled):
        return rank_candidate_corpus(
            SimpleNamespace(worker=worker), None, None, "What pressure for ZX-T 101?",
            list(records.values()), [r.payload["text"] for r in records.values()],
            retrieved, owners, {}, scoped_rows=enabled,
        )

    baseline = run(False)
    assert "Pressure | 8 bar" not in batches[0]
    trial = run(True)
    assert trial[0][0].id == "1-5"
    assert len(batches[1]) <= 5
    assert set(batches[0][:2]).issubset(batches[1])
    assert sorted(r.id for r, _ in trial) == sorted(r.id for r, _ in baseline) == ids
    assert all(score is None for _, score in trial[5:])


def test_local_rank_diagnostics_do_not_expose_text_or_change_results(monkeypatch):
    captured = []
    app = SimpleNamespace(_quality_diagnostic=lambda stage, **data: captured.append((stage, data)))

    @_capture_recovery_ranks
    def prepare(app, sources, result, question):
        for stage in ("channel.raw", "context.packed"):
            track_passages(stage, [{"text": "fixture body", "document_id": "raw document",
                                    "element_id": "raw element", "page": 2}], scores=[0.8])
        return 17

    monkeypatch.setenv("MAINTIDOC_QUALITY_DIAGNOSTICS_FILE", "fixture-only")
    monkeypatch.delenv("MAINTIDOC_RECOVERY_RANK_TRACE", raising=False)
    assert prepare(app, [], {}, "fixture query") == 17 and not captured
    monkeypatch.setenv("MAINTIDOC_RECOVERY_RANK_TRACE", "1")
    assert prepare(app, [], {}, "fixture query") == 17
    stages = captured[0][1]["stages"]
    assert stages[0]["hits"][0]["passage_ref"] == stages[1]["hits"][0]["passage_ref"]
    assert stages[0]["hits"][0]["score"] == 0.8
    for raw in ("fixture body", "fixture query", "raw document", "raw element"):
        assert raw not in json.dumps(captured)
