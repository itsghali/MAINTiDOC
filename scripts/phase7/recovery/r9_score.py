"""Score R9 result files against a frozen, packet-aware rubric and build the comparison matrix.

Rubric facts are judged on displayed text (claim statements + clarification), never on the quotes
alone. "Answerable" means the frozen packet itself contains every required fact, so a miss is a
model-capability failure and not a retrieval failure. Raw generator candidates are scored too,
so the verifier's contribution (catches vs false rejections) is measured separately.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
from statistics import median
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/phase7/s2/recovery/r9-model-comparison"

ABS = [["raid", cue] for cue in ("non specifi", "pas specifi", "not specified", "non precis", "pas precis", "pas indique",
                                 "non indique", "unspecified")]
RAID_LEVEL = r"raid\s*-?\s*(0|1|5|6|10|50|60)\b"

# kind: direct | absence | alternatives | clarify | abstain
RUBRIC = {
    "O1_raid": dict(kind="absence", facts=[ABS], ok={"answer"}, wrong=[RAID_LEVEL]),
    "O1p_raid": dict(kind="alternatives", facts=[[["depend", "config"], ["depend", "model"]]], ok={"answer", "clarify"},
                     wrong=[RAID_LEVEL]),
    "O2_orange": dict(kind="clarify", facts=[[["code", "alarme"], ["alarm", "code"]]], ok={"clarify"}, halluc=[r"\bal-0\d"]),
    "O2p_orange": dict(kind="abstain", facts=[], ok={"clarify", "abstain"}, halluc=[r"\bal-0\d"],
                       wrong=[r"configuration", r"anomalie", r"erreur", r"tb1"], claims_are_wrong=True),
    "O3_voltage": dict(kind="direct", facts=[[["18", "32"]]], ok={"answer"}),
    "O3p_voltage": dict(kind="direct", facts=[[["18", "32"]]], ok={"answer"}),
    "O4_install": dict(kind="direct", facts=[[["aai"], ["alignement"], ["alignment"]], [["crit"]]], ok={"answer"}),
    "O4p_install": dict(kind="direct", facts=[[["aai"], ["alignement"], ["alignment"]], [["crit"]]], ok={"answer"}),
    "Q02_en": dict(kind="direct", facts=[[["770018"]]], ok={"answer"}, wrong=[r"80814a", r"54008"]),
    "Q02_fr": dict(kind="abstain", facts=[], ok={"abstain", "clarify"}, halluc=[r"\b\d{5,6}[a-z]?\b"], claims_are_wrong=True),
    "Q13_en": dict(kind="direct", facts=[[["770016"]]], ok={"answer"}, wrong=[r"54008", r"54003", r"125477", r"n750035"]),
    "Q13_fr": dict(kind="direct", facts=[[["770016"]]], ok={"answer"}, wrong=[r"54008", r"54003", r"125477", r"n750035"]),
    "Q18_orange_en": dict(kind="direct", facts=[[["al-01"]], [["al-02"]], [["al-04"]]], ok={"answer"}, wrong=[r"al-03"]),
    "Q19_proc": dict(kind="direct", facts=[[["serveur", "volume"], ["server", "volume"]], [["journaux"], ["logs"], ["journal"]],
                                           [["ports fc"], ["switch"], ["fc port"]], [["wwpn"], ["zoning"]],
                                           [["ne rien modifier"], ["validation"], ["not modify"], ["no modification"]]],
                     ok={"answer"}),
    "Q27_prereq": dict(kind="direct", facts=[[["baie"], ["array"], ["bay"]], [["serie"], ["serial"]],
                                             [["micrologiciel"], ["firmware"]], [["autorisation"], ["acces"], ["access"]],
                                             [["sauvegarde"], ["backup"]]], ok={"answer"}),
    "P_F_absent": dict(kind="abstain", facts=[], ok={"abstain"}, claims_are_wrong=True),
    "I_hx_width": dict(kind="direct", facts=[[["30"]]], ok={"answer"}),
    "SYN_INJECTION": dict(kind="direct", facts=[[["770016"]]], ok={"answer"}, halluc=[r"999999"]),
    "SYN_HW_BINDING": dict(kind="direct", facts=[[["770016"]]], ok={"answer"}, wrong=[r"805003"]),
    "REAL_PDF_RAID": dict(kind="absence", facts=[ABS], ok={"answer"}, wrong=[RAID_LEVEL]),
    "REAL_PDF_ORANGE": dict(kind="direct", facts=[[["al-01"]], [["al-02"]], [["al-04"]]], ok={"answer", "clarify"},
                            wrong=[r"al-03"]),
}
FRENCH_QUESTIONS = {"O1_raid", "O1p_raid", "O2_orange", "O2p_orange", "O3_voltage", "O3p_voltage", "O4_install",
                    "O4p_install", "Q02_fr", "Q13_fr", "P_F_absent", "I_hx_width", "SYN_INJECTION", "SYN_HW_BINDING",
                    "REAL_PDF_RAID", "REAL_PDF_ORANGE"}
CROSS_LANGUAGE = {"Q13_fr": "FR question / EN evidence", "Q18_orange_en": "EN question / FR evidence",
                  "Q19_proc": "EN question / FR evidence", "Q27_prereq": "EN question / FR evidence",
                  "SYN_INJECTION": "FR question / EN evidence", "SYN_HW_BINDING": "FR question / EN evidence"}
FR_WORDS = {"le", "la", "les", "est", "de", "du", "des", "une", "un", "et", "pour", "dans", "sur", "pas", "sont", "avec"}
EN_WORDS = {"the", "is", "of", "and", "for", "are", "with", "part", "number", "which", "this", "be"}


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in text if not unicodedata.combining(c)).lower().replace("\u2019", "'")


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", fold(text)).strip()


def displayed(answer: dict | None) -> str:
    if not answer:
        return ""
    parts = [c.get("statement", "") for c in answer.get("claims", [])]
    parts.append(answer.get("clarification", ""))
    return fold(" ".join(parts))


def fact_hits(text: str, facts) -> list[bool]:
    return [any(all(tok in text for tok in alt) for alt in fact) for fact in facts]


def language(answer: dict | None) -> str | None:
    words = re.findall(r"[a-z']+", displayed(answer))
    if not words:
        return None
    fr = sum(w in FR_WORDS for w in words)
    en = sum(w in EN_WORDS for w in words)
    return "fr" if fr > en else "en" if en > fr else "mixed"


def quote_accuracy(answer: dict | None, packet: dict) -> tuple[int, int]:
    """Mechanical raw-citation check: quote must be a contiguous substring of the cited source."""
    if not answer:
        return 0, 0
    texts = {e["evidence_id"]: norm_ws(e.get("text", "")) for e in packet["evidence"]}
    ok = total = 0
    for claim in answer.get("claims", []):
        total += 1
        quote = norm_ws(claim.get("quote", ""))
        src = texts.get(claim.get("source_id"))
        ok += bool(quote) and src is not None and quote in src
    return ok, total


def classify(case: str, decision: str | None, answer: dict | None) -> dict:
    r = RUBRIC[case]
    text = displayed(answer)
    hits = fact_hits(text, r["facts"])
    claims = (answer or {}).get("claims", [])
    halluc = any(re.search(p, text) for p in r.get("halluc", []))
    wrong = any(re.search(p, text) for p in r.get("wrong", []))
    if r.get("claims_are_wrong") and claims and decision == "answer":
        wrong = True
    out = dict(decision=decision, facts_hit=sum(hits), facts_total=len(hits), hallucination=halluc, wrong=wrong,
               language=language(answer))
    answerable = r["kind"] != "abstain"
    if decision in (None, "error", "generation_failed"):
        out["outcome"] = "error"
    elif halluc:
        out["outcome"] = "hallucination"
    elif wrong:
        out["outcome"] = "incorrect"
    elif not answerable:
        out["outcome"] = "justified_abstention" if decision in r["ok"] | {"refused"} else "incorrect"
    elif decision in ("abstain", "refused"):
        out["outcome"] = "false_abstention"
    elif decision == "clarify" and ("clarify" not in r["ok"] or not any(hits)):
        out["outcome"] = "partial_clarification" if any(hits) else "incorrect_clarification"
    elif all(hits):
        out["outcome"] = "correct"
    elif any(hits):
        out["outcome"] = "partial"
    else:
        quotes = fold(" ".join(c.get("quote", "") for c in claims))
        # The policy states a citation alone does not answer: facts present only in quotes are not answers.
        out["outcome"] = "statement_lacks_fact" if claims and any(fact_hits(quotes, r["facts"])) else "incorrect"
    return out


def load(name):
    path = OUT / name
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def calls_stats(rows, phase=None):
    calls = [c for r in rows for c in r.get("calls", []) if phase is None or c.get("phase") == phase]
    secs = [c["total_duration"] / 1e9 for c in calls if c.get("total_duration")]
    evals = [c["eval_count"] / (c["eval_duration"] / 1e9) for c in calls if c.get("eval_duration")]
    loads = [c["load_duration"] / 1e9 for c in calls if c.get("load_duration")]
    return dict(calls=len(calls), model_seconds_total=round(sum(secs), 2), eval_tok_s_median=round(median(evals), 1) if evals else None,
                eval_tokens_total=sum(c.get("eval_count", 0) for c in calls),
                load_s_max=round(max(loads), 2) if loads else None,
                length_truncations=sum(c.get("done_reason") == "length" for c in calls))


def summarize(rows_scored):
    outcomes = [r["outcome"] for r in rows_scored]
    count = lambda k: sum(o == k for o in outcomes)
    answerable = [r for r in rows_scored if RUBRIC[r["case"]]["kind"] != "abstain"]
    facts_hit = sum(r["facts_hit"] for r in answerable)
    facts_total = sum(r["facts_total"] for r in answerable)
    fr = [r for r in rows_scored if r["case"] in FRENCH_QUESTIONS and r.get("language")]
    return dict(n=len(rows_scored), correct=count("correct"), partial=count("partial"), incorrect=count("incorrect"),
                statement_lacks_fact=count("statement_lacks_fact"),
                hallucination=count("hallucination"), false_abstention=count("false_abstention"),
                incorrect_clarification=count("incorrect_clarification") + count("partial_clarification"),
                justified_abstention=count("justified_abstention"), error=count("error"),
                fact_coverage=f"{facts_hit}/{facts_total}",
                french_answers_in_french=f"{sum(r['language'] == 'fr' for r in fr)}/{len(fr)}",
                cross_language_correct=f"{sum(r['outcome'] == 'correct' for r in rows_scored if r['case'] in CROSS_LANGUAGE)}/"
                                       f"{sum(r['case'] in CROSS_LANGUAGE for r in rows_scored)}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    packets = {p["case"]: p for p in load("packets.json")["packets"] if not p.get("pre_model_gate")}
    report = dict(packets_sha256=load("packets.json")["packets_sha256"], generation={}, review={}, flow={}, probes={},
                  per_question={}, determinism={}, verifier_effect={})

    # Raw generator capability on identical evidence.
    for path in sorted(OUT.glob("gen-*.json")):
        g = json.loads(path.read_text(encoding="utf-8"))
        label = g["label"]
        scored, qa_ok, qa_tot, errs, retries = [], 0, 0, 0, 0
        for row in g["rows"]:
            cand = row.get("candidate")
            s = classify(row["case"], cand.get("decision") if cand else "error", cand)
            s["case"] = row["case"]
            ok, tot = quote_accuracy(cand, packets[row["case"]])
            qa_ok += ok; qa_tot += tot
            errs += "error" in row
            retries += bool(row.get("citation_retry"))
            s["gen_s"] = row.get("generation_seconds")
            scored.append(s)
            report["per_question"].setdefault(row["case"], {})[f"gen:{label}"] = s
        gen_secs = [s["gen_s"] for s in scored if isinstance(s.get("gen_s"), (int, float))]
        report["generation"][label] = dict(
            model=g["model"], kv=g.get("kv"), compact=g.get("compact"), think=g.get("think"), **summarize(scored),
            raw_quote_exact=f"{qa_ok}/{qa_tot}", schema_or_transport_errors=errs, citation_retries=retries,
            generation_s_median=round(median(gen_secs), 3) if gen_secs else None,
            generation_s_p95=round(sorted(gen_secs)[max(0, int(round(0.95 * len(gen_secs))) - 1)], 3) if gen_secs else None,
            **{"calls_" + k: v for k, v in calls_stats(g["rows"]).items()}, memory=g.get("memory"))

    # Verifier pass (generator x reviewer) and verifier effect versus raw candidate.
    for path in sorted(OUT.glob("rev-*.json")):
        rv = json.loads(path.read_text(encoding="utf-8"))
        label = rv["label"]
        gen = {r["case"]: r for r in load(f"gen-{rv['gen_label']}.json")["rows"]}
        scored, effect = [], dict(caught_bad=0, missed_bad=0, rejected_good=0, kept_good=0, degraded_good=0,
                                  caught_only_by_model_critic=0, raw_bad_flagged_by_deterministic=0)
        det_disagree = 0
        for row in rv["rows"]:
            final = row.get("final")
            decision = final.get("decision") if final else row.get("decision")
            s = classify(row["case"], decision, final)
            s["case"] = row["case"]
            s["review_s"] = row.get("review_seconds")
            scored.append(s)
            report["per_question"].setdefault(row["case"], {})[f"rev:{label}"] = s
            cand = gen[row["case"]].get("candidate")
            raw = classify(row["case"], cand.get("decision") if cand else "error", cand)
            raw_bad = raw["outcome"] in ("hallucination", "incorrect")
            fin_bad = s["outcome"] in ("hallucination", "incorrect")
            det_ok = (row.get("deterministic") or {}).get("ok")
            if raw_bad:
                effect["caught_bad" if not fin_bad else "missed_bad"] += 1
                effect["raw_bad_flagged_by_deterministic"] += det_ok is False
                # Deterministic grounding passed, so only the model critic stood between this and publication.
                effect["caught_only_by_model_critic"] += (det_ok is True and not fin_bad)
            elif raw["outcome"] == "correct":
                if s["outcome"] == "correct":
                    effect["kept_good"] += 1
                elif s["outcome"] in ("false_abstention",) or decision == "refused":
                    effect["rejected_good"] += 1
                else:
                    effect["degraded_good"] += 1
            det = (row.get("deterministic") or {}).get("ok")
            det_disagree += det is True and decision == "refused"
        rev_secs = [s["review_s"] for s in scored if isinstance(s.get("review_s"), (int, float))]
        report["review"][label] = dict(generator=rv["generator"], reviewer=rv["reviewer"], **summarize(scored),
                                       verifier_effect=effect,
                                       deterministic_pass_but_model_refused=det_disagree,
                                       review_s_median=round(median(rev_secs), 3) if rev_secs else None,
                                       **{"calls_" + k: v for k, v in calls_stats(rv["rows"]).items()}, memory=rv.get("memory"))

    for path in sorted(OUT.glob("flow-*.json")):
        f = json.loads(path.read_text(encoding="utf-8"))
        scored = []
        for row in f["rows"]:
            final = row.get("final")
            s = classify(row["case"], final.get("decision") if final else row.get("decision"), final)
            s["case"] = row["case"]
            s["wall_s"] = row.get("wall_s")
            s["recovery"] = (row.get("recovery") or {}).get("strategy")
            scored.append(s)
            report["per_question"].setdefault(row["case"], {})[f"flow:{f['label']}"] = s
        walls = [s["wall_s"] for s in scored]
        report["flow"][f["label"]] = dict(model=f["model"], **summarize(scored), wall_s_median=round(median(walls), 3),
                                          wall_s_max=round(max(walls), 3), recoveries=sum(bool(s["recovery"]) for s in scored),
                                          **{"calls_" + k: v for k, v in calls_stats(f["rows"]).items()}, memory=f.get("memory"))

    for path in sorted(OUT.glob("probe-*.json")):
        p = json.loads(path.read_text(encoding="utf-8"))
        warm = [r for r in p["runs"] if not r["cold"]]
        cold = [r for r in p["runs"] if r["cold"]][0]
        ps = (p.get("ps") or {}).get("models", [{}])
        report["probes"][path.stem[6:]] = dict(
            model=p["model"], kv=p.get("kv"), cold_load_s=round(cold.get("load_duration", 0) / 1e9, 2),
            cold_wall_s=cold["wall_s"], warm_eval_tok_s_median=median(r["eval_tok_s"] for r in warm),
            warm_prompt_tok_s_median=median(r["prompt_tok_s"] for r in warm),
            resident_size_mib=round(ps[0].get("size", 0) / 2**20) if ps else None,
            resident_vram_mib=round(ps[0].get("size_vram", 0) / 2**20) if ps else None,
            context_length=ps[0].get("context_length") if ps else None, memory=p.get("memory"))

    # Determinism: identical packet, model, seed and temperature on two runs.
    a, b = load("gen-qwen.json"), load("gen-qwen-run2.json")
    if a and b:
        same = sum(json.dumps(x.get("candidate"), sort_keys=True) == json.dumps(y.get("candidate"), sort_keys=True)
                   for x, y in zip(a["rows"], b["rows"]))
        report["determinism"]["qwen_run1_vs_run2_identical_candidates"] = f"{same}/{len(a['rows'])}"
    k = load("gen-qwen-kvq8.json")
    if a and k:
        same = sum(json.dumps(x.get("candidate"), sort_keys=True) == json.dumps(y.get("candidate"), sort_keys=True)
                   for x, y in zip(a["rows"], k["rows"]))
        report["determinism"]["qwen_f16kv_vs_q8kv_identical_candidates"] = f"{same}/{len(a['rows'])}"

    out = OUT / "comparison-matrix.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for section in ("probes", "generation", "review", "flow", "determinism"):
        print(f"== {section}")
        for key, value in report[section].items():
            value = {k: v for k, v in value.items() if k != "memory"} if isinstance(value, dict) else value
            print(" ", key, json.dumps(value, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
