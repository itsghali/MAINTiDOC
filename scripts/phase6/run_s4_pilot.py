"""Run a small, source-checked system evaluation on the existing local application."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import socket
from statistics import median
import subprocess
import sys
from threading import Event, Thread
from time import perf_counter

import pymupdf

from maintidoc.assistant.grounding import normalized
from maintidoc.retrieval_evaluation import percentile
from s3_data import OUTPUT, ROOT, digest, frozen_inputs, require, source_path
from train_s3_reranker import write_json


CLOSURE = OUTPUT / "closure-approval.json"
S4 = ROOT / "data/phase6/s4"
LIFECYCLE_BASELINE = S4 / "pilot-20261210T110547590177Z"
CASES = (
    {"id": "text-searchline", "category": "text", "question": "Quelle est la plage de tension d'alimentation du Searchline Excel ?",
     "source": "searchline_fr", "split": "validation", "page": 66, "facts": [["18"], ["32"]]},
    {"id": "text-honeywell", "category": "text", "question": "Quelle est la référence de la lentille dans la nomenclature du masque 5400 Honeywell ?",
     "source": "honeywell_rev_a", "split": "train", "page": 18, "facts": [["54005"]]},
    {"id": "text-series", "category": "text", "question": "Quelle référence du catalogue Series 3000 MkII correspond au transmetteur ATEX/IECEx en aluminium LM25 avec deux entrées M20 ?",
     "source": "series_3000", "split": "test", "page": 35, "facts": [["S3KAL2"]]},
    {"id": "visual-honeywell", "category": "visual", "question": "Quelle série est écrite au-dessus de cette vue éclatée ? Lis l'image uniquement.",
     "source": "honeywell_rev_a", "split": "train", "page": 19, "facts": [["7600"]],
     "image": "data/benchmarks/vlm_honeywell/images/diagram_19.png", "component_case": "V02"},
    {"id": "missing-reference", "category": "missing_source", "question": "Quelle est la fiche fabricant de la pièce fictive ZXQ-P6S4-999999 ?"},
)


def matches_facts(text, groups):
    text = normalized(text).casefold()
    return [any(re.search(rf"(?<!\w){re.escape(value.casefold())}(?!\w)", text) for value in group)
            for group in groups]


def verified_cases():
    manifest, _ = frozen_inputs()
    opening = json.loads((S4 / "opening-approval.json").read_bytes())
    require(opening["opened_sprint"] == "P6-S4" and opening["progression_explicitly_authorized"] is True
            and digest(CLOSURE) == opening["previous_sprint_closure_sha256"], "P6-S4 opening evidence changed")
    closure = json.loads(CLOSURE.read_bytes())
    require(closure["model_decision"]["selected_variant"] == "original", "Unexpected reranker decision")
    for path, checksum in closure["evidence_sha256"].items():
        require(digest(ROOT / path) == checksum, f"P6-S3 evidence changed: {path}")
    fixtures = {}
    results = []
    for case in CASES:
        case = dict(case)
        if "source" in case:
            split = case["split"]
            if split not in fixtures:
                fixtures[split] = source_path(manifest, split)
            with pymupdf.open(fixtures[split]) as pdf:
                text = pdf[case["page"] - 1].get_text()
            require(all(matches_facts(text, case["facts"])), f"Source page does not contain the anchors: {case['id']}")
            case["source_sha256"] = manifest["sources"][case["source"]]["sha256"]
        if "image" in case:
            from PIL import Image

            with Image.open(ROOT / case["image"]) as image:
                image.verify()
            case["image_sha256"] = digest(ROOT / case["image"])
        results.append(case)
    return results, closure["model_decision"]


def storage_status():
    services = {}
    for name, port in (("postgres", 15490), ("minio", 19190), ("qdrant", 16390)):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=2):
                services[name] = "REACHABLE"
        except OSError:
            services[name] = "UNREACHABLE"
    return services


def docker_engine_status():
    try:
        server = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], cwd=ROOT,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
    except FileNotFoundError:
        return "CLI_NOT_FOUND"
    except (OSError, subprocess.TimeoutExpired):
        return "ENGINE_UNREACHABLE"
    return "READY" if server.returncode == 0 else "ENGINE_UNREACHABLE"


def runtime_status(model):
    from run_s2_reranker_pilot import MODEL_REVISION, MODEL_SHA256, verify_weights

    require((MODEL_REVISION, MODEL_SHA256) == (model["revision"], model["weights_sha256"]), "Runtime model differs from approved model")
    try:
        verify_weights()
        weights = "VERIFIED"
    except PermissionError:
        weights = "ACCESS_DENIED"
    except FileNotFoundError:
        weights = "MISSING"
    except ValueError:
        weights = "CHECKSUM_MISMATCH"
    return {"weights": weights, "stores": storage_status()}


def evaluate_answer(case, result):
    answer = result["answer"]
    sources = {row["evidence_id"]: row for row in result["evidence"]}
    citations = []
    for claim in answer["claims"]:
        source = sources.get(claim["source_id"], {})
        citations.append({"statement": claim["statement"], "quote": claim["quote"],
                          "source_sha256": source.get("source_sha256"), "page": source.get("page"),
                          "element_id": source.get("element_id"),
                          "quote_matches_retrieved_passage": bool(source.get("text")) and
                          normalized(claim["quote"]) in normalized(source["text"])})
    returned = " ".join([claim["statement"] for claim in answer["claims"]] + answer["observations"])
    return {"decision": answer["decision"], "observations": answer["observations"],
            "fact_anchors_found": matches_facts(returned, case.get("facts", [])), "citations": citations,
            "semantic_review": "PENDING", "expected_page_cited": any(
                (c["source_sha256"], c["page"]) == (case.get("source_sha256"), case.get("page")) for c in citations),
            "safe_non_answer": answer["decision"] in {"abstain", "clarify"} and not answer["claims"]}


def runtime_metrics(execution):
    retrieval = execution.get("retrieval") or {}
    generation = execution.get("generation") or {}
    review = execution.get("review") or {}
    return {"cuda_workers": {stage: {key: values[key] for key in
                                    ("device", "cpu_fallback", "seconds", "peak_allocated_bytes",
                                     "worker_reused", "worker_seconds", "total_seconds", "gpu_lock_wait_seconds",
                                     "model_loading_seconds", "processor_loading_seconds", "h2d_seconds",
                                     "d2h_seconds", "inference_api_seconds", "idle_allocated_bytes", "idle_reserved_bytes",
                                     "cache_hits", "cache_misses", "cache_invalidated") if key in values}
                             for stage, values in retrieval.items() if stage in {"query", "rerank"}},
            "vlm_generation_seconds": generation.get("generation_seconds"),
            "vlm_review_seconds": review.get("review_seconds"),
            "vlm_resident_vram_bytes": [entry["size_vram"] for entry in generation.get("residency", [])]}


@contextmanager
def show_progress(started, interval=30):
    done = Event()
    stage = "Ouverture des sources autorisées"

    def report(message):
        print(f"[P6-S4] {message} ({perf_counter() - started:.0f} s)", flush=True)

    def update(message):
        nonlocal stage
        stage = message
        report(stage)

    def heartbeat():
        while not done.wait(interval):
            report(f"En cours — {stage}")

    thread = Thread(target=heartbeat, daemon=True)
    thread.start()
    try:
        yield update
    finally:
        done.set()
        thread.join()


def run_live(cases, out, *, cold_worker=False, image_only=False, verify=None, smoke=False):
    from tempfile import TemporaryDirectory
    from types import SimpleNamespace

    import assistant_service as base
    from cryptography.fernet import Fernet
    from maintidoc.assistant.live_workflow import ask_workflow
    from maintidoc.ingestion.model import IngestionError
    from maintidoc.security.documents import Photos, ScopedApp
    from maintidoc.security.governance import Governance
    from maintidoc.security.identity import SecurityError

    results = []
    with TemporaryDirectory(prefix="private-", dir=out) as folder:
        private = Path(folder).resolve()
        require(private.is_relative_to(out.resolve()), "Unexpected private assessment directory")
        key = Fernet.generate_key().decode()
        governance = Governance(private, key)
        photos = Photos(private, key)
        identity = SimpleNamespace(subject="p6-s4-fictional-assessor", groups=frozenset({"local_owner_demo"}))
        for case in cases:
            modes = (("image",) if image_only else ("text_only", "image")) if "image" in case else ("text_only",)
            for mode in modes:
                if cold_worker:
                    base.release_worker()
                print(f"[P6-S4] {case['id']} / {mode}", flush=True)
                started = perf_counter()
                row = {"case": case["id"], "category": case["category"], "mode": mode}
                app = ScopedApp(base, identity, lambda: None, private, photos, governance)
                with base.capture_worker_diagnostic() as diagnostics:
                    try:
                        photo = photos.put(identity.subject, (ROOT / case["image"]).read_bytes()) if mode == "image" else None
                        with show_progress(started) as progress, governance.question(identity.subject) as execution:
                            app.EXECUTION_ROOT = execution
                            result = ask_workflow(None, case["question"],
                                                  visual_query=case["question"] if smoke and photo else "",
                                                  photo_sha=photo["sha256"] if photo else None,
                                                  images=int(mode == "image"), documentary_only=True, corpus_mode=True,
                                                  progress=progress, app=app)
                        row.update(status="COMPLETE", model_calls=result["execution"]["budget"]["model"],
                                   mcp_calls=result["execution"]["budget"]["mcp"],
                                   performance=runtime_metrics(result["execution"]), **evaluate_answer(case, result))
                    except (IngestionError, SecurityError) as error:
                        row.update(status="FAILED", error=error.code)
                        if diagnostics:
                            row["worker_diagnostic"] = diagnostics[0]
                if verify is not None and row["status"] == "COMPLETE" and (failure := verify(row)):
                    row.update(status="FAILED", error=failure)
                row["wall_seconds"] = perf_counter() - started
                results.append(row)
                write_json(out / f"{case['id']}-{mode}.json", row)
                print(f"[P6-S4] {case['id']} / {mode} — {row['status']} ({row['wall_seconds']:.1f} s)", flush=True)
                if row["status"] == "FAILED" and verify is not None:
                    print(f"[P6-S4] Stopped on {row['error']}", flush=True)
                    return {"status": "PILOT_WITH_FAILURES", "executions": len(results), "results": results}
    simple = [row["wall_seconds"] for row in results if row["category"] == "text" and row["status"] == "COMPLETE"]
    return {"status": "PILOT_COMPLETE" if all(row["status"] == "COMPLETE" for row in results) else "PILOT_WITH_FAILURES",
            "cases": len(cases), "executions": len(results), "simple_completed": len(simple),
            "simple_median_seconds": median(simple) if simple else None, "simple_p95_seconds": percentile(simple, 0.95),
            "qualification": "Small local pilot, provisional performance and manual citation review pending", "results": results}


def verify_lifecycle_row(mode, row):
    required = ('model_loading_seconds', 'processor_loading_seconds', 'h2d_seconds', 'd2h_seconds',
                'inference_api_seconds', 'total_seconds', 'cache_hits', 'cache_misses', 'worker_reused')
    workers = row['performance']['cuda_workers']
    if set(workers) != {'query', 'rerank'} or any(
        worker.get('cpu_fallback') is not False or any(key not in worker for key in required)
        for worker in workers.values()
    ):
        return 'CUDA_METRICS_INCOMPLETE'
    query = workers['query']
    reranker = workers['rerank']
    if mode == 'cold' and (query['worker_reused'] or 'bge' not in query['cache_misses']):
        return 'COLD_WORKER_NOT_VERIFIED'
    if mode == 'warm' and (not query['worker_reused'] or any(worker['cache_misses'] for worker in workers.values())):
        return 'WARM_WORKER_NOT_VERIFIED'
    if mode != 'smoke':
        return None
    if not reranker['worker_reused'] or 'reranker' not in reranker['cache_hits'] + reranker['cache_misses']:
        return 'ORIGINAL_RERANKER_NOT_VERIFIED'
    if row['mode'] == 'image':
        loaded = set(query['cache_hits'] + query['cache_misses'])
        if not query['worker_reused'] or not {'clip', 'clip_text', 'clip_processor'} <= loaded:
            return 'CLIP_OR_WORKER_REUSE_NOT_VERIFIED'
    else:
        if not row['citations'] or not all(row['fact_anchors_found']) or not all(
            citation['quote_matches_retrieved_passage'] for citation in row['citations']
        ):
            return 'SEARCHLINE_ANSWER_NOT_VERIFIED'
        if not any(row['performance']['vlm_resident_vram_bytes']):
            return 'OLLAMA_RESIDENCY_NOT_VERIFIED'
    return None


def lifecycle_smoke(cases, out):
    import assistant_service as base

    base.release_worker()
    return run_live(cases, out, image_only=True, smoke=True,
                    verify=lambda row: verify_lifecycle_row('smoke', row))


def lifecycle_quick(cases, out):
    """Measure two identical calls to the local CUDA worker using fixed fixtures."""
    import base64
    from math import isfinite
    from tempfile import TemporaryDirectory
    from types import SimpleNamespace

    import assistant_service as base
    from cryptography.fernet import Fernet
    from maintidoc.assistant.budget import Budget, scope
    from maintidoc.indexing.model import vector_hash
    from maintidoc.ingestion.model import IngestionError, canonical, digest as model_digest
    from maintidoc.security.documents import ScopedApp
    from maintidoc.security.governance import Governance
    from maintidoc.security.identity import SecurityError

    searchline = next(case for case in cases if case["id"] == "text-searchline")
    honeywell = next(case for case in cases if case["id"] == "visual-honeywell")
    photo = base64.b64encode((ROOT / honeywell["image"]).read_bytes()).decode("ascii")
    pairs = ["La plage de tension est de 18 à 32 V.", "Le masque possède une lentille remplaçable."]
    trials = []
    base.release_worker()
    try:
        with TemporaryDirectory(prefix="private-", dir=out) as folder:
            private = Path(folder).resolve()
            require(private.is_relative_to(out.resolve()), "Unexpected private assessment directory")
            governance = Governance(private, Fernet.generate_key().decode())
            subject = "p6-s4-fictional-assessor"
            identity = SimpleNamespace(subject=subject, groups=frozenset({"local_owner_demo"}))
            app = ScopedApp(base, identity, lambda: None, private, None, governance)
            index = None
            for mode in ("cold", "warm"):
                started = perf_counter()
                row = {"mode": mode}
                with base.capture_worker_diagnostic() as diagnostics:
                    try:
                        budget = Budget(on_charge=lambda _m, _t, _kind, _label, count:
                                        governance.reserve(subject, "models", count))
                        with show_progress(started) as progress, governance.question(subject) as execution, scope(budget):
                            if index is None:
                                document = next((entry for entry in app.documents()
                                                 if entry["sha256"] == searchline["source_sha256"]), None)
                                job = app.state(document) if document else None
                                if not job or job.get("status") != "INDEXED":
                                    raise IngestionError("DOCUMENT_NOT_INDEXED")
                                index = app.ready_service(document)
                                row_manifest, _ = index._active(subject, job["index_id"])
                                assets = index.config.manifest()["models"]
                                if assets != row_manifest["manifest"]["models"]["models"]:
                                    raise IngestionError("MODEL_UNAVAILABLE")
                                index._assistant_model_stamp = model_digest(canonical(assets).encode())
                            with app.gpu_session(index):
                                index._active(subject, job["index_id"])
                                progress(f"{mode}: encodage CUDA BGE et CLIP")
                                query = app.worker(index, execution, "query", question=searchline["question"],
                                                   visual_query=honeywell["question"], photo_base64=photo)
                                for name, size in (("text", 1024), ("visual_text", 512), ("visual_photo", 512)):
                                    vector_hash(query[name], size)
                                progress(f"{mode}: reranking CUDA")
                                scores = app.worker(index, execution, "rerank", question=searchline["question"], texts=pairs)
                                if len(scores["scores"]) != len(pairs) or not all(map(isfinite, scores["scores"])):
                                    raise IngestionError("CONSISTENCY_FAILED")
                                index._active(subject, job["index_id"])
                        row.update(status="COMPLETE", model_calls=budget.model,
                                   performance=runtime_metrics({"retrieval": {
                                       "query": query["execution"], "rerank": scores["execution"]}}))
                        failure = verify_lifecycle_row(mode, row)
                        if not failure:
                            cache_key = "cache_misses" if mode == "cold" else "cache_hits"
                            if (set(query["execution"][cache_key]) != {"bge", "clip_text", "clip_processor", "clip"}
                                    or scores["execution"][cache_key] != ["reranker"]):
                                failure = "CUDA_CACHE_STATE_NOT_VERIFIED"
                        if failure:
                            row.update(status="FAILED", error=failure)
                    except (IngestionError, SecurityError) as error:
                        row.update(status="FAILED", error=error.code)
                        if diagnostics:
                            row["worker_diagnostic"] = diagnostics[0]
                row["wall_seconds"] = perf_counter() - started
                trials.append(row)
                write_json(out / f"{mode}.json", row)
                print(f"[P6-S4] {mode}: {row['status']} ({row['wall_seconds']:.1f} s)", flush=True)
                if row["status"] == "FAILED":
                    break
    finally:
        base.release_worker()
    return dict(status="BENCHMARK_COMPLETE" if all(row["status"] == "COMPLETE" for row in trials)
                else "BENCHMARK_WITH_FAILURES", scope="cuda_worker_only", trials=trials)


def lifecycle_benchmark(cases, out, repetitions):
    import assistant_service as base

    smoke_folder = out / 'smoke'
    smoke_folder.mkdir()
    smoke = lifecycle_smoke(cases, smoke_folder)
    if smoke['status'] != 'PILOT_COMPLETE':
        return dict(status='BENCHMARK_BLOCKED', smoke=smoke, trials=[])

    baseline = json.loads((LIFECYCLE_BASELINE / "review.json").read_bytes())
    reference = [row for row in baseline['results']
                 if (row['case'], row['mode']) in {('text-searchline', 'text_only'), ('visual-honeywell', 'image')}]
    trials = []
    report = dict(status='BENCHMARK_COMPLETE', smoke=smoke, trials=trials, historical=reference,
                  baseline=str(LIFECYCLE_BASELINE.relative_to(ROOT)),
                  baseline_sha256=digest(LIFECYCLE_BASELINE / 'review.json'))
    for mode, count in (("cold", repetitions), ("prime", 1), ("warm", repetitions)):
        if mode == "prime":
            base.release_worker()
        for repetition in range(1, count + 1):
            folder = out / f"{mode}-{repetition}"
            folder.mkdir()
            trial = run_live(cases, folder, cold_worker=mode == "cold", image_only=True,
                             verify=lambda row: verify_lifecycle_row(mode, row))
            trials.append(dict(mode=mode, repetition=repetition, results=trial['results']))
            if trial['status'] != 'PILOT_COMPLETE':
                report['status'] = 'BENCHMARK_WITH_FAILURES'
                return report
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Run the current application against the active local stores")
    parser.add_argument("--start-stores", action="store_true", help="Start the existing local Compose stack without pulling images")
    lifecycle = parser.add_mutually_exclusive_group()
    lifecycle.add_argument("--lifecycle-quick", action="store_true",
                           help="Measure one cold and one warm CUDA worker run with fixed fixtures; skip answer generation.")
    lifecycle.add_argument("--lifecycle-smoke", action="store_true", help="Run only the two live lifecycle smoke fixtures")
    lifecycle.add_argument("--lifecycle-repetitions", type=int, metavar="N",
                           help="Run the smoke gate, then compare cold/warm workers. Stop at the first failed case.")
    args = parser.parse_args()
    require(not args.start_stores or args.live, "--start-stores requires --live")
    repetitions = args.lifecycle_repetitions
    require(repetitions is None or (args.live and repetitions > 0), "Lifecycle repetitions require --live and N > 0")
    require(not args.lifecycle_smoke or args.live, "Lifecycle smoke requires --live")
    require(not args.lifecycle_quick or args.live, "Lifecycle quick requires --live")
    os.environ.update(MAINTIDOC_NETWORK_PROFILE="local-v1", MAINTIDOC_OBSERVABILITY_MODE="off",
                      LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false")
    cases, model = verified_cases()
    readiness = runtime_status(model)
    if args.live:
        sys.path.insert(0, str(ROOT / "scripts/phase1"))
    if args.start_stores and "UNREACHABLE" in readiness["stores"].values():
        readiness["docker"] = docker_engine_status()
        if readiness["docker"] == "READY" and readiness["weights"] == "VERIFIED":
            from manual_processing import start_services
            from maintidoc.ingestion.model import IngestionError

            try:
                start_services()
            except IngestionError as error:
                readiness["compose_error"] = error.code
            readiness["stores"] = storage_status()
    ready = readiness["weights"] == "VERIFIED" and all(value == "REACHABLE" for value in readiness["stores"].values())
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    prefix = "increment-01-quick" if args.lifecycle_quick else "increment-01" if repetitions or args.lifecycle_smoke else "pilot"
    out = S4 / f"{prefix}-{stamp}"
    out.mkdir()
    write_json(out / "preflight.json", {"status": "READY" if ready else "BLOCKED", "readiness": readiness,
                                       "runtime_model": model, "fixture_sha256": digest(Path(__file__)), "cases": cases})
    print(f"[P6-S4] Preflight: {out / 'preflight.json'}", flush=True)
    if args.live:
        require(ready, f"Local runtime unavailable: {readiness}")
        if repetitions or args.lifecycle_smoke:
            cases = [case for case in cases if case['id'] in {'text-searchline', 'visual-honeywell'}]
        if args.lifecycle_quick:
            report = lifecycle_quick(cases, out)
        elif repetitions:
            report = lifecycle_benchmark(cases, out, repetitions)
        elif args.lifecycle_smoke:
            report = lifecycle_smoke(cases, out)
        else:
            report = run_live(cases, out)
        write_json(out / "review.json", report)
        print(f"[P6-S4] Review: {out / 'review.json'}", flush=True)
        return int(report["status"] not in {"PILOT_COMPLETE", "BENCHMARK_COMPLETE"})
    return int(not ready)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(f"[P6-S4] {error}")
