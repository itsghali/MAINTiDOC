"""R8 fail-closed evidence reporting without model calls."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts" / "phase7" / "recovery"
sys.path.insert(0, str(SCRIPT_DIR))
spec = importlib.util.spec_from_file_location("r8_qualification", SCRIPT_DIR / "r8_qualification.py")
assert spec and spec.loader
r8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r8)


def _capture() -> dict:
    return {"turns": [{
        "case_id": "case-1", "question": "Which value?", "decision": "answer",
        "state": "complete", "accepted_status": 202, "wall_s": 4.0,
        "perf_phase": "warm", "correlation_id": "corr-1",
        "claims": [{"statement": "Value is 2.", "source_id": "ev-1", "quote": "Value is 2."}],
        "evidence": [{"id": "ev-1", "document_id": "doc-1", "page": 3,
                      "text": "Value is 2."}],
    }], "runtime_status_start": {"runtime_stamp": "same"},
        "runtime_status_end": {"runtime_stamp": "same", "drift_detected": False},
        "reload_turns": [{"state_before": "complete", "reopened": True}],
        "csp_violations": [], "page_errors": []}


def _review(capture: dict) -> dict:
    template = r8.review_template(capture)
    entry = template["reviews"]["case-1"]
    entry.update(reviewer_type="independent_external", reviewer="different reviewer",
                 semantic_support_ok=True, claims_reviewed=1)
    entry["claim_reviews"][0].update(supported=True, citation_page_correct=True,
                                     answers_question=True, rationale="Exact value on page 3")
    return template


def test_review_bound_to_exact_answer_and_evidence():
    capture = _capture()
    review = _review(capture)
    valid, status = r8.valid_reviews(capture, review)
    assert status == {"case-1": "SUPPORTED"}
    assert valid["case-1"]["semantic_support_ok"] is True
    capture["turns"][0]["evidence"][0]["page"] = 4
    valid, status = r8.valid_reviews(capture, review)
    assert not valid
    assert status == {"case-1": "STALE_OR_UNBOUND_REVIEW"}


def test_review_rejects_missing_claim_judgments():
    capture = _capture()
    review = _review(capture)
    review["reviews"]["case-1"]["claim_reviews"] = []
    valid, status = r8.valid_reviews(capture, review)
    assert not valid
    assert status == {"case-1": "INCOMPLETE_CLAIM_REVIEW"}


def test_report_never_qualifies_incomplete_run(tmp_path: Path):
    run = tmp_path / "run"
    run.mkdir()
    capture = _capture()
    (run / "browser-capture.json").write_text(json.dumps(capture), encoding="utf-8")
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"cases": [
        {"id": "case-1", "expected_decision": "answer", "required_facts": ["value is 2"]},
        {"id": "case-2", "expected_decision": "answer"},
    ]}), encoding="utf-8")
    review = tmp_path / "reviews.json"
    review.write_text(json.dumps(_review(capture)), encoding="utf-8")
    result = r8.report(run, cases, reviews_path=review)
    assert result["qualification_verdict"] == "NOT_QUALIFIED"
    assert "CASE_COVERAGE_INCOMPLETE" in result["blockers"]
    assert "TRACE_COVERAGE_INCOMPLETE" in result["blockers"]
    assert "MEMORY_TIMELINE_MISSING" in result["blockers"]
    assert "REGRESSION_EVIDENCE_INCOMPLETE" in result["blockers"]
    assert result["case_coverage"]["missing"] == ["case-2"]


def test_warm_target_is_the_owner_seven_seconds(tmp_path: Path):
    """P02: an 8 s warm P50 met the old 10 s handoff objective but misses the owner's 7 s."""
    run = tmp_path / "run"
    run.mkdir()
    capture = _capture()
    capture["turns"][0]["wall_s"] = 8.0
    (run / "browser-capture.json").write_text(json.dumps(capture), encoding="utf-8")
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"cases": [{"id": "case-1", "expected_decision": "answer"}]}), encoding="utf-8")
    result = r8.report(run, cases)
    assert result["targets"]["warm_p50_s"] == 7.0
    assert "WARM_LATENCY_TARGET_UNMET" in result["blockers"]
    capture["turns"][0]["wall_s"] = 6.5
    (run / "browser-capture.json").write_text(json.dumps(capture), encoding="utf-8")
    assert "WARM_LATENCY_TARGET_UNMET" not in r8.report(run, cases)["blockers"]


def test_frozen_manifest_hashes_and_holdout():
    frozen = SCRIPT_DIR / "r8_frozen_sources_v1.json"
    assert r8._frozen_sources(frozen) == []
    entries = json.loads(frozen.read_text(encoding="utf-8"))["sources"]
    holdout = [s for s in entries if s["role"] == "holdout"]
    assert len(holdout) == 1 and holdout[0]["tune_allowed"] is False


def test_startup_is_excluded_from_warm_population_using_observed_health():
    capture = _capture()
    capture["health"] = [
        {"ts": "2026-12-20T12:01:00Z", "status": "ready"},
        {"ts": "2026-12-20T12:00:00Z", "status": "warming"},
    ]
    first = capture["turns"][0]
    first.update(submit_ts_utc="2026-12-20T12:00:01Z", wall_s=60)
    capture["turns"].append(dict(first, case_id="case-2", submit_ts_utc="2026-12-20T12:01:04Z", wall_s=4))
    cases = [{"id": turn["case_id"], "perf_phase": "warm"} for turn in capture["turns"]]
    evaluation = r8.evaluate_run(capture, cases)
    phases = evaluation["track_c_performance"]["by_phase"]
    assert phases["startup"]["p50_s"] == 60
    assert phases["warm"]["p50_s"] == 4
    assert cases[0]["perf_phase"] == "warm"
