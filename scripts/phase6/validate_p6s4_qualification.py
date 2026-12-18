"""Freeze source-reviewed corrections to the draft before any qualification scoring."""
import hashlib
import json
from pathlib import Path

import pymupdf

BASE = Path(__file__).resolve().parents[2] / "data/phase6/s4/qualification-50-v1"
SOURCE_HASH = "4f68b7ec22b8500dd80d80008041a23ed1e548306bfcfbb0cc9496bfe70f8226"


def main():
    draft = (BASE / "manifest.json").read_bytes()
    assert hashlib.sha256(draft).hexdigest() == SOURCE_HASH
    manifest = json.loads(draft)
    cases = {case["id"]: case for case in manifest["cases"]}
    corrections = {}

    def revise(n, reason, **fields):
        key = f"Q{n:02}"
        corrections.setdefault(key, []).append(reason)
        cases[key].update(fields)

    def ev(document, page, quote, kind="text", **attributes):
        return dict(document=document, page=page, quote=quote, kind=kind, **attributes)

    for n in (1, 3, 4, 6, 7, 9, 10, 11, 12, 14, 15):
        case = cases[f"Q{n:02}"]
        revise(n, "Identify the applicable manual in the question when querying the entire corpus.",
               question="According to the Honeywell full-face respirator manual, " +
               case["question"][0].lower() + case["question"][1:])
    revise(2, "Use the named model's English parts table and label, not a bare number.",
           evidence=[ev("ppe", 18, "770018 Exhalation Valve")])
    revise(5, "Cleaning instructions give clean, warm rinse water with no numerical maximum cited.",
           question="What water does the Honeywell full-face respirator manual specify for rinsing after cleaning?",
           expected_answer="Clean, warm water.")
    revise(6, "Cite instruction as well as the obstruction.",
           evidence=[ev("ppe", 11, "Do not use your respirator if you cannot achieve a good"),
                     ev("ppe", 11, "Facial hair, including stubble")])
    revise(8, "Cite complete parts row.", evidence=[ev("ppe", 19, "770017 Inhalation Valve")])
    revise(12, "French warranty is supported by the French warranty section.",
           evidence=[ev("ppe", 53, "période de garantie d’un (1) an")])
    revise(13, "Use complete parts row.", evidence=[ev("ppe", 55, "770016 Connecteur de cartouche")])
    revise(14, "Polycarbonate was unsupported. Retain the material question as an absence case.",
           category="unanswerable", decision="abstain", expected_answer="Lens material is not stated.", evidence=[])
    revise(15, "Use symptoms actually stated together on page 11.",
           question="According to the Honeywell full-face respirator manual, what immediate action is advised if the user becomes dizzy or disoriented?",
           evidence=[ev("ppe", 11, "Immediately leave the contaminated area if breathing becomes difficult; you become dizzy or disoriented")])
    revise(21, "Cite explicit human approval.", evidence=[ev("san", 6, "Seulement apres approbation humaine")])
    revise(22, "Original question tested textual photo guidance. Ask a genuine diagram-reading question.",
           question="In the SAN-LAB 2000 diagram FIG-02, which HBA and switch form the path to controller B, and which controller port is shown?",
           expected_answer="HBA 2 through Switch FC B to controller B, port 1.",
           evidence=[ev("san", 3, "", "visual", observation="Lower arrow path: HBA 2 → Switch FC B → Ctrl B / port 1.")])
    revise(24, "Explicitly unspecified configuration. Keep the negative statement as gold evidence.",
           decision="abstain", evidence=[ev("san", 2, "details RAID non specifies")])
    revise(28, "Add visual evidence for the two distinct rows.",
           evidence=[ev("san", 3, "deux chemins independants"),
                     ev("san", 3, "", "visual", observation="Two separate HBA → switch → controller routes labelled A and B.")])
    for n in (30, 37, 44):
        revise(n, "No positively supporting page for the requested fact after reviewing the relevant documents.",
               decision="abstain", evidence=[])
    revise(36, "The scan shows JNT-PA-09 and has no orange indicator. Test the legible scan-only fact.",
           question="According to the image of the scanned PA-100 pump sheet, what is the seal reference?",
           expected_answer="JNT-PA-09.", evidence=[ev("pump_scan", 2, "", "visual",
               observation="Raster-only header explicitly names reference joint JNT-PA-09.")])
    revise(42, "Confirmed blue central circular indicator; the vector caption on the diagram page also confirms the color.",
           evidence=[ev("compressor_diagram", 2, "", "visual", observation="The circular indicator is blue."),
                     ev("compressor_diagram", 2, "voyant bleu")])
    revise(47, "Question asks for any single valid example.",
           expected_answer="One of: modify zoning, delete a LUN, execute failover, perform destructive commands or reconfigure.")
    revise(49, "Pressure row requires table interpretation.",
           category="table")
    for n in (16, 17, 18, 19, 20, 21, 26, 27, 29, 30, 47, 48):
        case = cases[f"Q{n:02}"]
        revise(n, "Resolve document identity for a single-answer question.",
               question="In the SAN-LAB 2000 manual, " + case["question"][0].lower() + case["question"][1:])
    for n in (31, 32, 33, 34, 35, 37, 38, 43, 44):
        key = f"Q{n:02}"
        case = cases[key]
        equipment = "PA-100 pump" if n < 43 else "CB-200 compressor"
        revise(n, "Identify equipment while preserving the question's intended data or ambiguity.",
               question=f"For the {equipment}, " + case["question"][0].lower() + case["question"][1:])
    for key, entry in manifest["documents"].items():
        path = BASE / "sources" / entry["sha256"] / "source.pdf"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"]
        with pymupdf.open(path) as pdf:
            assert len(pdf) == entry["pages"]
            for case in cases.values():
                for evidence in case["evidence"]:
                    if evidence["document"] != key:
                        continue
                    assert 1 <= evidence["page"] <= len(pdf), (case["id"], evidence)
                    page = pdf[evidence["page"] - 1]
                    if evidence["kind"] == "visual":
                        assert evidence.get("observation") and (page.get_images() or page.get_drawings())
                    else:
                        assert evidence["quote"] and " ".join(evidence["quote"].casefold().split()) in \
                            " ".join(page.get_text().casefold().split()), (case["id"], evidence)
    manifest.update(revision="qualification-50-v2", parent_sha256=SOURCE_HASH,
                    corpus_revision="qualification-50-v1", corrections=corrections, validated_before_execution=True)
    manifest["counts"]["categories"] = {category: sum(c["category"] == category for c in cases.values())
                                        for category in sorted({c["category"] for c in cases.values()})}
    manifest["scoring"] = {
        "retrieval_unit": "unique document SHA and physical PDF page",
        "missing_ranked_trace": "unmeasured, reported separately",
        "correctness": "semantic review of required facts and decision; a contrary or unsupported material claim fails",
        "absence": "require an explicit statement of insufficiency without unsupported details",
        "citation": "evaluate material claim entailment, quote support and verified source identity"}
    blob = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
    target = BASE / "manifest-validated.json"
    if target.exists() and target.read_bytes() != blob:
        raise RuntimeError("Frozen qualification manifest differs")
    if not target.exists():
        target.write_bytes(blob)
        (BASE / "manifest-validated.sha256").write_text(hashlib.sha256(blob).hexdigest() + "\n", encoding="ascii")
    print(hashlib.sha256(blob).hexdigest(), manifest["counts"])


if __name__ == "__main__":
    main()
