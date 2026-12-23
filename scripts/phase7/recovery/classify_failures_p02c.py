"""P02c (CHG-0470): classify every failed qualification turn by cause from saved traces.

Reads only saved run artefacts (no GPU, no stores). For each failed turn (strict FAIL or
agent-semantic incorrect) it locates the gold source pages (case ``required_sources`` that are
not advisory, plus ``reference.evidence``) along the recorded pipeline stages and assigns one cause:

  a  gold page not in the fused candidates (``fusion.generic``)
  b  in fused candidates but outside the rerank window (``candidate.shortlist``)
  c  reranked in but dropped by packing / context budget (not in ``context.packed``)
  d  in context but the model abstained (generate decision != answer)
  e  generate answered, citation/grounding review rejected it (final abstain)
  f  equipment gate (decision_category equipment_*)
  g  other (answered but wrong with gold in context, expected non-answer answered, no trace...)

Granularity is the gold PAGE (traces carry passage hashes, not text, before packing); a hit on the
gold page may be a different passage of that page. For packed context the gold quote is also
checked in the packed text.

Usage: python scripts/phase7/recovery/classify_failures_p02c.py --out data/phase7/s2/p02c/causes
"""
from __future__ import annotations

import argparse
import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REC = ROOT / "data/phase7/s2/recovery"
P02 = ROOT / "data/phase7/s2/p02/web-cases"
P02B = ROOT / "data/phase7/s2/p02b"

DEFAULT_RUNS = {
    "owner": ("p02b-qual3-owner-20261223T012930Z", P02B / "web-cases/r1b-live-cases-v3.json", "qual-owner"),
    "q50": ("p02b-qual3-q50-20261223T014002Z", P02 / "qualification-50-v1.json", "qual-q50"),
    "holdout": ("p02b-qual3-holdout-20261223T020446Z", P02 / "qualification-holdout-v1.json", "qual-holdout"),
    "xdoc": ("p02b-qual3-xdoc-20261223T021142Z", P02 / "qualification-cross-document-v1.json", "qual-xdoc"),
    "fresh": ("p02b-qual3-fresh-20261223T021549Z", P02 / "qualification-i10-s5-fresh.json", "qual-fresh"),
    "photoctl": ("p02b-qual3-photoctl-20261223T022850Z", P02 / "upload-control-v1.json", "qual-photoctl"),
}


# Reference document keys used by the P02 case files (qualification-50 reference.documents).
ALIASES = {
    "ppe": "eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391",
    "san": "caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9",
    "pump": "6862c699637b89d8ea6efb1c6f2e1d16d06fc796659aae84be840ed674486bfd",
    "pump_table": "ac57fb9bf4bf269edb2b0e4197a11f851fedb4db2a8c1b0549ea98b31fbd8f8a",
    "pump_scan": "5eec49db47353f02461b1b102c83586b526bb3ff3dc4440b6729cddd5fe0f6c7",
    "compressor": "7f77a2ba96cb95761ba6cc5e107b3b67c4c0936d1f244a702209be74cb589335",
    "compressor_diagram": "8f79008214b4be9214ba9aab49e5e65b82cd207fb8535188f136cf0da7824c8b",
}


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    return " ".join(text.split())


def _gold(case: dict) -> list[dict]:
    gold = []
    for src in case.get("required_sources") or []:
        if src.get("advisory"):
            continue
        docs_ = list(src.get("document_sha256") or src.get("document_id_contains") or [])
        gold.append({"docs": [ALIASES.get(d, d) for d in docs_], "pages": list(src.get("pages") or []), "quotes": []})
    ref = case.get("reference") or {}
    docs = {**ALIASES, **(ref.get("documents") or {})}
    for ev in ref.get("evidence") or []:
        doc = docs.get(ev.get("document"), ev.get("document"))
        page = ev.get("page")
        if not doc or page is None:
            continue
        hit = next((g for g in gold if doc in g["docs"] and page in g["pages"]), None)
        if hit is None:
            hit = {"docs": [doc], "pages": [page], "quotes": []}
            gold.append(hit)
        if ev.get("quote"):
            hit["quotes"].append(ev["quote"])
    return gold


def _matches(hit: dict, gold: list[dict]) -> bool:
    src = str(hit.get("source_sha256") or hit.get("document") or "")
    page = hit.get("page")
    return any(page in g["pages"] and any(d in src for d in g["docs"]) for g in gold)


def _first_rank(hits: list[dict], gold: list[dict]):
    for i, h in enumerate(hits, 1):
        if _matches(h, gold):
            return h.get("rank", i)
    return None


def _group_quality(path: Path) -> dict[str, dict]:
    """Group quality-r1b rows per correlation id (generate/review attached by order)."""
    groups: dict[str, dict] = {}
    current = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        st = row.get("stage")
        cid = row.get("correlation_id")
        if st == "retrieval_ranks":
            current = groups.setdefault(cid, {"retrievals": [], "evidence": [], "generate": [], "review": []})
            current["retrievals"].append(row)
        elif st == "evidence_stage":
            g = groups.setdefault(cid, {"retrievals": [], "evidence": [], "generate": [], "review": []})
            g["evidence"].append(row)
            current = g
        elif st in ("generate", "review") and current is not None:
            current[st].append(row)
    return groups


def _stage_hits(retrievals: list[dict], name: str) -> list[dict]:
    out = []
    for r in retrievals:
        for s in r.get("stages") or []:
            if s.get("stage") == name:
                out.extend(s.get("hits") or [])
    return out


def _span_failures(path: Path) -> dict[str, dict]:
    """Per correlation id: failed span categories and graph nodes visited (from combined traces)."""
    out: dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        name = str(d.get("name", ""))
        if not (name.startswith(("graph.", "answer.", "request.equipment", "request.gate"))):
            continue
        rec = out.setdefault(d.get("correlation_id"), {"nodes": [], "failures": []})
        if name.startswith("graph."):
            rec["nodes"].append(name[6:])
        if d.get("status") == "error":
            cat = ((d.get("metadata") or {}).get("failure") or {}).get("category")
            rec["failures"].append(f"{name}:{cat}")
    return out


def classify_turn(case: dict, turn: dict, capture: dict, group: dict | None, semantic_ok, spans: dict | None = None) -> dict:
    gold = _gold(case)
    spans = spans or {}
    expected = case.get("expected_decision")
    decision = capture.get("decision")
    category = capture.get("decision_category")
    ev = {"expected": expected, "decision": decision, "decision_category": category,
          "strict": turn.get("correctness_verdict"), "strict_cause": turn.get("failure_classification"),
          "semantic_ok": semantic_ok, "question": case.get("question"),
          "span_failures": sorted(set(spans.get("failures", []))), "graph_nodes": list(dict.fromkeys(spans.get("nodes", []))),
          "gold": [{"docs": [d[:12] for d in g["docs"]], "pages": g["pages"]} for g in gold]}
    if category and str(category).startswith("equipment"):
        return {**ev, "cause": "f", "why": f"equipment gate ({category})"}
    if expected not in ("answer", None) and decision == "answer":
        return {**ev, "cause": "g", "sub": "g4-unexpected-answer", "why": "expected non-answer, system answered"}
    if not group or not group["retrievals"]:
        why = "no retrieval trace (gated before retrieval)" if decision != "answer" else "no retrieval trace"
        return {**ev, "cause": "g", "sub": "g3-pre-retrieval-gate", "why": f"{why}; category={category}; nodes={ev['graph_nodes']}"}
    if not gold:
        return {**ev, "cause": "g", "why": "no gold source in case"}
    R = group["retrievals"]
    channels = []
    for r in R:
        for s in r.get("stages") or []:
            if s.get("stage", "").startswith("channel.") or s.get("stage", "").startswith("fusion.per_index"):
                channels.extend(s.get("hits") or [])
    fused = _stage_hits(R, "fusion.generic")
    short = _stage_hits(R, "candidate.shortlist")
    rr_out = _stage_hits(R, "rerank.output")
    packed = _stage_hits(R, "context.packed")
    excl = {n: _stage_hits(R, n) for n in ("context.excluded_budget", "context.excluded_heading", "context.excluded_duplicate")}
    gen_src = []
    for e in group["evidence"]:
        for s in e.get("stages") or []:
            if s.get("stage") == "generation.sources":
                gen_src.extend(s.get("hits") or [])
    ev.update({
        "gold_in_channels": any(_matches(h, gold) for h in channels),
        "fused_rank": _first_rank(fused, gold), "fused_n": len(fused),
        "shortlist_rank": _first_rank(short, gold), "shortlist_n": len(short),
        "rerank_rank": _first_rank(rr_out, gold), "rerank_n": len(rr_out),
        "packed_rank": _first_rank(packed, gold) or _first_rank(gen_src, gold), "packed_n": len(packed) or len(gen_src),
        "excluded": {k: _first_rank(v, gold) for k, v in excl.items() if _first_rank(v, gold)},
        "packed_docs": sorted({str(h.get("source_sha256", ""))[:8] for h in (packed or gen_src)}),
        "retrieval_passes": len(R),
        "rerank_depth": [r.get("ranking", {}).get("candidate_rerank_depth") for r in R],
        "gold_banner_excluded": False,
    })
    gens = group["generate"]
    revs = group["review"]
    gen_dec = gens[-1]["candidate"].get("decision") if gens else None
    ev["generate_decision"] = gen_dec
    if revs:
        crit = revs[-1].get("critique") or {}
        ev["review_supported"] = crit.get("supported")
        ev["review_coverage"] = crit.get("answer_coverage")
        ev["review_contradiction"] = crit.get("contradiction")
    if gens and gold:
        texts = _norm(" ".join(s.get("text", "") for s in gens[-1].get("sources") or []))
        quotes = [q for g in gold for q in g["quotes"]]
        ev["gold_quote_in_context"] = (any(_norm(q) in texts for q in quotes) if quotes else None)
    in_ctx = ev["packed_rank"] is not None or ev.get("gold_quote_in_context")
    answered_wrong = decision == "answer"
    tag = "answered wrong: " if answered_wrong else ""
    if ev["fused_rank"] is None:
        return {**ev, "cause": "a", "why": tag + ("gold page in a per-index channel but not in fused list" if ev["gold_in_channels"] else "gold page not retrieved by any channel")}
    if ev["shortlist_rank"] is None:
        return {**ev, "cause": "b", "why": tag + f"gold fused at rank {ev['fused_rank']}/{len(fused)}, rerank window {len(short)}"}
    if not in_ctx:
        return {**ev, "cause": "c", "why": tag + f"gold reranked {ev['rerank_rank']}/{len(rr_out)}, not packed; excluded={ev['excluded']}"}
    if answered_wrong:
        if semantic_ok is True:
            return {**ev, "cause": "g", "sub": "g1-strict-only", "why": "gold in context; semantically correct, strict source/page or citation rule failed"}
        return {**ev, "cause": "g", "sub": "g2-model-wrong", "why": "gold in context, answer judged semantically wrong/incomplete"}
    if gen_dec and gen_dec != "answer":
        return {**ev, "cause": "d", "why": f"gold in context (packed rank {ev['packed_rank']}), model decision={gen_dec}"}
    if gen_dec == "answer":
        return {**ev, "cause": "e", "why": f"generate answered; review supported={ev.get('review_supported')} coverage={ev.get('review_coverage')}; failures={ev['span_failures']}"}
    return {**ev, "cause": "g", "why": "gold in context, no generate trace"}


P02C_FINAL = {
    "owner": ("p02c-qual-all-owner-20261223T135431Z", P02B / "web-cases/r1b-live-cases-v3.json", None),
    "q50": ("p02c-qual-all-q50-20261223T140514Z", P02 / "qualification-50-v1.json", None),
    "holdout": ("p02c-requal-holdout-20261223T143239Z", P02 / "qualification-holdout-v1.json", None),
    "xdoc": ("p02c-qual-all-xdoc-20261223T142854Z", P02 / "qualification-cross-document-v1.json", None),
    "fresh": ("p02c-requal-fresh-20261223T143902Z", P02 / "qualification-i10-s5-fresh.json", None),
    "photoctl": ("p02c-requal-photoctl-20261223T145122Z", P02 / "upload-control-v1.json", None),
}


def _semantic(verdicts: dict, cid: str):
    for key in ("answers", "nonanswers"):
        v = (verdicts.get(key) or {}).get(cid)
        if v is not None:
            return v.get("answer_correct", v.get("correct"))
    return None


def run(runs: dict, out: Path) -> dict:
    rows = []
    for cohort, (run_id, cases_path, review_key) in runs.items():
        rd = REC / run_id
        cases = {c["id"]: c for c in (_load_json(cases_path).get("cases") or [])}
        evaluation = _load_json(rd / "evaluation.json")
        capture = {t["case_id"]: t for t in _load_json(rd / "browser-capture.json")["turns"]}
        groups = _group_quality(rd / "quality-r1b.jsonl")
        spanmap = _span_failures(rd / "combined-traces.jsonl")
        vpath = (P02B / "reviews" / f"{review_key}-verdicts.json" if review_key
                 else ROOT / "data/phase7/s2/p02c/reviews" / f"{run_id}-verdicts.json")
        verdicts = _load_json(vpath) if vpath.exists() else {}
        for turn in evaluation["turns"]:
            cid = turn["case_id"]
            sem = _semantic(verdicts, cid)
            strict_fail = turn.get("correctness_verdict") == "FAIL"
            if not strict_fail and sem is not False:
                continue
            cap = capture.get(cid, {})
            corr = (turn.get("performance") or {}).get("correlation_id") or cap.get("correlation_id")
            res = classify_turn(cases.get(cid, {}), turn, cap, groups.get(corr), sem, spanmap.get(corr))
            rows.append({"cohort": cohort, "case_id": cid, "tune_allowed": cohort in ("owner", "q50"), **res})
    by_cohort = defaultdict(Counter)
    for r in rows:
        by_cohort[r["cohort"]][r["cause"]] += 1
    abst = [r for r in rows if r["expected"] == "answer" and r["decision"] != "answer"]
    report = {
        "schema": "p02c-cause-table-v1",
        "runs": {k: v[0] for k, v in runs.items()},
        "granularity": "gold page (document sha256 + page); packed context also checked by gold quote",
        "failed_turns": len(rows),
        "counts": dict(Counter(r["cause"] for r in rows)),
        "counts_by_cohort": {k: dict(v) for k, v in by_cohort.items()},
        "false_abstentions": len(abst),
        "false_abstention_counts": dict(Counter(r["cause"] for r in abst)),
        "tunable_counts": dict(Counter(r["cause"] for r in rows if r["tune_allowed"])),
        "sub_counts": dict(Counter(r.get("sub") for r in rows if r.get("sub"))),
        "rows": rows,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    lines = ["| cohort | case | expected → decision (category) | cause | evidence |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['cohort']} | {r['case_id']} | {r['expected']} → {r['decision']} ({r['decision_category']}) | {r['cause']}{('/' + r['sub']) if r.get('sub') else ''} | {r['why']} |")
    out.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data/phase7/s2/p02c/causes"))
    ap.add_argument("--set", choices=["p02b", "p02c"], default="p02b")
    a = ap.parse_args()
    rep = run(DEFAULT_RUNS if a.set == "p02b" else P02C_FINAL, Path(a.out))
    print(json.dumps({k: rep[k] for k in ("failed_turns", "counts", "counts_by_cohort", "false_abstentions", "false_abstention_counts", "tunable_counts")}, indent=1))


if __name__ == "__main__":
    main()
