"""Independent, fail-closed R8 report for an isolated authenticated run.

This consumes an existing run. It never starts models or changes runtime state.
Semantic judgments remain external and are bound to exact captured content.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Any

from eval_protocol import evaluate_run
from maintidoc.observability_analysis import load_jsonl_spans


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def answer_digest(turn: dict[str, Any]) -> str:
    """Bind review to exact question, answer, citations and captured evidence."""
    fields = {key: turn.get(key) for key in
              ("case_id", "question", "decision", "claims", "evidence", "clarification")}
    encoded = json.dumps(fields, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def review_template(capture: dict[str, Any]) -> dict[str, Any]:
    records = {}
    for turn in capture.get("turns", []):
        if turn.get("decision") != "answer":
            continue
        case_id = str(turn["case_id"])
        records[case_id] = {
            "answer_sha256": answer_digest(turn),
            "reviewer_type": None,
            "reviewer": None,
            "semantic_support_ok": None,
            "claims_reviewed": None,
            "claim_reviews": [
                {"claim_index": i, "supported": None, "citation_page_correct": None,
                 "answers_question": None, "rationale": None}
                for i, _ in enumerate(turn.get("claims") or [])
            ],
        }
    return {"schema_version": "r8-bound-review-v1", "reviews": records}


def valid_reviews(capture: dict[str, Any], payload: dict[str, Any] | None) -> tuple[dict, dict]:
    supplied = payload.get("reviews", {}) if isinstance(payload, dict) else {}
    valid: dict[str, dict[str, Any]] = {}
    status: dict[str, str] = {}
    for turn in capture.get("turns", []):
        if turn.get("decision") != "answer":
            continue
        case_id = str(turn.get("case_id"))
        entry = supplied.get(case_id)
        if not isinstance(entry, dict):
            status[case_id] = "MISSING_REVIEW"
            continue
        if entry.get("answer_sha256") != answer_digest(turn):
            status[case_id] = "STALE_OR_UNBOUND_REVIEW"
            continue
        if entry.get("reviewer_type") not in {"human", "independent_external"} or not entry.get("reviewer"):
            status[case_id] = "INVALID_REVIEWER"
            continue
        claims = turn.get("claims") or []
        items = entry.get("claim_reviews")
        if not isinstance(items, list) or len(items) != len(claims) or entry.get("claims_reviewed") != len(claims):
            status[case_id] = "INCOMPLETE_CLAIM_REVIEW"
            continue
        if [item.get("claim_index") for item in items if isinstance(item, dict)] != list(range(len(claims))):
            status[case_id] = "INCOMPLETE_CLAIM_REVIEW"
            continue
        reviewed = all(all(item.get(k) is True for k in
                           ("supported", "citation_page_correct", "answers_question"))
                       for item in items)
        if entry.get("semantic_support_ok") is not reviewed:
            status[case_id] = "INCONSISTENT_REVIEW"
            continue
        valid[case_id] = entry
        status[case_id] = "SUPPORTED" if reviewed else "UNSUPPORTED"
    return valid, status


def _memory_min(path: Path) -> float | None:
    if not path.is_file():
        return None
    values = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            try:
                value = json.loads(line).get("commit_available_mib")
                if isinstance(value, (int, float)):
                    values.append(float(value))
            except json.JSONDecodeError:
                pass
    return min(values) if values else None


def _frozen_sources(path: Path) -> list[str]:
    if not path.is_file():
        return ["FROZEN_MANIFEST_MISSING"]
    errors = []
    for item in _read(path).get("sources", []):
        source = Path(item["path"])
        if not source.is_absolute():
            source = Path(__file__).resolve().parents[3] / source
        if not source.is_file() or _sha(source) != item["sha256"]:
            errors.append("FROZEN_SOURCE_MISMATCH:" + item["id"])
        if item.get("role") == "holdout" and item.get("tune_allowed") is not False:
            errors.append("HOLDOUT_NOT_ISOLATED:" + item["id"])
    return errors


# P02 (CHG-0417): owner target for P7-S2 is warm P50 <= 7 s. The earlier hard-coded
# 10 s was the R8 handoff objective; a looser target is never accepted.
OWNER_WARM_P50_TARGET_S = 7.0


def report(run_dir: Path, cases_path: Path, *, reviews_path: Path | None = None,
           frozen_path: Path | None = None,
           regressions_path: Path | None = None,
           warm_p50_target_s: float = OWNER_WARM_P50_TARGET_S) -> dict[str, Any]:
    capture_path = run_dir / "browser-capture.json"
    capture = _read(capture_path)
    raw_cases = _read(cases_path)
    cases = raw_cases["cases"] if isinstance(raw_cases, dict) else raw_cases
    payload = _read(reviews_path) if reviews_path and reviews_path.is_file() else None
    bound_reviews, review_status = valid_reviews(capture, payload)
    traces_path = run_dir / "combined-traces.jsonl"
    spans = load_jsonl_spans(traces_path) if traces_path.is_file() else []
    evaluated = evaluate_run(capture, cases, trace_spans=spans,
                             independent_reviews=bound_reviews)
    expected = [str(case["id"]) for case in cases]
    actual = [str(turn.get("case_id")) for turn in capture.get("turns", [])]
    duplicate_cases = sorted(key for key, count in Counter(actual).items() if count > 1)
    missing_cases = sorted(set(expected) - set(actual))
    unexpected_cases = sorted(set(actual) - set(expected))
    blockers = []
    if missing_cases or unexpected_cases or duplicate_cases or len(actual) != len(expected):
        blockers.append("CASE_COVERAGE_INCOMPLETE")
    if evaluated["track_c_performance"]["trace_coverage"]["verification"] != "COMPLETE":
        blockers.append("TRACE_COVERAGE_INCOMPLETE")
    if evaluated["runtime_verification"] != "STABLE_VERIFIED":
        blockers.append("RUNTIME_IDENTITY_UNVERIFIED")
    if evaluated["reload_verification"] != "REOPENED_VERIFIED":
        blockers.append("RELOAD_UNVERIFIED")
    if capture.get("csp_violations") or capture.get("page_errors"):
        blockers.append("BROWSER_SECURITY_OR_PAGE_ERROR")
    if any(value != "SUPPORTED" for value in review_status.values()):
        blockers.append("SEMANTIC_REVIEW_UNRESOLVED_OR_FAILED")
    strict_pass_rate = (evaluated["track_b_correctness"]["counts"].get("PASS", 0) / len(expected)) if expected else None
    if strict_pass_rate is None or strict_pass_rate < 0.9:
        blockers.append("ANSWER_ACCURACY_TARGET_UNMET")
    min_commit = _memory_min(run_dir / "memory-timeline.jsonl")
    if min_commit is None:
        blockers.append("MEMORY_TIMELINE_MISSING")
    if frozen_path is not None:
        blockers.extend(_frozen_sources(frozen_path))
    phases = evaluated["track_c_performance"]["by_phase"]
    warm = phases.get("warm", {})
    if not warm:
        blockers.append("WARM_SAMPLE_MISSING")
    if warm.get("p50_s") is None or warm.get("p50_s") > warm_p50_target_s:
        blockers.append("WARM_LATENCY_TARGET_UNMET")
    claims_reviewed = sum(len((turn.get("claims") or [])) for turn in capture.get("turns", [])
                          if review_status.get(str(turn.get("case_id"))) in {"SUPPORTED", "UNSUPPORTED"})
    supported_claims = sum(sum(item.get("supported") is True and
                               item.get("citation_page_correct") is True for item in entry["claim_reviews"])
                           for entry in bound_reviews.values())
    precision = supported_claims / claims_reviewed if claims_reviewed else None
    if precision is None or precision < 0.9:
        blockers.append("CITATION_PRECISION_TARGET_UNMET")
    regressions = _read(regressions_path) if regressions_path and regressions_path.is_file() else None
    suites = regressions.get("suites", []) if isinstance(regressions, dict) else []
    if not suites or not {"security", "functional", "frontend"}.issubset(
            {s.get("category") for s in suites if isinstance(s, dict) and s.get("status") == "PASS"}):
        blockers.append("REGRESSION_EVIDENCE_INCOMPLETE")
    if any(s.get("status") != "PASS" or s.get("failed") or s.get("errors")
           for s in suites if isinstance(s, dict)):
        blockers.append("REGRESSION_FAILURE")
    correctness = evaluated["track_b_correctness"]["counts"]
    result = {
        "schema_version": "r8-report-v1",
        "targets": {"warm_p50_s": warm_p50_target_s, "answer_accuracy": 0.9, "citation_precision": 0.9},
        "run": run_dir.name,
        "inputs_sha256": {"capture": _sha(capture_path), "cases": _sha(cases_path),
                           "reviews": _sha(reviews_path) if reviews_path and reviews_path.is_file() else None},
        "case_coverage": {"expected": len(expected), "observed": len(actual),
                          "missing": missing_cases, "unexpected": unexpected_cases,
                          "duplicates": duplicate_cases},
        "review_status": review_status,
        "correctness": {"verdict": evaluated["track_b_correctness"]["verdict"],
                        "counts": correctness,
                        "failure_causes": evaluated["track_b_correctness"]["failure_classification_counts"],
                        "strict_pass_rate": strict_pass_rate},
        "citation_precision": {"supported_claims": supported_claims,
                               "reviewed_claims": claims_reviewed,
                               "fraction": precision},
        "performance": {"by_phase": phases,
                        "trace_coverage": evaluated["track_c_performance"]["trace_coverage"],
                        "min_free_commit_mib": min_commit},
        "runtime_verification": evaluated["runtime_verification"],
        "reload_verification": evaluated["reload_verification"],
        "security_observations": {"csp_violations": len(capture.get("csp_violations") or []),
                                  "page_errors": len(capture.get("page_errors") or [])},
        "regressions": regressions,
        "blockers": sorted(set(blockers)),
        "qualification_verdict": "READY_FOR_HUMAN_REVIEW" if not blockers else "NOT_QUALIFIED",
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--frozen", type=Path)
    parser.add_argument("--regressions", type=Path)
    parser.add_argument("--template", type=Path, help="write a bound review template only")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--warm-p50-target", type=float, default=OWNER_WARM_P50_TARGET_S)
    args = parser.parse_args()
    if args.template:
        args.template.write_text(json.dumps(review_template(_read(args.run_dir / "browser-capture.json")),
                                            ensure_ascii=False, indent=2), encoding="utf-8")
        return 0
    if not args.output:
        parser.error("--output is required unless --template is used")
    if args.warm_p50_target > OWNER_WARM_P50_TARGET_S:
        parser.error("the warm P50 target cannot be relaxed above the owner target")
    result = report(args.run_dir, args.cases, reviews_path=args.reviews,
                    warm_p50_target_s=args.warm_p50_target,
                    frozen_path=args.frozen, regressions_path=args.regressions)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": result["qualification_verdict"], "blockers": result["blockers"]}))
    return 0 if not result["blockers"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
