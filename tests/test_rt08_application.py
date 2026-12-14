"""Check paired application benchmark accounting without model or store access."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def pilot(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts/phase6"))
    import run_s4_pilot

    return run_s4_pilot


def test_benchmark_pairs_identical_cases(pilot, monkeypatch, tmp_path):
    calls = []
    released = []
    fixture = {"id": "known-part", "question": "Quelle est la référence de la pièce ?"}

    def run_live(cases, folder, *, cold_runtime, image_only, profile_resources, trace_candidates):
        assert cases[0] == fixture and image_only and profile_resources and folder.is_dir()
        assert trace_candidates is True
        calls.append(cold_runtime)
        return {"results": [dict(case=fixture["id"], status="COMPLETE",
                                 wall_seconds=30 if cold_runtime else 3, decision="answer",
                                 fact_anchors_found=[True], expected_page_cited=True)]}

    monkeypatch.setattr(pilot, "run_live", run_live)
    monkeypatch.setitem(sys.modules, "assistant_service",
                        SimpleNamespace(release_worker=lambda: released.append(True)))
    report = pilot.application_benchmark([fixture], tmp_path, 2, trace_candidates=True)
    assert calls == [True, False, True, False]
    assert released == [True]
    assert report["trials"] == 4
    assert report["summaries"][0]["p95_seconds"] == 30
    assert report["summaries"][1]["median_seconds"] == 3
    assert report["summaries"][1]["all_anchors_found"] == 2
    assert (tmp_path / "application-trials.json").is_file()


def test_benchmark_keeps_failed_cold_and_blocked_warm(pilot, monkeypatch, tmp_path):
    def run_live(cases, _folder, *, cold_runtime, image_only, profile_resources, trace_candidates):
        assert cold_runtime
        assert trace_candidates is False
        return {"results": [dict(case=cases[0]["id"], status="FAILED", wall_seconds=1)]}

    monkeypatch.setattr(pilot, "run_live", run_live)
    monkeypatch.setitem(sys.modules, "assistant_service", SimpleNamespace(release_worker=lambda: None))
    report = pilot.application_benchmark([{"id": "case"}], tmp_path, 1)
    assert report["status"] == "BENCHMARK_WITH_FAILURES"
    assert report["trials"] == 2
    assert report["summaries"][1]["median_seconds"] is None
    assert report["summaries"][1]["failed"] == 1
