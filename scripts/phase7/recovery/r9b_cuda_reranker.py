"""R9-B: CUDA fp16 reranker beside resident Qwen in the real documentary pipeline (experiment only).

Arms (run as separate processes, one experiment-owned Ollama server each):
  cpu     production path: CPU worker encodes the query and reranks in fp32.
  cuda16  same pipeline, but every rerank call is routed to an experiment-owned, CUDA-resident
          fp16 reranker (r9b_rerank_server.py). Query encoding stays on the production CPU worker.

Unchanged: retrieval code, candidate selection, context packing, prompts, generation, verification,
budgets (the rerank call is still charged as one model call), security policy, model weights and
production configuration. Each turn records retrieval/rerank/generation/review time, the evidence
packet digest (compared with the frozen R9 CPU packets), Qwen GPU residency and memory samples.
An optional photo transition (text -> photo -> text) exercises the production CUDA photo path
(Qwen hand-off, CLIP image query) while the fp16 reranker stays resident.

    $env:PYTHONPATH = "src;scripts/phase1"
    .venv/Scripts/python.exe scripts/phase7/recovery/r9b_cuda_reranker.py --arm cpu --rounds 2 --photo
    .venv/Scripts/python.exe scripts/phase7/recovery/r9b_cuda_reranker.py --arm cuda16 --rounds 2 --photo
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from time import perf_counter, time
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent))
from r9_compare import (CALLS, OUT as R9_OUT, PACKETS, PHASE, STORES, bind, canon_sha, load_app, save,  # noqa: E402
                        start_ollama, stop_ollama, unload_all)

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/phase7/s2/recovery/r9b-cuda-reranker"
PY312 = Path(os.environ.get("APPDATA", "")) / "uv/python/cpython-3.12.15-windows-x86_64-none/python.exe"
PHOTO_CONTROL = ROOT / "data/phase6/s4/qualification-50-v1/upload-control-v1.json"


class Sampler:
    def __init__(self):
        import psutil
        self.ps = psutil
        self.samples, self._stop = [], threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _gpu(self):
        try:
            return int(subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                               text=True, timeout=5).split()[0])
        except Exception:
            return None

    def _run(self):
        while not self._stop.is_set():
            ollama = workers = rerank = 0
            for p in self.ps.process_iter(["name"]):
                name = (p.info.get("name") or "").lower()
                try:
                    if name.startswith(("ollama", "llama")):
                        ollama += p.memory_info().private
                    elif name.startswith("python"):
                        cmd = " ".join(p.cmdline())
                        if "r9b_rerank_server" in cmd:
                            rerank += p.memory_info().private
                        elif "maintidoc.assistant.cpu_worker" in cmd or "maintidoc.assistant.worker" in cmd:
                            workers += p.memory_info().private
                except Exception:
                    pass
            self.samples.append(dict(t=round(time(), 2), gpu_mib=self._gpu(), ollama_mib=round(ollama / 2**20),
                                     workers_mib=round(workers / 2**20), rerank_server_mib=round(rerank / 2**20),
                                     sys_available_mib=round(self.ps.virtual_memory().available / 2**20)))
            self._stop.wait(0.5)

    def __enter__(self):
        self._t.start(); return self

    def __exit__(self, *exc):
        self._stop.set(); self._t.join(timeout=5)

    def summary(self):
        col = lambda k: [s[k] for s in self.samples if s[k] is not None]
        return dict(samples=len(self.samples), gpu_max_mib=max(col("gpu_mib"), default=None),
                    ollama_private_max_mib=max(col("ollama_mib"), default=None),
                    workers_private_max_mib=max(col("workers_mib"), default=None),
                    rerank_server_private_max_mib=max(col("rerank_server_mib"), default=None),
                    sys_available_min_mib=min(col("sys_available_mib"), default=None))


class RerankServer:
    def __init__(self, log: Path):
        env = dict(os.environ, PYTHONPATH=f"{ROOT / 'src'};C:/models/runtimes/maintidoc-ml-py312/site-packages",
                   HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONIOENCODING="utf-8",
                   CUDA_MODULE_LOADING="LAZY")
        log.parent.mkdir(parents=True, exist_ok=True)
        self.proc = subprocess.Popen([str(PY312), "-u", str(Path(__file__).parent / "r9b_rerank_server.py")], env=env,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log.open("wb"),
                                     text=True, encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.ready = json.loads(self.proc.stdout.readline())

    def score(self, question, texts):
        self.proc.stdin.write(json.dumps(dict(question=question, texts=texts), ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def close(self):
        try:
            self.proc.stdin.write('{"op": "stop"}\n'); self.proc.stdin.flush(); self.proc.wait(timeout=20)
        except Exception:
            self.proc.kill()


def qwen_residency(app_mod):
    models = [m for m in app_mod.api(app_mod.OLLAMA, "/api/ps", timeout=10)["models"] if m["name"] == app_mod.MODEL]
    if not models:
        return dict(resident=False)
    m = models[0]
    return dict(resident=True, size_mib=round(m["size"] / 2**20), size_vram_mib=round(m["size_vram"] / 2**20),
                fully_on_gpu=m["size_vram"] >= m["size"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["cpu", "cuda16"], required=True)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--photo", action="store_true")
    args = ap.parse_args()

    from filelock import FileLock
    from r5_compare import active, live_snapshot, stored_reports, verify_stores
    from r7_evaluate import EVAL_CASES
    from r9_score import classify
    from maintidoc.assistant import corpus
    from maintidoc.assistant.budget import Budget, charge, scope
    from maintidoc.assistant.context_packing import document_titles_context
    from maintidoc.assistant.grounding import decision_category, physical_control_request
    from maintidoc.assistant.request_router import documentary_settings
    from maintidoc.ingestion.model import IngestionError
    from maintidoc.security.artifacts import private_execution

    OUT.mkdir(parents=True, exist_ok=True)
    stamp = str(int(time()))
    ollama = start_ollama("11435", STORES["qwen"], None, R9_OUT / f"logs/ollama-r9b-{args.arm}-{stamp}.log")
    server = None
    report = dict(arm=args.arm, rounds=args.rounds, started_utc=stamp, turns=[])
    try:
        app_mod = load_app()
        bind(app_mod, "qwen")
        app_mod.ensure_ollama()
        frozen = {p["case"]: p for p in json.loads(PACKETS.read_text(encoding="utf-8"))["packets"]}
        verify_stores()
        before = live_snapshot()

        worker_calls = []
        production_worker = app_mod.worker
        if args.arm == "cuda16":
            server = RerankServer(OUT / f"rerank-server-{stamp}.log")
            report["rerank_server_ready"] = server.ready

        def routed_worker(index, folder, phase, **values):
            started = perf_counter()
            if phase == "rerank" and server is not None:
                charge("model", "cuda_rerank", 1)  # same budget accounting as the production worker call
                reply = server.score(values["question"], list(values["texts"]))
                if not reply.get("finite"):
                    raise IngestionError("ENCODING_FAILED")
                result = dict(scores=reply["scores"], execution=dict(placement="cuda_fp16_experiment", device="cuda",
                                                                     inference_seconds=reply["seconds"],
                                                                     peak_allocated_mib=reply["peak_allocated_mib"]))
            else:
                result = production_worker(index, folder, phase, **values)
            worker_calls.append(dict(case=PHASE["case"], phase=phase, placement=values.get("worker_placement"),
                                     routed="cuda_fp16" if phase == "rerank" and server is not None else "production",
                                     pairs=len(values.get("texts") or []), wall_s=round(perf_counter() - started, 4)))
            return result

        app_mod.worker = routed_worker

        pinned = json.loads((ROOT / "data/phase7/s2/recovery/r5-verification/indexes.json").read_bytes())
        documents = {doc["sha256"][:8]: doc for doc in active.documents()}
        sources = {}
        for (arm, key), (index, iid, status, rep) in stored_reports("verification").items():
            if arm != "B":
                continue
            row, principal = index._active(active.SUBJECT, iid)
            sha = pinned[f"B-{key}"]["source_sha256"]
            document = documents.get(key, {"sha256": sha, "path": str(ROOT / "data/phase7/s2/recovery/r5-verification/fixtures" / f"{key}.pdf")})
            first = index.ingestion.profile_elements(active.SUBJECT, rep["generation_id"], policy_revision=row["policy_revision"])
            sources[key] = dict(index=index, row=row, principal=principal, document=document,
                                job=dict(index_id=iid, generation_id=rep["generation_id"], status="INDEXED"),
                                profile=corpus.profile(document, first))

        photo_info = json.loads(PHOTO_CONTROL.read_text(encoding="utf-8"))
        photo_bytes = (ROOT / photo_info["photo_path"]).read_bytes()
        scratch = OUT / f"scratch-{args.arm}"
        scratch.mkdir(parents=True, exist_ok=True)

        def turn(label, cid, target_key, question, photo=False):
            PHASE.update(name=f"r9b-{args.arm}", case=label)
            is_indep = target_key in {"hx", "scan"}
            selected = {k: v for k, v in sources.items() if (k in {"hx", "scan"}) == is_indep}
            by_sha = {s["document"]["sha256"]: s for s in selected.values()}
            app = SimpleNamespace(
                SUBJECT=active.SUBJECT, CANDIDATE_GENERIC_RANKING=True,
                documents=lambda: [s["document"] for s in by_sha.values()],
                state=lambda doc: by_sha[doc["sha256"]]["job"], service=lambda doc: by_sha[doc["sha256"]]["index"],
                api=app_mod.api, gpu_session=app_mod.gpu_session, worker=app_mod.worker,
                release_cuda_worker=app_mod.release_cuda_worker, cuda_handoff=app_mod.cuda_handoff,
                registered_images=lambda: [dict(sha256=photo_info["photo_sha256"])],
                read_registered_image=lambda entry: photo_bytes,
            )
            ordered = list(selected.values())
            result = dict(source_sha256=corpus.CORPUS_SHA, corpus_sources=corpus.manifest(ordered),
                          request=dict(documentary_only=True), evidence=[])
            photo_sha = photo_info["photo_sha256"] if photo else None
            settings = documentary_settings(question, photo=photo_sha, generic_documentary=True)
            entry = dict(label=label, case=cid, photo=photo)
            n_calls, n_worker = len(CALLS), len(worker_calls)
            started = perf_counter()
            try:
                with private_execution(), app_mod.runtime_request(), scope(Budget()) as budget:
                    t = perf_counter()
                    prepared, attachments = corpus.prepare(app, ordered, result, question, settings["visual"], photo_sha,
                                                           settings["pages"], settings["images"], settings["context"],
                                                           scratch, lambda _: None)
                    entry["retrieval_s"] = round(perf_counter() - t, 3)
                    ev = prepared["evidence"]
                    titles = {sha: s["profile"]["title"] for sha, s in by_sha.items()}
                    if not photo and cid in frozen:
                        sha = canon_sha(dict(question=question, evidence=ev, attachments=[str(a) for a in attachments],
                                             titles=titles, context=settings["context"]))
                        ident = lambda pack: [(e["source_sha256"], e["page"], e["element_id"], e["text_sha256"]) for e in pack]
                        ref = frozen[cid]["evidence"]
                        entry["packet_digest_equal_frozen_cpu"] = sha == frozen[cid]["packet_sha256"]
                        # Same passages, same order, same text: the generator sees identical evidence apart from
                        # the recorded reranker_score field (fp16 vs fp32 numerics).
                        entry["packet_equal_frozen_cpu"] = ident(ev) == ident(ref)
                        diffs = [abs((a.get("reranker_score") or 0) - (b.get("reranker_score") or 0)) for a, b in zip(ev, ref)]
                        entry["evidence_score_maxdiff"] = round(max(diffs), 6) if diffs and ident(ev) == ident(ref) else None
                        entry["evidence_ids"] = [(e["source_sha256"][:8], e["page"], e["element_id"]) for e in ev]
                    with FileLock(app_mod.GPU_LOCK, timeout=120), document_titles_context(titles):
                        corpus.authorize(app, result)
                        t = perf_counter()
                        cand, gmeta = app_mod.generate(question, ev, attachments, settings["context"], photo,
                                                       candidate_only=True, generic_documentary=True)
                        entry["generation_s"] = round(perf_counter() - t, 3)
                        t = perf_counter()
                        try:
                            checked, rmeta = app_mod.review_value(question, cand, ev, attachments, settings["context"], photo,
                                                                  generic_documentary=True, check_completeness=True)
                            entry.update(decision=checked["decision"], category=decision_category(checked, rmeta.get("critique")),
                                         final=checked)
                        except IngestionError as err:
                            entry.update(decision="refused", category="refused_unverified", refusal=err.code, final=None)
                        entry["review_s"] = round(perf_counter() - t, 3)
                        entry["model_budget_used"] = budget.model
            except IngestionError as err:
                entry.update(decision="error", error=err.code, final=None)
            except Exception as err:
                entry.update(decision="error", error=type(err).__name__, error_detail=str(err)[:300], final=None)
            entry["wall_s"] = round(perf_counter() - started, 3)
            entry["worker_calls"] = worker_calls[n_worker:]
            entry["rerank_s"] = round(sum(c["wall_s"] for c in entry["worker_calls"] if c["phase"] == "rerank"), 4)
            entry["query_encode_s"] = round(sum(c["wall_s"] for c in entry["worker_calls"] if c["phase"] == "query"), 4)
            calls = CALLS[n_calls:]
            entry["ollama_load_s_max"] = round(max((c.get("load_duration", 0) for c in calls), default=0) / 1e9, 3)
            entry["ollama_calls"] = len(calls)
            entry["qwen"] = qwen_residency(app_mod)
            # The R9 rubric is packet-aware: it is valid only when the evidence equals the frozen packet.
            if cid in frozen and not photo:
                entry["score"] = (classify(cid, entry.get("decision"), entry.get("final"))
                                  if entry.get("packet_equal_frozen_cpu") else dict(outcome="packet_changed"))
            if photo:
                text = " ".join(c.get("statement", "") for c in (entry.get("final") or {}).get("claims", []))
                entry["photo_expected_7600"] = "7600" in text
            report["turns"].append(entry)
            save(OUT / f"{args.arm}.json", report)
            print(args.arm, label, entry.get("error") or entry.get("decision"), (entry.get("score") or {}).get("outcome"),
                  f"ret={entry.get('retrieval_s')} rr={entry['rerank_s']} gen={entry.get('generation_s')} rev={entry.get('review_s')}",
                  f"wall={entry['wall_s']}", f"packet_eq={entry.get('packet_equal_frozen_cpu')}",
                  f"qwen_gpu={entry['qwen'].get('fully_on_gpu')}", flush=True)

        with Sampler() as sampler:
            for r in range(args.rounds):
                for cid, group, target_key, question, expected in EVAL_CASES:
                    if physical_control_request(question):
                        continue
                    turn(f"r{r + 1}:{cid}", cid, target_key, question)
            if args.photo:
                case = photo_info["case"]
                turn("photo:before", "O3_voltage", "33a6a299", next(q for c, _, _, q, _ in EVAL_CASES if c == "O3_voltage"))
                turn("photo:image", case["id"], "eddfe61d", case["question"], photo=True)
                turn("photo:after", "Q13_en", "eddfe61d", next(q for c, _, _, q, _ in EVAL_CASES if c == "Q13_en"))
        report["memory"] = sampler.summary()
        report["memory_samples"] = sampler.samples
        unload_all(app_mod)
        app_mod.release_worker()
        try:
            app_mod.release_cuda_worker()
        except Exception:
            pass
        after = live_snapshot()
        report["active_pointers_equal"] = before == after
        save(OUT / f"{args.arm}.json", report)
    finally:
        if server is not None:
            server.close()
        stop_ollama(ollama)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
