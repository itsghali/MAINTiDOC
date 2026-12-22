"""P02: score R9-packet flow replays with the frozen R9 rubric, without touching R9 evidence.

    python scripts/phase7/recovery/p02_score_replay.py <flow.json> [<flow.json> ...] --output <file>

The baseline is ``data/phase7/s2/recovery/r9-model-comparison/flow-qwen.json``
(frozen R9 flow). Rows are classified by ``r9_score.classify`` against the same
rubric; summaries use ``r9_score.summarize``. Per-case outcome changes are listed.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts/phase7/recovery"), str(ROOT / "src")]

import r9_score  # noqa: E402

BASELINE = ROOT / "data/phase7/s2/recovery/r9-model-comparison/flow-qwen.json"


def score(path):
    flow = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = []
    for row in flow["rows"]:
        final = row.get("final")
        s = r9_score.classify(row["case"], final.get("decision") if final else row.get("decision"), final)
        s.update(case=row["case"], wall_s=row.get("wall_s"),
                 recovery=(row.get("recovery") or {}).get("strategy"),
                 absence_rescue=(row.get("absence_rescue") or {}).get("applied", False),
                 extractive_steps_added=row.get("extractive_steps_added", 0))
        rows.append(s)
    return dict(label=flow.get("label"), model=flow.get("model"), summary=r9_score.summarize(rows),
                rows={r["case"]: r for r in rows})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("flows", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base = score(BASELINE)
    result = dict(baseline=dict(path=str(BASELINE.relative_to(ROOT)), summary=base["summary"]), runs=[])
    for path in args.flows:
        run = score(path)
        changes = {case: dict(before=base["rows"][case]["outcome"], after=row["outcome"],
                              facts_before=f"{base['rows'][case]['facts_hit']}/{base['rows'][case]['facts_total']}",
                              facts_after=f"{row['facts_hit']}/{row['facts_total']}")
                   for case, row in run["rows"].items()
                   if case in base["rows"] and (row["outcome"] != base["rows"][case]["outcome"]
                                                or row["facts_hit"] != base["rows"][case]["facts_hit"])}
        result["runs"].append(dict(path=str(path), label=run["label"], summary=run["summary"], changes=changes,
                                   rows=run["rows"]))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(baseline=result["baseline"]["summary"],
                          runs=[dict(label=r["label"], summary=r["summary"], changes=r["changes"])
                                for r in result["runs"]]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
