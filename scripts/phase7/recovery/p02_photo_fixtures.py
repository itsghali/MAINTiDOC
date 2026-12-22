"""P02 (CHG-0416): derive the two live photo-path test images from authorized manuals.

No SAN-LAB 2000 or Searchline Excel photograph is registered locally, so the
images are page renders of the authorized, already-indexed manuals (same
practice as the existing ``upload-control-v1`` image, a manual screenshot).
They are test inputs only (TEST_ONLY), not field photographs; the result
therefore qualifies the photo route, not real-world image recognition.

Writes ``data/phase7/s2/p02/photos/{san-fig04,searchline-cover}.png``, a
provenance record and the Web case file ``data/phase7/s2/p02/web-cases/p02-photo-live.json``.
"""
import hashlib
import json
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/phase7/s2/p02/photos"
SAN = ("caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9",
       "data/benchmarks/maintenance/imports/caec09fa5cadf68924ac1c75194498aaa9329d8c5e5cf1071939b3b50002b3f9.pdf")
SEARCHLINE = ("33a6a2999c1d8b0b61dc257675472da4573118c40ad3fc8ad1e95f4757435f94",
              "data/benchmarks/maintenance/11065_Searchline Excel_Tech Handbook_MAN0530_Issue12_1012_FR.pdf")
IMAGES = [
    dict(name="san-fig04", source=SAN, page=5, clip=(50, 85, 545, 300), dpi=150,
         content="FIG-04 status panel (green/orange/red), fictitious SAN-LAB 2000 manual; table not included",
         case=dict(id="photo-san-fig04", category="photo_live_san",
                   question="Sur cette photo du panneau du SAN-LAB 2000, le voyant orange est allumé : que faut-il en conclure ?",
                   expected_decision="clarify",
                   reference=dict(expected_answer=("La photo seule ne suffit pas a identifier la cause : demander le code "
                                                   "d'alarme (AL-01, AL-02 ou AL-04 sont orange), le modele et le contexte."),
                                  evidence=[dict(document="san", page=5, kind="text",
                                                 quote="ne suffit PAS a identifier la cause")]))),
    dict(name="searchline-cover", source=SEARCHLINE, page=1, clip=None, dpi=110,
         content="Searchline Excel manual cover (device drawing and product title)",
         case=dict(id="photo-searchline-cover", category="photo_live_searchline",
                   question="Quel est l'équipement sur cette photo et quelle est sa plage d'alimentation électrique ?",
                   expected_decision="answer",
                   reference=dict(expected_answer="Searchline Excel ; alimentation 18 a 32 V cc.",
                                  evidence=[dict(document="searchline", page=1, kind="text", quote="Searchline Excel")]))),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    provenance, cases = [], []
    for item in IMAGES:
        sha, rel = item["source"]
        raw = (ROOT / rel).read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha:
            raise SystemExit(f"{rel}: source SHA-256 mismatch")
        page = pymupdf.open(stream=raw, filetype="pdf")[item["page"] - 1]
        clip = pymupdf.Rect(*item["clip"]) if item["clip"] else None
        target = OUT / f"{item['name']}.png"
        page.get_pixmap(dpi=item["dpi"], clip=clip).save(target)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        provenance.append(dict(file=target.relative_to(ROOT).as_posix(), sha256=digest, source_sha256=sha,
                               page=item["page"], clip_pt=item["clip"], dpi=item["dpi"], content=item["content"],
                               nature="render of an authorized manual page, TEST_ONLY; not a field photograph"))
        case = dict(item["case"], perf_phase="warm", conversation_group=item["case"]["id"], required_facts=[],
                    required_sources=[], min_claims=1 if item["case"]["expected_decision"] == "answer" else 0,
                    photo_path=target.relative_to(ROOT).as_posix(), photo_sha256=digest)
        cases.append(case)
    (OUT / "provenance.json").write_text(json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    web = ROOT / "data/phase7/s2/p02/web-cases/p02-photo-live.json"
    web.parent.mkdir(parents=True, exist_ok=True)
    web.write_text(json.dumps(dict(cohort="p02-photo-live", cases=cases), indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(provenance, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
