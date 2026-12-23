"""TDD tests for P06 Prometheus metrics, span hooks, label hygiene, and loopback server."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from maintidoc.metrics import (
    ALLOWED_DECISIONS,
    ALLOWED_ROUTES,
    ALLOWED_STAGES,
    MetricsRegistry,
    MetricsServer,
    metrics_server_from_env,
    use_metrics_registry,
)
from maintidoc.observability import Config, Observer, span, use_observer, worker_environment


def _scrape(url: str) -> tuple[int, str, str]:
    with urllib.request.urlopen(url, timeout=3) as resp:
        return resp.status, resp.headers.get("Content-Type", ""), resp.read().decode("utf-8")


def test_all_twelve_metrics_rendered_in_prometheus_format():
    registry = MetricsRegistry()
    registry.observe_request_duration(route="documentary", decision="answered", seconds=1.25)
    registry.observe_stage_duration(stage="retrieve", seconds=0.42)
    registry.observe_stage_duration(stage="rerank", seconds=0.18)
    registry.observe_stage_duration(stage="generate", seconds=0.51)
    registry.observe_stage_duration(stage="verify", seconds=0.11)
    registry.observe_stage_duration(stage="display", seconds=0.03)
    registry.set_gpu_memory_used_bytes(4_294_967_296)
    registry.inc_gpu_inference_concurrency()
    registry.observe_vlm_calls(2)
    registry.observe_mcp_calls(1)
    registry.inc_verdict("answered")
    registry.observe_citations_verified(verified=9, total=10)
    registry.inc_reranker_degraded()
    registry.inc_admission_rejection("memory")
    registry.inc_tickets_created()
    registry.inc_ticket_approval_refusal("approval_invalid")

    text = registry.render_prometheus()
    expected_metrics = [
        "maintidoc_request_duration_seconds",
        "maintidoc_stage_duration_seconds",
        "maintidoc_gpu_memory_used_bytes",
        "maintidoc_gpu_inference_concurrency",
        "maintidoc_vlm_calls_per_request",
        "maintidoc_mcp_calls_per_request",
        "maintidoc_verdicts_total",
        "maintidoc_citations_verified_ratio",
        "maintidoc_reranker_degraded_total",
        "maintidoc_admission_rejections_total",
        "maintidoc_tickets_created_total",
        "maintidoc_ticket_approval_refusals_total",
    ]
    for name in expected_metrics:
        assert f"# HELP {name} " in text
        assert f"# TYPE {name} " in text

    assert 'maintidoc_request_duration_seconds_count{decision="answered",route="documentary"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="retrieve"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="rerank"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="generate"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="verify"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="display"} 1' in text
    assert "maintidoc_gpu_memory_used_bytes 4294967296" in text
    assert "maintidoc_gpu_inference_concurrency 1" in text
    assert "maintidoc_vlm_calls_per_request_count 1" in text
    assert "maintidoc_mcp_calls_per_request_count 1" in text
    assert 'maintidoc_verdicts_total{decision="answered"} 1' in text
    assert "maintidoc_citations_verified_ratio 0.9" in text
    assert "maintidoc_reranker_degraded_total 1" in text
    assert 'maintidoc_admission_rejections_total{reason="memory"} 1' in text
    assert "maintidoc_tickets_created_total 1" in text
    assert 'maintidoc_ticket_approval_refusals_total{reason="approval_invalid"} 1' in text

    registry.dec_gpu_inference_concurrency()
    assert "maintidoc_gpu_inference_concurrency 0" in registry.render_prometheus()


def test_label_hygiene_rejects_disallowed_values_and_never_emits_canaries():
    registry = MetricsRegistry()
    canaries = [
        "CANARY_QUESTION_TEXT_LEAK",
        "CANARY_SUBJECT_ALICE",
        "alice.tech@example.com",
        "DEMO-GAZ-001",
        "Searchline Excel MAN0530",
        "CANARY_APPROVAL_TOKEN_XYZ",
    ]

    for bad in canaries:
        with pytest.raises(ValueError):
            registry.observe_request_duration(route=bad, decision="answered", seconds=0.1)
        with pytest.raises(ValueError):
            registry.observe_request_duration(route="documentary", decision=bad, seconds=0.1)
        with pytest.raises(ValueError):
            registry.observe_stage_duration(stage=bad, seconds=0.1)
        with pytest.raises(ValueError):
            registry.inc_verdict(bad)
        with pytest.raises(ValueError):
            registry.inc_admission_rejection(bad)
        with pytest.raises(ValueError):
            registry.inc_ticket_approval_refusal(bad)

    assert "answered" in ALLOWED_DECISIONS
    assert "clarify" in ALLOWED_DECISIONS
    assert "abstain" in ALLOWED_DECISIONS
    assert "refused" in ALLOWED_DECISIONS
    assert "error" in ALLOWED_DECISIONS
    assert {"retrieve", "rerank", "generate", "verify", "display"} == set(ALLOWED_STAGES)
    assert "documentary" in ALLOWED_ROUTES

    rendered = registry.render_prometheus()
    for canary in canaries:
        assert canary not in rendered


def test_spans_feed_metrics_automatically_without_leaking_content(tmp_path):
    registry = MetricsRegistry()
    observer = Observer(Config(mode="local", directory=tmp_path))
    canaries = [
        "CANARY_USER_SUBJECT",
        "CANARY_EQUIPMENT_ID_SAN2000",
        "CANARY_MANUAL_TITLE_SECRET",
    ]

    with use_observer(observer), use_metrics_registry(registry):
        with span("request.documentary") as root:
            root.subject(canaries[0])
            root.tag(route="documentary", decision="answered")
            with span("retrieval.hybrid"):
                pass
            with span("retrieval.rerank") as rerank_span:
                rerank_span.measure(peak_allocated_bytes=1_500_000_000)
                rerank_span.count(reranker_degraded=1)
            with span("runtime.gpu_file_lock"):
                # Inside GPU lock span, concurrency gauge must be 1.
                assert registry.snapshot()["gpu_inference_concurrency"] == 1
                with span("answer.generate") as gen_span:
                    gen_span.measure(resident_vram_bytes=4_000_000_000)
            with span("answer.verify") as ver_span:
                ver_span.count(citations_verified=4, citations_total=5)
            with span("session.load"):
                pass
            root.count(model_calls=2, mcp_calls=1)

        with span("runtime.memory_admission") as adm_span:
            adm_span.count(memory_refused=1)

        with pytest.raises(RuntimeError):
            with span("job.reserve"):
                err = RuntimeError("CANARY_EQUIPMENT_ID_SAN2000")
                err.code = "USER_QUOTA_EXCEEDED"
                raise err

    text = registry.render_prometheus()
    assert 'maintidoc_request_duration_seconds_count{decision="answered",route="documentary"} 1' in text
    assert 'maintidoc_verdicts_total{decision="answered"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="retrieve"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="rerank"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="generate"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="verify"} 1' in text
    assert 'maintidoc_stage_duration_seconds_count{stage="display"} 1' in text
    assert "maintidoc_gpu_memory_used_bytes 4000000000" in text
    assert "maintidoc_gpu_inference_concurrency 0" in text
    assert "maintidoc_vlm_calls_per_request_count 1" in text
    assert "maintidoc_mcp_calls_per_request_count 1" in text
    assert "maintidoc_citations_verified_ratio 0.8" in text
    assert "maintidoc_reranker_degraded_total 1" in text
    assert 'maintidoc_admission_rejections_total{reason="memory"} 1' in text
    assert 'maintidoc_admission_rejections_total{reason="quota"} 1' in text

    for canary in canaries:
        assert canary not in text


def test_loopback_server_opt_in_and_rejects_non_loopback():
    assert metrics_server_from_env({}) is None
    assert metrics_server_from_env({"MAINTIDOC_METRICS_ENABLED": "0"}) is None

    with pytest.raises(ValueError, match="METRICS_LOOPBACK_ONLY"):
        MetricsServer(MetricsRegistry(), host="0.0.0.0", port=0)
    with pytest.raises(ValueError, match="METRICS_LOOPBACK_ONLY"):
        MetricsServer(MetricsRegistry(), host="192.168.1.50", port=0)

    registry = MetricsRegistry()
    registry.inc_verdict("clarify")
    server = MetricsServer(registry, host="127.0.0.1", port=0)
    server.start()
    try:
        assert server.host == "127.0.0.1"
        assert server.port > 0
        status, ctype, body = _scrape(f"http://127.0.0.1:{server.port}/metrics")
        assert status == 200
        assert "text/plain" in ctype and "0.0.4" in ctype
        assert 'maintidoc_verdicts_total{decision="clarify"} 1' in body

        h_status, h_ctype, h_body = _scrape(f"http://127.0.0.1:{server.port}/healthz")
        assert h_status == 200
        assert "application/json" in h_ctype
        assert json.loads(h_body)["status"] == "ok"

        with pytest.raises(urllib.error.HTTPError) as exc_info:
            _scrape(f"http://127.0.0.1:{server.port}/CANARY_SECRET_PATH")
        assert exc_info.value.code == 404
        err_body = exc_info.value.read().decode("utf-8")
        assert "CANARY_SECRET_PATH" not in err_body
    finally:
        server.stop()


def test_worker_environment_disables_metrics_server():
    env = worker_environment({"MAINTIDOC_METRICS_ENABLED": "1", "MAINTIDOC_METRICS_PORT": "9108"})
    assert env["MAINTIDOC_METRICS_ENABLED"] == "0"
    assert "MAINTIDOC_METRICS_PORT" not in env


def test_compose_observability_profile_is_loopback_and_pinned():
    import yaml

    compose_path = Path(__file__).resolve().parents[1] / "docker" / "observability.compose.yaml"
    assert compose_path.is_file()
    content = compose_path.read_text(encoding="utf-8")
    parsed = yaml.safe_load(content)
    assert "prometheus" in parsed["services"]
    assert "grafana" in parsed["services"]
    for svc_name in ("prometheus", "grafana"):
        svc = parsed["services"][svc_name]
        assert "observability" in svc["profiles"]
        assert "@sha256:" in svc["image"]
        for port in svc["ports"]:
            assert str(port).startswith("127.0.0.1:")
    assert "GRAFANA_ADMIN_PASSWORD:?" in content or "${GRAFANA_ADMIN_PASSWORD:?required}" in content
    assert "0.0.0.0:" not in content
    assert "GF_SECURITY_ADMIN_PASSWORD: admin" not in content

    dash_path = (
        Path(__file__).resolve().parents[1]
        / "docker"
        / "observability"
        / "grafana"
        / "dashboards"
        / "maintidoc-overview.json"
    )
    dash = json.loads(dash_path.read_text(encoding="utf-8"))
    assert dash["uid"] == "maintidoc-overview"
    assert len(dash["panels"]) >= 6


def test_mcp_client_create_ticket_hooks_metrics_without_leaking_payload():
    import asyncio
    from types import SimpleNamespace
    from maintidoc.maintenance.client import create_ticket
    from maintidoc.maintenance.contracts import MaintenanceError

    registry = MetricsRegistry()

    class FakeClient:
        def __init__(self, responses):
            self._responses = list(responses)

        async def call_tool(self, name, args):
            assert name == "create_ticket"
            return self._responses.pop(0)

    created_resp = SimpleNamespace(
        is_error=False,
        structured_content={
            "equipment_id": "DEMO-GAZ-001",
            "demo_fictional": True,
            "replayed": False,
            "ticket": {
                "ticket_id": "DEMO-C-1",
                "title": "CANARY_SECRET_TITLE",
                "description": "CANARY_SECRET_DESC",
                "status": "open",
            },
        },
    )
    replayed_resp = SimpleNamespace(
        is_error=False,
        structured_content={
            "equipment_id": "DEMO-GAZ-001",
            "demo_fictional": True,
            "replayed": True,
            "ticket": {
                "ticket_id": "DEMO-C-1",
                "title": "CANARY_SECRET_TITLE",
                "description": "CANARY_SECRET_DESC",
                "status": "open",
            },
        },
    )
    refused_resp = SimpleNamespace(
        is_error=True,
        content=[SimpleNamespace(text=json.dumps({"error": {"code": "APPROVAL_EXPIRED"}}))],
    )

    fake = FakeClient([created_resp, replayed_resp, refused_resp])
    with use_metrics_registry(registry):
        asyncio.run(
            create_ticket(
                fake,
                equipment_id="DEMO-GAZ-001",
                title="CANARY_SECRET_TITLE",
                description="CANARY_SECRET_DESC",
                approval_token="CANARY_APPROVAL_TOK",
            )
        )
        asyncio.run(
            create_ticket(
                fake,
                equipment_id="DEMO-GAZ-001",
                title="CANARY_SECRET_TITLE",
                description="CANARY_SECRET_DESC",
                approval_token="CANARY_APPROVAL_TOK",
            )
        )
        with pytest.raises(MaintenanceError) as exc_info:
            asyncio.run(
                create_ticket(
                    fake,
                    equipment_id="DEMO-GAZ-001",
                    title="CANARY_SECRET_TITLE",
                    description="CANARY_SECRET_DESC",
                    approval_token="CANARY_APPROVAL_TOK",
                )
            )
        assert exc_info.value.code == "APPROVAL_EXPIRED"

    rendered = registry.render_prometheus()
    assert "maintidoc_tickets_created_total 1" in rendered
    assert 'maintidoc_ticket_approval_refusals_total{reason="approval_expired"} 1' in rendered
    for canary in ("DEMO-GAZ-001", "CANARY_SECRET_TITLE", "CANARY_SECRET_DESC", "CANARY_APPROVAL_TOK"):
        assert canary not in rendered
