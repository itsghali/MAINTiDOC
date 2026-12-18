from types import SimpleNamespace

import pytest

import assistant_service as assistant

from maintidoc.assistant import cpu_worker
from maintidoc.ingestion.model import IngestionError


@pytest.mark.parametrize("generic,full_cpu,expected", [
    (True, False, [('query', {})]),
    (False, False, [('query', {}), ('rerank', {'texts': ['Prewarm']})]),
    (True, True, [('query', {'visual_query': 'equipment diagram', 'visual_text_cpu': True}),
                  ('rerank', {'texts': ['Prewarm']})]),
])
def test_cpu_prewarm_plan(generic, full_cpu, expected):
    phases = assistant.cpu_prewarm_phases(generic=generic, full_cpu=full_cpu)
    assert phases == expected
    for phase, fields in phases:
        cpu_worker.validate_payload(dict(phase=phase, question='Prewarm', **fields))


def test_worker_eof_reports_sanitized_process_exit_status():
    from io import StringIO
    import queue
    from maintidoc.assistant import worker

    client = assistant.WorkerClient.__new__(assistant.WorkerClient)
    client.lines = queue.Queue()
    client.lines.put(None)
    client.process = SimpleNamespace(stdin=StringIO(), poll=lambda: None, wait=lambda timeout: 3221225477)
    with assistant.capture_worker_diagnostic() as captured:
        with pytest.raises(IngestionError) as failure:
            client.call({})
    client.sender.join(timeout=1)
    assert failure.value.code == 'ENCODING_FAILED'
    assert captured == [dict(operation='read_reply', exception_class='IngestionError',
                             code='ENCODING_FAILED', process_returncode=3221225477)]
    assert 'process_returncode' not in worker.diagnostic('read_reply', 'IngestionError', 'ENCODING_FAILED',
                                                          process_returncode='private stderr')
    assert 'process_returncode' not in worker.diagnostic('asset_load', 'OSError', 'ENCODING_FAILED',
                                                          process_returncode=1)



@pytest.mark.parametrize("kind", ["missing_once", "sharing_once", "missing_always",
                                  "access_denied", "identity_changed"])
def test_manifest_cold_acquisition_is_bounded_and_fail_closed(monkeypatch, kind):
    from dataclasses import dataclass
    from maintidoc.assistant import runtime_manifest as rm

    expected = {"bge": {"files": {}}, "clip": {"files": {}}}
    state = {"attempts": 0, "closed": [], "locks": [], "hashes": 0, "sleeps": []}

    @dataclass
    class Config:
        revision: int = 1

        def manifest(self):
            state["hashes"] += 1
            return {"models": expected}

    def lock(path):
        if path == "b":
            if kind == "missing_always" or (kind == "missing_once" and state["attempts"] == 1):
                raise FileNotFoundError(2, "test-only")
            if kind == "sharing_once" and state["attempts"] == 1:
                error = OSError("test-only")
                error.winerror = 32
                raise error
            if kind == "access_denied":
                raise PermissionError(13, "test-only")
        handle = (state["attempts"], path)
        state["locks"].append(handle)
        return handle

    def paths(config, manifest):
        state["attempts"] += 1
        return ["a", "b"]

    def signature(paths):
        if kind == "identity_changed" and state["locks"]:
            return ("changed",)
        return ("same",)

    monkeypatch.setattr(rm, "_asset_paths", paths)
    monkeypatch.setattr(rm, "_signature", signature)
    monkeypatch.setattr(rm, "_lock_file", lock)
    monkeypatch.setattr(rm, "_close_file", state["closed"].append)
    monkeypatch.setattr(rm.time, "sleep", state["sleeps"].append)
    monkeypatch.setattr(rm, "ACTIVE", SimpleNamespace(get=lambda: None))

    cache = rm.RuntimeManifestCache()
    if kind in {"missing_once", "sharing_once"}:
        assert cache.get(Config(), expected) == (expected, False)
        assert state["closed"] == [(1, "a")]
        assert cache.get(Config(), expected) == (expected, True)
        assert state["hashes"] == 1
        assert len(cache._handles) == 2
        assert state["sleeps"] == [0.25]
    else:
        code = "CONSISTENCY_FAILED" if kind == "identity_changed" else "MODEL_UNAVAILABLE"
        with pytest.raises(IngestionError, match=code):
            cache.get(Config(), expected)
        assert not cache._handles and cache._manifest is None
        assert set(state["locks"]) == set(state["closed"])
        assert state["hashes"] == 0
        assert state["sleeps"] == ([0.25] if kind == "missing_always" else [])


def test_manifest_cache_hit_identity_change_is_not_retried(monkeypatch):
    from dataclasses import dataclass
    from maintidoc.assistant import runtime_manifest as rm

    @dataclass
    class Config:
        revision: int = 1

        def manifest(self):
            return {"models": {}}

    monkeypatch.setattr(rm, "_asset_paths", lambda *_: ["a"])
    monkeypatch.setattr(rm, "_signature", lambda _: ("same",))
    monkeypatch.setattr(rm, "_lock_file", lambda _: 1)
    monkeypatch.setattr(rm, "ACTIVE", SimpleNamespace(get=lambda: None))

    cache = rm.RuntimeManifestCache()
    assert cache.get(Config(), {}) == ({}, False)
    monkeypatch.setattr(rm, "_signature", lambda _: ("changed",))
    monkeypatch.setattr(rm.time, "sleep", lambda _: pytest.fail("Unexpected retry"))
    with pytest.raises(IngestionError, match="CONSISTENCY_FAILED"):
        cache.get(Config(), {})
    assert cache._invalid is True
    with pytest.raises(IngestionError, match="CONSISTENCY_FAILED"):
        cache.get(Config(), {})


def test_text_query_accepted():
    cpu_worker.validate_payload({
        "phase": "query",
        "question": "Find the part number."
    })


def test_text_rerank_accepted():
    cpu_worker.validate_payload({
        "phase": "rerank",
        "question": "Find the part number.",
        "texts": ["manual passage"]
    })


def test_cpu_rerank_batches_similar_lengths_and_restores_input_order():
    texts = ["four", "a", "medium", "bb", "to"]

    def predict(pairs, *, batch_size):
        assert batch_size == 4
        assert pairs == [("question", text) for text in ("a", "bb", "to", "four", "medium")]
        return [1.0, 2.0, 3.0, 4.0, 5.0]

    assert cpu_worker.predict_rerank_scores(SimpleNamespace(predict=predict), "question", texts) == [4, 1, 5, 2, 3]


@pytest.mark.parametrize("field", [
    "visual_query", "photo", "photo_base64"
])
def test_visual_request_refused(field):
    with pytest.raises(ValueError):
        cpu_worker.validate_payload({
            "phase": "query",
            "question": "Find the part.",
            field: "nonempty"
        })


def test_opt_in_visual_text_embedding_reuses_cpu_worker(monkeypatch):
    from contextlib import nullcontext
    import sys
    from maintidoc.assistant import worker

    seen = []

    def asset(kind, _paths, _measurements):
        def encode(text, *, normalize_embeddings):
            assert normalize_embeddings
            seen.append((kind, text))
            return SimpleNamespace(tolist=lambda: [1.0] + [0.0] * (1023 if kind == "bge" else 511))
        return SimpleNamespace(parameters=lambda: [], encode=encode)

    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(
        cuda=SimpleNamespace(is_available=lambda: False), inference_mode=nullcontext))
    monkeypatch.setattr(worker, "asset", asset)
    monkeypatch.setattr(worker, "model_identity", lambda _: ())
    monkeypatch.setattr(worker, "STAMP", ())
    result = cpu_worker.run({
        "phase": "query", "question": "Locate the connector", "visual_query": "wiring drawing",
        "visual_text_cpu": True, "paths": {}, "versions": {},
    })
    assert seen == [("bge", "Locate the connector"), ("clip_text", "wiring drawing")]
    assert len(result["text"]) == 1024 and len(result["visual_text"]) == 512
    assert result["execution"]["placement"] == "cpu_fp32"


@pytest.mark.parametrize("texts", [
    [], [""], [123], ["x"] * 26
])
def test_invalid_rerank_refused(texts):
    with pytest.raises(ValueError):
        cpu_worker.validate_payload({
            "phase": "rerank",
            "question": "Find the part.",
            "texts": texts
        })


def test_guarded_error_is_sanitized():
    result = cpu_worker.guarded({
        "phase": "query",
        "question": "question",
        "visual_query": "image"
    })

    assert result["error"] == "INVALID_REQUEST"
    assert "question" not in result


def test_unknown_placement_refused(tmp_path):
    with pytest.raises(IngestionError) as error:
        assistant._observed_worker(
            None, tmp_path, "query",
            worker_placement="auto",
            question="test"
        )

    assert error.value.code == "INVALID_REQUEST"


def test_visual_cpu_route_refused(tmp_path):
    with pytest.raises(IngestionError):
        assistant._observed_worker(
            None, tmp_path, "query",
            worker_placement="cpu_fp32",
            question="test",
            photo="image"
        )


@pytest.mark.parametrize("device,dtype", [
    ("cuda", "float32"),
    ("cpu", "float16")
])
def test_wrong_device_or_precision_refused(device, dtype):

    tensor = SimpleNamespace(
        device=SimpleNamespace(type=device),
        dtype=dtype,
        is_floating_point=lambda: True
    )

    model = SimpleNamespace(
        parameters=lambda: [tensor]
    )

    torch = SimpleNamespace(float32="float32")

    with pytest.raises(ValueError):
        cpu_worker.check_model(model, torch)
def test_reranker_load_memory_pressure_keeps_resident_encoder(monkeypatch):
    from maintidoc.assistant import cpu_worker, worker

    bge = object()
    stamp = object()
    monkeypatch.setattr(worker, 'CACHE', {'bge': bge})
    monkeypatch.setattr(worker, 'STAMP', stamp)

    def fail(*args, **kwargs):
        raise worker.WorkerFailure(worker.diagnostic('asset_load', 'OSError', 'ENCODING_FAILED',
                                                      asset='reranker', winerror=1455))

    monkeypatch.setattr(cpu_worker, 'run', fail)
    result = cpu_worker.guarded({'phase': 'rerank'})
    assert worker.reranker_memory_limit(result['diagnostic'])
    assert worker.CACHE == {'bge': bge}
    assert worker.STAMP is stamp


def test_worker_accepts_next_query_after_reranker_load_memory_pressure(monkeypatch):
    from io import StringIO
    import json
    from maintidoc.assistant import worker

    diagnostic = worker.diagnostic('asset_load', 'OSError', 'ENCODING_FAILED',
                                   asset='reranker', winerror=1455)
    responses = iter([{'error': 'ENCODING_FAILED', 'diagnostic': diagnostic}, {'execution': {}}])
    monkeypatch.setattr(worker, 'guarded', lambda _: next(responses))
    request = '\n'.join(json.dumps({'request_id': n, 'payload': {}}) for n in (1, 2))
    output = StringIO()
    worker.serve(StringIO(request), output, keep_cpu_allocation_failure=True)
    assert [json.loads(line)['request_id'] for line in output.getvalue().splitlines()] == [1, 2]


def test_clip_allocation_retry_evicts_only_optional_reranker(monkeypatch):
    from maintidoc.assistant import cpu_worker, worker

    cache = {'bge': object(), 'reranker': object()}
    monkeypatch.setattr(worker, 'CACHE', cache)
    visual = object()
    calls = []

    def asset(kind, paths, measurements):
        calls.append(kind)
        if 'reranker' in cache:
            raise worker.WorkerFailure(dict(operation='asset_load', category='commit_limit',
                                            asset='clip_text', code='ENCODING_FAILED'))
        return visual

    monkeypatch.setattr(worker, 'asset', asset)
    measurements = {}
    assert cpu_worker.load_visual_encoder({}, measurements) is visual
    assert calls == ['clip_text', 'clip_text']
    assert list(cache) == ['bge']
    assert measurements == {'reranker_evicted_for_visual_allocation': True}
