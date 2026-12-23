"""Content-free Prometheus metrics and opt-in loopback-only exposition server.

DERIVED / TARGET (PDF §9, §10, §11, §14; ADR-035).
Pure standard-library Prometheus text format 0.0.4: zero extra runtime packages,
strict bounded-enum label allowlists, and loopback-only HTTP binding.
"""
from __future__ import annotations

import atexit
from contextlib import contextmanager
from contextvars import ContextVar
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from threading import Lock, Thread
from typing import Mapping


ALLOWED_ROUTES = frozenset({"documentary", "maintenance", "photo", "http", "unknown"})
ALLOWED_DECISIONS = frozenset({"answered", "clarify", "abstain", "refused", "error"})
ALLOWED_STAGES = frozenset({"retrieve", "rerank", "generate", "verify", "display"})
ALLOWED_ADMISSION_REASONS = frozenset({"memory", "quota", "capacity", "active_request", "other"})
ALLOWED_APPROVAL_REFUSAL_REASONS = frozenset({
    "approval_required",
    "approval_invalid",
    "approval_expired",
    "draft_conflict",
    "access_denied",
    "other",
})
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})

REQUEST_DURATION_BUCKETS = (0.5, 1.0, 2.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0, 60.0, 120.0)
STAGE_DURATION_BUCKETS = (0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0, 60.0)
VLM_CALLS_BUCKETS = (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 12.0)
MCP_CALLS_BUCKETS = (0.0, 1.0, 2.0, 3.0, 5.0)

SPAN_STAGE_MAP = {
    "retrieval.hybrid": "retrieve",
    "retrieval.rerank": "rerank",
    "answer.generate": "generate",
    "answer.verify": "verify",
    "session.load": "display",
    "conversation.turn_read": "display",
}
GPU_CONCURRENCY_SPANS = frozenset({"runtime.gpu_file_lock"})

_DECISION_NORMALIZATION = {
    "answer": "answered",
    "answered": "answered",
    "clarify": "clarify",
    "abstain": "abstain",
    "refused": "refused",
    "error": "error",
}
_JOB_RESERVE_REASON_MAP = {
    "USER_QUOTA_EXCEEDED": "quota",
    "JOB_CAPACITY_EXCEEDED": "capacity",
    "USER_REQUEST_ACTIVE": "active_request",
}
_APPROVAL_ERROR_REASON_MAP = {
    "APPROVAL_REQUIRED": "approval_required",
    "APPROVAL_INVALID": "approval_invalid",
    "APPROVAL_EXPIRED": "approval_expired",
    "DRAFT_CONFLICT": "draft_conflict",
    "ACCESS_DENIED": "access_denied",
}

_REGISTRY_OVERRIDE: ContextVar[MetricsRegistry | None] = ContextVar("maintidoc_metrics_registry", default=None)


def _validate_enum(name: str, value: str, allowed: frozenset[str]) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"Disallowed label value for {name}")
    return value


def _validate_non_negative_number(name: str, value: int | float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"Invalid non-negative metric value for {name}")
    return float(value)


def _format_number(value: int | float) -> str:
    if isinstance(value, int):
        return str(value)
    if value == int(value) and abs(value) < 1e15:
        return str(int(value)) if value == 0 else repr(float(value))
    return repr(float(value))


def _format_labels(labels: Mapping[str, str]) -> str:
    if not labels:
        return ""
    parts = [f'{k}="{v}"' for k, v in sorted(labels.items())]
    return "{" + ",".join(parts) + "}"


class _HistogramState:
    __slots__ = ("buckets", "counts", "sum", "count")

    def __init__(self, buckets: tuple[float, ...]):
        self.buckets = buckets
        self.counts = [0] * len(buckets)
        self.sum = 0.0
        self.count = 0

    def observe(self, value: float) -> None:
        for idx, bound in enumerate(self.buckets):
            if value <= bound:
                self.counts[idx] += 1
        self.sum += value
        self.count += 1


class MetricsRegistry:
    """Thread-safe, bounded-label Prometheus registry for MAINTiDOC."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._request_duration: dict[tuple[str, str], _HistogramState] = {}
        self._stage_duration: dict[str, _HistogramState] = {}
        self._gpu_memory_used_bytes: int = 0
        self._gpu_inference_concurrency: int = 0
        self._vlm_calls = _HistogramState(VLM_CALLS_BUCKETS)
        self._mcp_calls = _HistogramState(MCP_CALLS_BUCKETS)
        self._verdicts: dict[str, int] = {d: 0 for d in sorted(ALLOWED_DECISIONS)}
        self._citations_verified_ratio: float = 0.0
        self._citations_verified_sum: int = 0
        self._citations_total_sum: int = 0
        self._reranker_degraded_total: int = 0
        self._admission_rejections: dict[str, int] = {r: 0 for r in sorted(ALLOWED_ADMISSION_REASONS)}
        self._tickets_created_total: int = 0
        self._ticket_approval_refusals: dict[str, int] = {r: 0 for r in sorted(ALLOWED_APPROVAL_REFUSAL_REASONS)}

    def observe_request_duration(self, *, route: str, decision: str, seconds: float) -> None:
        r = _validate_enum("route", route, ALLOWED_ROUTES)
        d = _validate_enum("decision", decision, ALLOWED_DECISIONS)
        val = _validate_non_negative_number("request_duration_seconds", seconds)
        with self._lock:
            hist = self._request_duration.get((r, d))
            if hist is None:
                hist = _HistogramState(REQUEST_DURATION_BUCKETS)
                self._request_duration[(r, d)] = hist
            hist.observe(val)

    def observe_stage_duration(self, *, stage: str, seconds: float) -> None:
        s = _validate_enum("stage", stage, ALLOWED_STAGES)
        val = _validate_non_negative_number("stage_duration_seconds", seconds)
        with self._lock:
            hist = self._stage_duration.get(s)
            if hist is None:
                hist = _HistogramState(STAGE_DURATION_BUCKETS)
                self._stage_duration[s] = hist
            hist.observe(val)

    def set_gpu_memory_used_bytes(self, value: int | float) -> None:
        val = int(_validate_non_negative_number("gpu_memory_used_bytes", value))
        with self._lock:
            self._gpu_memory_used_bytes = val

    def inc_gpu_inference_concurrency(self) -> None:
        with self._lock:
            self._gpu_inference_concurrency += 1

    def dec_gpu_inference_concurrency(self) -> None:
        with self._lock:
            self._gpu_inference_concurrency = max(0, self._gpu_inference_concurrency - 1)

    def observe_vlm_calls(self, count: int) -> None:
        val = _validate_non_negative_number("vlm_calls_per_request", count)
        with self._lock:
            self._vlm_calls.observe(val)

    def observe_mcp_calls(self, count: int) -> None:
        val = _validate_non_negative_number("mcp_calls_per_request", count)
        with self._lock:
            self._mcp_calls.observe(val)

    def inc_verdict(self, decision: str) -> None:
        d = _validate_enum("decision", decision, ALLOWED_DECISIONS)
        with self._lock:
            self._verdicts[d] = self._verdicts.get(d, 0) + 1

    def observe_citations_verified(self, *, verified: int, total: int) -> None:
        if isinstance(verified, bool) or isinstance(total, bool) or not isinstance(verified, int) or not isinstance(total, int):
            raise ValueError("Citation counts must be integers")
        if total <= 0 or verified < 0 or verified > total:
            raise ValueError("Invalid citation counts")
        with self._lock:
            self._citations_verified_sum += verified
            self._citations_total_sum += total
            self._citations_verified_ratio = self._citations_verified_sum / self._citations_total_sum

    def inc_reranker_degraded(self, amount: int = 1) -> None:
        if isinstance(amount, bool) or not isinstance(amount, int) or amount < 1:
            raise ValueError("Invalid increment amount")
        with self._lock:
            self._reranker_degraded_total += amount

    def inc_admission_rejection(self, reason: str = "other") -> None:
        r = _validate_enum("reason", reason, ALLOWED_ADMISSION_REASONS)
        with self._lock:
            self._admission_rejections[r] = self._admission_rejections.get(r, 0) + 1

    def inc_tickets_created(self, amount: int = 1) -> None:
        if isinstance(amount, bool) or not isinstance(amount, int) or amount < 1:
            raise ValueError("Invalid increment amount")
        with self._lock:
            self._tickets_created_total += amount

    def inc_ticket_approval_refusal(self, reason: str = "other") -> None:
        r = _validate_enum("reason", reason, ALLOWED_APPROVAL_REFUSAL_REASONS)
        with self._lock:
            self._ticket_approval_refusals[r] = self._ticket_approval_refusals.get(r, 0) + 1

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "gpu_memory_used_bytes": self._gpu_memory_used_bytes,
                "gpu_inference_concurrency": self._gpu_inference_concurrency,
                "verdicts": dict(self._verdicts),
                "citations_verified_ratio": self._citations_verified_ratio,
                "reranker_degraded_total": self._reranker_degraded_total,
                "admission_rejections": dict(self._admission_rejections),
                "tickets_created_total": self._tickets_created_total,
                "ticket_approval_refusals": dict(self._ticket_approval_refusals),
                "vlm_calls_count": self._vlm_calls.count,
                "mcp_calls_count": self._mcp_calls.count,
            }

    @staticmethod
    def _render_histogram(lines: list[str], name: str, help_text: str, entries: list[tuple[dict[str, str], _HistogramState]]) -> None:
        lines.append(f"# HELP {name} {help_text}")
        lines.append(f"# TYPE {name} histogram")
        for labels, state in entries:
            for bound, count in zip(state.buckets, state.counts):
                lbl = dict(labels, le=_format_number(bound))
                lines.append(f"{name}_bucket{_format_labels(lbl)} {count}")
            inf_lbl = dict(labels, le="+Inf")
            lines.append(f"{name}_bucket{_format_labels(inf_lbl)} {state.count}")
            base = _format_labels(labels)
            lines.append(f"{name}_sum{base} {_format_number(round(state.sum, 6))}")
            lines.append(f"{name}_count{base} {state.count}")

    def render_prometheus(self) -> str:
        lines: list[str] = []
        with self._lock:
            req_entries = [
                ({"route": r, "decision": d}, state)
                for (r, d), state in sorted(self._request_duration.items())
            ]
            self._render_histogram(
                lines,
                "maintidoc_request_duration_seconds",
                "End-to-end request duration in seconds by route and decision.",
                req_entries,
            )

            stage_entries = [
                ({"stage": s}, state)
                for s, state in sorted(self._stage_duration.items())
            ]
            self._render_histogram(
                lines,
                "maintidoc_stage_duration_seconds",
                "Duration in seconds of pipeline stages (retrieve/rerank/generate/verify/display).",
                stage_entries,
            )

            lines.append("# HELP maintidoc_gpu_memory_used_bytes Latest observed GPU memory usage in bytes.")
            lines.append("# TYPE maintidoc_gpu_memory_used_bytes gauge")
            lines.append(f"maintidoc_gpu_memory_used_bytes {self._gpu_memory_used_bytes}")

            lines.append("# HELP maintidoc_gpu_inference_concurrency Active GPU-exclusive inference operations (bounded 0 or 1).")
            lines.append("# TYPE maintidoc_gpu_inference_concurrency gauge")
            lines.append(f"maintidoc_gpu_inference_concurrency {self._gpu_inference_concurrency}")

            self._render_histogram(
                lines,
                "maintidoc_vlm_calls_per_request",
                "Distribution of VLM calls per request (budget max 6, PDF §9).",
                [({}, self._vlm_calls)],
            )

            self._render_histogram(
                lines,
                "maintidoc_mcp_calls_per_request",
                "Distribution of MCP calls per request (budget max 3, PDF §9).",
                [({}, self._mcp_calls)],
            )

            lines.append("# HELP maintidoc_verdicts_total Count of assistant verdicts by decision.")
            lines.append("# TYPE maintidoc_verdicts_total counter")
            for decision, count in sorted(self._verdicts.items()):
                lines.append(f'maintidoc_verdicts_total{{decision="{decision}"}} {count}')

            lines.append("# HELP maintidoc_citations_verified_ratio Ratio of verified citations over total checked claims.")
            lines.append("# TYPE maintidoc_citations_verified_ratio gauge")
            lines.append(f"maintidoc_citations_verified_ratio {_format_number(round(self._citations_verified_ratio, 6))}")

            lines.append("# HELP maintidoc_reranker_degraded_total Total requests where neural reranking degraded to unscored fallback.")
            lines.append("# TYPE maintidoc_reranker_degraded_total counter")
            lines.append(f"maintidoc_reranker_degraded_total {self._reranker_degraded_total}")

            lines.append("# HELP maintidoc_admission_rejections_total Total admission rejections by bounded reason.")
            lines.append("# TYPE maintidoc_admission_rejections_total counter")
            for reason, count in sorted(self._admission_rejections.items()):
                lines.append(f'maintidoc_admission_rejections_total{{reason="{reason}"}} {count}')

            lines.append("# HELP maintidoc_tickets_created_total Total non-replayed fictional tickets created via MCP.")
            lines.append("# TYPE maintidoc_tickets_created_total counter")
            lines.append(f"maintidoc_tickets_created_total {self._tickets_created_total}")

            lines.append("# HELP maintidoc_ticket_approval_refusals_total Total ticket approval refusals by bounded reason.")
            lines.append("# TYPE maintidoc_ticket_approval_refusals_total counter")
            for reason, count in sorted(self._ticket_approval_refusals.items()):
                lines.append(f'maintidoc_ticket_approval_refusals_total{{reason="{reason}"}} {count}')

        return "\n".join(lines) + "\n"


_DEFAULT_REGISTRY = MetricsRegistry()


def current_registry() -> MetricsRegistry:
    override = _REGISTRY_OVERRIDE.get()
    return override if override is not None else _DEFAULT_REGISTRY


@contextmanager
def use_metrics_registry(registry: MetricsRegistry):
    token = _REGISTRY_OVERRIDE.set(registry)
    try:
        yield registry
    finally:
        _REGISTRY_OVERRIDE.reset(token)


def on_span_start(name: str) -> None:
    if name in GPU_CONCURRENCY_SPANS:
        current_registry().inc_gpu_inference_concurrency()


def on_span_end(
    name: str,
    *,
    duration_ms: float,
    status: str,
    metadata: Mapping[str, object],
    tags: Mapping[str, str] | None = None,
    error_code: str | None = None,
) -> None:
    registry = current_registry()
    if name in GPU_CONCURRENCY_SPANS:
        registry.dec_gpu_inference_concurrency()

    seconds = max(0.0, float(duration_ms) / 1000.0) if math.isfinite(duration_ms) else 0.0

    stage = SPAN_STAGE_MAP.get(name)
    if stage is not None:
        registry.observe_stage_duration(stage=stage, seconds=seconds)

    for gpu_key in ("resident_vram_bytes", "peak_allocated_bytes"):
        gpu_val = metadata.get(gpu_key)
        if not isinstance(gpu_val, bool) and isinstance(gpu_val, (int, float)) and math.isfinite(gpu_val) and gpu_val >= 0:
            registry.set_gpu_memory_used_bytes(int(gpu_val))

    if metadata.get("reranker_degraded"):
        val = metadata["reranker_degraded"]
        if not isinstance(val, bool) and isinstance(val, int) and val > 0:
            registry.inc_reranker_degraded(val)

    if metadata.get("memory_refused"):
        val = metadata["memory_refused"]
        if isinstance(val, (int, bool)) and int(val) > 0:
            registry.inc_admission_rejection("memory")

    if name == "job.reserve" and status == "error":
        reason = _JOB_RESERVE_REASON_MAP.get(error_code or "", "other")
        registry.inc_admission_rejection(reason)

    cit_total = metadata.get("citations_total")
    cit_verified = metadata.get("citations_verified")
    if (
        isinstance(cit_total, int)
        and not isinstance(cit_total, bool)
        and cit_total > 0
        and isinstance(cit_verified, int)
        and not isinstance(cit_verified, bool)
        and 0 <= cit_verified <= cit_total
    ):
        registry.observe_citations_verified(verified=cit_verified, total=cit_total)

    if name in {"request.documentary", "request.legacy"}:
        raw_route = (tags or {}).get("route", "documentary")
        route = raw_route if raw_route in ALLOWED_ROUTES else "unknown"
        raw_decision = (tags or {}).get("decision")
        if status == "error" and raw_decision is None:
            decision = "error"
        else:
            decision = _DECISION_NORMALIZATION.get(raw_decision or "", "error" if status == "error" else "answered")
        registry.observe_request_duration(route=route, decision=decision, seconds=seconds)
        registry.inc_verdict(decision)
        model_calls = metadata.get("model_calls")
        if isinstance(model_calls, int) and not isinstance(model_calls, bool) and model_calls >= 0:
            registry.observe_vlm_calls(model_calls)
        mcp_calls = metadata.get("mcp_calls")
        if isinstance(mcp_calls, int) and not isinstance(mcp_calls, bool) and mcp_calls >= 0:
            registry.observe_mcp_calls(mcp_calls)


def record_ticket_created(*, replayed: bool) -> None:
    if not replayed:
        current_registry().inc_tickets_created()


def record_ticket_approval_refusal(error_code: str) -> None:
    reason = _APPROVAL_ERROR_REASON_MAP.get(error_code, "other")
    current_registry().inc_ticket_approval_refusal(reason)


class MetricsServer:
    """Loopback-only HTTP server serving /metrics in Prometheus 0.0.4 format."""

    def __init__(self, registry: MetricsRegistry, *, host: str = "127.0.0.1", port: int = 9108) -> None:
        if not isinstance(host, str) or host.strip() not in LOOPBACK_HOSTS:
            raise ValueError("METRICS_LOOPBACK_ONLY")
        if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535:
            raise ValueError("METRICS_INVALID_PORT")
        self.registry = registry
        self.host = host.strip()
        self._requested_port = port
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: Thread | None = None
        self._lock = Lock()

    @property
    def port(self) -> int:
        if self._httpd is None:
            return self._requested_port
        return int(self._httpd.server_address[1])

    def start(self) -> None:
        with self._lock:
            if self._httpd is not None:
                return
            registry = self.registry

            class Handler(BaseHTTPRequestHandler):
                def log_message(self, format, *args):  # noqa: A002
                    return

                def do_GET(self):  # noqa: N802
                    path = self.path.split("?", 1)[0]
                    if path == "/metrics":
                        body = registry.render_prometheus().encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
                        self.send_header("Content-Length", str(len(body)))
                        self.send_header("Cache-Control", "no-store")
                        self.end_headers()
                        self.wfile.write(body)
                        return
                    if path == "/healthz":
                        body = json.dumps({"status": "ok"}).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(body)))
                        self.send_header("Cache-Control", "no-store")
                        self.end_headers()
                        self.wfile.write(body)
                        return
                    body = b'{"error":"NOT_FOUND"}'
                    self.send_response(404)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)

            httpd = ThreadingHTTPServer((self.host, self._requested_port), Handler)
            httpd.daemon_threads = True
            self._httpd = httpd
            self._thread = Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.2}, daemon=True, name="maintidoc-metrics")
            self._thread.start()

    def stop(self) -> None:
        with self._lock:
            httpd = self._httpd
            thread = self._thread
            self._httpd = None
            self._thread = None
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()
        if thread is not None:
            thread.join(timeout=2.0)


def metrics_server_from_env(
    environ: Mapping[str, str] | None = None,
    *,
    registry: MetricsRegistry | None = None,
) -> MetricsServer | None:
    env = os.environ if environ is None else environ
    enabled = str(env.get("MAINTIDOC_METRICS_ENABLED", "0")).strip().lower()
    if enabled not in {"1", "true", "yes"}:
        return None
    host = env.get("MAINTIDOC_METRICS_HOST", "127.0.0.1")
    raw_port = env.get("MAINTIDOC_METRICS_PORT", "9108")
    try:
        port = int(raw_port)
    except (TypeError, ValueError):
        raise ValueError("METRICS_INVALID_PORT") from None
    return MetricsServer(registry or _DEFAULT_REGISTRY, host=host, port=port)


_AUTO_SERVER: MetricsServer | None = None
_AUTO_SERVER_LOCK = Lock()


def ensure_metrics_server_started(environ: Mapping[str, str] | None = None) -> MetricsServer | None:
    """Idempotently start the loopback metrics server when opt-in env is set."""
    global _AUTO_SERVER
    with _AUTO_SERVER_LOCK:
        if _AUTO_SERVER is not None:
            return _AUTO_SERVER
        server = metrics_server_from_env(environ, registry=_DEFAULT_REGISTRY)
        if server is None:
            return None
        server.start()
        atexit.register(server.stop)
        _AUTO_SERVER = server
        return _AUTO_SERVER
