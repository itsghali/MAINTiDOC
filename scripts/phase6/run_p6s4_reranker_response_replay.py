"""Replay authorized P6-S3 paired rankings through the Phase 6 answer and citation service."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from time import perf_counter

from filelock import FileLock

from run_p6s4_qualification import ROOT, read, sha, write
from rt08_oracle import CONTEXT, LOCK, check_model, packet
from s3_data import BASELINE, candidate_pools, frozen_inputs, load_split


PHASE = ROOT / "data/phase6"
ARCHIVE = PHASE / "s3/corrective-comparison-20261203T203425016970Z.json"
ARMS = ("no_reranker", "original", "corrective")
DEPTH = 5


def freeze():
    manifest, baseline = frozen_inputs()
    approval = read(PHASE / "s3/closure-approval.json")
    archive_hash = sha(ARCHIVE.read_bytes())
    if archive_hash != approval["evidence_sha256"][ARCHIVE.relative_to(ROOT).as_posix()]:
        raise ValueError("RERANKER_REPLAY_ARCHIVE_CHANGED")
    archived = read(ARCHIVE)
    annotations, cases, corpus = load_split(manifest, "validation")
    pools = candidate_pools(cases, baseline["partitions"]["validation"])
    refs = {}
    expected = defaultdict(set)
    for row in annotations:
        refs[row["positive_id"]] = row["positive"]
        refs[row["negative_id"]] = row["hard_negative"]
        if row.get("expected_answer"):
            expected[row["question"]].add(row["expected_answer"])
    changed_adapter, changed_neural = [], []
    for case in cases:
        key = case["id"]
        ranked = {arm: archived["predictions"][arm][key]["ranking"] for arm in ARMS}
        if any(len(values) != len(pools[key]) or set(values) != set(pools[key]) for values in ranked.values()):
            raise ValueError(f"NON_IDENTICAL_RERANKER_POOL:{key}")
        if ranked["original"][:DEPTH] != ranked["corrective"][:DEPTH]:
            changed_adapter.append((case, ranked))
        elif ranked["no_reranker"][:DEPTH] != ranked["original"][:DEPTH]:
            changed_neural.append((case, ranked))
    selected = changed_adapter[:3] + changed_neural[:3]
    if not selected:
        raise ValueError("EMPTY_RERANKER_REPLAY")
    result = []
    for case, ranked in selected:
        key = case["id"]
        question = case["inputs"]["question"]
        evidence = {
            arm: [{**packet(refs[uid], corpus[uid])[0], "evidence_id": f"S{rank}", "archived_passage_id": uid}
                  for rank, uid in enumerate(ranked[arm][:DEPTH], 1)]
            for arm in ARMS
        }
        result.append(dict(id=key, question=question, expected_answers=sorted(expected[question]),
                           candidate_pool=pools[key], ranking=ranked, selected_context=evidence,
                           archived_scoring_ms={arm: archived["predictions"][arm][key].get("latency_ms")
                                                for arm in ARMS}))
    return {"source_archive_sha256": archive_hash, "historical_model_selection": "Searchline",
            "baseline_sha256": sha(BASELINE.read_bytes()), "dataset_sha256": baseline["manifest_sha256"],
            "selection": "First up to three cases in each disjoint cohort with a changed top-five ranking.",
            "reranker_execution": archived["execution"], "cases": result}


def replay(frozen, out):
    import assistant_service as app
    from maintidoc.assistant.budget import Budget, scope
    from maintidoc.ingestion.model import IngestionError
    from maintidoc.observability import capture_request_diagnostics
    from maintidoc.security.artifacts import private_execution
    from run_s4_pilot import sample_resources

    index = app.service({"pages": 1}, initialize=False)
    rows = []
    with app.gpu_session(index), FileLock(str(LOCK), timeout=60):
        app.ensure_ollama()
        check_model(app)
        for sequence, case in enumerate(frozen["cases"]):
            for arm in ARMS[sequence % len(ARMS):] + ARMS[:sequence % len(ARMS)]:
                evidence = [{k: v for k, v in item.items() if k != "archived_passage_id"}
                            for item in case["selected_context"][arm]]
                start = perf_counter()
                budget = Budget()
                row = dict(id=case["id"], arm=arm)
                with sample_resources(True) as resources, capture_request_diagnostics() as trace:
                    try:
                        with scope(budget), private_execution():
                            answer, generation = app.generate(
                                case["question"], evidence, [], CONTEXT, False, candidate_only=True,
                                generic_documentary=True, compact_documentary=True)
                            answer, verification = app.review_value(
                                case["question"], answer, evidence, [], CONTEXT, False,
                                generic_documentary=True, check_completeness=True)
                        row.update(status="COMPLETE", answer=answer, generation=generation, verification=verification)
                    except IngestionError as exc:
                        row.update(status="FAILED", reason=exc.code)
                    row.update(seconds=perf_counter() - start, model_calls=budget.model, mcp_calls=budget.mcp,
                               resource_samples=resources, trace=trace.snapshot())
                write(out / f"{case['id']}-{arm}.json", row)
                rows.append(row)
                print(case["id"], arm, row["status"], round(row["seconds"], 3), flush=True)
    write(out / "results.json", {"rows": rows, "boundary": "Historical frozen candidate replay, local answer service"})


def main():
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    frozen = freeze()
    write(args.output / "frozen-pools.json", frozen)
    print("Verified source-bound archived pools:", len(frozen["cases"]), flush=True)
    if args.live:
        os.environ.update(MAINTIDOC_NETWORK_PROFILE="local-v1", MAINTIDOC_OBSERVABILITY_MODE="off",
                          LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false")
        replay(frozen, args.output)


if __name__ == "__main__":
    main()
