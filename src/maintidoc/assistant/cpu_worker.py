"""Explicit offline FP32 CPU worker for textual input."""

from time import perf_counter

BOOT_STARTED = perf_counter()

import gc
import math
import os
import sys

from importlib.metadata import version

from maintidoc.assistant import worker
from maintidoc.assistant.cpu_scheduling import configure_worker, measure_stage
from maintidoc.config import get_cpu_settings, get_rerank_batch_size, get_rerank_device, RERANK_BATCH_SIZES

MODULE_IMPORTED = perf_counter()

PLACEMENT = "cpu_fp32"
GROUP_SIZE = 25
MAX_GROUPS = 4


def rerank_texts(payload):
    """Bound the global pool without truncating a document or changing its order."""
    if "text_groups" in payload:
        groups = payload["text_groups"]
        if ("texts" in payload or not isinstance(groups, list)
                or not 2 <= len(groups) <= MAX_GROUPS):
            raise ValueError("INVALID_REQUEST")
    else:
        groups = [payload.get("texts")]
    for group in groups:
        if (not isinstance(group, list) or not 1 <= len(group) <= GROUP_SIZE
                or any(not isinstance(t, str) or not t.strip() for t in group)):
            raise ValueError("INVALID_REQUEST")
    return [text for group in groups for text in group]


def predict_rerank_scores(model, question, texts, *, batch_size=4):
    if type(batch_size) is not int or batch_size not in RERANK_BATCH_SIZES:
        raise ValueError("INVALID_REQUEST")
    # CrossEncoder pads each batch to its longest pair. Group similar-length
    # passages and restore the input order before scores are attached to IDs.
    order = sorted(range(len(texts)), key=lambda index: len(texts[index]))
    predictions = model.predict([(question, texts[index]) for index in order], batch_size=batch_size)
    scores = [0.0] * len(texts)
    if len(predictions) != len(scores):
        raise ValueError("ENCODING_FAILED")
    for index, prediction in zip(order, predictions, strict=True):
        scores[index] = float(prediction)
    if not all(math.isfinite(score) for score in scores):
        raise ValueError("ENCODING_FAILED")
    return scores


def validate_payload(payload):

    if not isinstance(payload, dict):
        raise ValueError("INVALID_REQUEST")

    if payload.get("phase") not in {"query", "rerank"}:
        raise ValueError("INVALID_REQUEST")

    visual = payload.get("visual_query", "")
    visual_enabled = payload.get("visual_text_cpu", False)
    if (payload.get("photo") or payload.get("photo_base64")
            or not isinstance(visual, str) or len(visual) > 500
            or type(visual_enabled) is not bool or visual_enabled != bool(visual.strip())
            or (visual_enabled and payload["phase"] != "query")):
        raise ValueError("INVALID_REQUEST")

    question = payload.get("question")

    if not isinstance(question, str) or not question.strip():
        raise ValueError("INVALID_REQUEST")

    if "rerank_batch_size" in payload:
        batch = payload["rerank_batch_size"]
        if (payload["phase"] != "rerank" or type(batch) is not int
                or batch not in RERANK_BATCH_SIZES):
            raise ValueError("INVALID_REQUEST")

    if payload["phase"] == "rerank":

        rerank_texts(payload)


def check_model(model, torch, kind="bge"):
    """Encoders: CPU FP32 only. Reranker: CPU FP32, or CUDA FP16 when configured.

    Every parameter of one model must share a single placement.
    """
    network = getattr(model, "model", model)
    allowed = {("cpu", getattr(torch, "float32", "float32"))}
    if kind == "reranker" and get_rerank_device() == "cuda_fp16":
        allowed.add(("cuda", getattr(torch, "float16", "float16")))
    seen = set()

    for parameter in network.parameters():

        if parameter.device.type not in {device for device, _ in allowed}:
            raise ValueError("MODEL_UNAVAILABLE")

        if parameter.is_floating_point():
            if (parameter.device.type, parameter.dtype) not in allowed:
                raise ValueError("MODEL_UNAVAILABLE")
            seen.add((parameter.device.type, parameter.dtype))

    if len(seen) > 1:
        raise ValueError("MODEL_UNAVAILABLE")


def admitted_asset(kind, paths, measurements):
    """R1-B: measured commit admission immediately before a cache-miss load."""
    if kind not in worker.CACHE:
        planned = worker.reranker_cuda_device() if kind == 'reranker' else 'cpu'
        if kind == 'reranker':
            # GPU placement was admitted against the reranker_cuda commit cost.
            worker.PLANNED_RERANK_DEVICE = planned
        if planned != 'cuda':
            worker.require_admission(kind, 'load', 'asset_load')
    return worker.asset(kind, paths, measurements)


def evict(kind, measurements):
    gpu = kind == 'reranker' and worker.reranker_placement(worker.CACHE[kind]) == 'cuda_fp16'
    del worker.CACHE[kind]
    gc.collect()
    if gpu:
        import torch
        torch.cuda.empty_cache()
    # Measured: freed tensors return commit on gc; _heapmin is a no-op safeguard.
    worker.release_heap()


def admit_inference(kind, payload, measurements):
    """Admit one inference; under external commit pressure release OPTIONAL models first.

    R1-B run 3: other applications consumed ~1.1 GiB of commit during an idle gap and
    the query-encoder inference was refused, failing the request. Optional residents
    (CLIP text unless this request needs it, then the reranker, whose absence has a
    documented degraded ranking route) are evicted and the decision is rechecked before
    the request is refused.
    """
    operation = 'bge_encode' if kind == 'bge' else 'reranker_predict'
    try:
        worker.require_admission(kind, 'infer', operation)
        return
    except worker.WorkerFailure as failure:
        if failure.detail.get('category') != 'commit_admission':
            raise
        keep = {kind}
        if kind == 'bge' and payload.get('visual_text_cpu'):
            keep.add('clip_text')
        optional = [name for name in ('clip_text', 'reranker') if name in worker.CACHE and name not in keep]
        if not optional:
            raise
    for name in optional:
        evict(name, measurements)
        if name == 'reranker':
            measurements['reranker_evicted_for_memory'] = True
        try:
            worker.require_admission(kind, 'infer', operation)
            return
        except worker.WorkerFailure as failure:
            if failure.detail.get('category') != 'commit_admission' or name == optional[-1]:
                raise


def load_visual_encoder(paths, measurements):
    try:
        return admitted_asset('clip_text', paths, measurements)
    except worker.WorkerFailure as error:
        if not worker.asset_memory_limit(error.detail, 'clip_text') or 'reranker' not in worker.CACHE:
            raise
    # Release the optional CPU reranker only after an admission refusal or an
    # actual allocation failure. A successful retry keeps the required query
    # encoder and visual encoder.
    evict('reranker', measurements)
    measurements['reranker_evicted_for_visual_allocation'] = True
    return admitted_asset('clip_text', paths, measurements)


def run(payload, *, load_only=False, measurements=None):

    started = perf_counter()

    with worker.operation("worker_setup"):
        validate_payload(payload)

    versions_started = perf_counter()
    with worker.operation(
        "runtime_versions", "MODEL_UNAVAILABLE"
    ):
        if any(
            version(name) != value
            for name, value in payload["versions"].items()
        ):
            raise ValueError("MODEL_UNAVAILABLE")

    identity_started = perf_counter()
    with worker.operation(
        "model_identity", "MODEL_UNAVAILABLE"
    ):
        identity = worker.model_identity(payload)
    identity_finished = perf_counter()

    invalidated = (
        worker.STAMP is not None
        and worker.STAMP != identity
    )

    if worker.STAMP != identity:
        worker.CACHE.clear()
        gc.collect()
        worker.STAMP = identity

    import torch

    if get_rerank_device() == "cpu_fp32" and torch.cuda.is_available():
        raise ValueError("MODEL_UNAVAILABLE")

    if measurements is None:
        measurements = {}
    measurements.update({
        "model_loading_seconds": 0.0,
        "processor_loading_seconds": 0.0,
        "h2d_seconds": 0.0,
        "d2h_seconds": 0.0,
        "inference_api_seconds": 0.0,
        "cache_hits": [],
        "cache_misses": [],
        "cache_invalidated": invalidated
    })
    measurements.update(runtime_versions_seconds=identity_started - versions_started,
                        asset_identity_seconds=identity_finished - identity_started)

    kind = (
        "bge"
        if payload["phase"] == "query"
        else "reranker"
    )

    if (kind == "reranker" and kind in worker.CACHE and get_rerank_device() == "cuda_fp16"
            and worker.reranker_placement(worker.CACHE[kind]) == "cpu_fp32"
            and worker.reranker_cuda_device() == "cuda"):
        # A CPU fallback copy was loaded while VRAM was short; return to the GPU.
        evict(kind, measurements)
        measurements["rerank_returned_to_cuda"] = True

    if kind in worker.CACHE:
        model = admitted_asset(kind, payload["paths"], measurements)
    else:
        with measure_stage(measurements, "asset_load"):
            model = admitted_asset(kind, payload["paths"], measurements)

    with worker.operation(
        "runtime_configuration", "MODEL_UNAVAILABLE"
    ):
        check_model(model, torch, kind)

    if kind == "reranker":
        measurements["rerank_device"] = worker.reranker_placement(model)
        measurements["rerank_fallback_cpu"] = (
            get_rerank_device() == "cuda_fp16" and measurements["rerank_device"] == "cpu_fp32"
        )

    if load_only:
        return {"execution": dict(measurements, placement=PLACEMENT, device="cpu",
                                  resident=sorted(worker.CACHE),
                                  worker_seconds=perf_counter() - started)}

    # Inference transient (activations) is admitted separately from the load.
    admit_inference(kind, payload, measurements)
    inference_started = perf_counter()

    with measure_stage(measurements, "inference"), torch.inference_mode():

        if kind == "bge":

            with worker.operation("bge_encode"):

                vector = model.encode(
                    payload["question"],
                    normalize_embeddings=True
                ).tolist()

                if (
                    len(vector) != 1024
                    or not all(
                        math.isfinite(v) for v in vector
                    )
                    or not 0.99 <= math.sqrt(
                        sum(v*v for v in vector)
                    ) <= 1.01
                ):
                    raise ValueError("ENCODING_FAILED")

                result = {"text": vector}

            if payload.get("visual_text_cpu"):
                visual_model = load_visual_encoder(payload["paths"], measurements)
                with worker.operation("runtime_configuration", "MODEL_UNAVAILABLE"):
                    check_model(visual_model, torch, "clip_text")
                worker.require_admission('clip_text', 'infer', 'clip_text_encode')
                with worker.operation("clip_text_encode"):
                    visual_vector = visual_model.encode(payload["visual_query"], normalize_embeddings=True).tolist()
                    if (len(visual_vector) != 512 or not all(math.isfinite(value) for value in visual_vector)
                            or not 0.99 <= math.sqrt(sum(value * value for value in visual_vector)) <= 1.01):
                        raise ValueError("ENCODING_FAILED")
                    result["visual_text"] = visual_vector

        else:

            with worker.operation("reranker_predict"):
                texts = rerank_texts(payload)
                batch_size = payload.get("rerank_batch_size", get_rerank_batch_size())
                scores = predict_rerank_scores(model, payload["question"], texts, batch_size=batch_size)
                measurements.update(rerank_batch_size=batch_size, rerank_pairs=len(texts))
                result = {"scores": scores}

    gc.collect()
    measurements["inference_api_seconds"] = (
        perf_counter() - inference_started
    )

    elapsed = perf_counter() - started

    from maintidoc.assistant.memory_admission import read_system_memory, read_process_memory
    measurements.update(read_process_memory())
    memory = read_system_memory()
    if memory is not None:
        measurements['commit_available_bytes'] = memory.available_commit_bytes
        if memory.physical_available_bytes is not None:
            measurements['physical_available_bytes'] = memory.physical_available_bytes
    result["execution"] = dict(
        **measurements,
        resident=sorted(worker.CACHE),
        device="cpu",
        placement=PLACEMENT,
        cpu_fallback=False,
        seconds=elapsed,
        worker_seconds=elapsed,
        gpu_lock_wait_seconds=0.0,
        peak_allocated_bytes=0,
        idle_allocated_bytes=0,
        idle_reserved_bytes=0
    )

    return result


def guarded(payload, **kwargs):

    try:
        return run(payload, **kwargs)

    except Exception as error:
        result = worker.safe_error(error)
        if not worker.recoverable_cpu_allocation(result['diagnostic']):
            worker.CACHE.clear()
            worker.STAMP = None
        gc.collect()
        result['resident'] = sorted(worker.CACHE)
        return result


def main(*, asset_probe=False):

    from maintidoc.observability import worker_environment
    from maintidoc.security.outbound import helper_offline

    os.environ.update(worker_environment(os.environ))
    worker.TEXT_WORKER = True
    try:
        gpu_reranker = get_rerank_device() == "cuda_fp16"
    except ValueError:
        gpu_reranker = False
    if not gpu_reranker:
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

    helper_offline()

    try:
        with worker.operation("runtime_configuration", "MODEL_UNAVAILABLE"):
            settings = get_cpu_settings()
            placement = configure_worker(settings.threads)
        imports_started = perf_counter()
        with measure_stage(placement, "torch_import"), worker.operation("library_import", "MODEL_UNAVAILABLE"):
            import torch
        torch_imported = perf_counter()
        with worker.operation("runtime_configuration", "MODEL_UNAVAILABLE"):
            torch.set_num_threads(settings.threads)
            torch.set_num_interop_threads(settings.interop_threads)
            if get_rerank_device() == "cpu_fp32" and torch.cuda.is_available():
                raise ValueError("MODEL_UNAVAILABLE")
    except worker.WorkerFailure as failure:
        worker.guarded = lambda payload, detail=failure.detail: {
            'error': detail['code'], 'diagnostic': detail,
        }
        worker.serve(sys.stdin, sys.stdout, measure_protocol=True)
        return

    # Same bounded request/response protocol as CUDA.
    # This replacement is confined to the CPU subprocess.

    startup = dict(**placement, worker_startup_seconds=perf_counter() - BOOT_STARTED,
                   child_module_entered_at=BOOT_STARTED,
                   worker_module_import_seconds=MODULE_IMPORTED - BOOT_STARTED,
                   worker_environment_setup_seconds=imports_started - MODULE_IMPORTED,
                   torch_import_seconds=torch_imported - imports_started,
                   torch_configuration_seconds=perf_counter() - torch_imported,
                   cpu_threads=settings.threads, cpu_interop_threads=settings.interop_threads,
                   rerank_batch_size=get_rerank_batch_size())
    if asset_probe:
        from maintidoc.assistant.asset_diagnostics import probe
        def handle(payload):
            return probe(payload, guarded)
    else:
        handle = guarded

    def measured(payload):
        nonlocal startup
        result = handle(payload)
        result.setdefault('execution', {}).update(startup)
        startup = {}
        return result

    worker.guarded = measured
    worker.serve(sys.stdin, sys.stdout, measure_protocol=True, keep_cpu_allocation_failure=True)


if __name__ == "__main__":
    if sys.argv[1:] not in (["--serve"], ["--asset-probe"]):
        raise SystemExit(2)

    main(asset_probe=sys.argv[1:] == ["--asset-probe"])
