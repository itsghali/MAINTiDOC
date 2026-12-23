"""P02c (CHG-0475/0476): per-run review bookkeeping for the measurement and requalification runs.

  reuse  --run <run-id> --cohort <cb|owner|q50|xdoc|holdout|fresh|photoctl>
         Reuses a verdict only for a byte-identical answer (``p02b_reuse_reviews`` fingerprint)
         from the P02b runs of the same cohort and from P02c runs already reviewed. Writes
         ``data/phase7/s2/p02c/reviews/<run>-verdicts.json`` and ``<run>-pending.md`` (question,
         frozen reference, decision, claims with quotes and cited excerpt) for a fresh review.
  merge  --run <run-id> --verdicts <file>
         Adds fresh verdicts (same format as ``p02_fill_reviews``) for pending cases only.
  report --run <run-id> --cohort <c>
         ``p02_fill_reviews`` -> ``r8_qualification`` report (bound reviews, frozen sources).

Verdicts are AI-agent reviews (Claude), independent of the answering model, NOT human reviews.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REC = ROOT / "data/phase7/s2/recovery"
P02B = ROOT / "data/phase7/s2/p02b"
OUT = ROOT / "data/phase7/s2/p02c/reviews"
REG = ROOT / "data/phase7/s2/p02c/regressions.json"
W = ROOT / "data/phase7/s2/p02/web-cases"
CASES = {
    "cb": P02B / "web-cases/r1b-live-cases-v3.json", "owner": P02B / "web-cases/r1b-live-cases-v3.json",
    "q50": W / "qualification-50-v1.json", "xdoc": W / "qualification-cross-document-v1.json",
    "holdout": W / "qualification-holdout-v1.json", "fresh": W / "qualification-i10-s5-fresh.json",
    "photoctl": W / "upload-control-v1.json",
}
OLD = {
    "cb": [("p02b-cb-allb-20261223T024641Z", "cb-allb"), ("p02b-cb-all-20261222T222752Z", "cb-all")],
    "owner": [("p02b-qual3-owner-20261223T012930Z", "qual-owner")],
    "q50": [("p02b-qual3-q50-20261223T014002Z", "qual-q50"), ("p02b-qual4-q50sub-20261223T023620Z", "qual-q50sub")],
    "xdoc": [("p02b-qual3-xdoc-20261223T021142Z", "qual-xdoc")],
    "holdout": [("p02b-qual3-holdout-20261223T020446Z", "qual-holdout")],
    "fresh": [("p02b-qual3-fresh-20261223T021549Z", "qual-fresh")],
    "photoctl": [("p02b-qual3-photoctl-20261223T022850Z", "qual-photoctl")],
}
COHORT_TAG = {"cb": "-cb-", "owner": "-owner-", "q50": "-q50-", "xdoc": "-xdoc-", "holdout": "-holdout-",
              "fresh": "-fresh-", "photoctl": "-photoctl-"}


def _py(*args):
    env = {"PYTHONPATH": f"{ROOT / 'src'};{ROOT};{ROOT / 'scripts/phase7/recovery'};{ROOT / 'scripts/phase1'}",
           "PYTHONUTF8": "1"}
    import os
    return subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, env={**os.environ, **env},
                          capture_output=True, text=True, encoding="utf-8")


def old_pairs(cohort, run):
    pairs = [(REC / r, P02B / "reviews" / f"{v}-verdicts.json") for r, v in OLD[cohort]]
    for f in sorted(OUT.glob("p02c-*-verdicts.json")):
        rid = f.name[: -len("-verdicts.json")]
        if rid != run and COHORT_TAG[cohort] in rid and (REC / rid).exists():
            data = json.loads(f.read_text(encoding="utf-8"))
            if not [k for k, v in data.get("provenance", {}).items() if v == "pending"]:
                pairs.append((REC / rid, f))
    return [(r, v) for r, v in pairs if r.exists() and v.exists()]


def reuse(run, cohort):
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{run}-verdicts.json"
    args = [ROOT / "scripts/phase7/recovery/p02b_reuse_reviews.py", "--new", REC / run, "--out", out]
    for r, v in old_pairs(cohort, run):
        args += ["--old", r, v]
    res = _py(*args)
    if res.returncode:
        raise SystemExit(res.stderr)
    summary = json.loads(res.stdout.strip().splitlines()[-1])
    cases = {c["id"]: c for c in json.loads(CASES[cohort].read_text(encoding="utf-8"))["cases"]}
    capture = {t["case_id"]: t for t in json.loads((REC / run / "browser-capture.json").read_text(encoding="utf-8"))["turns"]}
    lines = [f"# Pending review - {run} ({len(summary['pending'])} of {summary['turns']})", ""]
    for cid in summary["pending"]:
        c, t = cases.get(cid, {}), capture[cid]
        ref = c.get("reference") or {}
        lines += [f"## {cid}", f"Q: {t['question']}", f"Expected: {c.get('expected_decision')} | reference: {ref.get('expected_answer')}",
                  f"Facts: {c.get('required_facts')} | forbidden: {c.get('forbidden_facts') or c.get('forbidden_patterns')}",
                  f"Decision: {t.get('decision')} ({t.get('decision_category')}) | clarification: {t.get('clarification')}"]
        ev = {e.get("id"): e for e in t.get("evidence") or []}
        for i, cl in enumerate(t.get("claims") or [], 1):
            e = ev.get(cl.get("source_id")) or {}
            lines += [f"- claim {i}: {cl.get('statement')} [{cl.get('source_id')} p.{e.get('page')} {str(e.get('document_id'))[3:15]}]",
                      f"  quote: {cl.get('quote')}", f"  excerpt: {(e.get('text') or '')[:600]}"]
        lines.append("")
    (OUT / f"{run}-pending.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


def merge(run, verdicts):
    out = OUT / f"{run}-verdicts.json"
    data = json.loads(out.read_text(encoding="utf-8"))
    new = json.loads(Path(verdicts).read_text(encoding="utf-8"))
    for section in ("answers", "nonanswers"):
        for cid, v in (new.get(section) or {}).items():
            if data["provenance"].get(cid) != "pending":
                raise SystemExit(f"{cid} is not pending")
            data[section][cid] = v
            data["provenance"][cid] = "p02c-session"
    data["reviewer"] = ("Claude Opus 5.5 AI agent (verdicts reused only for byte-identical answers; P02c session for "
                        "new ones); independent of the answering model; NOT a human review")
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    left = [k for k, v in data["provenance"].items() if v == "pending"]
    print(json.dumps(dict(pending_left=left)))


def report(run, cohort):
    rd = REC / run
    v = OUT / f"{run}-verdicts.json"
    res = _py(ROOT / "scripts/phase7/recovery/p02_fill_reviews.py", rd, v, "--output", rd / "r8-bound-reviews.json")
    if res.returncode:
        raise SystemExit(res.stderr)
    res = _py(ROOT / "scripts/phase7/recovery/r8_qualification.py", "--run-dir", rd, "--cases", CASES[cohort],
              "--reviews", rd / "r8-bound-reviews.json", "--frozen", ROOT / "scripts/phase7/recovery/r8_frozen_sources_v1.json",
              *(["--regressions", REG] if REG.exists() else []), "--output", rd / "r8-report.json")
    print(res.stdout[-600:], res.stderr[-600:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["reuse", "merge", "report"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--cohort", choices=sorted(CASES))
    ap.add_argument("--verdicts")
    a = ap.parse_args()
    if a.cmd == "reuse":
        reuse(a.run, a.cohort)
    elif a.cmd == "merge":
        merge(a.run, a.verdicts)
    else:
        report(a.run, a.cohort)


if __name__ == "__main__":
    main()
