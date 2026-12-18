"""Show verified quote anchors, candidate ranks and answers for semantic review."""
import argparse
import json
from pathlib import Path

from score_p6s4_qualification import load, retrieval


def inspect(row, truth):
    exact = []
    for reference in truth:
        ev = reference["truth"]
        ids = set(reference["index_matches"] if ev["kind"] == "text" else reference["visual_page_elements"])
        stages = {}
        for stage in row["trace"]["tracked_passages"]:
            for hit in stage["hits"]:
                if hit.get("index_id") == reference["index_id"] and hit.get("element_id") in ids:
                    rank = hit["rank"]
                    stages[stage["stage"]] = min(rank, stages.get(stage["stage"], rank))
        exact.append(dict(document=ev["document"], page=ev["page"], kind=ev["kind"],
                          quote=ev.get("quote") or ev.get("observation"),
                          matching_elements=sorted(ids), extracted_elements=reference["extraction_matches"],
                          rank_by_stage=stages))
    return dict(index_anchors=exact, text_page_ranking=retrieval(row))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("questions", nargs="*")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--audit", type=Path)
    parser.add_argument("--directory", type=Path, help="Frozen dataset directory if the run is stored elsewhere")
    args = parser.parse_args()
    directory = args.directory or args.run.parent
    audit = load(args.audit or directory / "index-evidence-audit.json")["evidence"]
    manifest = load(directory / "manifest-validated.json")
    # Historical audits predate index IDs in each anchor. Join through the
    # frozen index binding, since element names can repeat across documents.
    indexes = {d["key"]: d["index_id"] for d in load(directory / "corpus-index.json")["documents"]}
    keys = {d["sha256"]: k for k, d in manifest["documents"].items()}
    details = {}
    for row in load(args.run / "benchmark.json")["rows"]:
        if args.questions and row["id"] not in args.questions:
            continue
        references = audit.get(row.get("case_id", row["id"]), [])
        diagnosis = inspect(row, [{**r, "index_id": indexes[r["truth"]["document"]]} for r in references])
        details[row["id"]] = diagnosis
        if args.output:
            continue
        print(row["id"], row["status"], round(row["wall_seconds"], 2), row["expected_decision"], row["expected_answer"])
        if row["status"] != "COMPLETE":
            print(row["error"], row["failure"], row["worker_diagnostics"])
            continue
        ans = row["answer"]
        print(ans["decision"], ans["clarification"], ans["observations"])
        print("route", row["performance"]["candidate_generic_route"], "rank", diagnosis["text_page_ranking"])
        print("context", [(keys[e["source_sha256"]], e["page"], e["kind"]) for e in row["evidence"]])
        for c in row["citations"]:
            print(f"  {c['statement']} [{keys[c['source_sha256']]} {c['page']}] {c['quote']}")
        for entry in diagnosis["index_anchors"]:
            print("  gold:", entry["document"], entry["page"], entry["quote"], entry["rank_by_stage"])
    if args.output:
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(details, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
