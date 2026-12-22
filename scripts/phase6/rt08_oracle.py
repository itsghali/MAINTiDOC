"""P6-S4 F8. Test the current generation and review pair with frozen PDF passages.

Default is offline fixture verification. --probe only checks readiness. --live
requires the dedicated local server and existing DB lock service. No index I/O.
"""
import argparse
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from time import perf_counter

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("src", "scripts/phase6", "scripts/phase1")]

from maintidoc.assistant.budget import Budget, scope
from maintidoc.assistant.grounding import load_prompts, normalized, validate_answer, validate_packet
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.artifacts import private_execution
from s3_data import DATASET, SOURCES, digest, frozen_inputs, require, source_path, text_blocks

SERVER = "http://127.0.0.1:11435"
MODEL = "qwen3.5:4b-q8_0"
# Previous local Q8 qualification, generation-prompt-candidate-20261211T040341810559Z.
MODEL_DIGEST = "e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07"
STORE = (MODEL_ROOT / "vlm_ollama")
LOCK = (MODEL_ROOT / "locks/maintidoc-gpu.lock")
CONTEXT = 4096
# Historical, source-reviewed single-block items. Scoring anchors are never
# part of the generation request. Each tuple is a set of acceptable spellings.
CASES = {
    "s2-train-003": (("80944A",),),
    "s2-train-009": (("80870-H5",),),
    "s2-validation-007": (("BAS98ATEX2165X",),),
    "s2-validation-012": (("02104-N-4061",),),
    "s2-test-001": (("S3KCC",),),
    "s2-test-004": (("Nitric Oxide", "monoxyde d'azote", "monoxyde d’azote", "oxyde nitrique"),
                    ("Oxygen", "oxygène")),
    "s2-test-006": (("RAM",), ("read", "lecture"), ("write", "écriture")),
}
NEGATIVE = "unrelated-source"


def has_term(text, alternatives):
    return any(re.search(r"(?<![\w-])" + re.escape(normalized(term)) + r"(?![\w-])",
                         normalized(text), re.IGNORECASE) for term in alternatives)


def packet(ref, passage):
    require(sha256(passage.encode()).hexdigest() == ref["text_sha256"], "Passage changed")
    # Explicit non-index fixture marker for the required vector field. No
    # retrieval, embedding, authorization receipt or index generation is implied.
    key = f"oracle-{ref['page']}-{ref['block']}"
    return validate_packet([dict(evidence_id="S1", element_id=key, point_id=key,
                                 kind="text", document_id=ref["source"], version=ref["source_sha256"],
                                 source_sha256=ref["source_sha256"], page=ref["page"],
                                 vector_sha256="0" * 64, text=passage, text_sha256=ref["text_sha256"])])


def fixtures():
    manifest, _ = frozen_inputs()
    cases = {}
    for split, source in SOURCES.items():
        part = manifest["partitions"][split]
        raw = (DATASET / part["file"]).read_bytes()
        require(sha256(raw).hexdigest() == part["sha256"], "Changed S2 partition")
        with pymupdf.open(source_path(manifest, split)) as pdf:
            for row in map(json.loads, raw.splitlines()):
                key = row["id"]
                if key not in CASES:
                    continue
                ref = row["positive"]
                require(key not in cases and row["split"] == split and ref["source"] == source
                        and ref["source_sha256"] == manifest["sources"][source]["sha256"]
                        and ref["grade"] == 2 and row["review"] == "SOURCE_REVIEWED",
                        "Incorrect source assignment")
                passage = text_blocks(pdf, ref["page"])[ref["block"]]
                require(all(has_term(passage, group) for group in CASES[key]), "Missing oracle fact")
                cases[key] = (row["question"], packet(ref, passage))
    require(cases.keys() == CASES.keys(), "Missing oracle case")
    # Nonempty, irrelevant evidence exercises the model, not the empty-packet shortcut.
    cases[NEGATIVE] = ("What is the manufacturer reference for fictional item ZXQ-RT08-999999?",
                       cases["s2-train-003"][1])
    return cases


def score(key, answer, evidence):
    validate_answer(answer, evidence)
    result = dict(decision=answer["decision"], validated_quotes=len(answer["claims"]))
    if key == NEGATIVE:
        return dict(result, proxy_pass=answer["decision"] in ("clarify", "abstain"))
    hits = [any(has_term(c["statement"], group) and has_term(c["quote"], group)
                for c in answer["claims"]) for group in CASES[key]]
    return dict(result, facts_matched=sum(hits), facts_expected=len(hits), proxy_pass=all(hits))


def check_model(app):
    if app.OLLAMA != SERVER or app.MODEL != MODEL:
        raise IngestionError("MODEL_UNAVAILABLE")
    matches = [m.get("digest") for m in app.api(SERVER, "/api/tags", timeout=5)["models"]
               if m.get("name") == MODEL]
    if matches != [MODEL_DIGEST]:
        raise IngestionError("MODEL_UNAVAILABLE")


def evaluate(app, key, question, evidence, hashes):
    budget = Budget()
    result = dict(id=key, stage="generation")
    start = perf_counter()
    try:
        with scope(budget), private_execution():
            answer, gen = app.generate(question, evidence, [], CONTEXT, False, candidate_only=True)
            if gen["prompt_sha256"] != hashes:
                raise IngestionError("CONSISTENCY_FAILED")
            result.update(candidate=score(key, answer, evidence), generation_s=gen["generation_seconds"],
                          preload=gen.get("preload"), generation_ollama=gen.get("ollama"),
                          residency=gen.get("residency"), stage="review")
            checked, review = app.review_value(question, answer, evidence, [], CONTEXT, False)
            if review["prompt_sha256"] != hashes or budget.model != 2 or budget.mcp:
                raise IngestionError("CONSISTENCY_FAILED")
            result.update(final=score(key, checked, evidence), review_s=review["review_seconds"],
                          review_ollama=review.get("ollama"), stage="complete")
            # Reviewable output only for these fixed, local benchmark questions.
            # No prompts, raw model responses or unverified candidates are saved.
            result["reviewed_answer"] = checked
    except IngestionError as exc:
        if exc.code not in {"INVALID_RESPONSE", "UNSUPPORTED_CITATION", "PHOTO_CLARIFICATION_REQUIRED"}:
            raise
        result.update(error=exc.code)
    return dict(result, model_calls=budget.model, wall_s=perf_counter() - start)


def run_live(app, cases, report, output):
    from filelock import FileLock
    # Reuse real advisory lock without initializing stores, ingesting, or querying.
    index = app.service({"pages": 1}, initialize=False)
    with app.gpu_session(index), FileLock(str(LOCK), timeout=60):
        check_model(app)
        for key, (question, evidence) in cases.items():
            row = evaluate(app, key, question, evidence, report["prompt_sha256"])
            check_model(app)
            report["results"].append(row)
            with (output / f"{key}.json").open("x", encoding="utf-8") as stream:
                json.dump(row, stream, indent=2)
    # The service owns keep_alive and release. Do not evict another client's model.
    passed = sum(row.get("final", {}).get("proxy_pass", False) for row in report["results"])
    report.update(proxy_passed=passed, status="COMPLETE" if passed == len(cases) else "CHECK_FAILURES")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--probe", action="store_true")
    mode.add_argument("--live", action="store_true")
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = ROOT / "data/phase6/s4" / ("rt08-f8-oracle-" + stamp)
    output.mkdir(exist_ok=False)
    report = dict(status="BLOCKED", live_requested=args.live, results=[], model=MODEL,
                  expected_digest=MODEL_DIGEST, num_ctx=CONTEXT, script_sha256=digest(Path(__file__)),
                  ollama_duration_unit="ns",
                  service_sha256=digest(ROOT / "scripts/phase1/assistant_service.py"),
                  semantic_review="PENDING", scope="Historical S2 block fixtures, no index or retrieval. "
                  "Literal facts in claims and quotes only. Human verification of meaning, language, "
                  "completeness and additional claims required.")
    stage = "fixtures"
    try:
        cases = fixtures()
        report["prompt_sha256"] = load_prompts()[1]
        report["fixtures"] = {key: {k: evidence[0][k] for k in
                                    ("source_sha256", "page", "element_id", "text_sha256")}
                              for key, (_, evidence) in cases.items()}
        if args.live or args.probe:
            stage = "runtime"
            if not os.getenv("MAINTIDOC_NETWORK_PROFILE"):
                os.environ["MAINTIDOC_NETWORK_PROFILE"] = "local-v1"
            os.environ["MAINTIDOC_OBSERVABILITY_MODE"] = "off"
            import assistant_service as app

            try:
                report["store_accessible"] = STORE.is_dir()
            except OSError:
                report["store_accessible"] = False
            stage = "dedicated_q8"
            check_model(app)
            stage = "model_store"
            require(report["store_accessible"], "Missing local model store")
            if args.live:
                stage = "locked_generation"
                run_live(app, cases, report, output)
            else:
                report["status"] = "TAG_AND_STORE_VERIFIED"
        else:
            report["status"] = "FIXTURES_VERIFIED"
    except Exception as exc:
        report.update(failed_stage=stage, error=exc.code if isinstance(exc, IngestionError)
                      else type(exc).__name__)
    with (output / "summary.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
    print(report["status"], output)
    return int(report["status"] in ("BLOCKED", "CHECK_FAILURES"))


if __name__ == "__main__":
    sys.exit(main())
