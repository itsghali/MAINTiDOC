"""Run frozen P6-S4 cases through the governed live workflow on isolated stores."""
import argparse
import hashlib
import json
import os
import socket
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "data/phase6/s4/qualification-50-v1"
sys.path[:0] = [str(ROOT / "scripts/phase1"), str(ROOT / "src"), str(Path(__file__).resolve().parent)]
# These content diagnostics are restricted to this reviewed synthetic input.
DIAGNOSTIC_MANIFESTS = {
    "e2d33ded5ddf0ad40ec786f4df899dc17c44af2d5cd7e5768d2d9eebab4f5cb6",
    "2b1b513815590cba8b578cd06527fe7914d155c99742fc9e15b232ccf56453f0",
}
from maintidoc.assistant.documentary_profile import PROFILE, resolve_documentary_profile, require_documentary_profile

ISOLATION_FLAGS = dict(MAINTIDOC_NETWORK_PROFILE="local-v1", MAINTIDOC_OBSERVABILITY_MODE="off",
                       LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false")


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


@contextmanager
def diagnostic_calls(base, enabled):
    events = []
    if not enabled:
        yield events
        return

    def observe(name):
        original = getattr(base, name)

        def call(*args, **kwargs):
            if name == "timed_chat":
                span_name, body = args
                message = body["messages"][-1]
                event = dict(stage=span_name, input=json.loads(message["content"]),
                             image_count=len(message.get("images", [])), options=body["options"])
            else:
                event = dict(stage=name, candidate=args[0])
                if name == "apply_review":
                    event["review"] = args[1]
                elif not any('selected_evidence' in entry for entry in events):
                    event["selected_evidence"] = args[1]
            events.append(event)
            started = perf_counter()
            try:
                result = original(*args, **kwargs)
                if name == "timed_chat":
                    event["output"] = result.get("message", {}).get("content")
                    event["ollama"] = base.ollama_metrics(result)
                    event["done_reason"] = result.get("done_reason")
                else:
                    event["decision"] = result["decision"]
                return result
            except Exception as exc:
                event["error"] = getattr(exc, "code", type(exc).__name__)
                raise
            finally:
                event["seconds"] = perf_counter() - started

        return patch.object(base, name, call)

    with observe("timed_chat"), observe("validate_answer"), observe("apply_review"):
        yield events


def start_existing_stores():
    for port in (25490, 29190, 26390):
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=1):
                pass
        except OSError:
            break
    else:
        return False
    command = ['docker', 'compose', '-p', 'maintidoc-p6s4-qualification', '--env-file',
               str(ROOT / '.env.s1'), '-f', str(ROOT / 'scripts/phase6/qualification.compose.yaml'),
               'start', '--wait', '--wait-timeout', '60']
    try:
        subprocess.run(command, cwd=ROOT, capture_output=True, check=True, timeout=70)
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError('QUALIFICATION_STORES_UNAVAILABLE') from None
    return True


@contextmanager
def qualification_ports():
    """Test process grants only isolated loopback ports; keep stock input checks."""
    from maintidoc.security import outbound
    from psycopg.conninfo import conninfo_to_dict, make_conninfo

    original_postgres = outbound.postgres

    def postgres(dsn):
        values = conninfo_to_dict(dsn)
        if values.get("port") == "25490":
            # Apply all original DSN and network-profile guards to this alias.
            original_postgres(make_conninfo(dsn, port="15490"))
            outbound.destination(values["host"], 25490)
        else:
            original_postgres(dsn)

    with patch.object(outbound, "PORTS", outbound.PORTS | {25490, 29190, 26390}), \
            patch.object(outbound, "postgres", postgres):
        yield


def processing(manifest, indexed, identity, directory):
    from maintidoc.ingestion import Config, IngestionService, Principal
    from maintidoc.ingestion.storage import Objects, Postgres
    from maintidoc.indexing.service import IndexService
    from maintidoc.indexing.vectors import VectorStore

    env = dict(line.split("=", 1) for line in (ROOT / ".env.s1").read_text(encoding="utf-8").splitlines()
               if line and "=" in line and not line.startswith("#"))
    runtime = read(ROOT / "data/phase1/s1/environment.json")
    runtime["worker_pythonpath"] += os.pathsep + os.pathsep.join(map(str, sys.path[:2] + [Path(__file__).parent]))
    cfg = Config(max_bytes=50_000_000, max_pages=500, timeout_seconds=600, **runtime)
    db = Postgres(f"host=127.0.0.1 port=25490 dbname=maintidoc user=maintidoc password={env['POSTGRES_PASSWORD']}")
    objects = Objects("127.0.0.1:29190", env["MINIO_ROOT_USER"], env["MINIO_ROOT_PASSWORD"],
                      bucket=indexed["bucket"])
    vectors = VectorStore("http://127.0.0.1:26390")
    family = "qualification_documentary_corpus"
    documents = []
    jobs = {}
    for row in indexed["documents"]:
        entry = manifest["documents"][row["key"]]
        digest = entry["sha256"]
        path = directory / "sources" / digest / "source.pdf"
        if sha(path.read_bytes()) != digest or row["sha256"] != digest or row["pages"] != entry["pages"]:
            raise ValueError("SOURCE_INTEGRITY_MISMATCH")
        documents.append(dict(sha256=digest, pages=entry["pages"], path=str(path),
                              original_filename=entry["file"], document_id=f"qualification-{digest}",
                              version=manifest["corpus_revision"]))
        jobs[digest] = dict(status="INDEXED", index_id=row["index_id"], generation_id=row["generation_id"])
    if len(jobs) != len(manifest["documents"]):
        raise ValueError("QUALIFICATION_INDEX_INCOMPLETE")

    def service(_document):
        ingestion = IngestionService(db, objects, {identity.subject: Principal(identity.groups, False)},
                                     set(identity.groups), {family}, cfg)
        return IndexService(ingestion, vectors)

    def current(document):
        if sha(Path(document["path"]).read_bytes()) != document["sha256"]:
            raise ValueError("SOURCE_INTEGRITY_MISMATCH")
        return document

    # All three transports and the identity are fixed in this trusted factory.
    # The adapter still reads live authority, vectors and bytes at every gate.
    stamp = (db, objects, vectors, cfg, identity.subject, identity.groups)
    return SimpleNamespace(documents=lambda: documents, state=lambda d: jobs[d["sha256"]],
                           service=service, current_document=current, service_binding_stamp=lambda: stamp)


def run(args, out, started):
    import assistant_service as base
    require_documentary_profile(base, args.inference)
    from cryptography.fernet import Fernet
    from maintidoc.assistant.corpus import open_sources
    from maintidoc.assistant.grounding import normalized
    from maintidoc.assistant.live_workflow import freeze_runtime_identity
    from maintidoc.observability import capture_request_diagnostics, describe_failure
    from maintidoc.security.documents import Documentary, Photos, ScopedApp
    from maintidoc.security.governance import Governance, Policy
    from run_s4_pilot import runtime_metrics, sample_resources
    from s4_recovery_evidence import exclusive_timing

    directory = args.directory.resolve()
    mpath = directory / "manifest-validated.json"
    frozen = mpath.read_bytes()
    manifest_hash = sha(frozen)
    if manifest_hash != (directory / "manifest-validated.sha256").read_text().strip():
        raise ValueError("FROZEN_MANIFEST_CHANGED")
    manifest = json.loads(frozen)
    diagnostic_ids = set(args.diagnostic_cases or ())
    selected_ids = set(args.cases or ()) | diagnostic_ids
    if selected_ids and not selected_ids <= {case['id'] for case in manifest['cases']}:
        raise ValueError('UNKNOWN_CASE_SELECTION')
    if diagnostic_ids and manifest_hash not in DIAGNOSTIC_MANIFESTS:
        raise ValueError("DIAGNOSTIC_REQUIRES_FROZEN_SYNTHETIC_CASES")
    indexed = read(directory / "corpus-index.json")
    index_hash = sha((directory / "corpus-index.json").read_bytes())
    if indexed["manifest_sha256"] != manifest["parent_sha256"]:
        raise ValueError("INDEX_MANIFEST_MISMATCH")
    identity = SimpleNamespace(subject="qualification-reader", groups=frozenset({indexed["authorization_group"]}))
    adapter = processing(manifest, indexed, identity, directory)
    key = Fernet.generate_key().decode()
    private = out / "private"
    policy = Policy(requests=200, gpu=300, models=2000)
    governance = Governance(private, key, policy=policy)
    photos = Photos(private, key)
    runtime_identity = freeze_runtime_identity(base)
    documentary = Documentary(base, private, photos, governance, runtime_identity=runtime_identity)
    app = ScopedApp(base, identity, lambda: None, private, photos, governance,
                    processing=adapter, runtime_identity=runtime_identity)
    app.state = adapter.state

    stores_started = start_existing_stores()
    sources, coverage = open_sources(app)
    expected_binding = {(d["sha256"], d["index_id"], d["generation_id"]) for d in indexed["documents"]}
    admitted = {(s["document"]["sha256"], s["job"]["index_id"], s["job"]["generation_id"]) for s in sources}
    if expected_binding != admitted:
        raise ValueError("QUALIFICATION_CORPUS_MISMATCH")
    base.ensure_ollama()
    reset_seconds = None
    if args.reset_runtime:
        reset_started = perf_counter()
        base.reset_runtime(sources[0]["index"])
        reset_seconds = perf_counter() - reset_started
    resident = base.api(base.OLLAMA, "/api/ps", timeout=5).get("models", [])
    tags = base.api(base.OLLAMA, "/api/tags", timeout=10).get("models", [])
    vlm = [{key: model.get(key) for key in ("name", "digest", "details")}
           for model in tags if model.get("name") == base.MODEL]
    from maintidoc.config import get_cpu_settings, get_rerank_batch_size
    cpu = get_cpu_settings()
    cpu_client = base.CPU_MANAGER._client
    cpu_cold = cpu_client is None or cpu_client.process.poll() is not None
    startup = {"cpu_scheduling": {"threads": cpu.threads, "interop_threads": cpu.interop_threads,
                                  "rerank_batch_size": get_rerank_batch_size()},
               "preflight_seconds": perf_counter() - started, "binding": sorted(admitted), "coverage": coverage,
               "existing_stores_started": stores_started, "diagnostic_cases": sorted(diagnostic_ids),
               "selected_cases": sorted(selected_ids),
               "ollama_resident_at_start": [m["name"] for m in resident],
               "cpu_process_initially_cold": cpu_cold, "flags": {**ISOLATION_FLAGS, **dict(args.inference.values)},
               "documentary_profile": args.inference.audit(),
               "runtime_identity": runtime_identity.public_summary(),
               "reset_seconds": reset_seconds,
               "subject_quota": policy.model_dump(),
               "index_manifest_sha256": index_hash,
               "vlm": vlm,
               "index_models": [s["row"]["manifest"]["models"] for s in sources],
               "boundary": "governed application workflow, direct Python with no HTTP or browser"}
    write(out / "startup.json", startup)
    if args.startup_preload:
        from contextlib import ExitStack
        import manual_processing
        from s4_resource_samples import memory

        # Bind the existing local UI preload routine exclusively to this
        # process's isolated, read-only corpus. Use the same model calls.
        preload_started = perf_counter()
        startup["preload_host_before"] = memory()
        with sample_resources(True) as samples, capture_request_diagnostics() as capture, \
                base.capture_worker_diagnostic() as diagnostic, ExitStack() as isolated:
            for module, replacements in ((manual_processing, {"documents": adapter.documents}),
                    (base, {"SUBJECT": identity.subject, "state": adapter.state,
                            "current_document": adapter.current_document, "service": adapter.service,
                            "ready_service": adapter.service})):
                for setting, value in replacements.items():
                    isolated.enter_context(patch.object(module, setting, value))
            if args.reranker_first:
                # Controlled startup experiment, with normal request ranking restored on exit.
                isolated.enter_context(patch.object(base, "QWEN_FIRST", False))
                isolated.enter_context(patch.object(base, "CANDIDATE_GENERIC_RANKING", False, create=True))
            startup["preload_mode"] = ("bge-clip-reranker-qwen" if args.full_cpu_preload
                                       else "bge-reranker-qwen" if args.reranker_first else "stock")
            try:
                # Startup must use the same private helper profile as governed requests.
                # This synthetic warmup is not a user request and must not consume its quota.
                from maintidoc.security.artifacts import PRIVATE, private_execution
                from maintidoc.security.web import measured_admission_enabled
                with private_execution():
                    startup["preload_private_execution"] = PRIVATE.get()
                    startup["preload_residency"] = base.prewarm_local(
                        verify_corpus=True, full_cpu=args.full_cpu_preload,
                        memory_plan=args.full_cpu_preload and measured_admission_enabled())
            except Exception as exc:
                startup["preload_failure"] = describe_failure(exc)
                startup["preload_error"] = getattr(exc, "code", None)
            startup["preload_wall_seconds"] = perf_counter() - preload_started
        startup["preload_trace"] = capture.snapshot()
        startup["preload_worker_diagnostics"] = diagnostic
        startup["preload_host_after"] = memory()
        startup["preload_resource_samples"] = samples
        if "preload_failure" not in startup:
            startup["ready_seconds_including_preflight_and_preload"] = perf_counter() - started
        write(out / "startup.json", startup)
        if "preload_failure" in startup:
            raise RuntimeError("STARTUP_PRELOAD_FAILED")

    cases = manifest["cases"] if not args.smoke else [
        dict(id="control", question="What kind of subject does the authorized corpus cover?",
             category="harness-control", expected_answer=None, decision=None, evidence=[])]
    if selected_ids:
        cases = [case for case in cases if case["id"] in selected_ids]
    requests = [(case, "") for case in cases]
    uploaded = None
    if args.photo_control:
        photo_spec = read(args.photo_control)
        photo_path = (ROOT / photo_spec["photo_path"]).resolve()
        photo_path.relative_to(ROOT / "data/benchmarks/maintenance/photos")
        raw = photo_path.read_bytes()
        if sha(raw) != photo_spec["photo_sha256"]:
            raise ValueError("QUALIFICATION_PHOTO_CHANGED")
        uploaded = photos.put(identity.subject, raw)
        answer_case = photo_spec["case"]
        no_photo_case = {**answer_case, **photo_spec["without_photo"]}
        requests = [(no_photo_case, "text_only"), (answer_case, "uploaded_photo")]
        startup["photo_control_sha256"] = sha(args.photo_control.read_bytes())
        startup["input_photo_sha256"] = photo_spec["photo_sha256"]
        startup["stored_photo_sha256"] = uploaded['sha256']
        write(out / "startup.json", startup)
    if args.paired_visual:
        visual = [case for case in cases if any(e["kind"] == "visual" for e in case["evidence"])]
        # Both orders are used so preloading does not always favor the same arm.
        requests = [(case, mode) for number, case in enumerate(visual)
                    for mode in (("text_only", "normal") if number % 2 == 0 else ("normal", "text_only"))]
    if args.repeat_alternating:
        simple = next(case for case in cases if case["category"] == "factual" and case["decision"] == "answer")
        visual = next(case for case in cases if any(e["kind"] == "visual" for e in case["evidence"]))
        requests = [(case, f"repeat_{repeat}") for repeat in range(1, args.repeat_alternating + 1)
                    for case in (simple, visual)]
    if not requests:
        raise ValueError("EMPTY_QUALIFICATION_REQUESTS")
    print(f"Verified {len(admitted)} corpus bindings; executing {len(requests)} requests", flush=True)
    rows = []
    try:
        for case, mode in requests:
            question = case["question"]
            truth = sorted({(manifest["documents"][e["document"]]["sha256"], e["page"]) for e in case["evidence"]})
            photo_id = uploaded['id'] if mode == "uploaded_photo" else None
            request_id = f"{case['id']}-{mode}" if mode else case["id"]
            row = {"id": request_id, "case_id": case["id"], "arm": mode or "normal",
                   "category": case["category"], "question": question,
                   "expected_answer": case["expected_answer"], "expected_decision": case["decision"],
                   "expected_evidence": truth}
            with sample_resources(True) as samples:
                with base.capture_worker_diagnostic() as diagnostics, capture_request_diagnostics(all_passages=True) as capture, \
                        diagnostic_calls(base, bool(diagnostic_ids)) as events:
                    t0 = perf_counter()
                    try:
                        result, settings = documentary.execute(app, question, photo_id,
                                                               text_only=mode == "text_only")
                        row['input'] = settings
                        row["wall_seconds"] = perf_counter() - t0
                        observed = {(s["source_sha256"], s["index_id"], s["generation_id"])
                                    for s in result["corpus_sources"]}
                        if expected_binding != observed:
                            raise ValueError("QUALIFICATION_CORPUS_MISMATCH")
                        evidence = [{k: e[k] for k in ("evidence_id", "source_sha256", "page", "kind", "text", "element_id")
                                     if k in e} for e in result["evidence"]]
                        by_id = {e["evidence_id"]: e for e in evidence}
                        answer = result["answer"]
                        citations = []
                        for claim in answer["claims"]:
                            item = by_id[claim["source_id"]]
                            quote = normalized(claim["quote"])
                            citations.append(dict(source_id=claim["source_id"], statement=claim["statement"],
                                                  quote=claim["quote"], source_sha256=item["source_sha256"],
                                                  page=item["page"], element_id=item.get("element_id"), kind=item["kind"],
                                                  exact_quote=(bool(quote and quote in normalized(item["text"])) if item['kind']=='text' else None)))
                        execution = result["execution"]
                        row.update(status="COMPLETE", answer=answer, evidence=evidence, citations=citations,
                                   binding=sorted(observed), model_calls=execution["budget"]["model"],
                                   mcp_calls=execution["budget"]["mcp"], performance=runtime_metrics(execution),
                                   reranker_fallback=(execution.get("retrieval") or {}).get("candidate_rerank_fallback"),
                                   reported_coverage=(execution.get("review") or {}).get("critique",{}).get("answer_coverage"),
                                   semantic_review="PENDING")
                        if 'calculation' in answer:
                            from maintidoc.assistant.calculations import presentation
                            row['calculation'] = presentation(answer,normalize=normalized)
                    except Exception as exc:
                        row.update(status="FAILED", error=getattr(exc, "code", None), failure=describe_failure(exc))
                    row.setdefault("wall_seconds", perf_counter() - t0)
                row["worker_diagnostics"] = diagnostics
                row["trace"] = capture.snapshot()
                row["timing"] = exclusive_timing(row["trace"])
            row["resource_samples"] = samples
            if diagnostic_ids:
                row["test_only_model_diagnostics"] = events
            write(out / f"{request_id}.json", row)
            rows.append(row)
            if len(rows) % 5 == 0:
                import gc
                gc.collect()
            print(case["id"], row["status"], round(row["wall_seconds"], 3),
                  row.get("error") or row.get("answer", {}).get("decision") or row.get("failure"), flush=True)
    finally:
        base.release_worker()
    write(out / "benchmark.json", {"start": startup, "code": args.label, "manifest_sha256": manifest_hash,
                                   "rows": rows, "elapsed_seconds": perf_counter() - started})
    print(out / "benchmark.json", flush=True)


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", choices=("baseline", "candidate", "holdout", "cross-document", "multimodal",
                                          "residency", "photo-control"))
    parser.add_argument("--directory", type=Path, default=BASE)
    parser.add_argument("--output", type=Path, help="Use this new run directory instead of a generated one")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--startup-preload", action="store_true")
    parser.add_argument("--reranker-first", action="store_true")
    parser.add_argument("--full-cpu-preload", action="store_true",
                        help="Candidate cold startup: exercise BGE, CLIP-text and reranker before Qwen")
    evaluation = parser.add_mutually_exclusive_group()
    evaluation.add_argument("--paired-visual", action="store_true")
    evaluation.add_argument("--repeat-alternating", type=int, choices=(2, 3, 4, 5))
    evaluation.add_argument("--photo-control", type=Path)
    evaluation.add_argument("--cases", nargs="+", metavar="CASE",
                            help="Run selected frozen cases without model content diagnostics")
    evaluation.add_argument("--diagnostic-cases", nargs="+", metavar="CASE",
                            help="Capture bounded model content for the frozen synthetic development corpus")
    parser.add_argument("--reset-runtime", action="store_true",
                        help="Deliberately unload the local Qwen runtime in an exclusive cold-start experiment")
    parser.add_argument("--documentary-profile", choices=("interactive", "generic-comparison", "legacy"),
                        help="Use the Web inference defaults or explicitly select a comparison profile.")
    parser.add_argument("--profile-only", action="store_true",
                        help="Print the effective inference profile without starting services.")
    args = parser.parse_args()
    if args.diagnostic_cases and (args.label != "holdout" or args.smoke):
        parser.error("Content diagnostics require synthetic holdout development cases")
    if args.cases and args.smoke:
        parser.error("Selected cases require a frozen manifest")
    if args.full_cpu_preload and not args.startup_preload:
        parser.error("Full CPU preload requires --startup-preload")
    if args.reranker_first and not (args.startup_preload and args.reset_runtime):
        parser.error("Reranker-first requires cold startup preloading")
    if (args.paired_visual or args.repeat_alternating or args.photo_control) and args.smoke:
        parser.error("Paired and repeated modes require frozen cases")
    overrides = dict(os.environ)
    if args.documentary_profile:
        overrides[PROFILE] = args.documentary_profile
    if args.startup_preload:
        overrides["MAINTIDOC_STARTUP_PREWARM"] = "1"
    elif overrides.get("MAINTIDOC_STARTUP_PREWARM") == "1":
        parser.error("Use --startup-preload to run prewarm in the direct runner")
    args.inference = resolve_documentary_profile(overrides, default="interactive")
    if args.profile_only:
        print(json.dumps(args.inference.audit(), sort_keys=True))
        return
    args.inference.apply()
    os.environ.update(ISOLATION_FLAGS)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = (args.output or args.directory / f"{args.label}-{'control-' if args.smoke else ''}{stamp}").resolve()
    out.mkdir(parents=True)
    tracked = subprocess.check_output(["git", "diff", "HEAD", "--", "src", "scripts/phase1", "prompts"],
                                      cwd=ROOT)
    (out / "application.diff").write_bytes(tracked)
    inputs = [Path(__file__).resolve(), *(ROOT / "src/maintidoc").rglob("*.py"),
              *(ROOT / "scripts/phase1").glob("*.py"), *(ROOT / "prompts").rglob("*"),
              ROOT / "pyproject.toml"]
    write(out / "revision.json", {"head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                                                  text=True).strip(),
                                  "application_diff_sha256": sha(tracked),
                                  "inputs_sha256": {p.relative_to(ROOT).as_posix(): sha(p.read_bytes())
                                                    for p in sorted(inputs) if p.is_file()}})
    with qualification_ports():
        run(args, out, started)


if __name__ == "__main__":
    main()
