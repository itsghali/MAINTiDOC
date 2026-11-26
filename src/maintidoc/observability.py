"""Content-free telemetry. Business data never enters the exporter queue.

No automatic LangChain tracer is enabled: graph nodes use the same safe spans
as custom code. LangSmith receives completed runs through its public SDK.
"""
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from queue import Queue, Empty, Full
from threading import Lock, Thread
from urllib.parse import urlsplit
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
NAMES = frozenset({
    'request.documentary', 'request.legacy', 'session.load', 'session.edit',
    'session.approve', 'retrieval.corpus', 'retrieval.hybrid', 'retrieval.visual',
    'retrieval.encode', 'retrieval.rerank', 'answer.generate', 'answer.verify',
    'ingestion.extract', 'ingestion.process', 'ingestion.extract_and_persist', 'index.prepare',
    'graph.verifier_acces', 'graph.recherche_rag', 'graph.consulter_historique',
    'graph.synthese_reponse', 'graph.verification_references',
    'graph.preparer_brouillon_ticket', 'graph.initialiser', 'graph.stage', 'graph.appel_mcp_historique', 'graph.preparation_ticket',
    'graph.interruption_approbation_humaine',
})
COUNTS = frozenset({'candidate_count', 'result_count', 'index_count', 'page_count',
                    'depth', 'rrf_k', 'timing_available', 'model_calls', 'mcp_calls'})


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
        return _default


@contextmanager
def use_observer(value):
    """Explicit application/test injection; propagates with graph contextvars."""
    token = OVERRIDE.set(value)
    try:
        yield value
    finally:
        OVERRIDE.reset(token)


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
    status: str = 'ok'

    def fingerprint(self, key, value):
        if key == 'runtime_sha256' and isinstance(value,str) and len(value)==64:
            try: int(value,16)
            except ValueError: return
            self.metadata[key]=value

    def session(self, identifier):
        self.reference('session_ref', identifier)

    def reference(self, kind, identifier):
        if kind in {'session_ref', 'generation_ref', 'index_ref'} and isinstance(identifier, str):
            self.metadata[kind] = hmac.new(self.owner._hmac_key,
                identifier.encode(), hashlib.sha256).hexdigest()

    def count(self, **values):
        # Counts only. Arbitrary string values, names, errors and IDs are never accepted.
        for key, value in values.items():
            if key in COUNTS and type(value) in (int, bool) and 0 <= value <= 1_000_000:
                self.metadata[key] = value


def correlation_id():
    current = ACTIVE.get()
    return current.correlation_id if current else None


@contextmanager
def span(name):
    if name not in NAMES:
        raise ValueError('OBSERVABILITY_UNKNOWN_SPAN')
    parent = ACTIVE.get()
    owner = parent.owner if parent else observer()
    run_id = str(uuid4())
    now = datetime.now(timezone.utc)
    order = now.strftime('%Y%m%dT%H%M%S%fZ') + run_id
    sampled = parent.sampled if parent else (
        owner.config.mode != 'off' and random.random() < owner.config.sample_rate)
    current = Span(owner, name, run_id, parent.trace_id if parent else run_id,
                   parent.correlation_id if parent else str(uuid4()),
                   parent.run_id if parent else None,
                   parent.dotted_order + '.' + order if parent else order,
                   now.isoformat(), time.monotonic(), sampled)
    token = ACTIVE.set(current)
    try:
        with _automatic_tracing_disabled():
            yield current
    except BaseException:
        current.status = 'error'
        raise
    finally:
        ACTIVE.reset(token)
        if sampled:
            owner.emit(dict(schema_revision=1, name=name, run_id=run_id, trace_id=current.trace_id,
                            correlation_id=current.correlation_id,
                            parent_run_id=current.parent_run_id, dotted_order=current.dotted_order,
                            start_time=current.start_time, end_time=datetime.now(timezone.utc).isoformat(),
                            duration_ms=(time.monotonic()-current.started)*1000,
                            status=current.status, metadata=dict(owner.versions, **current.metadata)))


def observed(name):
    def decorate(fn):
        @wraps(fn)
        def call(*args, **kwargs):
            with span(name):
                return fn(*args, **kwargs)
        return call
    return decorate


def worker_environment(environment):
    """GPU subprocesses are measured at parent; never give them export credentials."""
    allowed={'PATH','PATHEXT','SYSTEMROOT','WINDIR','SYSTEMDRIVE','COMSPEC','TEMP','TMP',
             'HOME','USERPROFILE','APPDATA','LOCALAPPDATA','PROGRAMFILES','PROGRAMFILES(X86)',
             'NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','PYTHONPATH','PYTHONIOENCODING','PYTHONUTF8',
             'VIRTUAL_ENV','CUDA_VISIBLE_DEVICES','CUDA_MODULE_LOADING','CUDA_DEVICE_ORDER',
             'CUBLAS_WORKSPACE_CONFIG','TOKENIZERS_PARALLELISM','OMP_NUM_THREADS','MKL_NUM_THREADS',
             'OLLAMA_HOST','OLLAMA_MODELS','OLLAMA_KEEP_ALIVE','OLLAMA_MAX_LOADED_MODELS',
             'OLLAMA_NUM_PARALLEL','OLLAMA_FLASH_ATTENTION','OLLAMA_KV_CACHE_TYPE'}
    return {**{k:v for k,v in environment.items() if k.upper() in allowed},
            'HF_HOME':'D:/models/huggingface','HF_HUB_CACHE':'D:/models/huggingface/hub',
            'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TORCH_HOME':'D:/models/torch',
            'SENTENCE_TRANSFORMERS_HOME':'D:/models/sentence-transformers',
            'MAINTIDOC_OBSERVABILITY_MODE': 'off', 'LANGSMITH_TRACING': 'false',
            'MAINTIDOC_NETWORK_PROFILE':'offline-v1',
            'LANGCHAIN_TRACING_V2': 'false'}
