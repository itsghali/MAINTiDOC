"""P02 (CHG-0417): aggregate per-cohort R8 reports into one measured gap table.

    python scripts/phase7/recovery/p02_aggregate.py --run <cohort>=<run-dir> [...] --output <file>

Each run directory must hold ``browser-capture.json`` and ``r8-report.json``
(written by ``r8_qualification.py``). Values are computed from the captured
turns only: wall-clock latency per phase (nearest-rank percentiles, n given),
the reporter's strict pass count, bound-review citation precision, decision
correctness for expected non-answers, false abstentions on expected answers,
and degraded-ranking turns. Nothing is estimated or extrapolated.
"""
import argparse
import json
import math
from pathlib import Path


def percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]


def cohort(name, run_dir, cases_path):
    capture = json.loads((run_dir / "browser-capture.json").read_text(encoding="utf-8"))
    report = json.loads((run_dir / "r8-report.json").read_text(encoding="utf-8"))
    cases = json.loads(Path(cases_path).read_text(encoding="utf-8"))["cases"] if cases_path else []
    expected = {c["id"]: c.get("expected_decision", "answer") for c in cases}
    turns = capture.get("turns", [])
    warm = [t["wall_s"] for t in turns if t.get("perf_phase") == "warm" and isinstance(t.get("wall_s"), (int, float))]
    cold = [t["wall_s"] for t in turns if t.get("perf_phase") == "first_request"]
    answers_expected = [t for t in turns if expected.get(t["case_id"], "answer") == "answer"]
    nonanswers_expected = [t for t in turns if expected.get(t["case_id"], "answer") != "answer"]
    false_abstention = [t["case_id"] for t in answers_expected
                        if t.get("decision") in ("abstain", "clarify") and not t.get("retrieval_degraded")]
    nonanswer_ok = [t["case_id"] for t in nonanswers_expected if t.get("decision") == expected[t["case_id"]]]
    counts = report["correctness"]["counts"]
    n = len(turns)
    reviews_path = run_dir / "r8-bound-reviews.json"
    semantic = None
    if reviews_path.is_file():
        reviews = json.loads(reviews_path.read_text(encoding="utf-8"))
        verdicts = {**{k: v.get("answer_correct") for k, v in reviews.get("reviews", {}).items()},
                    **{k: v.get("answer_correct") for k, v in reviews.get("nonanswer_judgments", {}).items()}}
        judged = [verdicts.get(t["case_id"]) for t in turns]
        semantic = dict(correct=sum(v is True for v in judged), judged=sum(v is not None for v in judged), n=n,
                        incorrect_cases=[t["case_id"] for t in turns if verdicts.get(t["case_id"]) is False])
    return dict(
        cohort=name, run=run_dir.name, n=n, verdict=report["qualification_verdict"], blockers=report["blockers"],
        strict_pass=counts.get("PASS", 0), accuracy=(counts.get("PASS", 0) / n) if n else None,
        semantic_accuracy=semantic,
        correctness_counts=counts, failure_causes=report["correctness"].get("failure_causes"),
        citation_precision=report["citation_precision"],
        expected_answers=len(answers_expected), false_abstentions=false_abstention,
        expected_nonanswers=len(nonanswers_expected), nonanswer_correct=len(nonanswer_ok),
        ranking_degraded=[t["case_id"] for t in turns if t.get("retrieval_degraded")],
        errors=[t["case_id"] for t in turns if t.get("error")],
        warm=dict(n=len(warm), p50_s=percentile(warm, 50), p90_s=percentile(warm, 90),
                  max_s=max(warm) if warm else None),
        cold_first_turn_s=cold[0] if cold else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="append", required=True, help="cohort=run_dir[=cases_file]")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for item in args.run:
        name, run_dir, *rest = item.split("=")
        rows.append(cohort(name, Path(run_dir), rest[0] if rest else None))
    warm = []
    for item in args.run:
        _, run_dir, *_ = item.split("=")
        capture = json.loads((Path(run_dir) / "browser-capture.json").read_text(encoding="utf-8"))
        warm += [t["wall_s"] for t in capture["turns"] if t.get("perf_phase") == "warm"]
    total = sum(r["n"] for r in rows)
    reviewed = sum(r["citation_precision"]["reviewed_claims"] or 0 for r in rows)
    supported = sum(r["citation_precision"]["supported_claims"] or 0 for r in rows)
    result = dict(cohorts=rows, aggregate=dict(
        n=total, strict_pass=sum(r["strict_pass"] for r in rows),
        accuracy=sum(r["strict_pass"] for r in rows) / total if total else None,
        semantic_correct=sum((r["semantic_accuracy"] or {}).get("correct", 0) for r in rows),
        semantic_judged=sum((r["semantic_accuracy"] or {}).get("judged", 0) for r in rows),
        citation_precision=dict(supported=supported, reviewed=reviewed,
                                fraction=supported / reviewed if reviewed else None),
        false_abstentions=sum(len(r["false_abstentions"]) for r in rows),
        expected_answers=sum(r["expected_answers"] for r in rows),
        nonanswer_correct=sum(r["nonanswer_correct"] for r in rows),
        expected_nonanswers=sum(r["expected_nonanswers"] for r in rows),
        ranking_degraded=sum(len(r["ranking_degraded"]) for r in rows),
        warm=dict(n=len(warm), p50_s=percentile(warm, 50), p90_s=percentile(warm, 90),
                  max_s=max(warm) if warm else None)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["aggregate"], indent=2))


if __name__ == "__main__":
    main()
