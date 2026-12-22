"""P02 (CHG-0417): record the frozen qualification candidate before the live run.

Writes ``data/phase7/s2/p02/freeze.json``: git HEAD and cleanliness, a source
fingerprint (SHA-256 over sorted ``relative path`` + file SHA-256 of ``src``,
``scripts/phase1``, ``frontend/src`` and ``prompts``), the 7 frozen R8 sources,
the frozen Web case mappings, the qualification store build receipt, the
production model digest and the documentary profile fingerprint. Refuses a
dirty tracked tree: the qualified code must be a commit.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts/phase1")]
OUT = ROOT / "data/phase7/s2/p02/freeze.json"
TREES = ("src", "scripts/phase1", "frontend/src", "prompts")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def fingerprint():
    tracked = [line for line in git("ls-files", *TREES).splitlines() if line]
    digest = hashlib.sha256()
    for rel in sorted(tracked):
        digest.update(rel.encode("utf-8") + b"\0" + sha(ROOT / rel).encode("ascii") + b"\n")
    return digest.hexdigest(), len(tracked)


def main():
    import argparse
    global OUT
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--mappings", type=Path, default=ROOT / "scripts/phase7/recovery/p02_frozen_web_cases.json")
    args = parser.parse_args()
    OUT = args.out
    dirty = [line for line in git("status", "--porcelain", "--untracked-files=no").splitlines() if line]
    if dirty:
        raise SystemExit(f"tracked tree is dirty ({len(dirty)} entries): commit before freezing")
    from maintidoc.assistant.documentary_profile import resolve_documentary_profile
    profile = resolve_documentary_profile({**os.environ, "MAINTIDOC_DOCUMENTARY_PROFILE": "generic-comparison",
                                           "MAINTIDOC_STARTUP_PREWARM": "1"}, default="interactive")
    source_fp, files = fingerprint()
    frozen = json.loads((ROOT / "scripts/phase7/recovery/r8_frozen_sources_v1.json").read_text(encoding="utf-8"))
    mappings = json.loads(args.mappings.read_text(encoding="utf-8"))
    receipt_path = ROOT / "data/phase7/s2/p02/qual-store/build-receipt.json"
    record = dict(
        mappings_file=str(args.mappings.relative_to(ROOT)) if args.mappings.is_relative_to(ROOT) else str(args.mappings),
        head=git("rev-parse", "HEAD"), branch=git("branch", "--show-current"), tracked_dirty_entries=0,
        source_fingerprint=source_fp, source_files=files, trees=TREES,
        frozen_sources=[dict(id=s["id"], sha256=s["sha256"], verified=sha(ROOT / s["path"]) == s["sha256"])
                        for s in frozen["sources"]],
        web_case_mappings=[dict(id=c["id"], sha256=c.get("web_cases_sha256"),
                                verified=(sha(ROOT / c["web_cases"]) == c["web_cases_sha256"])
                                if c.get("submitted") else None)
                           for c in mappings["cohorts"]],
        qual_store=dict(project="maintidoc-p7s2-qual", build_receipt_sha256=sha(receipt_path)
                        if receipt_path.is_file() else None),
        model=dict(name="qwen3.5:4b-q8_0",
                   digest="e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07"),
        documentary_profile=profile.audit(),
        security_contract_sha256=sha(ROOT / "scripts/phase5/S7_P7_SECURITY_CONTRACT.md")
        if (ROOT / "scripts/phase5/S7_P7_SECURITY_CONTRACT.md").is_file() else None)
    if not all(s["verified"] for s in record["frozen_sources"]) or not all(
            m["verified"] in (True, None) for m in record["web_case_mappings"]):
        raise SystemExit("frozen input hash mismatch")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(dict(head=record["head"], source_fingerprint=source_fp, files=files,
                          profile=record["documentary_profile"].get("fingerprint")), indent=2))


if __name__ == "__main__":
    main()
