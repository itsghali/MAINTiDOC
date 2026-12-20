"""Summarize matched authenticated Web ranking arms without promoting either."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _arm(directory, expected):
    run = _read(directory / "run-meta.json")
    capture = _read(directory / "browser-capture.json")
    evaluation = _read(directory / "evaluation.json")
    profile = _read(directory / "runtime-config-public.json")["documentary_profile"]
    expected_log = f"documentary_profile={expected} inference_fingerprint={profile['fingerprint']}"
    if (not capture.get("finished_utc") or profile["name"] != expected or
            not re.fullmatch(r"[0-9a-f]{64}", profile["fingerprint"]) or
            expected_log not in (directory / "server.stderr.log").read_text(encoding="utf-8-sig")):
        raise ValueError(f"Incomplete or unverified runtime: {directory.name}")
    results = evaluation["turns"]
    turns = capture["turns"]
    ids = [row["case_id"] for row in turns]
    if not ids or len(set(ids)) != len(ids) or ids != [row["case_id"] for row in results]:
        raise ValueError(f"Missing, repeated or misaligned cases: {directory.name}")
    return run, profile, turns, results


def compare(baseline, generic):
    ra, pa, ta, ea = _arm(baseline, "interactive")
    rb, pb, tb, eb = _arm(generic, "generic-comparison")
    if (ra["head"], ra["cases_file"]) != (rb["head"], rb["cases_file"]):
        raise ValueError("Different Git heads or case manifests")
    manifest = _read(Path(ra["cases_file"]))
    expected_ids = [case["id"] for case in manifest["cases"]]
    if [[row["case_id"] for row in turns] for turns in (ta, tb)] != [expected_ids, expected_ids]:
        raise ValueError("Arms did not complete the full case manifest in order")
    if [row["question"] for row in ta] != [row["question"] for row in tb]:
        raise ValueError("Questions differ")
    if pa["fingerprint"] == pb["fingerprint"]:
        raise ValueError("Experimental profiles did not diverge")
    case_rows = []
    for index, (a, b, ya, yb) in enumerate(zip(ta, tb, ea, eb)):
        case_rows.append({"case": a["case_id"], "first_turn": index == 0,
                          "interactive_seconds": a["wall_s"], "generic_seconds": b["wall_s"],
                          "interactive_verdict": ya["correctness_verdict"],
                          "generic_verdict": yb["correctness_verdict"]})
    return {"status": "DIAGNOSTIC_ONLY", "head": ra["head"],
            "limitations": ["Not a direct-vs-Web run", "Compare observed first turns separately",
                            "No independent review or authorized corpus parity inferred",
                            "Matching Git HEAD does not identify uncommitted source changes"],
            "manifest_sha256_at_comparison": hashlib.sha256(Path(ra["cases_file"]).read_bytes()).hexdigest(),
            "profiles": [pa, pb],
            "interactive_verdicts": dict(Counter(row["correctness_verdict"] for row in ea)),
            "generic_verdicts": dict(Counter(row["correctness_verdict"] for row in eb)),
            "cases": case_rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("interactive", type=Path)
    parser.add_argument("generic", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.interactive, args.generic)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)


if __name__ == "__main__":
    main()
