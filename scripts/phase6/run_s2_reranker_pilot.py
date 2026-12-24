"""Compare the archived P6-S2 BM25 rankings with the local reranker on the same pages."""

import argparse
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
from datetime import datetime, timezone
from hashlib import file_digest, sha256
import json
import math
import os
from pathlib import Path
import subprocess
from threading import Event, Thread
from time import monotonic

from maintidoc.observability import worker_environment
from maintidoc.retrieval_evaluation import compare, evaluate
from run_s2_lexical_pilot import ROOT, load_pages, require


OUTPUT_DIR = ROOT / "data/phase6/s2"
BASELINE = OUTPUT_DIR / "lexical-pilot-20261203.json"
BASELINE_SHA256 = "690536285e00cd74d10e454e089fa2bf2c2844ca653534cc3259e0e06c4c5f57"
RUNTIME = ROOT / "data/presentation/corpus_runs/b59f46ad206b43bc8aee7d55be13776a/worker-runtime.json"
MODEL_ROOT = MODEL_ROOT
MODEL_REVISION = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
MODEL_PATH = MODEL_ROOT / "huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots" / MODEL_REVISION
MODEL_SHA256 = "d9e3e081faff1eefb84019509b2f5558fd74c1a05a2c7db22f74174fcedb5286"


def read_baseline():
    raw = BASELINE.read_bytes()
    require(sha256(raw).hexdigest() == BASELINE_SHA256, "Archived BM25 report checksum changed")
    return json.loads(raw)


def weights_digest(model_path):
    weights = model_path / "model.safetensors"
    require(weights.resolve(strict=True).is_relative_to(MODEL_ROOT.resolve(strict=True)),
            f"Model weights must resolve under {MODEL_ROOT}")
    with weights.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def verify_weights():
    require(weights_digest(MODEL_PATH) == MODEL_SHA256, "Unexpected reranker weight checksum")


def score_requests(runtime, requests):
    candidate_count = sum(len(request["texts"]) for request in requests)
    return run_cuda_worker(runtime, requests, ["-m", "maintidoc.assistant.worker", "--serve"],
                           f"CUDA reranking for {len(requests)} questions and {candidate_count} candidates")


def run_cuda_worker(runtime, requests, command, activity, *, sprint="P6-S2"):
    python = Path(runtime["python"])
    require(python.is_file(), f"Worker Python is missing at {python}")
    env = worker_environment(dict(os.environ, PYTHONPATH=os.pathsep.join([
        str(ROOT / "src"), *runtime["library_paths"],
    ])))
    print(f"[{sprint}] Running {activity} (10-minute worker limit).", flush=True)
    finished = Event()
    start = monotonic()

    def show_progress():
        while not finished.wait(15):
            print(f"[{sprint}] Waiting for the CUDA worker ({monotonic() - start:.0f} s).", flush=True)

    progress = Thread(target=show_progress, daemon=True)
    progress.start()
    try:
        completed = subprocess.run(
            [str(python), "-B", "-X", "utf8", "-u", *command],
            cwd=ROOT, env=env, input="".join(json.dumps(request) + "\n" for request in requests),
            capture_output=True, encoding="utf-8", timeout=600,
        )
    finally:
        finished.set()
        progress.join()
    require(completed.returncode == 0, f"{activity} worker exited with code {completed.returncode}")
    return [json.loads(line) for line in completed.stdout.splitlines()]


def rerank_rankings(runtime, dataset, pages, initial_predictions, cutoff, score=score_requests):
    requests, pools = [], []
    for case in dataset:
        case_id = case["id"]
        pool = initial_predictions[case_id]["ranking"]
        require(0 < len(pool) <= cutoff and len(set(pool)) == len(pool),
                f"{case_id}: unexpected candidate count or duplicate")
        pools.append(pool)
        requests.append(dict(phase="rerank", paths={"reranker": str(MODEL_PATH)},
                             versions=runtime["versions"], model_stamp=MODEL_SHA256,
                             question=case["inputs"]["question"], texts=[pages[page] for page in pool]))

    responses = score(runtime, requests)
    require(len(responses) == len(dataset), "Reranker worker returned an unexpected number of responses")
    predictions = {}
    for case, pool, response in zip(dataset, pools, responses, strict=True):
        case_id = case["id"]
        require("error" not in response, f"{case_id}: worker error {response.get('error')}")
        scores = response["scores"]
        require(len(scores) == len(pool) and all(type(value) in (int, float) and math.isfinite(value)
                                                 for value in scores),
                f"{case_id}: invalid reranker scores")
        execution = response["execution"]
        require(execution["cpu_fallback"] is False and execution["device"], f"{case_id}: CUDA is required")
        scores_by_page = dict(zip(pool, scores, strict=True))
        predictions[case_id] = dict(ranking=sorted(pool, key=lambda page: -scores_by_page[page]), input_ranking=pool,
                                    scores=scores_by_page, execution=execution,
                                    latency_ms=1000 * execution["seconds"])
    return predictions


def run_pilot(runtime, score=score_requests):
    baseline = read_baseline()
    sources, pages = load_pages()
    require(sources == baseline["sources"], "PDF metadata differs from the archived BM25 pilot")
    dataset, baseline_predictions = baseline["dataset"], baseline["predictions"]
    baseline_evaluation = evaluate(dataset, baseline_predictions)
    predictions = rerank_rankings(runtime, dataset, pages, baseline_predictions, baseline["cutoff"], score)
    for prediction in predictions.values():
        prediction["bm25_ranking"] = prediction.pop("input_ranking")

    evaluation = evaluate(dataset, predictions)
    evaluation.pop("note")
    return dict(scope="development-only, fixed BM25 candidate pages", sources=sources,
                baseline={"path": BASELINE.relative_to(ROOT).as_posix(), "sha256": BASELINE_SHA256,
                          "cutoff": baseline["cutoff"], "metrics": baseline_evaluation["global_metrics"]["metrics"]},
                model={"id": "BAAI/bge-reranker-v2-m3", "revision": MODEL_REVISION,
                       "weights_sha256": MODEL_SHA256, "versions": runtime["versions"],
                       "max_length": 1024, "batch_size": 4},
                latency_scope="GPU worker scoring including model load on the first request",
                predictions=predictions, evaluation=evaluation,
                metric_deltas=compare(baseline_evaluation, evaluation))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, default=RUNTIME, help="Existing MAINTiDOC worker-runtime.json")
    args = parser.parse_args()
    try:
        print("[P6-S2] Verifying the local reranker weights under the configured model root.", flush=True)
        verify_weights()
        print("[P6-S2] Checking the three PDFs and the archived BM25 rankings.", flush=True)
        runtime = json.loads(args.runtime.read_text(encoding="utf-8"))
        result = run_pilot(runtime)
        report = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        path = OUTPUT_DIR / f"reranker-pilot-{stamp}.json"
        with path.open("x", encoding="utf-8") as output:
            output.write(report)
    except subprocess.TimeoutExpired:
        parser.exit(1, "P6-S2 run failed: CUDA worker timed out after 10 minutes.\n")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"P6-S2 run failed: {error}\n")
    print(json.dumps({"baseline": result["baseline"]["metrics"],
                      "reranked": result["evaluation"]["global_metrics"]["metrics"],
                      "deltas": result["metric_deltas"]}, indent=2))
    print(f"Report: {path}")


if __name__ == "__main__":
    main()
