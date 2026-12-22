"""P02: print a compact review sheet for one run (question, reference, decision, claims, cited text).

    python scripts/phase7/recovery/p02_review_sheet.py <run-dir> <cases.json> [--case ID ...]

Read-only. The reviewer uses it to fill the bound review (r8_qualification.py --template).
The cited text is the captured evidence text of the cited source id (truncated for display).
"""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--case", nargs="*")
    parser.add_argument("--width", type=int, default=260)
    args = parser.parse_args()
    capture = json.loads((args.run_dir / "browser-capture.json").read_text(encoding="utf-8-sig"))
    cases = {c["id"]: c for c in json.loads(args.cases.read_text(encoding="utf-8"))["cases"]}
    for turn in capture["turns"]:
        if args.case and turn["case_id"] not in args.case:
            continue
        case = cases.get(turn["case_id"], {})
        ref = case.get("reference") or {}
        print(f"=== {turn['case_id']} [{turn.get('perf_phase')}] {turn.get('wall_s')}s state={turn.get('state')} "
              f"err={turn.get('error')} decision={turn.get('decision')} expected={case.get('expected_decision')} "
              f"cat={turn.get('decision_category')} degraded={turn.get('retrieval_degraded')}")
        print(f"Q: {turn['question']}")
        if ref:
            print(f"REF: {ref.get('expected_answer')} | ev: " + "; ".join(
                f"{e.get('document')} p{e.get('page')} '{(e.get('quote') or '')[:80]}'" for e in ref.get('evidence', [])))
        for fact in case.get("required_facts") or []:
            print(f"REQ: {fact}")
        if turn.get("clarification"):
            print(f"CLAR: {turn['clarification'][:args.width]}")
        evidence = {e.get("id"): e for e in turn.get("evidence") or []}
        for index, claim in enumerate(turn.get("claims") or []):
            ev = evidence.get(claim.get("source_id"), {})
            print(f"  [{index}] {claim.get('statement')}")
            print(f"      quote({claim.get('source_id')} {str(ev.get('document_id'))[3:15]} p{ev.get('page')}): "
                  f"{(claim.get('quote') or '')[:args.width]}")
            text = (ev.get("text") or "").replace("\n", " ")
            if text and claim.get("quote", "")[:40] not in text:
                print(f"      SOURCE TEXT: {text[:args.width]}")


if __name__ == "__main__":
    main()
