"""Content-free telemetry. Business data never enters the exporter queue.

No automatic LangChain tracer is enabled: graph nodes use the same safe spans
as custom code. LangSmith receives completed runs through its public SDK.
"""
from contextlib import contextmanager, nullcontext
from collections import deque
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from queue import Queue, Empty, Full
from threading import Lock, Thread
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError
from uuid import uuid4
import atexit
import hashlib
import hmac
import secrets
from importlib.metadata import version, PackageNotFoundError
import json
import math
import os
import random
import sys
import time
import warnings

ACTIVE = ContextVar('maintidoc_observation', default=None)
OVERRIDE = ContextVar('maintidoc_observer_override', default=None)
CAPTURE = ContextVar('maintidoc_request_diagnostics', default=None)
NAMES = frozenset({
    'request.documentary', 'request.legacy', 'session.load', 'session.edit',
    'session.approve', 'retrieval.corpus', 'retrieval.hybrid', 'retrieval.visual',
    'retrieval.encode', 'retrieval.rerank', 'answer.generate', 'answer.verify',
    'ingestion.extract', 'ingestion.process', 'ingestion.extract_and_persist', 'index.prepare',
    'graph.verifier_acces', 'graph.recherche_rag', 'graph.consulter_historique',
    'graph.synthese_reponse', 'graph.verification_references',
    'graph.preparer_brouillon_ticket', 'graph.initialiser', 'graph.stage', 'graph.appel_mcp_historique', 'graph.preparation_ticket',
    'graph.interruption_approbation_humaine',
    'request.sources', 'request.integrity', 'request.authorization', 'request.corpus_reauthorization', 'request.corpus_revision_check', 'request.revision_active', 'request.finalize',
    'request.runtime_stamp', 'request.session_start', 'request.prompt_config',
    'request.graph_setup', 'request.graph_invoke', 'request.session_finish',
    'request.artifacts', 'request.session_cleanup', 'request.service_binding',
    'request.service_guard', 'request.service_construct', 'request.service_configuration',
    'request.integrity_local_pdf', 'request.integrity_report', 'request.integrity_pdf',
    'request.integrity_records', 'request.integrity_active', 'request.integrity_profile',
    'request.integrity_visual_citation',
    'rehearsal.backend_identity',
    'runtime.manifest', 'runtime.manifest_check', 'runtime.database_lock', 'runtime.gpu_file_lock',
    'runtime.cpu_worker', 'runtime.cuda_worker', 'runtime.worker_reply', 'runtime.worker_configuration',
    'retrieval.qdrant.hybrid', 'retrieval.qdrant.dense', 'retrieval.qdrant.raw',
    'retrieval.qdrant.normalized', 'retrieval.qdrant.bilingual', 'retrieval.qdrant.focus', 'retrieval.qdrant.verify',
    'retrieval.qdrant.identifiers',
    'retrieval.fusion', 'retrieval.context', 'retrieval.artifacts', 'retrieval.element_report',
    'ollama.version', 'ollama.tags', 'ollama.residency', 'ollama.model_check',
    'ollama.ensure', 'ollama.admission', 'ollama.prepare', 'ollama.preload', 'ollama.generate', 'ollama.verify', 'ollama.verify_coverage',
    'ollama.unload', 'ollama.request', 'storage.request',
    'http.request', 'auth.session_resolve', 'auth.keycloak_introspect', 'auth.token_validate', 'auth.authorization',
    'auth.authorization_local', 'auth.session_db_read', 'auth.session_decrypt',
    'auth.keycloak_jwks', 'auth.jwks_read', 'auth.policy_read', 'auth.token_signature',
    'job.reserve', 'job.queue_wait', 'job.execute', 'job.readiness_wait',
    'runtime.memory_admission', 'runtime.prewarm',
    'conversation.submit', 'conversation.reload',
    'conversation.turn_read', 'session.checkpoint_verify', 'session.connect',
    'storage.postgres_connect', 'storage.generation_permission', 'storage.index_permission',
    'storage.minio_get', 'storage.minio_stat',
    'storage.minio_read', 'storage.postgres_query', 'storage.qdrant_search',
    'worker.create', 'worker.torch_import', 'worker.model_load',
    'citation.validate', 'request.health', 'request.runtime_status',
})
COUNTS = frozenset({'candidate_count', 'result_count', 'index_count', 'page_count',
                    'depth', 'rrf_k', 'timing_available', 'model_calls', 'mcp_calls',
                    'worker_reused', 'cache_hits', 'cache_misses', 'rerank_count',
                    'http_status', 'turn_count',
                    'admission_warm', 'admission_warming', 'admission_degraded',
                    'memory_admitted', 'memory_refused', 'memory_measured',
                    'citations_verified', 'citations_total', 'reranker_degraded'})
SPAN_TAG_ALLOWLIST = {
    'route': frozenset({'documentary', 'maintenance', 'photo', 'http', 'unknown'}),
    'decision': frozenset({'answer', 'answered', 'clarify', 'abstain', 'refused', 'error'}),
}
MEASUREMENTS = frozenset({
    'load_duration_ns', 'prompt_eval_duration_ns', 'eval_duration_ns', 'total_duration_ns',
    'prompt_eval_count', 'eval_count', 'eval_tokens_per_second', 'model_loading_seconds', 'inference_api_seconds',
    'worker_seconds', 'worker_startup_seconds', 'total_seconds', 'peak_allocated_bytes', 'idle_allocated_bytes',
    'idle_reserved_bytes', 'h2d_seconds', 'd2h_seconds', 'gpu_lock_wait_seconds',
    'resident_vram_bytes', 'resident_total_bytes', 'context_length',
    'process_creation_seconds', 'python_pre_module_seconds', 'worker_module_import_seconds',
    'worker_environment_setup_seconds', 'torch_import_seconds', 'torch_configuration_seconds',
    'request_encode_seconds', 'request_pipe_write_seconds', 'request_decode_seconds',
    'worker_reply_wait_seconds', 'reply_encode_seconds', 'reply_pipe_seconds',
    'runtime_versions_seconds', 'asset_identity_seconds',
    'queue_wait_seconds', 'cold_load_seconds',
    'readiness_wait_seconds', 'commit_available_bytes', 'commit_required_bytes',
    'commit_headroom_bytes', 'physical_available_bytes', 'commit_deficit_bytes',
    'worker_private_bytes', 'worker_working_set_bytes', 'worker_peak_commit_bytes',
    'worker_page_fault_count', 'cpu_threads', 'cpu_interop_threads', 'rerank_batch_size',
    'cpu_performance_requested', 'cpu_selected_cores',
    'torch_import_cpu_seconds', 'torch_import_read_bytes', 'torch_import_page_faults',
    'asset_load_cpu_seconds', 'asset_load_read_bytes', 'asset_load_page_faults',
    'inference_cpu_seconds', 'inference_read_bytes', 'inference_page_faults',
})
EXCEPTIONS = frozenset({
    'IngestionError', 'SecurityError', 'HTTPError', 'URLError', 'TimeoutError',
    'ConnectionTimeout', 'ConnectionRefusedError', 'ConnectionResetError', 'RemoteDisconnected',
    'IncompleteRead', 'BrokenPipeError', 'PermissionError', 'FileNotFoundError',
    'JSONDecodeError', 'UnicodeDecodeError', 'ValidationError', 'ValueError', 'TypeError',
    'KeyError', 'RuntimeError', 'OperationalError', 'Timeout', 'Empty', 'OutOfMemoryError',
    'OSError', 'KeyboardInterrupt',
})
CATEGORIES = {
    'MODEL_UNAVAILABLE': 'model_unavailable', 'STORAGE_UNAVAILABLE': 'storage_unavailable',
    'CPU_FALLBACK_REFUSED': 'residency_refused', 'RESOURCE_LIMIT': 'resource_limit',
    'ACCESS_DENIED': 'authorization_denied', 'CONSISTENCY_FAILED': 'integrity_failure',
    'OUTBOUND_DENIED': 'outbound_denied', 'INVALID_RESPONSE': 'invalid_response',
    'INVALID_REQUEST': 'invalid_request', 'DOCUMENT_NOT_INDEXED': 'document_not_indexed',
    'UNSUPPORTED_CITATION': 'unsupported_citation', 'INVALID_CONFIG': 'configuration_failure',
    'PHOTO_CLARIFICATION_REQUIRED': 'photo_clarification_required',
    'SENSITIVE_DATA': 'sensitive_data', 'UNTRUSTED_DATA': 'untrusted_data',
    'ENCODING_FAILED': 'encoding_failed', 'DOCKER_IDENTITY_QUERY_FAILED': 'backend_identity_query_failed',
    'REHEARSAL_DOCKER_UNAVAILABLE': 'backend_unavailable',
}
OLLAMA_FAILURE_CATEGORIES = frozenset({
    'missing_model', 'insufficient_memory', 'runner_allocation_assertion', 'runner_startup_failure',
})


def describe_failure(error):
    """Names and numbers only. Never serialize exception messages or backend bodies."""
    kind = type(error).__name__
    reason = error.reason if isinstance(error, URLError) and not isinstance(error, HTTPError) else error
    cause = type(reason).__name__
    diagnostic = {'exception_class': kind if kind in EXCEPTIONS else 'Other'}
    if reason is not error and cause in EXCEPTIONS:
        diagnostic['cause_class'] = cause
    if isinstance(error, HTTPError):
        if type(error.code) is int and 100 <= error.code <= 599:
            diagnostic['http_status'] = error.code
        category = 'http_error'
    elif cause in {'TimeoutError', 'ConnectionTimeout', 'Timeout', 'Empty'}:
        category = 'timeout'
    elif isinstance(error, URLError) or cause in {'ConnectionRefusedError', 'ConnectionResetError', 'RemoteDisconnected'}:
        category = 'transport_failure'
    elif kind in {'JSONDecodeError', 'UnicodeDecodeError', 'ValidationError'}:
        category = 'invalid_response'
    elif isinstance(error, PermissionError):
        category = 'permission_denied'
    elif isinstance(error, FileNotFoundError):
        category = 'missing_file'
    else:
        code = getattr(error, 'code', None)
        category = CATEGORIES.get(code, 'operation_failed') if isinstance(code, str) else 'operation_failed'
        reason = getattr(error, 'reason', None)
        if isinstance(reason, str):
            from maintidoc.ingestion.model import CONSISTENCY_REASONS
            if reason in CONSISTENCY_REASONS:
                diagnostic['reason'] = reason
    diagnostic['category'] = category
    return diagnostic


class RequestDiagnostics:
    def __init__(self, tracked=(), *, all_passages=False):
        self._events = deque(maxlen=4096)
        self._lock = Lock()
        self._total = 0
        self.started = time.perf_counter()
        self._tracked = {key: position for position, key in enumerate(tracked, 1)}
        self._all_passages = all_passages
        self._passages = deque(maxlen=256)
        self._passage_stages = 0

    def record(self, event):
        with self._lock:
            self._events.append(event)
            self._total += 1

    def snapshot(self):
        with self._lock:
            return dict(schema_revision=3, dropped=self._total - len(self._events),
                        stages=list(self._events), tracked_passages=list(self._passages),
                        dropped_passage_stages=self._passage_stages - len(self._passages))

    def track(self, stage, payloads, scores=None):
        if not self._tracked and not self._all_passages:
            return
        hits = []
        dropped = 0
        identity_fields = ('source_sha256', 'document_id', 'version', 'generation_id', 'index_id', 'element_id', 'page')
        for rank, payload in enumerate(payloads, 1):
            ordinal = self._tracked.get((payload.get('source_sha256'), payload.get('element_id')))
            if ordinal is None and not self._all_passages:
                continue
            if len(hits) >= 256:
                dropped += 1
                continue
            excerpt = payload.get('text', '')
            entry = dict(rank=rank, characters=len(excerpt), sha256=hashlib.sha256(excerpt.encode()).hexdigest())
            if ordinal is not None:
                entry['target'] = ordinal
            if scores is not None and (score := scores[rank - 1]) is not None:
                if type(score) in (int, float) and math.isfinite(score):
                    entry['score'] = score
            if self._all_passages:
                entry.update({key: payload[key] for key in identity_fields if key in payload})
            hits.append(entry)
        with self._lock:
            self._passages.append(dict(stage=stage, hits=hits, **({'dropped': dropped} if dropped else {})))
            self._passage_stages += 1


@contextmanager
def capture_request_diagnostics(*, tracked=(), all_passages=False):
    """Opt-in in-process capture, independent of local and external exporters."""
    capture = RequestDiagnostics(tracked, all_passages=all_passages)
    token = CAPTURE.set(capture)
    try:
        yield capture
    finally:
        CAPTURE.reset(token)


def track_passages(stage, payloads, *, scores=None):
    if (capture := CAPTURE.get()) is not None:
        capture.track(stage, payloads, scores)


@dataclass(frozen=True)
class Config:
    mode: str = 'off'
    directory: Path = Path(__file__).resolve().parents[2] / 'data/observability'
    endpoint: str = ''
    project: str = ''
    api_key: str = field(default='', repr=False)
    workspace: str = ''
    hmac_key: str = field(default='', repr=False)
    sample_rate: float = 1.0
    max_events: int = 10000
    max_bytes: int = 10_000_000
    queue_size: int = 256

    def __post_init__(self):
        if self.mode not in {'off', 'local', 'langsmith'}:
            raise ValueError('OBSERVABILITY_INVALID_MODE')
        if not math.isfinite(self.sample_rate) or not 0 <= self.sample_rate <= 1:
            raise ValueError('OBSERVABILITY_INVALID_SAMPLING')
        if any(type(n) is not int or n < 1 for n in (self.max_events, self.max_bytes, self.queue_size)):
            raise ValueError('OBSERVABILITY_INVALID_LIMIT')
        if self.mode == 'langsmith':
            u = urlsplit(self.endpoint)
            if (u.scheme != 'https' or not u.hostname or u.username or u.password
                    or u.query or u.fragment or u.path not in {'', '/'}
                    or not self.api_key.strip() or not self.project.strip()):
                raise ValueError('OBSERVABILITY_DESTINATION_REQUIRED')

    @classmethod
    def from_env(cls):
        return cls(mode=os.getenv('MAINTIDOC_OBSERVABILITY_MODE', 'off'),
                   directory=Path(os.getenv('MAINTIDOC_OBSERVABILITY_DIR', str(cls.directory))),
                   endpoint=os.getenv('LANGSMITH_ENDPOINT', ''),
                   project=os.getenv('LANGSMITH_PROJECT', ''),
                   api_key=os.getenv('LANGSMITH_API_KEY', ''),
                   workspace=os.getenv('LANGSMITH_WORKSPACE_ID', ''),
                   hmac_key=os.getenv('MAINTIDOC_OBSERVABILITY_HMAC_KEY', ''),
                   sample_rate=float(os.getenv('LANGSMITH_TRACING_SAMPLING_RATE', '1')),
                   max_events=int(os.getenv('MAINTIDOC_OBSERVABILITY_MAX_EVENTS', '10000')),
                   max_bytes=int(os.getenv('MAINTIDOC_OBSERVABILITY_MAX_BYTES', '10000000')))


def _automatic_tracing_disabled():
    # Pure ingestion/offline metrics do not require importing the optional SDK.
    if 'langsmith.run_helpers' not in sys.modules:
        return nullcontext()
    from langsmith import tracing_context
    return tracing_context(enabled=False)


def _client(config):
    from langsmith import Client
    from urllib3.util.retry import Retry
    return Client(api_url=config.endpoint, api_key=config.api_key,
                  workspace_id=config.workspace or None, auto_batch_tracing=False,
                  hide_inputs=True, hide_outputs=True, omit_traced_runtime_info=True,
                  tracing_sampling_rate=1.0, timeout_ms=(1000, 1000),
                  retry_config=Retry(total=0), disable_prompt_cache=True)


class Observer:
    def __init__(self, config=Config(), client_factory=_client):
        self.config = config
        self._factory = client_factory
        self._hmac_key = config.hmac_key.encode() if config.hmac_key else secrets.token_bytes(32)
        self.versions = {}
        for name in ('langsmith', 'langchain-core', 'langgraph'):
            try: self.versions[name.replace('-', '_') + '_version'] = version(name)
            except PackageNotFoundError: pass
        self.versions['strategy'] = 'bge-m3+bm25/rrf/bge-reranker-v2-m3'
        try:
            source = Path(__file__).parent
            files = sorted((source/'assistant').glob('*.py')) + [Path(__file__)]
            self.versions['code_sha256'] = hashlib.sha256(b''.join(p.read_bytes() for p in files)).hexdigest()
            prompts=sorted((source.parents[1]/'prompts').glob('*.yaml'))
            if prompts: self.versions['prompts_sha256']=hashlib.sha256(b''.join(p.read_bytes() for p in prompts)).hexdigest()
        except OSError: pass
        self._lock = Lock()
        self._queue = Queue(maxsize=config.queue_size)
        self._thread = None
        self._closed = False
        self.accepted = self.dropped = self.failed = 0

    def emit(self, event):
        """Only internal, already filtered event envelopes reach this seam."""
        if self.config.mode == 'off':
            return
        with self._lock:
            if self._closed or self.accepted >= self.config.max_events:
                self.dropped += 1
                return
            if self.config.mode == 'local':
                try:
                    folder = self.config.directory
                    folder.mkdir(parents=True, exist_ok=True)
                    # Per-process file, bounded across restarts by its existing size.
                    path = folder / f'traces-{os.getpid()}.jsonl'
                    raw = (json.dumps(event, separators=(',', ':')) + '\n').encode()
                    if path.exists() and path.stat().st_size + len(raw) > self.config.max_bytes:
                        self.dropped += 1
                        return
                    if len(raw) > self.config.max_bytes:
                        self.dropped += 1
                        return
                    with path.open('ab') as out:
                        out.write(raw)
                    self.accepted += 1
                except OSError:
                    self.failed += 1
                return
            try:
                self._queue.put_nowait(event)
                self.accepted += 1
                if self._thread is None:
                    self._thread = Thread(target=self._export, daemon=True,
                                          name='maintidoc-safe-traces')
                    self._thread.start()
            except (Full, RuntimeError):
                self.dropped += 1

    def _export(self):
        client = None
        try:
            client = self._factory(self.config)
            while True:
                try:
                    event = self._queue.get(timeout=0.1)
                except Empty:
                    if self._closed:
                        break
                    continue
                try:
                    client.create_run(name=event['name'], inputs={}, outputs={},
                        run_type='chain', project_name=self.config.project,
                        id=event['run_id'], trace_id=event['trace_id'],
                        parent_run_id=event['parent_run_id'], dotted_order=event['dotted_order'],
                        start_time=datetime.fromisoformat(event['start_time']),
                        end_time=datetime.fromisoformat(event['end_time']),
                        error='OPERATION_FAILED' if event['status'] == 'error' else None,
                        extra={'metadata': dict(event['metadata'], duration_ms=event['duration_ms'],
                                                 correlation_id=event['correlation_id'], schema_revision=1)},
                        tags=['app:maintidoc', 'phase:3', 'profile:content-free'])
                except Exception:
                    self.failed += 1
                finally:
                    self._queue.task_done()
        except Exception:
            self.failed += 1
            # Initialization failure is terminal; future events must not fill a dead queue.
            self._closed = True
        finally:
            if client is not None:
                try:
                    client.close(timeout=0.2)
                except Exception:
                    self.failed += 1

    def close(self, timeout=0.5):
        with self._lock:
            self._closed = True
        if self._thread is not None:
            self._thread.join(timeout=max(0, min(timeout, 2)))
        # A blocked exporter may finish its current bounded request; discard pending work.
        if self._thread is not None and self._thread.is_alive():
            while True:
                try:
                    self._queue.get_nowait(); self._queue.task_done(); self.dropped += 1
                except Empty:
                    break


_default = None
_default_lock = Lock()


def observer():
    if (override := OVERRIDE.get()) is not None:
        return override
    global _default
    with _default_lock:
        if _default is None:
            try:
                config = Config.from_env()
            except (ValueError, TypeError):
                warnings.warn('OBSERVABILITY_CONFIGURATION_INVALID_EXPORT_DISABLED', RuntimeWarning)
                config = Config()
            _default = Observer(config)
            atexit.register(_default.close)
            try:
                from maintidoc.metrics import ensure_metrics_server_started
                ensure_metrics_server_started()
            except Exception:
                warnings.warn('OBSERVABILITY_METRICS_SERVER_FAILED_DISABLED', RuntimeWarning)
        return _default


@contextmanager
def use_observer(value):
    """Explicit application/test injection; propagates with graph contextvars."""
    token = OVERRIDE.set(value)
    try:
        yield value
    finally:
        OVERRIDE.reset(token)


def pseudonymize_subject(subject, hmac_key):
    """Return a deterministic HMAC-SHA256 pseudonym for a subject identifier."""
    if not isinstance(subject, str) or not subject:
        raise ValueError('OBSERVABILITY_INVALID_SUBJECT')
    key = hmac_key.encode() if isinstance(hmac_key, str) else hmac_key
    if not key:
        raise ValueError('OBSERVABILITY_HMAC_KEY_REQUIRED')
    return hmac.new(key, ('subject:' + subject).encode('utf-8'), hashlib.sha256).hexdigest()


@dataclass
class Span:
    owner: Observer
    name: str
    run_id: str
    trace_id: str
    correlation_id: str
    parent_run_id: str | None
    dotted_order: str
    start_time: str
    started: float
    sampled: bool
    metadata: dict = field(default_factory=dict)
    tags: dict = field(default_factory=dict)
    status: str = 'ok'
    failure: dict | None = None

    def tag(self, **values):
        """Bounded low-cardinality enum tags only; free text is rejected silently."""
        for key, value in values.items():
            allowed = SPAN_TAG_ALLOWLIST.get(key)
            if allowed is not None and isinstance(value, str) and value in allowed:
                self.tags[key] = value

    def fingerprint(self, key, value):
        if key == 'runtime_sha256' and isinstance(value,str) and len(value)==64:
            try: int(value,16)
            except ValueError: return
            self.metadata[key]=value

    def session(self, identifier):
        self.reference('session_ref', identifier)

    def subject(self, identifier):
        self.reference('subject_ref', identifier)

    def reference(self, kind, identifier):
        if kind in {'session_ref', 'generation_ref', 'index_ref', 'subject_ref'} and isinstance(identifier, str):
            payload = ('subject:' + identifier) if kind == 'subject_ref' else identifier
            self.metadata[kind] = hmac.new(self.owner._hmac_key,
                payload.encode(), hashlib.sha256).hexdigest()

    def count(self, **values):
        # Counts only. Arbitrary string values, names, errors and IDs are never accepted.
        for key, value in values.items():
            if key in COUNTS and type(value) in (int, bool) and 0 <= value <= 1_000_000:
                self.metadata[key] = value

    def measure(self, **values):
        for key, value in values.items():
            if key in MEASUREMENTS and type(value) in (int, float) and 0 <= value <= 10**16:
                self.metadata[key] = value

    def inner_failure(self, error):
        self.failure = describe_failure(error)

    def ollama_failure(self, error, category):
        self.inner_failure(error)
        if category in OLLAMA_FAILURE_CATEGORIES:
            self.failure['category'] = category


def correlation_id():
    current = ACTIVE.get()
    return current.correlation_id if current else None


@contextmanager
def span(name, *, correlation_id_override=None):
    if name not in NAMES:
        raise ValueError('OBSERVABILITY_UNKNOWN_SPAN')
    parent = ACTIVE.get()
    owner = parent.owner if parent else observer()
    run_id = str(uuid4())
    now = datetime.now(timezone.utc)
    order = now.strftime('%Y%m%dT%H%M%S%fZ') + run_id
    sampled = parent.sampled if parent else (
        owner.config.mode != 'off' and random.random() < owner.config.sample_rate)
    corr_id = (
        correlation_id_override
        if (isinstance(correlation_id_override, str) and len(correlation_id_override) == 36)
        else (parent.correlation_id if parent else str(uuid4()))
    )
    current = Span(owner, name, run_id, parent.trace_id if parent else run_id,
                   corr_id,
                   parent.run_id if parent else None,
                   parent.dotted_order + '.' + order if parent else order,
                   now.isoformat(), time.perf_counter(), sampled)
    token = ACTIVE.set(current)
    error_code = None
    try:
        from maintidoc.metrics import on_span_start
        on_span_start(name)
    except Exception:
        pass
    try:
        with _automatic_tracing_disabled():
            yield current
    except BaseException as error:
        current.status = 'error'
        raw_code = getattr(error, 'code', None)
        if isinstance(raw_code, str):
            error_code = raw_code
        if current.failure is None:
            current.failure = describe_failure(error)
        raise
    finally:
        ACTIVE.reset(token)
        duration = (time.perf_counter()-current.started)*1000
        try:
            from maintidoc.metrics import on_span_end
            on_span_end(
                name,
                duration_ms=duration,
                status=current.status,
                metadata=current.metadata,
                tags=current.tags,
                error_code=error_code,
            )
        except Exception:
            pass
        if (capture := CAPTURE.get()) is not None:
            capture.record(dict(operation=name, elapsed_ms=duration,
                                start_ms=(current.started - capture.started)*1000, status=current.status,
                                failure=current.failure, measurements={
                                    key: value for key, value in current.metadata.items()
                                    if key in COUNTS or key in MEASUREMENTS
                                }))
        if sampled:
            event_meta = dict(owner.versions, **current.metadata)
            if current.status == 'error' and isinstance(current.failure, dict):
                safe_failure = {k: current.failure[k] for k in ('exception_class', 'cause_class', 'category', 'reason', 'http_status') if k in current.failure}
                if safe_failure:
                    event_meta['failure'] = safe_failure
            owner.emit(dict(schema_revision=1, name=name, run_id=run_id, trace_id=current.trace_id,
                            correlation_id=current.correlation_id,
                            parent_run_id=current.parent_run_id, dotted_order=current.dotted_order,
                            start_time=current.start_time, end_time=datetime.now(timezone.utc).isoformat(),
                            duration_ms=duration,
                            status=current.status, metadata=event_meta))


def observed(name):
    def decorate(fn):
        @wraps(fn)
        def call(*args, **kwargs):
            with span(name):
                return fn(*args, **kwargs)
        return call
    return decorate


def worker_environment(environment):
    """Model subprocesses never receive export credentials."""
    from maintidoc.config import (
        RuntimeSettings,
        subprocess_configuration,
    )

    configuration = subprocess_configuration(environment)
    runtime = RuntimeSettings.from_environment(configuration)
    allowed={'PATH','PATHEXT','SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','TEMP','TMP',
             'HOME','USERPROFILE','APPDATA','LOCALAPPDATA','PROGRAMFILES','PROGRAMFILES(X86)',
             'NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','PYTHONPATH','PYTHONIOENCODING','PYTHONUTF8',
             'VIRTUAL_ENV','CUDA_VISIBLE_DEVICES','CUDA_MODULE_LOADING','CUDA_DEVICE_ORDER',
             'CUBLAS_WORKSPACE_CONFIG','TOKENIZERS_PARALLELISM','OMP_NUM_THREADS','MKL_NUM_THREADS',
             'OLLAMA_HOST','OLLAMA_MODELS','OLLAMA_KEEP_ALIVE','OLLAMA_MAX_LOADED_MODELS',
             'OLLAMA_NUM_PARALLEL','OLLAMA_FLASH_ATTENTION','OLLAMA_KV_CACHE_TYPE',
             # R1-B: the CPU worker rechecks the same measured admission policy.
             'MAINTIDOC_MEMORY_HEADROOM_GB','MAINTIDOC_MEMORY_COSTS_FILE'}
    return {**{k:v for k,v in environment.items() if k.upper() in allowed},
            **configuration,
            **runtime.offline_environment(),
            'MAINTIDOC_OBSERVABILITY_MODE': 'off', 'MAINTIDOC_METRICS_ENABLED': '0',
            'LANGSMITH_TRACING': 'false',
            'MAINTIDOC_NETWORK_PROFILE':'offline-v1',
            'LANGCHAIN_TRACING_V2': 'false'}
