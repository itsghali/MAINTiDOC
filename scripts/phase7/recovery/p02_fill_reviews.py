"""P02: build the bound review file for one run from a reviewer's verdict file.

    python scripts/phase7/recovery/p02_fill_reviews.py <run-dir> <verdicts.json> --output <reviews.json>

``verdicts.json``::

    {"reviewer": "...", "reviewer_type": "independent_external",
     "answers": {"<case>": {"answer_correct": true, "rationale": "...",
                            "claims": [[supported, citation_page_correct, answers_question, "rationale"], ...]}},
     "nonanswers": {"<case>": {"answer_correct": true, "rationale": "..."}}}

Per-claim fields feed ``r8_qualification.valid_reviews`` (bound by ``answer_sha256``);
``semantic_support_ok`` is derived, never typed. ``answer_correct`` is the answer-level
judgment against the frozen reference (decision, expected facts, right equipment) and is
reported as semantic accuracy separately from the reporter's strict count.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r8_qualification import review_template  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("verdicts", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    capture = json.loads((args.run_dir / "browser-capture.json").read_text(encoding="utf-8-sig"))
    verdicts = json.loads(args.verdicts.read_text(encoding="utf-8"))
    template = review_template(capture)
    turns = {t["case_id"]: t for t in capture["turns"]}
    missing = []
    for case_id, entry in template["reviews"].items():
        verdict = verdicts["answers"].get(case_id)
        if verdict is None or len(verdict["claims"]) != len(entry["claim_reviews"]):
            missing.append(case_id)
            continue
        for item, (supported, page_ok, answers, rationale) in zip(entry["claim_reviews"], verdict["claims"]):
            item.update(supported=supported, citation_page_correct=page_ok, answers_question=answers,
                        rationale=rationale)
        entry.update(reviewer_type=verdicts["reviewer_type"], reviewer=verdicts["reviewer"],
                     claims_reviewed=len(entry["claim_reviews"]),
                     semantic_support_ok=all(i["supported"] and i["citation_page_correct"] and i["answers_question"]
                                             for i in entry["claim_reviews"]),
                     answer_correct=verdict["answer_correct"], answer_rationale=verdict["rationale"])
    nonanswers = {}
    for case_id, turn in turns.items():
        if turn.get("decision") == "answer":
            continue
        verdict = verdicts.get("nonanswers", {}).get(case_id)
        if verdict is None:
            missing.append(case_id)
            continue
        nonanswers[case_id] = dict(decision=turn.get("decision"), **verdict)
    if missing:
        raise SystemExit(f"verdicts missing or claim count mismatch: {missing}")
    template["nonanswer_judgments"] = nonanswers
    template["reviewer_note"] = verdicts.get("note")
    args.output.write_text(json.dumps(template, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(template['reviews'])} answers, {len(nonanswers)} non-answers -> {args.output}")


if __name__ == "__main__":
    main()
