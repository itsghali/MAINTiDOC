"""Compare local warm RAG routes; never promote an unvalidated route."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/phase1"))
PRIMARY = ("control-series-icon", "text-searchline")
MODES = {"reference": (None, False), "zero-shortlist": (0, True),
         "depth-3": (3, False), "depth-5": (5, False), "adaptive": (None, False),
         "scoped-zero": (None, False), "scoped-compact": (None, False),
         "scoped-parallel": (None, False), "scoped-linked": (None, False), "generic": (None, False)}
SCREENING_MODES = ("scoped-linked",)
TARGET = 10.0


def assess(row):
    """Use the V4 quality contract, plus safe non-answer controls."""
    if row.get("status") != "COMPLETE" or row.get("mcp_calls") != 0:
        return False
    citations = row.get("citations") or []
    if not row.get("expected_answer"):
        return row.get("expected_decision_met") is True and row.get("safe_non_answer") is True
    if (row.get("decision") != "answer" or row.get("expected_page_cited") is not True
            or not citations or not all(c.get("quote_matches_retrieved_passage") is True for c in citations)):
        return False
    anchors = row.get("fact_anchors_found") or []
    if anchors and all(anchors):
        return True
    # Existing V4 semantic adjudication for a supported French equivalent.
    return bool(row.get("case") == "control-series-icon" and anchors and anchors[0]
                and any("toutes les secondes" in c["statement"].lower()
                        and "every second" in c["quote"].lower() for c in citations))


def summary(rows, expected):
    return {mode: {
        "runs": len(group := [r for r in rows if r["mode"] == mode and r["phase"] == "warm"]),
        "quality_pass": len(group) == expected and all(r["quality"] for r in group),
        "median_seconds": median([r["wall_seconds"] for r in group]) if group else None,
        "max_seconds": max((r["wall_seconds"] for r in group), default=None),
        "target_pass": len(group) == expected and all(r["passed"] for r in group),
    } for mode in dict.fromkeys(r["mode"] for r in rows if r["phase"] == "warm")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=1, choices=(1, 2, 3))
    parser.add_argument("--mode", action="append", choices=tuple(MODES))
    parser.add_argument("--expanded", action="store_true", help="All frozen text and non-answer controls")
    parser.add_argument("--qualification", action="store_true", help="Measure complete responses without heavy resource sampling or all-candidate tracing")
    parser.add_argument("--application-routing", action="store_true", help="Use the actual text-first UI modality settings instead of forcing text-only retrieval")
    args = parser.parse_args()
    modes = args.mode or list(SCREENING_MODES)
    if len(set(modes)) != len(modes):
        parser.error("Duplicate mode")
    if os.environ.get("MAINTIDOC_ASSISTANT_RUNTIME") != "optimized" or os.environ.get("MAINTIDOC_CANDIDATE_RETRIEVAL") != "1":
        parser.error("Use Start-P6S4Reactive.ps1 -Benchmark")
    from run_s4_pilot import verified_cases, run_live, write_json, runtime_status
    import assistant_service as app

    cases, model = verified_cases(application_controls=True)
    by_id = {c["id"]: c for c in cases}
    ids = tuple(c["id"] for c in cases if "image" not in c) if args.expanded else PRIMARY
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = ROOT / "scratch/p6-s4-recovery" / ("reactive-" + stamp)
    out.mkdir(parents=True, exist_ok=False)
    readiness = runtime_status(model)
    write_json(out / "preflight.json", dict(readiness=readiness, modes=modes, cases=ids,
                                          repetitions=args.repetitions, target_seconds=TARGET,
                                          qualification=args.qualification,
                                          application_routing=args.application_routing,
                                          profile_resources=not args.qualification,
                                          trace_candidates=not args.qualification))
    if readiness["weights"] != "VERIFIED" or not all(v == "REACHABLE" for v in readiness["stores"].values()):
        raise SystemExit(f"Preflight blocked; see {out}")
    rows = []

    def execute(mode, case, phase):
        depth, shortlist = MODES[mode]
        folder = out / f"{len(rows)+1:03d}-{mode}-{case}-{phase}"
        folder.mkdir()
        report = run_live([by_id[case]], folder, profile_resources=not args.qualification,
                          trace_candidates=not args.qualification, stop_on_failure=False,
                          rerank_depth=depth, fast_shortlist=shortlist,
                          adaptive_routing=mode == 'adaptive', scoped_ranking=mode in {'scoped-zero', 'scoped-compact', 'scoped-parallel', 'scoped-linked'},
                          compact_documentary=mode in {'scoped-compact', 'scoped-parallel', 'scoped-linked', 'generic'},
                          parallel_source_reads=mode in {'scoped-parallel', 'scoped-linked', 'generic'},
                          linked_quotes=mode in {'scoped-linked', 'generic'}, application_routing=args.application_routing,
                          generic_ranking=mode == 'generic')
        row, = report["results"]
        quality = assess(row)
        metrics = row.get("performance") or {}
        actual_depth = metrics.get("candidate_rerank_depth")
        admission = (metrics.get("retrieval_seconds") or {}).get("qwen_admission_seconds")
        reused = ((metrics.get("cuda_workers") or {}).get("query") or {}).get("worker_reused")
        elapsed = row["wall_seconds"]
        # Refusal before retrieval may correctly have no worker or depth.
        expected_route = depth is None or actual_depth == depth or (
            row.get("safe_non_answer") is True and actual_depth is None)
        if mode == "adaptive" and row.get("expected_answer"):
            expected_route = (metrics.get("candidate_adaptive_route") in {"fast", "deep"}
                              or metrics.get("candidate_route") == "catalogue")
        if mode in {"scoped-zero", "scoped-compact", "scoped-parallel", "scoped-linked"} and row.get("expected_answer"):
            expected_route = ((metrics.get("candidate_scoped_route") == "fast" and actual_depth == 0)
                              or (metrics.get("candidate_scoped_route") == "deep" and actual_depth in (10, 20))
                              or metrics.get("candidate_route") == "catalogue")
        if mode == "generic" and row.get("expected_answer"):
            expected_route = (metrics.get("candidate_route") == "generic" and
                              ((metrics.get("candidate_generic_route") == "fast" and actual_depth == 0)
                               or (metrics.get("candidate_generic_route") == "deep" and
                                   type(actual_depth) is int and 1 <= actual_depth <= 20))
                              and metrics.get("compact_documentary") is True
                              and metrics.get("linked_quotes") is True
                              and metrics.get("completeness_review") is True)
        if mode == "zero-shortlist" and row.get("expected_answer"):
            expected_route = expected_route and (metrics.get("candidate_fast_shortlist") is True
                                                 or metrics.get("candidate_route") == "catalogue")
        if mode in {"scoped-compact", "scoped-parallel", "scoped-linked"} and metrics.get("candidate_scoped_route") == "fast":
            expected_route = expected_route and metrics.get("compact_documentary") is True
        if mode == "scoped-linked" and metrics.get("candidate_scoped_route") == "fast":
            expected_route = expected_route and metrics.get("linked_quotes") is True and metrics.get("completeness_review") is True
        # Explicit visual queries legitimately take the original visual path.
        # Keep the exact same quality and latency gates; do not require CPU-only routing telemetry.
        visual_route = args.application_routing and (row.get("input_routing") or {}).get("placement") == "cuda"
        if visual_route and depth is None:
            expected_route = metrics.get("query_placement") == "cuda"
        passed = quality and expected_route and elapsed < TARGET
        if phase == "warm" and row.get("expected_answer") and not visual_route:
            passed = passed and reused is True and isinstance(admission, (int, float)) and admission <= 5
        record = dict(mode=mode, case=case, phase=phase, quality=quality, passed=passed,
                      wall_seconds=elapsed, depth=actual_depth, admission_seconds=admission,
                      resource_sampling=not args.qualification,
                      all_candidate_tracing=not args.qualification,
                      application_seconds=(row["request_timing"]["application_ms"]/1000
                                           if row.get("request_timing") and row["request_timing"].get("application_ms") is not None else None),
                      worker_reused=reused, decision=row.get("decision"), error=row.get("error"),
                      application_routing=args.application_routing,
                      input_routing=row.get("input_routing"), query_placement=metrics.get("query_placement"),
                      rerank_placement=metrics.get("rerank_placement"),
                      adaptive_route=metrics.get("candidate_adaptive_route"),
                      adaptive_reason=metrics.get("candidate_adaptive_reason"),
                      generic_route=metrics.get("candidate_generic_route"),
                      generic_reason=metrics.get("candidate_generic_reason"),
                      scoped_route=metrics.get("candidate_scoped_route"),
                      scoped_reason=metrics.get("candidate_scoped_reason"),
                      compact_documentary=metrics.get("compact_documentary"),
                      linked_quotes=metrics.get("linked_quotes"),
                      linked_quotes_required=metrics.get("linked_quotes_required"),
                      linked_quote_count=metrics.get("linked_quote_count"),
                      linked_quotes_used=metrics.get("linked_quotes_used"),
                      completeness_review=metrics.get("completeness_review"),
                      fact_anchors_found=row.get("fact_anchors_found"),
                      expected_page_cited=row.get("expected_page_cited"),
                      generation_seconds=metrics.get("vlm_generation_seconds"),
                      review_seconds=metrics.get("vlm_review_seconds"),
                      generation_tokens=(metrics.get("ollama_generation") or {}).get("eval_count"),
                      rerank_seconds=((metrics.get("cuda_workers") or {}).get("rerank") or {}).get("seconds"),
                      exclusive_seconds={k: round(v/1000, 3) for k, v in
                          ((row.get("request_timing") or {}).get("exclusive_ms") or {}).items()},
                      evidence_folder=folder.name)
        rows.append(record)
        write_json(out / f"progress-{len(rows):03d}.json", record)
        print("REACTIVE", json.dumps(record, ensure_ascii=True), flush=True)

    try:
        # Warm the requested route instead of running an unrelated expensive
        # reference reranker when screening a fast-path-only candidate.
        execute(modes[0], PRIMARY[0], "prime")
        # Interleave configurations and reverse order between repetitions.
        for repetition in range(args.repetitions):
            for case in (ids if repetition % 2 == 0 else tuple(reversed(ids))):
                for mode in (modes if repetition % 2 == 0 else list(reversed(modes))):
                    execute(mode, case, "warm")
    finally:
        app.release_worker()
    results = summary(rows, len(ids) * args.repetitions)
    write_json(out / "review.json", dict(results=results, records=rows, target_seconds=TARGET,
        qualification="Isolated text benchmark, manual semantic review and interactive latency not certified. No route promoted.",
        resource_sampling=not args.qualification, all_candidate_tracing=not args.qualification,
        application_routing=args.application_routing))
    print(json.dumps(results, indent=2), flush=True)
    print(f"Evidence: {out}", flush=True)
    passed = any(r["target_pass"] for r in results.values())
    print("SCREENING TARGET PASS (not promotion)" if passed else "SCREENING TARGET NOT MET", flush=True)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
