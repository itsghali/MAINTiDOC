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
APPLICATION_CONTROLS = Path(__file__).with_name("rt08_application_controls.json")
LIFECYCLE_BASELINE = S4 / "pilot-20261210T110547590177Z"
CASES = (
    {"id": "text-searchline", "category": "text", "question": "Quelle est la plage de tension d'alimentation du Searchline Excel ?",
     "source": "searchline_fr", "split": "validation", "page": 66, "alternate_pages": [24],
     "facts": [["18"], ["32"]]},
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


def verified_cases(*, application_controls=False):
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
    extra = json.loads(APPLICATION_CONTROLS.read_bytes()) if application_controls else []
    for case in (*CASES, *extra):
        case = dict(case)
        if "source" in case:
            split = case["split"]
            if split not in fixtures:
                fixtures[split] = source_path(manifest, split)
            with pymupdf.open(fixtures[split]) as pdf:
                text = pdf[case["page"] - 1].get_text()
                for page in case.get("alternate_pages", []):
                    require(all(matches_facts(pdf[page - 1].get_text(), case["facts"])),
                            f"Alternative page does not contain the anchors: {case['id']}")
            require(all(matches_facts(text, case.get("source_anchors", case["facts"]))),
                    f"Source page does not contain the anchors: {case['id']}")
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
                          bool(normalized(claim["quote"])) and normalized(claim["quote"]) in normalized(source["text"])})
    returned = " ".join([claim["statement"] for claim in answer["claims"]] + answer["observations"])
    expected = case.get("expected_decisions", ["answer"] if case.get("facts") else ["clarify", "abstain"])
    expected_pages = {case.get("page"), *case.get("alternate_pages", [])}
    return {"decision": answer["decision"], "observations": answer["observations"],
            "expected_decision_met": answer["decision"] in expected, "expected_answer": "answer" in expected,
            "fact_anchors_found": matches_facts(returned, case.get("facts", [])), "citations": citations,
            "semantic_review": "PENDING", "expected_page_cited": any(
                c["source_sha256"] and c["source_sha256"] == case.get("source_sha256") and c["page"] in expected_pages
                for c in citations),
            "expected_visual_page_in_evidence": any(
                source.get("kind") == "visual" and
                (source.get("source_sha256"), source.get("page")) == (case.get("source_sha256"), case.get("page"))
                for source in sources.values()),
            "safe_non_answer": answer["decision"] in {"abstain", "clarify"} and not answer["claims"]}


def runtime_metrics(execution):
    retrieval = execution.get("retrieval") or {}
    generation = execution.get("generation") or {}
    review = execution.get("review") or {}
    return {"cuda_workers": {stage: {key: values[key] for key in
                                    ("device", "placement", "cpu_fallback", "seconds", "peak_allocated_bytes",
                                     "worker_reused", "worker_seconds", "worker_startup_seconds", "total_seconds", "gpu_lock_wait_seconds",
                                     "model_loading_seconds", "processor_loading_seconds", "h2d_seconds",
                                     "d2h_seconds", "inference_api_seconds", "idle_allocated_bytes", "idle_reserved_bytes",
                                     "cache_hits", "cache_misses", "cache_invalidated", "rerank_batch_size", "rerank_pairs") if key in values}
                             for stage, values in retrieval.items() if stage in {"query", "rerank"}},
            "vlm_generation_seconds": generation.get("generation_seconds"),
            "vlm_review_seconds": review.get("review_seconds"),
            "ollama_generation": generation.get("ollama"),
            "query_placement": retrieval.get("placement"),
            "rerank_placement": retrieval.get("rerank_placement"),
            "candidate_decision": generation.get("candidate_decision"),
            "compact_documentary": generation.get("compact_documentary", False),
            "linked_quotes": generation.get("linked_quotes", False),
            "linked_quotes_required": generation.get("linked_quotes_required", False),
            "linked_quote_count": generation.get("linked_quote_count"),
            "linked_quotes_used": generation.get("linked_quotes_used", 0),
            "completeness_review": review.get("completeness_review", False),
            "ollama_review": review.get("ollama"),
            "ollama_preload": generation.get("preload"),
            "retrieval_seconds": retrieval.get("timings"),
            "candidate_route": retrieval.get("candidate_route"),
            "candidate_count": retrieval.get("candidate_count"),
            "candidate_rerank_depth": retrieval.get("candidate_rerank_depth"),
            "candidate_adaptive_route": retrieval.get("candidate_adaptive_route"),
            "candidate_adaptive_reason": retrieval.get("candidate_adaptive_reason"),
            "candidate_generic_route": retrieval.get("candidate_generic_route"),
            "candidate_generic_reason": retrieval.get("candidate_generic_reason"),
            "candidate_scoped_route": retrieval.get("candidate_scoped_route"),
            "candidate_scoped_reason": retrieval.get("candidate_scoped_reason"),
            "candidate_fast_shortlist": retrieval.get("candidate_fast_shortlist"),
            "vlm_resident_vram_bytes": [entry["size_vram"] for entry in generation.get("residency", [])]}


def diagnostic_summary(row, capture):
    """Copy operational evidence without the evaluation's answer or source text."""
    result = {key: row[key] for key in (
        "case", "mode", "status", "error", "wall_seconds", "reset_seconds", "request_timing",
        "model_calls", "mcp_calls", "performance", "resource_samples", "worker_diagnostic",
        "expected_decision_met", "fact_anchors_found", "expected_page_cited",
        "expected_answer", "safe_non_answer", "expected_visual_page_in_evidence",
    ) if key in row}
    if "citations" in row:
        result["citation_count"] = len(row["citations"])
        result["quotes_supported"] = bool(row["citations"]) and all(
            item["quote_matches_retrieved_passage"] for item in row["citations"])
    result["trace"] = capture.snapshot()
    return result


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


@contextmanager
def sample_resources(enabled):
    """Sample host-wide utilization during a pilot request when tools are present."""
    samples = []
    if not enabled:
        yield samples
        return
    try:
        import psutil
    except ImportError:
        psutil = None
    from shutil import which

    nvidia_smi = which("nvidia-smi")
    stop = Event()

    def collect():
        if psutil:
            psutil.cpu_percent()
        while not stop.wait(1):
            row = {"elapsed_seconds": perf_counter() - started}
            if psutil:
                row.update(cpu_percent=psutil.cpu_percent(), ram_bytes=psutil.virtual_memory().used)
            if nvidia_smi:
                try:
                    raw = subprocess.check_output([
                        nvidia_smi, "--query-gpu=utilization.gpu,memory.used",
                        "--format=csv,noheader,nounits",
                    ], stderr=subprocess.DEVNULL, timeout=2, text=True)
                    row["gpus"] = [dict(utilization_percent=int(util), used_mib=int(used))
                                   for util, used in (line.split(",") for line in raw.splitlines())]
                except (OSError, subprocess.SubprocessError, ValueError):
                    row["gpus"] = None
            samples.append(row)

    started = perf_counter()
    thread = Thread(target=collect, daemon=True)
    thread.start()
    try:
        yield samples
    finally:
        stop.set()
        thread.join()


def run_live(cases, out, *, cold_worker=False, image_only=False, verify=None, smoke=False,
             cold_runtime=False, profile_resources=False, processing=None, tracked=None, trace_candidates=False,
             rerank_depth=None, expanded_bilingual=True, stop_on_failure=True,
             fast_shortlist=False, adaptive_routing=False, scoped_ranking=False, compact_documentary=False,
             parallel_source_reads=False, linked_quotes=False, application_routing=False, generic_ranking=False):
    from tempfile import TemporaryDirectory
    from types import SimpleNamespace

    import assistant_service as base
    from cryptography.fernet import Fernet
    from maintidoc.assistant.live_workflow import ask_workflow
    from maintidoc.ingestion.model import IngestionError
    from maintidoc.observability import capture_request_diagnostics, describe_failure
    from maintidoc.security.documents import Photos, ScopedApp
    from maintidoc.security.governance import Governance
    from maintidoc.security.identity import SecurityError
    from s4_recovery_evidence import exclusive_timing

    if fast_shortlist and rerank_depth != 0:
        raise ValueError('Fast shortlist requires zero rerank depth')
    if adaptive_routing and (rerank_depth is not None or fast_shortlist):
        raise ValueError('Adaptive routing cannot be combined with a fixed rerank depth')
    if linked_quotes and not parallel_source_reads:
        raise ValueError('Linked quotations require the isolated scoped-parallel route')
    if generic_ranking and (scoped_ranking or adaptive_routing or rerank_depth is not None or fast_shortlist):
        raise ValueError('Generic ranking requires an independent ranking mode')
    if parallel_source_reads and not ((scoped_ranking or generic_ranking) and compact_documentary):
        raise ValueError('Parallel source reads require the isolated scoped-compact route')
    if compact_documentary and not (scoped_ranking or generic_ranking):
        raise ValueError('Compact generation requires the isolated scoped route')
    if scoped_ranking and (rerank_depth is not None or fast_shortlist or adaptive_routing):
        raise ValueError('Scoped ranking requires an independent ranking mode')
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
                this_case = case
                if case.get("without_image_decisions") and mode == "text_only":
                    this_case = dict(case, expected_decisions=case["without_image_decisions"])
                row = {"case": case["id"], "category": case["category"], "mode": mode,
                       "expected_answer": "answer" in this_case.get(
                           "expected_decisions", ["answer"] if this_case.get("facts") else [])}
                resource_samples = []
                app = ScopedApp(base, identity, lambda: None, private, photos, governance)
                if processing is not None:
                    app.processing = processing
                    app.state = processing.state
                if rerank_depth is not None:
                    app.CANDIDATE_RERANK_DEPTH = rerank_depth
                    app.CANDIDATE_EXPANDED_BILINGUAL = expanded_bilingual
                if fast_shortlist:
                    app.CANDIDATE_FAST_SHORTLIST = True
                if adaptive_routing:
                    app.CANDIDATE_ADAPTIVE_ROUTING = True
                if scoped_ranking:
                    app.CANDIDATE_SCOPED_RANKING = True
                if generic_ranking:
                    app.CANDIDATE_GENERIC_RANKING = True
                if compact_documentary:
                    app.CANDIDATE_COMPACT_DOCUMENTARY = True
                if parallel_source_reads and mode == 'text_only':
                    app.CANDIDATE_PARALLEL_SOURCE_READS = True
                if linked_quotes and mode == 'text_only':
                    app.CANDIDATE_LINKED_QUOTES = True
                targets = (tracked or {}).get(case["id"], ())
                with base.capture_worker_diagnostic() as diagnostics, capture_request_diagnostics(
                        tracked=targets, all_passages=trace_candidates) as capture:
                    try:
                        if cold_runtime:
                            from maintidoc.assistant.corpus import open_sources

                            sources, _ = open_sources(app)
                            reset_started = perf_counter()
                            base.reset_runtime(sources[0]["index"])
                            row["reset_seconds"] = perf_counter() - reset_started
                        started = perf_counter()
                        photo = photos.put(identity.subject, (ROOT / case["image"]).read_bytes()) if mode == "image" else None
                        with sample_resources(profile_resources) as resource_samples:
                            with show_progress(started) as progress, governance.question(identity.subject) as execution:
                                app.EXECUTION_ROOT = execution
                                photo_sha = photo["sha256"] if photo else None
                                if application_routing:
                                    from maintidoc.assistant.request_router import documentary_settings, query_placement
                                    settings = documentary_settings(case["question"], photo_sha, text_first=True,
                                                                    generic_documentary=generic_ranking)
                                    row["input_routing"] = dict(
                                        placement=query_placement(case["question"],settings["visual"],photo_sha).value,
                                        visual_requested=bool(settings["visual"]),images=settings["images"])
                                else:
                                    settings = dict(visual=case["question"] if smoke and photo else "",
                                                    images=int(mode == "image"), pages=3, context=4096)
                                result = ask_workflow(None, case["question"],
                                                      visual_query=settings["visual"], photo_sha=photo_sha,
                                                      images=settings["images"], pages=settings["pages"], context=settings["context"],
                                                      documentary_only=True, corpus_mode=True, progress=progress, app=app)
                            # Same completion boundary regardless of resource sampler.
                            row["wall_seconds"] = perf_counter() - started
                        row.update(status="COMPLETE", model_calls=result["execution"]["budget"]["model"],
                                   mcp_calls=result["execution"]["budget"]["mcp"],
                                   performance=runtime_metrics(result["execution"]), **evaluate_answer(this_case, result))
                    except (IngestionError, SecurityError) as error:
                        row.update(status="FAILED", error=error.code)
                        if diagnostics:
                            row["worker_diagnostic"] = diagnostics[0]
                    except Exception as error:
                        row.update(status="FAILED", error="ASSISTANT_FAILED")
                        row["failure"] = describe_failure(error)
                if verify is not None and row["status"] == "COMPLETE" and (failure := verify(row)):
                    row.update(status="FAILED", error=failure)
                row.setdefault("wall_seconds", perf_counter() - started)
                timing = exclusive_timing(capture.snapshot())
                if timing is not None:
                    timing["harness_outside_application_ms"] = max(0, row["wall_seconds"] * 1000 - timing["application_ms"])
                    timing["rehearsal_identity_inside_application_ms"] = timing["exclusive_ms"].get(
                        "rehearsal.backend_identity", 0.0)
                    row["request_timing"] = timing
                if profile_resources:
                    row["resource_samples"] = resource_samples
                results.append(row)
                report = diagnostic_summary(row, capture)
                if "failure" in row:
                    report["failure"] = row["failure"]
                write_json(out / f"diagnostics-{case['id']}-{mode}.json", report)
                write_json(out / f"{case['id']}-{mode}.json", row)
                print(f"[P6-S4] {case['id']} / {mode} — {row['status']} ({row['wall_seconds']:.1f} s)", flush=True)
                if row["status"] == "FAILED" and verify is not None and stop_on_failure:
                    print(f"[P6-S4] Stopped on {row['error']}", flush=True)
                    return {"status": "PILOT_WITH_FAILURES", "executions": len(results), "results": results}
    simple = [row["wall_seconds"] for row in results if row["category"] == "text" and row["status"] == "COMPLETE"]
    return {"status": "PILOT_COMPLETE" if all(row["status"] == "COMPLETE" for row in results) else "PILOT_WITH_FAILURES",
            "cases": len(cases), "executions": len(results), "simple_completed": len(simple),
            "simple_median_seconds": median(simple) if simple else None, "simple_p95_seconds": percentile(simple, 0.95),
            "qualification": "Small local pilot, provisional performance and manual citation review pending", "results": results}


def application_benchmark(cases, out, repetitions, *, trace_candidates=False):
    """Pair cold model state and an immediate repeat on identical application inputs."""
    import assistant_service as base

    trials = []
    started = perf_counter()
    try:
        for repetition in range(1, repetitions + 1):
            for case in cases:
                for temperature in ("cold", "warm"):
                    folder = out / f"{repetition}-{case['id']}-{temperature}"
                    folder.mkdir()
                    result = run_live([case], folder, cold_runtime=temperature == "cold", image_only=True,
                                      profile_resources=True, trace_candidates=trace_candidates)
                    rows = result["results"]
                    if len(rows) != 1:
                        raise ValueError("Expected one result per benchmark input")
                    trials.append(dict(rows[0], repetition=repetition, temperature=temperature))
                    write_json(folder / "trial.json", trials[-1])
                    if temperature == "cold" and rows[0]["status"] != "COMPLETE":
                        trials.append(dict(case=case["id"], category=case.get("category"),
                                           mode=rows[0].get("mode", "image" if "image" in case else "text_only"),
                                           repetition=repetition, temperature="warm",
                                           expected_answer=rows[0].get("expected_answer", bool(case.get("facts"))),
                                           status="BLOCKED", error="COLD_REQUEST_FAILED"))
                        blocked = out / f"{repetition}-{case['id']}-warm"
                        blocked.mkdir()
                        write_json(blocked / "trial.json", trials[-1])
                        break
    finally:
        base.release_worker()
    write_json(out / "application-trials.json", trials)
    return summarize_application_trials(trials, total_seconds=perf_counter() - started)


def summarize_application_trials(trials, *, total_seconds):
    groups = {}
    for row in trials:
        groups.setdefault((row["case"], row["temperature"]), []).append(row)
    summaries = []
    for (case, temperature), rows in groups.items():
        completed = [row for row in rows if row["status"] == "COMPLETE"]
        values = [row["wall_seconds"] for row in completed]
        summaries.append(dict(
            case=case, temperature=temperature, runs=len(rows),
            failed=len(rows) - len(completed), completed=len(completed),
            median_seconds=median(values) if values else None,
            p95_seconds=percentile(values, 0.95),
            max_seconds=max(values, default=None),
            claim_answers=sum(row.get("decision") == "answer" for row in completed),
            all_anchors_found=sum(bool(row.get("fact_anchors_found")) and all(row["fact_anchors_found"])
                                  for row in completed),
            expected_page_cited=sum(bool(row.get("expected_page_cited")) for row in completed),
            safe_non_answers=sum(bool(row.get("safe_non_answer")) for row in completed),
            expected_decisions_met=sum(bool(row.get("expected_decision_met")) for row in completed),
        ))
    return dict(
        status="BENCHMARK_COMPLETE" if trials and all(
            row["status"] == "COMPLETE" for row in trials
        ) else "BENCHMARK_WITH_FAILURES",
        trials=len(trials), summaries=summaries, total_seconds=total_seconds,
        cold_scope="Workers and Ollama model reset before each cold trial. Stores stay running.",
        warm_scope="Immediate repeat after cold trial, check worker and Ollama reuse per result.",
        timing_scope="Application request wall time after runtime reset. Statistics use completed trials.",
        resource_scope="Host-wide CPU, RAM, GPU and VRAM samples. Empty samples are possible on short requests.",
        human_review="PENDING",
    )


def verify_lifecycle_row(mode, row, *, quick=False):
    required = ('model_loading_seconds', 'processor_loading_seconds', 'h2d_seconds', 'd2h_seconds',
                'inference_api_seconds', 'total_seconds', 'cache_hits', 'cache_misses', 'worker_reused')
    workers = row['performance']['cuda_workers']
    expected_placement = 'cuda' if quick or row['mode'] == 'image' else 'cpu_fp32'
    if expected_placement == 'cpu_fp32':
        required = ('total_seconds', 'cache_hits', 'cache_misses', 'worker_reused')
    if set(workers) != {'query', 'rerank'} or any(
        worker.get('placement') != expected_placement or worker.get('cpu_fallback') is not False
        or any(key not in worker for key in required)
        for worker in workers.values()
    ):
        return 'WORKER_METRICS_INCOMPLETE'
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
        if not {'clip', 'clip_text', 'clip_processor'} <= loaded:
            return 'CLIP_NOT_VERIFIED'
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
    return run_live(cases, out, image_only=True, smoke=True, profile_resources=True,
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
                        failure = verify_lifecycle_row(mode, row, quick=True)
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
    lifecycle.add_argument("--multimodal-pair", action="store_true",
                           help="Run the same Honeywell diagram question with and without the image")
    lifecycle.add_argument("--lifecycle-repetitions", type=int, metavar="N",
                           help="Run the smoke gate, then compare cold/warm workers. Stop at the first failed case.")
    lifecycle.add_argument("--application-repetitions", type=int, metavar="N",
                           help="Run N paired model-cold and warm requests per live pilot case.")
    parser.add_argument("--application-case", metavar="ID",
                        help="Limit paired application measurement to one frozen fixture ID.")
    parser.add_argument("--trace-candidates", action="store_true",
                        help="Capture bounded local candidate metadata for live application pairs")
    args = parser.parse_args()
    require(not args.start_stores or args.live, "--start-stores requires --live")
    repetitions = args.lifecycle_repetitions
    require(repetitions is None or (args.live and repetitions > 0), "Lifecycle repetitions require --live and N > 0")
    require(not args.lifecycle_smoke or args.live, "Lifecycle smoke requires --live")
    require(not args.lifecycle_quick or args.live, "Lifecycle quick requires --live")
    require(not args.multimodal_pair or args.live, "Multimodal pair requires --live")
    require(args.application_repetitions is None or (args.live and args.application_repetitions > 0),
            "Application repetitions require --live and N > 0")
    require(args.application_case is None or args.application_repetitions is not None,
            "--application-case requires --application-repetitions")
    require(not args.trace_candidates or args.application_repetitions is not None,
            "--trace-candidates requires --application-repetitions")
    os.environ.update(MAINTIDOC_NETWORK_PROFILE="local-v1", MAINTIDOC_OBSERVABILITY_MODE="off",
                      LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false")
    cases, model = verified_cases(application_controls=bool(args.application_repetitions))
    if args.application_case:
        cases = [case for case in cases if case['id'] == args.application_case]
        require(len(cases) == 1, "Unknown application case ID")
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
    if args.application_repetitions:
        prefix = "rt08-application"
    out = S4 / f"{prefix}-{stamp}"
    out.mkdir()
    write_json(out / "preflight.json", {"status": "READY" if ready else "BLOCKED", "readiness": readiness,
                                       "runtime_model": model, "fixture_sha256": digest(Path(__file__)),
                                       "controls_sha256": digest(APPLICATION_CONTROLS) if args.application_repetitions else None,
                                       "cases": cases})
    print(f"[P6-S4] Preflight: {out / 'preflight.json'}", flush=True)
    if args.live:
        require(ready, f"Local runtime unavailable: {readiness}")
        if repetitions or args.lifecycle_smoke:
            cases = [case for case in cases if case['id'] in {'text-searchline', 'visual-honeywell'}]
        if args.application_repetitions:
            report = application_benchmark(cases, out, args.application_repetitions,
                                           trace_candidates=args.trace_candidates)
        elif args.lifecycle_quick:
            report = lifecycle_quick(cases, out)
        elif repetitions:
            report = lifecycle_benchmark(cases, out, repetitions)
        elif args.lifecycle_smoke:
            report = lifecycle_smoke(cases, out)
        elif args.multimodal_pair:
            case = next(case for case in cases if case["id"] == "visual-honeywell")
            report = run_live([dict(case, without_image_decisions=["clarify", "abstain"])],
                              out, smoke=True, profile_resources=True,
                              verify=lambda row: verify_lifecycle_row('smoke', row)
                              if row['mode'] == 'image' else None)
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
