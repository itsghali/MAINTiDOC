"""Explicit offline FP32 CPU worker for text-only queries."""

from time import perf_counter

BOOT_STARTED = perf_counter()

import gc
import math
import os
import sys

from importlib.metadata import version

from maintidoc.assistant import worker
from maintidoc.config import get_cpu_settings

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


def predict_rerank_scores(model, question, texts):
    # CrossEncoder pads each batch to its longest pair. Group similar-length
    # passages and restore the input order before scores are attached to IDs.
    order = sorted(range(len(texts)), key=lambda index: len(texts[index]))
    predictions = model.predict([(question, texts[index]) for index in order], batch_size=4)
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

    if any(payload.get(key) for key in (
        "visual_query", "photo", "photo_base64"
    )):
        raise ValueError("INVALID_REQUEST")

    question = payload.get("question")

    if not isinstance(question, str) or not question.strip():
        raise ValueError("INVALID_REQUEST")

    if payload["phase"] == "rerank":

        rerank_texts(payload)


def check_model(model, torch):

    network = getattr(model, "model", model)

    for parameter in network.parameters():

        if parameter.device.type != "cpu":
            raise ValueError("MODEL_UNAVAILABLE")

        if (
            parameter.is_floating_point()
            and parameter.dtype != torch.float32
        ):
            raise ValueError("MODEL_UNAVAILABLE")


def run(payload, *, load_only=False, measurements=None):

    started = perf_counter()

    with worker.operation("worker_setup"):
        validate_payload(payload)

    with worker.operation(
        "runtime_versions", "MODEL_UNAVAILABLE"
    ):
        if any(
            version(name) != value
            for name, value in payload["versions"].items()
        ):
            raise ValueError("MODEL_UNAVAILABLE")

    with worker.operation(
        "model_identity", "MODEL_UNAVAILABLE"
    ):
        identity = worker.model_identity(payload)

    invalidated = (
        worker.STAMP is not None
        and worker.STAMP != identity
    )

    if worker.STAMP != identity:
        worker.CACHE.clear()
        gc.collect()
        worker.STAMP = identity

    import torch

    if torch.cuda.is_available():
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

    kind = (
        "bge"
        if payload["phase"] == "query"
        else "reranker"
    )

    model = worker.asset(
        kind,
        payload["paths"],
        measurements
    )

    with worker.operation(
        "runtime_configuration", "MODEL_UNAVAILABLE"
    ):
        check_model(model, torch)

    if load_only:
        return {"execution": dict(measurements, placement=PLACEMENT, device="cpu",
                                  worker_seconds=perf_counter() - started)}

    inference_started = perf_counter()

    with torch.inference_mode():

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

        else:

            with worker.operation("reranker_predict"):
                scores = predict_rerank_scores(model, payload["question"], rerank_texts(payload))
                result = {"scores": scores}

    measurements["inference_api_seconds"] = (
        perf_counter() - inference_started
    )

    elapsed = perf_counter() - started

    result["execution"] = dict(
        **measurements,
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

        worker.CACHE.clear()
        worker.STAMP = None

        gc.collect()

        return worker.safe_error(error)


def main(*, asset_probe=False):

    from maintidoc.observability import worker_environment
    from maintidoc.security.outbound import helper_offline

    os.environ.update(worker_environment(os.environ))
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

    helper_offline()

    imports_started = perf_counter()
    try:
        with worker.operation("library_import", "MODEL_UNAVAILABLE"):
            import torch
        torch_imported = perf_counter()
        with worker.operation("runtime_configuration", "MODEL_UNAVAILABLE"):
            settings = get_cpu_settings()
            torch.set_num_threads(settings.threads)
            torch.set_num_interop_threads(settings.interop_threads)
            if torch.cuda.is_available():
                raise ValueError("MODEL_UNAVAILABLE")
    except worker.WorkerFailure as failure:
        worker.guarded = lambda payload, detail=failure.detail: {
            'error': detail['code'], 'diagnostic': detail,
        }
        worker.serve(sys.stdin, sys.stdout, measure_protocol=True)
        return

    # Same bounded request/response protocol as CUDA.
    # This replacement is confined to the CPU subprocess.

    startup = dict(worker_startup_seconds=perf_counter() - BOOT_STARTED,
                   child_module_entered_at=BOOT_STARTED,
                   worker_module_import_seconds=MODULE_IMPORTED - BOOT_STARTED,
                   worker_environment_setup_seconds=imports_started - MODULE_IMPORTED,
                   torch_import_seconds=torch_imported - imports_started,
                   torch_configuration_seconds=perf_counter() - torch_imported)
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
    worker.serve(sys.stdin, sys.stdout, measure_protocol=True)


if __name__ == "__main__":
    if sys.argv[1:] not in (["--serve"], ["--asset-probe"]):
        raise SystemExit(2)

    main(asset_probe=sys.argv[1:] == ["--asset-probe"])
