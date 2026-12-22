"""P02 (CHG-0415): map the frozen R8 sources to authenticated Web case files.

Inputs are the 7 sources of ``r8_frozen_sources_v1.json`` (SHA-256 verified
first; any mismatch stops the mapping). Phase 6 manifests are reference rubrics:
their correctness method is semantic review of the expected answer, decision
and cited evidence, so the Web cases carry no keyword facts. Each case keeps
the reference answer and evidence for the bound independent review, the
expected decision, and the expected source pages (by document SHA-256).

``r1b-representative-cases-v2`` is a strict subset of ``r1b-live-cases-v1``
(6/6, R8 overlap analysis); it is recorded as covered by the live set and not
submitted twice. Holdout and fresh cases remain evaluation-only (tune_allowed
false): the mapping copies them, it does not read answers back into runtime.

Outputs: ``data/phase7/s2/p02/web-cases/<cohort>.json`` and the frozen digest
record ``scripts/phase7/recovery/p02_frozen_web_cases.json``.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FROZEN = ROOT / "scripts/phase7/recovery/r8_frozen_sources_v1.json"
OUT = ROOT / "data/phase7/s2/p02/web-cases"
RECORD = ROOT / "scripts/phase7/recovery/p02_frozen_web_cases.json"
PREFIX = {"qualification_50": "q50", "holdout": "hold", "cross_document_6": "xdoc", "fresh_24": "fresh"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources_for(case, documents):
    pages = {}
    for item in case.get("evidence", []):
        doc = documents[item["document"]]
        entry = pages.setdefault(doc["sha256"], dict(pages=set(), visual=False))
        entry["pages"].add(int(item["page"]))
        entry["visual"] |= item.get("kind") == "visual"
    answer = case["decision"] == "answer"
    return [dict(document_id_contains=[digest], pages=sorted(entry["pages"]),
                 advisory=not answer or entry["visual"])
            for digest, entry in sorted(pages.items())]


def phase6_cases(source_id, role, manifest):
    documents = manifest["documents"]
    cases = []
    for index, case in enumerate(manifest["cases"]):
        cases.append(dict(
            id=f"{PREFIX[role]}-{case['id']}", source_case=case["id"], cohort=source_id,
            category=case["category"], question=case["question"],
            perf_phase="first_request" if index == 0 else "warm",
            conversation_group=f"{PREFIX[role]}-{case['id']}",
            expected_decision=case["decision"], required_facts=[],
            required_sources=sources_for(case, documents),
            min_claims=1 if case["decision"] == "answer" else 0,
            reference=dict(expected_answer=case["expected_answer"], evidence=case.get("evidence", []),
                           documents={k: v["sha256"] for k, v in documents.items()})))
    return cases


def photo_cases(source_id, control):
    case = control["case"]
    documents = {"ppe": dict(sha256="eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391")}
    with_photo = dict(id=f"photo-{case['id']}", source_case=case["id"], cohort=source_id,
                      category=case["category"], question=case["question"], perf_phase="first_request",
                      conversation_group=f"photo-{case['id']}", expected_decision=case["decision"],
                      required_facts=[], required_sources=sources_for(case, documents), min_claims=1,
                      photo_path=control["photo_path"], photo_sha256=control["photo_sha256"],
                      reference=dict(expected_answer=case["expected_answer"], evidence=case["evidence"]))
    without = control["without_photo"]
    no_photo = dict(id=f"photo-{case['id']}-nophoto", source_case=case["id"], cohort=source_id,
                    category="uploaded_image_control_missing", question=case["question"], perf_phase="warm",
                    conversation_group=f"photo-{case['id']}-nophoto",
                    expected_decision=without["decision"], required_facts=[], required_sources=[],
                    min_claims=0, reference=dict(expected_answer=without["expected_answer"], evidence=[]))
    return [with_photo, no_photo]


def main():
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    mismatches = [s["id"] for s in frozen["sources"] if sha(ROOT / s["path"]) != s["sha256"]]
    if mismatches:
        raise SystemExit(f"frozen source hash mismatch: {mismatches}")
    OUT.mkdir(parents=True, exist_ok=True)
    record = dict(schema_version="p02-frozen-web-cases-v1", frozen_sources_sha256=sha(FROZEN), cohorts=[])
    for source in frozen["sources"]:
        value = json.loads((ROOT / source["path"]).read_text(encoding="utf-8"))
        role = source["role"]
        if role in PREFIX:
            cases = phase6_cases(source["id"], role, value)
        elif role == "photo_upload_controls":
            cases = photo_cases(source["id"], value)
        elif source["id"] == "r1b-live-cases-v1":
            cases = value["cases"] if isinstance(value, dict) else value
        else:
            live = json.loads((ROOT / next(s["path"] for s in frozen["sources"]
                                           if s["id"] == "r1b-live-cases-v1")).read_text(encoding="utf-8"))
            live_questions = {c["question"] for c in (live["cases"] if isinstance(live, dict) else live)}
            subset = value["cases"] if isinstance(value, dict) else value
            covered = all(c["question"] in live_questions for c in subset)
            record["cohorts"].append(dict(id=source["id"], role=role, source_sha256=source["sha256"],
                                          cases=len(subset), submitted=False,
                                          covered_by="r1b-live-cases-v1" if covered else None))
            if not covered:
                raise SystemExit(f"{source['id']} is not a subset of r1b-live-cases-v1")
            continue
        path = OUT / f"{source['id']}.json"
        path.write_text(json.dumps(dict(cohort=source["id"], source_sha256=source["sha256"],
                                        tune_allowed=source["tune_allowed"], cases=cases),
                                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        record["cohorts"].append(dict(id=source["id"], role=role, source_sha256=source["sha256"],
                                      cases=len(cases), submitted=True,
                                      web_cases=path.relative_to(ROOT).as_posix(), web_cases_sha256=sha(path)))
    record["unique_questions"] = len({c["question"] for p in OUT.glob("*.json")
                                      for c in json.loads(p.read_text(encoding="utf-8"))["cases"]})
    RECORD.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
