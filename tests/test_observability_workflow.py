import json
from io import BytesIO
from urllib.error import HTTPError
from types import SimpleNamespace

import pytest
from test_live_workflow import app, runtime, history
from maintidoc.assistant.live_workflow import ask_workflow, load_session
from maintidoc.observability import Config, Observer, capture_request_diagnostics, use_observer
from maintidoc.ingestion.model import IngestionError
from maintidoc.security import outbound


LIVE_API = app.api


@pytest.mark.parametrize(("code", "message", "category"), [
    (500, "GGML_ASSERT(ctx->mem_buffer != NULL) failed", "runner_allocation_assertion"),
    (500, "cudaMalloc failed: out of memory", "insufficient_memory"),
    (500, "llama-server process has terminated", "runner_startup_failure"),
    (404, "model named CS_NOT_FOUND not found", "missing_model"),
])
def test_ollama_error_envelopes_keep_only_the_allowlisted_category(monkeypatch, code, message, category):
    raw = json.dumps({"error": message + " PRIVATE_BACKEND_SENTINEL"}).encode()

    def unavailable(request, timeout):
        raise HTTPError(request.full_url, code, "SECRET", {
            "Content-Type": "application/json", "Content-Length": str(len(raw)),
        }, BytesIO(raw))

    monkeypatch.setenv("MAINTIDOC_NETWORK_PROFILE", "local-v1")
    monkeypatch.setattr(outbound, "opener", lambda: SimpleNamespace(open=unavailable))
    with capture_request_diagnostics() as capture, pytest.raises(IngestionError, match="MODEL_UNAVAILABLE"):
        LIVE_API(app.OLLAMA, "/api/generate", {"model": app.MODEL})
    report = capture.snapshot()
    assert report["stages"][0]["failure"]["category"] == category
    assert report["stages"][0]["failure"]["http_status"] == code
    assert "SENTINEL" not in json.dumps(report)


def test_failed_graph_preserves_http_failure_without_raw_data(runtime, monkeypatch):
    def unavailable(request, timeout):
        assert timeout == 240
        raise HTTPError(request.full_url, 503, "SECRET_BACKEND_MESSAGE", {}, None)

    def generate(*args, **kwargs):
        return app.timed_chat("ollama.generate", {"messages": [{"content": "PRIVATE_PROMPT"}]})

    monkeypatch.setenv("MAINTIDOC_NETWORK_PROFILE", "local-v1")
    monkeypatch.setattr(outbound, "opener", lambda: SimpleNamespace(open=unavailable))
    monkeypatch.setattr(app, "api", LIVE_API)
    monkeypatch.setattr(app, "generate", generate)
    with capture_request_diagnostics() as capture, pytest.raises(IngestionError, match="MODEL_UNAVAILABLE"):
        ask_workflow(runtime, "PRIVATE_QUESTION", documentary_only=True)

    report = capture.snapshot()
    failure = next(e for e in report["stages"] if e["operation"] == "ollama.request")
    assert failure["status"] == "error"
    assert failure["elapsed_ms"] >= 0
    assert failure["failure"] == {
        "exception_class": "HTTPError", "http_status": 503, "category": "http_error",
    }
    assert "SECRET_BACKEND_MESSAGE" not in json.dumps(report)
    assert "PRIVATE_" not in json.dumps(report)
    assert "127.0.0.1" not in json.dumps(report)
    assert any(event["operation"] == "runtime.gpu_file_lock" for event in report["stages"])


def test_actual_graph_matches_off_and_local_without_raw_callbacks(runtime,tmp_path,monkeypatch):
    off=Observer(Config())
    with use_observer(off):
        baseline=ask_workflow(runtime,'CANARY question',equipment_id='TEST-E1',history_provider=history,history_mode='TEST_ONLY')
    local=Observer(Config(mode='local',directory=tmp_path/'safe-traces',hmac_key='synthetic-key'))
    monkeypatch.setenv('LANGSMITH_TRACING','true')
    monkeypatch.setenv('LANGCHAIN_TRACING_V2','true')
    with use_observer(local):
        observed=ask_workflow(runtime,'CANARY question',equipment_id='TEST-E1',history_provider=history,history_mode='TEST_ONLY')
    for key in ['answer','evidence','execution']:
        assert observed[key]==baseline[key]
    assert {k:v for k,v in observed['orchestration'].items() if k!='session_id'} == {k:v for k,v in baseline['orchestration'].items() if k!='session_id'}
    rows=[json.loads(line) for p in (tmp_path/'safe-traces').glob('*.jsonl') for line in p.read_text().splitlines()]
    names={row['name'] for row in rows}
    assert {'graph.verifier_acces','graph.recherche_rag','graph.verification_references'}<=names
    assert len({row['trace_id'] for row in rows})==1
    root=next(row for row in rows if row['parent_run_id'] is None)
    assert observed['correlation_id']==root['correlation_id']
    assert 'CANARY' not in json.dumps(rows)
    assert '18 et 32' not in json.dumps(rows)
    # Session model calls were counted exactly as before instrumentation.
    assert observed['execution']['budget']['model']==5
