from maintidoc.assistant.generation_policy import load_candidate_reviewer, validate_review_policy
from maintidoc.assistant.reference_guard import build_catalogue_rows, validate_reference_claims
"""Local live-store RAG adapter with explicit evidence, support checks and CUDA phases."""
from maintidoc.observability import observed, span, ACTIVE, correlation_id, worker_environment
from maintidoc.security.artifacts import PRIVATE,write_text,write_bytes
import base64
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
import unicodedata
import urllib.request
from urllib.error import HTTPError
import uuid
import atexit
import email
import queue
import threading
from contextlib import contextmanager, ExitStack
from contextvars import ContextVar
import psycopg

from manual_import import ROOT, ManualImportError
from manual_processing import SUBJECT, current_document, job_directory, process, ready_service, state
import manual_processing as _processing
import sys
from image_import import read_registered_image, registered_images
from maintidoc.ingestion.model import IngestionError, canonical, digest
from maintidoc.indexing.vectors import COLLECTIONS, selector
from maintidoc.indexing.model import vector_hash
from maintidoc.assistant.retrieval import search, rerank
from maintidoc.assistant.rerank_representation import reranker_text
from maintidoc.assistant.context_packing import (
    contextual_manifest, pack_texts, section_fields, prompt_source
)
from maintidoc.assistant.context import select_context, aligned_text_neighbors
from maintidoc.assistant.worker import ERROR_CODES, diagnostic
from maintidoc.assistant.runtime_manifest import request_models, verified_runtime_models
from maintidoc.assistant.a3_quality import (
    distance_quote_choices, distance_range_question, exact_quote_choices, frequency_question,
    may_retry_generation, validate_distance_citations, validate_frequency_answer,
)
from maintidoc.assistant.grounding import (NO_SUPPORT, PHOTO_UNKNOWN, CONFLICT, OUT_OF_ROLE, CLARIFICATIONS,
    normalized, validate_packet, validate_answer, safe_response, review_schema, apply_review,
    parse_message, receipt, check_receipt, authorize_packet, one_pixel_photo, physical_control_request, load_prompts)

OLLAMA = 'http://127.0.0.1:11435'
MODEL = 'qwen3.5:4b-q8_0'
GPU_LOCK = 'D:/models/locks/maintidoc-gpu.lock'
QWEN_RETAINED = threading.Event()
CANDIDATE_RETRIEVAL = os.environ.get("MAINTIDOC_CANDIDATE_RETRIEVAL") == "1"
# Opt-in local experimental preview; normal application behavior is unchanged.
if os.environ.get("MAINTIDOC_GENERIC_PREVIEW") == "1":
    CANDIDATE_GENERIC_RANKING = True
    CANDIDATE_COMPACT_DOCUMENTARY = True
    CANDIDATE_PARALLEL_SOURCE_READS = True
    CANDIDATE_LINKED_QUOTES = True
QWEN_FIRST = os.environ.get("MAINTIDOC_QWEN_FIRST", "1") == "1"
PATHS = dict(bge='D:/models/embeddings/bge-m3', clip='D:/models/visual_encoders/clip-vit-base-patch32',
             clip_text='D:/models/huggingface/hub/models--sentence-transformers--clip-ViT-B-32-multilingual-v1/snapshots/58edf8cada9e398793dca955574a48cbb7f18be2',
             reranker='D:/models/huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e')
WORKER_DIAGNOSTICS = ContextVar('maintidoc_worker_diagnostics', default=None)

@observed('request.service_binding')
def service(document, initialize=False):
    """Reuse only constructed local-owner adapters within one guarded request."""
    from maintidoc.assistant.service_bindings import bindings_for
    scope = bindings_for(sys.modules[__name__])
    def construct():
        with span('request.service_construct'):
            return _processing.service(document, initialize=True) if initialize else _processing.service(document)
    if (os.environ.get('MAINTIDOC_GENERIC_PREVIEW') != '1'
            or scope is None or initialize):
        return construct()

    def signature():
        with span('request.service_configuration'):
            if SUBJECT != _processing.SUBJECT:
                raise IngestionError('ACCESS_DENIED')
            return (_processing.service_binding_stamp(), _processing.service,
                    _processing.service_at, SUBJECT, _processing.GROUP)

    from maintidoc.ingestion.model import Principal
    index, hit = scope.resolve(document['sha256'], int(document['pages']), signature, construct)
    if index.ingestion.principals != {
            SUBJECT: Principal(frozenset({_processing.GROUP}), True),
            'denied': Principal(frozenset({'other'}))}:
        raise IngestionError('ACCESS_DENIED')
    ACTIVE.get().count(cache_hits=int(hit), cache_misses=int(not hit))
    return index



@contextmanager
def capture_worker_diagnostic():
    """Opt-in, request-local capture for the operator pilot."""
    captured = []
    token = WORKER_DIAGNOSTICS.set(captured)
    try:
        yield captured
    finally:
        WORKER_DIAGNOSTICS.reset(token)


def report_worker_failure(operation, exception_class, code, **details):
    captured = WORKER_DIAGNOSTICS.get()
    if captured is not None and not captured:
        captured.append(diagnostic(operation, exception_class, code, **details))


def protocol_failure(operation, exception_class='IngestionError', code='ENCODING_FAILED'):
    report_worker_failure(operation, exception_class, code)
    return IngestionError(code)


def worker_paths(configured_paths, versions):
    """Use the configured model-runtime libraries, excluding unrelated app packages.

    Keep D:/models library roots and the first configured distribution for each
    pinned runtime version. Libraries (e.g. torchvision) may live on C:, weights
    still use explicit D: paths. Do not rewrite historical environment metadata.
    """
    paths = list(dict.fromkeys(configured_paths.split(os.pathsep)))
    from maintidoc.config import get_runtime_settings
    model_root = get_runtime_settings().model_root
    selected = {p for p in paths if Path(p).resolve().is_relative_to(model_root)}
    for name, expected in versions:
        found = False
        for root in paths:
            for metadata in Path(root).glob(name.replace('-', '_') + '-*.dist-info/METADATA'):
                info = email.message_from_bytes(metadata.read_bytes())
                if info['Name'].lower().replace('_', '-') != name.lower().replace('_', '-'):
                    continue
                if info['Version'] != expected:
                    raise IngestionError('MODEL_UNAVAILABLE')
                selected.add(root)
                found = True
                break
            if found:
                break
        if not found:
            raise IngestionError('MODEL_UNAVAILABLE')
    return [p for p in paths if p in selected]


class WorkerClient:
    """One local helper, CPU-resident cached weights and CUDA-only neural forwards."""
    def __init__(self, profile, *, asset_probe=False):
        python, pythonpath, versions, _private = profile[:4]
        placement = profile[4] if len(profile) >= 5 else 'cuda'
        if len(profile) not in (4, 5, 6) or placement not in {'cuda','cpu_fp32'}:
            raise IngestionError('INVALID_CONFIG')
        if asset_probe and placement != 'cpu_fp32':
            raise IngestionError('INVALID_CONFIG')

        from maintidoc.config import subprocess_configuration_stamp

        try:
            stamp = subprocess_configuration_stamp()

            if len(profile) == 6 and profile[5] != stamp:
                raise ValueError("Stale worker configuration.")

        except (ValueError, TypeError, OSError, RuntimeError):
            raise IngestionError('INVALID_CONFIG') from None
        module = (
            'maintidoc.assistant.cpu_worker'
            if placement == 'cpu_fp32'
            else 'maintidoc.assistant.worker'
        )
        self.profile = profile
        self.lines = queue.Queue()
        self.used = False
        self.sender = None
        try:
            paths = worker_paths(pythonpath, versions)
        except Exception as error:
            report_worker_failure('runtime_configuration', type(error).__name__, 'MODEL_UNAVAILABLE')
            raise
        self.runtime = dict(python=python, library_paths=paths, versions=dict(versions))
        try:
            env = worker_environment(dict(
                os.environ,
                **dict(stamp),
                PYTHONPATH=os.pathsep.join([str(ROOT/'src'), *paths])
            ))
        except (ValueError, TypeError, OSError, RuntimeError):
            raise IngestionError('INVALID_CONFIG') from None
        if placement == 'cpu_fp32':
            env['CUDA_VISIBLE_DEVICES'] = '-1'
            self.runtime['placement'] = placement
        # A persistent subprocess has no request-owned log destination.
        self.launch_started = time.perf_counter()
        try:
            self.process = subprocess.Popen(
                [python, '-B', '-u', '-m', module, '--asset-probe' if asset_probe else '--serve'],
                env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding='utf-8', creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        except OSError as error:
            report_worker_failure('process_start', type(error).__name__, 'MODEL_UNAVAILABLE')
            raise
        self.launch_returned = time.perf_counter()
        self.reader = threading.Thread(target=self.read_lines, daemon=True)
        self.reader.start()

    def read_lines(self):
        try:
            while line := self.process.stdout.readline():
                self.lines.put(line)
                del line
        except (OSError, UnicodeError) as error:
            self.lines.put(diagnostic('read_reply', type(error).__name__, 'ENCODING_FAILED'))
        finally:
            self.lines.put(None)

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.process.kill();self.process.wait(timeout=5)
        if self.sender is not None:
            self.sender.join()
        self.reader.join()
        try:
            self.process.stdin.close()
        except OSError:
            pass  # Child already exited with buffered input pending.
        self.process.stdout.close()

    def call(self,payload, *, wait_check=None):
        request_id = uuid.uuid4().hex
        started = time.perf_counter()
        wire = json.dumps(dict(request_id=request_id, payload=payload), ensure_ascii=True) + '\n'
        timings = {'request_encode_seconds': time.perf_counter() - started}

        def send():
            try:
                writing = time.perf_counter()
                self.process.stdin.write(wire)
                self.process.stdin.flush()
                timings['request_pipe_write_seconds'] = time.perf_counter() - writing
            except (OSError, ValueError) as error:
                self.lines.put(diagnostic('write_request', type(error).__name__, 'ENCODING_FAILED'))

        # The same deadline covers a worker that stops reading stdin and one
        # that accepts the request but never returns an answer.
        self.sender = threading.Thread(target=send, daemon=True)
        self.sender.start()
        waiting = time.perf_counter()
        deadline = waiting + 300
        try:
            if wait_check is None:
                line = self.lines.get(timeout=300)
            else:
                while True:
                    wait_check()
                    remaining = deadline - time.perf_counter()
                    if remaining <= 0:
                        raise queue.Empty
                    try:
                        line = self.lines.get(timeout=min(remaining, .5))
                    except queue.Empty:
                        continue
                    break
            received = time.perf_counter()
            if line is None:
                raise protocol_failure('read_reply')
            if isinstance(line, dict):
                raise protocol_failure(line['operation'], line['exception_class'])
            reply = json.loads(line)
        except queue.Empty:
            raise protocol_failure('reply_timeout', 'Empty', 'RESOURCE_LIMIT') from None
        except ValueError as error:
            raise protocol_failure('decode_reply', type(error).__name__) from None
        self.sender.join(timeout=5)
        if self.sender.is_alive():
            raise protocol_failure('reply_timeout', code='RESOURCE_LIMIT')
        self.sender = None
        if not isinstance(reply, dict) or reply.get('request_id') != request_id:
            raise protocol_failure('correlate_reply')
        result = reply.get('result')
        if not isinstance(result, dict) or ('error' not in result and not isinstance(result.get('execution'), dict)):
            raise protocol_failure('validate_reply')
        protocol = reply.get('protocol')
        if isinstance(protocol, dict) and isinstance(result.get('execution'), dict):
            execution = result['execution']
            execution.update(timings, worker_reply_wait_seconds=received - waiting)
            for field in ('request_decode_seconds', 'reply_encode_seconds'):
                if type(protocol.get(field)) in (int, float):
                    execution[field] = protocol[field]
            encoded = protocol.get('child_reply_encoded_at')
            if type(encoded) in (int, float) and waiting <= encoded <= received:
                execution['reply_pipe_seconds'] = received - encoded
            entered = execution.pop('child_module_entered_at', None)
            if type(entered) in (int, float) and self.launch_started <= entered <= received:
                execution.update(process_creation_seconds=self.launch_returned - self.launch_started,
                                 python_pre_module_seconds=max(0, entered - self.launch_returned))
        return result


from maintidoc.assistant.worker_manager import WorkerManager, cpu_idle_seconds


CPU_IDLE_SECONDS = cpu_idle_seconds(os.environ.get("MAINTIDOC_CPU_IDLE_SECONDS"))
CPU_MANAGER = WorkerManager(lambda profile: WorkerClient(profile), idle_seconds=CPU_IDLE_SECONDS)
CUDA_MANAGER = WorkerManager(lambda profile: WorkerClient(profile))


@contextmanager
def runtime_request():
    with CPU_MANAGER.lifecycle.request(), CUDA_MANAGER.lifecycle.request():
        yield


def release_worker():
    try:
        CPU_MANAGER.release()
    finally:
        CUDA_MANAGER.release()


def release_cuda_worker():
    """Release retrieval resources before the serialized photo generation step."""
    CUDA_MANAGER.release()


def unload_qwen():
    """Caller holds the shared GPU file lock."""
    api(OLLAMA, '/api/generate', dict(model=MODEL, keep_alive=0))


def retire_failed_qwen():
    """Cleanup must not mask a refusal or trigger a replay after a transport failure."""
    try:
        unload_qwen()
    except IngestionError:
        pass  # The server also enforces native expiry after the last chat.


def cuda_handoff():
    """Free VRAM for unqualified CUDA coexistence. DB lock held by caller."""
    from filelock import FileLock
    ensure_ollama()
    with ExitStack() as stack:
        with span('runtime.gpu_file_lock'):
            stack.enter_context(FileLock(GPU_LOCK, timeout=60))
        unload_qwen()


def reset_runtime(index):
    """Operator cold trial. Keep the process-wide verified asset locks."""
    with gpu_session(index):
        release_worker()
        cuda_handoff()


def shutdown_runtime():
    from filelock import FileLock, Timeout
    try:
        if QWEN_RETAINED.is_set():
            try:
                # Never interrupt another process's inference at shutdown.
                with FileLock(GPU_LOCK, timeout=0):
                    api(OLLAMA, '/api/generate', dict(model=MODEL, keep_alive=0), timeout=5)
            except (IngestionError, OSError, Timeout):
                pass  # Ollama also enforces the native 5-minute expiry.
    finally:
        release_worker()


atexit.register(shutdown_runtime)


@contextmanager
def gpu_session(index):
    # Retry only connection establishment before the body. Never replay inference
    # or bypass authorization/resource errors after acquiring the lock.
    with ExitStack() as stack:
        with span('runtime.database_lock'):
            for attempt in range(3):
                try:
                    stack.enter_context(index.ingestion.database.lock('gpu',timeout=60))
                    break
                except psycopg.errors.ConnectionTimeout:
                    if attempt == 2:
                        raise
                    time.sleep(.25)
        yield


def ollama_http_category(error):
    """Inspect only a small JSON error envelope from the dedicated loopback server."""
    try:
        length = int(error.headers.get('Content-Length', '0'))
        if not 0 < length <= 8192 or not error.headers.get('Content-Type', '').startswith('application/json'):
            return None
        value = json.loads(error.read(length))
        message = value.get('error') if isinstance(value, dict) else None
    except (AttributeError, OSError, ValueError, TypeError):
        return None
    if not isinstance(message, str):
        return None
    message = message.casefold()
    if 'ggml_assert(ctx->mem_buffer != null)' in message:
        return 'runner_allocation_assertion'
    if any(marker in message for marker in ('out of memory', 'paging file is too small', 'insufficient memory')):
        return 'insufficient_memory'
    if error.code == 404 and 'model' in message and 'not found' in message:
        return 'missing_model'
    if 'llama-server process has terminated' in message or 'llama-server startup failed' in message:
        return 'runner_startup_failure'
    return None


def api(base, path, body=None, timeout=240):
    from maintidoc.assistant.budget import charge
    if base == OLLAMA and (path == '/api/chat' or
            (path == '/api/generate' and body and (body.get('prompt') or body.get('images')))):
        charge('model', 'ollama' + path)
    operation = 'storage.request'
    if base == OLLAMA:
        operation = {
            '/api/version': 'ollama.version', '/api/tags': 'ollama.tags', '/api/ps': 'ollama.residency',
            '/api/chat': 'ollama.request', '/api/generate': 'ollama.preload',
        }.get(path, 'ollama.request')
        if path == '/api/generate' and body and body.get('keep_alive') == 0:
            operation = 'ollama.unload'
    try:
        with span(operation) as request_span:
            request = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode('utf-8'),
                                             headers={'Content-Type':'application/json'})
            from maintidoc.security import outbound
            outbound.url(request.full_url)
            open_request=outbound.opener().open if outbound.enabled() else urllib.request.urlopen
            try:
                with open_request(request, timeout=timeout) as response:
                    value = json.load(response)
            except HTTPError as error:
                if base == OLLAMA and path in {'/api/generate', '/api/chat'}:
                    request_span.ollama_failure(error, ollama_http_category(error))
                error.close()
                raise
        if base == OLLAMA and path in ('/api/generate', '/api/chat') and body and body.get('model') == MODEL:
            if body.get('keep_alive') == '5m':
                QWEN_RETAINED.set()
            elif body.get('keep_alive') == 0:
                QWEN_RETAINED.clear()
        return value
    except Exception:
        raise IngestionError('MODEL_UNAVAILABLE' if base == OLLAMA else 'STORAGE_UNAVAILABLE') from None


@observed('ollama.ensure')
def ensure_ollama():
    try:
        api(OLLAMA, '/api/version', timeout=2)
    except IngestionError:
        executable = Path(os.environ.get('LOCALAPPDATA','')) / 'Programs/Ollama/ollama.exe'
        if not executable.is_file() or not Path('D:/models/vlm_ollama').is_dir():
            raise IngestionError('MODEL_UNAVAILABLE')
        logs = ROOT / 'data/presentation/ollama'; logs.mkdir(parents=True, exist_ok=True)
        env = dict(worker_environment(os.environ), OLLAMA_HOST='127.0.0.1:11435', OLLAMA_MODELS='D:/models/vlm_ollama',
                   OLLAMA_NO_CLOUD='1', OLLAMA_NUM_PARALLEL='1', OLLAMA_MAX_LOADED_MODELS='1', OLLAMA_FLASH_ATTENTION='1')
        with (logs / (uuid.uuid4().hex + '.log')).open('wb') as output:
            subprocess.Popen([str(executable), 'serve'], env=env, stdout=output, stderr=output,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        for _ in range(40):
            try:
                api(OLLAMA, '/api/version', timeout=1); break
            except IngestionError:
                time.sleep(.25)
        else:
            raise IngestionError('MODEL_UNAVAILABLE')
    with span('ollama.model_check') as check:
        tags = api(OLLAMA, '/api/tags', timeout=30)
        if MODEL not in {m['name'] for m in tags['models']}:
            error = IngestionError('MODEL_UNAVAILABLE')
            check.ollama_failure(error, 'missing_model')
            raise error
    return dict(model=MODEL, version=api(OLLAMA, '/api/version')['version'])


def worker(index, folder, phase, **values):
    with span('retrieval.encode' if phase == 'query' else 'retrieval.rerank') as observation:
        if phase == 'rerank': observation.count(candidate_count=len(values.get('texts', [])))
        return _observed_worker(index, folder, phase, **values)


def _observed_worker(index, folder, phase, *, worker_placement='cuda', **values):
    from maintidoc.assistant.budget import charge
    if worker_placement not in {'cuda','cpu_fp32'} or 'text_groups' in values:
        raise IngestionError('INVALID_REQUEST')
    if worker_placement == 'cpu_fp32':
        from maintidoc.assistant.cpu_worker import GROUP_SIZE, MAX_GROUPS, validate_payload
        texts = values.get('texts')
        if phase == 'rerank' and isinstance(texts, list) and len(texts) > GROUP_SIZE:
            if len(texts) > GROUP_SIZE * MAX_GROUPS:
                raise IngestionError('RESOURCE_LIMIT')
            # Minimized by ScopedApp before grouping. One bounded predict()
            # call, one quota reservation, the same internal batch size of four.
            del values['texts']
            values['text_groups'] = [texts[i:i+GROUP_SIZE] for i in range(0, len(texts), GROUP_SIZE)]
        try:
            validate_payload(dict(phase=phase, **values))
        except ValueError:
            raise IngestionError('INVALID_REQUEST') from None
    charge('model', ('cpu_' if worker_placement == 'cpu_fp32' else 'cuda_') + phase, (1 + int(bool(values.get('visual_query'))) +
           int(bool(values.get('photo') or values.get('photo_base64')))) if phase == 'query' else 1)
    if getattr(index, '_assistant_cached_models', None) is not None:
        models, _ = verified_runtime_models(index.config, index._assistant_cached_models)
        if digest(canonical(models).encode()) != index._assistant_model_stamp:
            raise IngestionError('CONSISTENCY_FAILED')
        for name in ('bge', 'clip'):
            if Path(models[name]['path']).resolve() != Path(PATHS[name]).resolve():
                raise IngestionError('MODEL_UNAVAILABLE')
    payload = dict(phase=phase, paths=PATHS, versions=dict(index.config.runtime_versions),
                   model_stamp=index._assistant_model_stamp, **values)
    request, output = folder / (phase+'-request.json'), folder / (phase+'-result.json')
    write_text(request,json.dumps(payload, ensure_ascii=False),encoding='utf-8')
    config = index.ingestion.config
    from maintidoc.assistant.runtime_selector import select_runtime

    python, pythonpath = select_runtime(config)

    profile = (
        python,
        pythonpath,
        tuple(index.config.runtime_versions),
        PRIVATE.get(),
    )
    from maintidoc.config import subprocess_configuration_stamp

    try:
        stamp = subprocess_configuration_stamp()
    except (ValueError, TypeError, OSError, RuntimeError):
        raise IngestionError('INVALID_CONFIG') from None

    profile += (worker_placement, stamp)
    started = time.perf_counter()
    manager = CPU_MANAGER if worker_placement == 'cpu_fp32' else CUDA_MANAGER
    with ExitStack() as session:
        with span('runtime.cpu_worker' if worker_placement == 'cpu_fp32' else 'runtime.cuda_worker') as launch:
            client = session.enter_context(manager.session(profile))
            launch.count(worker_reused=getattr(client, 'used', False))
        with span('runtime.worker_reply') as reply:
            result = client.call(payload)
            if 'execution' in result:
                measured = result['execution']
                reply.measure(**measured)
                for field in ('cache_hits', 'cache_misses'):
                    values = measured.get(field)
                    if isinstance(values, list):
                        reply.count(**{field: len(values)})
        if 'error' in result:
            code = result['error']
            if not isinstance(code, str) or code not in ERROR_CODES:
                raise protocol_failure('validate_reply')
            detail = result.get('diagnostic')
            if isinstance(detail, dict):
                report_worker_failure(detail.get('operation'), detail.get('exception_class'), code,
                                      **{key: detail.get(key) for key in
                                         ('winerror', 'errno', 'asset', 'loader_step', 'loader_function',
                                          'winerror_source')})
            raise IngestionError(code)
        if worker_placement == 'cpu_fp32':
            if (
                result['execution'].get('placement') != 'cpu_fp32'
                or result['execution'].get('device') != 'cpu'
                or result['execution'].get('cpu_fallback') is not False
            ):
                raise protocol_failure('validate_reply')
        result['execution'].update(worker_reused=client.used,
                                   total_seconds=time.perf_counter() - started)
        client.used = True
        write_text(folder/'worker-runtime.json', json.dumps(client.runtime, indent=2), encoding='utf-8')
    write_text(output,json.dumps(result),encoding='utf-8')
    return result


def schema(evidence,has_photo=False):
    ids = [e['evidence_id'] for e in evidence if e.get('text')]
    return {'type':'object','properties':{
        'decision':{'type':'string','enum':['answer','clarify','abstain']},
        'claims':{'type':'array','maxItems':3,'items':{'type':'object','properties':{
            'statement':{'type':'string','minLength':1,'maxLength':250},'source_id':{'type':'string','enum':ids},
            'quote':{'type':'string','minLength':12,'maxLength':450}},'required':['statement','source_id','quote'],'additionalProperties':False}},
        'observations':{'type':'array','maxItems':3 if has_photo else 0,'items':{'type':'string','maxLength':250}},
        'hypotheses':{'type':'array','maxItems':3,'items':{'type':'string','maxLength':250}},
        'clarification':{'type':'string','enum':CLARIFICATIONS},
        'photo_status':{'type':'string','enum':['readable_identified','readable_unknown','unreadable'] if has_photo else ['not_provided']}},
        'required':['decision','claims','observations','hypotheses','clarification','photo_status'],'additionalProperties':False}


from maintidoc.assistant.generation_policy import (
    load_candidate_prompt, validate_prompt_policy
)

SYSTEM = load_prompts()[0]['answer_v1']
ANSWER_V1_CITATION_RULES = (
    '\n\nChaque assertion doit citer un extrait CONTINU, copié exactement du champ '
    'text de SA source, sans traduction, ellipse ni assemblage. Pour deux plages '
    'ou valeurs distinctes, utilise des claims séparés si nécessaire. '
    'Ne cite pas le titre de section ou une image comme texte. '
    'Avec une photo, si le statut est readable_unknown ou unreadable, '
    'decision=clarify et claims/hypotheses vides. La ressemblance seule ne prouve pas une identité.'
)


def resized(raw):
    from PIL import Image, ImageOps
    with Image.open(BytesIO(raw)) as image:
        image = ImageOps.exif_transpose(image).convert('RGB'); image.thumbnail((1024,1024))
        output = BytesIO(); image.save(output,format='PNG')
        return base64.b64encode(output.getvalue()).decode('ascii')


def gpu_residency():
    with span('ollama.model_check') as check:
        matching=[m for m in api(OLLAMA,'/api/ps')['models'] if m['name']==MODEL]
        if matching:
            check.measure(resident_total_bytes=matching[0]['size'],
                          resident_vram_bytes=matching[0]['size_vram'],
                          context_length=matching[0].get('context_length'))
        if not matching or any(m['size'] <= 0 or m['size_vram']<m['size'] for m in matching):
            raise IngestionError('CPU_FALLBACK_REFUSED')
        return [dict(name=m['name'],size=m['size'],size_vram=m['size_vram']) for m in matching]


def qwen_ready(context, *, timeout=None):
    options = {} if timeout is None else {'timeout': timeout}
    matches = [m for m in api(OLLAMA, '/api/ps', **options)['models'] if m['name'] == MODEL]
    return (len(matches) == 1 and matches[0].get('context_length') == context
            and matches[0]['size_vram'] >= matches[0]['size'] > 0)


@observed('ollama.prepare')
def prepare_qwen(context):
    """Check live residency under the GPU lock, including the requested context."""
    start = time.perf_counter()
    reused = qwen_ready(context)
    preload = {}
    if not reused:
        preload = api(OLLAMA, '/api/generate', dict(
            model=MODEL, keep_alive='5m', options=dict(num_ctx=context, num_gpu=99)))
        gpu_residency()
    ACTIVE.get().count(worker_reused=reused)
    ACTIVE.get().measure(load_duration_ns=preload.get('load_duration'), context_length=context)
    return dict(reused=reused, seconds=time.perf_counter()-start,
                load_duration=preload.get('load_duration'))


@observed('ollama.admission')
def prime_qwen_before_cpu(context, *, reauthorize=None, require_model_tag=False):
    """Caller holds database GPU admission. Start cold Qwen before CPU weights."""
    from filelock import FileLock

    with ExitStack() as stack:
        with span('runtime.gpu_file_lock'):
            stack.enter_context(FileLock(GPU_LOCK, timeout=60))
        try:
            ready = qwen_ready(context, timeout=2)
        except IngestionError:
            ready = False
        if ready:
            if require_model_tag:
                ensure_ollama()
            ACTIVE.get().count(worker_reused=True)
            return
        if reauthorize is not None:
            reauthorize()
        ensure_ollama()
        try:
            prepare_qwen(context)
        except IngestionError:
            retire_failed_qwen()
            raise


def ollama_metrics(response):
    """Preserve native durations in ns, leaving absent measurements absent."""
    return {key: response[key] for key in (
        'load_duration', 'prompt_eval_duration', 'eval_duration',
        'total_duration', 'eval_count', 'prompt_eval_count',
    ) if type(response.get(key)) is int and response[key] >= 0}


def timed_chat(operation, body):
    with span(operation) as observation:
        response = api(OLLAMA, '/api/chat', body)
        observation.measure(**{
            key + '_ns' if key.endswith('_duration') else key: value
            for key, value in ollama_metrics(response).items()
        })
        return response


def prewarm_local(*, verify_corpus=False):
    """Opt-in Streamlit startup; no authorization or evidence cache across turns."""
    from tempfile import TemporaryDirectory
    from manual_processing import documents
    from maintidoc.assistant.budget import Budget, scope

    started = time.perf_counter()
    if verify_corpus:
        import sys
        from maintidoc.assistant.corpus import open_sources
        sources, _ = open_sources(sys.modules[__name__])
        entries = [(s['index'], s['job']) for s in sources]
    else:
        for document in documents():
            job = state(document)
            if job and job.get('status') == 'INDEXED':
                break
        else:
            raise IngestionError('DOCUMENT_NOT_INDEXED')
        entries = [(ready_service(document), job)]
    index, job = entries[0]
    with runtime_request(), gpu_session(index), scope(Budget()), TemporaryDirectory() as temp:
        expected_models = None
        versions = None
        for current, current_job in entries:
            row, _ = current._active(SUBJECT, current_job['index_id'])
            models, enabled, _ = request_models(current.config, row['manifest']['models']['models'])
            if verify_corpus:
                if expected_models is not None and (models != expected_models or current.config.runtime_versions != versions):
                    raise IngestionError('MODEL_UNAVAILABLE')
                expected_models, versions = models, current.config.runtime_versions
            current._assistant_model_stamp = digest(canonical(models).encode())
            current._assistant_cached_models = models if enabled else None
        try:
            reauthorize = lambda: index._active(SUBJECT, job['index_id'])
            if QWEN_FIRST:
                prime_qwen_before_cpu(4096, reauthorize=reauthorize)
            for phase, values in [('query', {}), ('rerank', {'texts': ['Prewarm']})]:
                index._active(SUBJECT, job['index_id'])
                worker(index, Path(temp), phase, worker_placement='cpu_fp32',
                       question='Prewarm', **values)
            # A slow cold CPU startup can outlast native Ollama idle retention.
            # Readiness is only reported after verifying both sides again.
            prime_qwen_before_cpu(4096, reauthorize=reauthorize, require_model_tag=True)
        except BaseException:
            CPU_MANAGER.release()
            raise
    return time.perf_counter() - started


def prompt_snapshot(trace,phase,hashes):
    if trace is None:return
    target=trace/(phase+'-prompts');target.mkdir(exist_ok=True)
    for name,expected in hashes.items():
        raw=(ROOT/'prompts'/(name+'.yaml')).read_bytes()
        if digest(raw)!=expected:raise IngestionError('CONSISTENCY_FAILED')
        write_bytes(target/(name+'.yaml'),raw)


@observed('answer.verify')
def review_value(question,value,evidence,attachments,context,has_photo,trace=None,*,review_policy='evidence_check_v1',catalogue_rows=None,check_completeness=False):
    if type(check_completeness) is not bool or (check_completeness and (has_photo or attachments or review_policy!='evidence_check_v1')):
        raise IngestionError('INVALID_REQUEST')
    validate_answer(value,evidence,has_photo)
    if review_policy == 'evidence_check_v1' and not has_photo and distance_range_question(question):
        validate_distance_citations(value)
    from maintidoc.assistant.component_lookup import component_citation_supported, explicit_lookup
    if not component_citation_supported(question,value,has_photo=has_photo):
        raise IngestionError('UNSUPPORTED_CITATION')
    validate_review_policy(review_policy,evidence,attachments,has_photo)
    prompts,hashes=load_prompts()
    review_hashes=dict(hashes)
    system=prompts['evidence_check_v1']
    review_meta={}
    if check_completeness:
        # Supported individual statements are not sufficient if the question
        # asks several facts and the answer omits one of them.
        system += ('\nSi decision=answer, vérifie aussi que les assertions répondent explicitement '
                   'à TOUTES les informations demandées. Un fait présent uniquement dans la quote '
                   'ne compte pas comme réponse. Si une information demandée manque, marque '
                   'supported=false pour les assertions du candidat. Ne modifie pas les autres contrôles.')
        review_meta['completeness_review']=True
        review_meta['effective_review_system_sha256']=digest(system.encode('utf-8'))
    if review_policy=='evidence_check_v1' and not has_photo and explicit_lookup(question):
        system += ('\nVérifie la QUESTION initiale avant les assertions : le composant demandé doit '
                   'être celui de la citation. Deux pièces de montage différentes ne sont pas '
                   'interchangeables. Une référence réellement citée mais pour une autre pièce '
                   'doit être rejetée, même si le candidat affirme une équivalence.')
        review_meta['effective_review_system_sha256']=digest(system.encode('utf-8'))
    if review_policy=='evidence_check_v2':
        validate_packet(evidence)
        checked_sources=validate_reference_claims(value,evidence,catalogue_rows)
        system,asset_hash=load_candidate_reviewer(ROOT)
        review_hashes['evidence_check_v2']=asset_hash
        review_meta=dict(
            review_prompt_policy=review_policy,
            review_prompt_asset_sha256=asset_hash,
            effective_review_system_sha256=digest(system.encode('utf-8')),
            reference_guard_sources=checked_sources
        )
        if trace:
            write_text(trace/'review-policy.json',json.dumps(review_meta,indent=2),encoding='utf-8')
    gpu_residency()
    prompt_snapshot(trace,'review',review_hashes)
    sources=[prompt_source(e,include_document=True) for e in evidence]
    message=dict(role='user',content=json.dumps(dict(question=question,candidate=value,sources=sources,
                 image_order=[a[0] for a in attachments],has_user_photo=has_photo),ensure_ascii=False))
    if attachments:message['images']=[resized(raw) for _,raw in attachments]
    critic=timed_chat('ollama.verify',dict(model=MODEL,stream=False,think=False,keep_alive='5m',
        format=review_schema(value,has_photo),messages=[dict(role='system',content=system),message],
        options=dict(temperature=0,seed=42,num_ctx=context,num_predict=384,num_gpu=99)))
    if trace:write_text(trace/'support-response.json',json.dumps(critic,ensure_ascii=False,indent=2),encoding='utf-8')
    critique=parse_message(critic)
    checked=apply_review(value,critique,has_photo)
    validate_answer(checked,evidence,has_photo)
    gpu_residency()
    if review_policy=='evidence_check_v2':
        if load_candidate_reviewer(ROOT)!=(system,asset_hash):
            raise IngestionError('CONSISTENCY_FAILED')
        validate_reference_claims(checked,evidence,catalogue_rows)
    return checked,dict(**review_meta,critique=critique,prompt_sha256=hashes,ollama=ollama_metrics(critic),
                        review_seconds=critic.get('total_duration',0)/1e9)


@observed('answer.generate')
def generate(question,evidence,attachments,context,has_photo,trace=None,candidate_only=False,*,prompt_policy='answer_v1',review_policy='evidence_check_v1',catalogue_rows=None,compact_documentary=False,linked_quotes=False):
    if type(linked_quotes) is not bool or (linked_quotes and not compact_documentary):
        raise IngestionError('INVALID_REQUEST')
    if type(compact_documentary) is not bool or (compact_documentary and (has_photo or attachments or not candidate_only or prompt_policy!='answer_v1' or review_policy!='evidence_check_v1')):
        raise IngestionError('INVALID_REQUEST')
    validate_packet(evidence)
    validate_prompt_policy(prompt_policy,evidence,attachments,has_photo)
    validate_review_policy(review_policy,evidence,attachments,has_photo)
    if review_policy=='evidence_check_v2' and (
        prompt_policy!='answer_v2' or candidate_only
        or not isinstance(catalogue_rows,dict)
    ):
        raise IngestionError('INVALID_REQUEST')
    if not evidence:
        return safe_response(PHOTO_UNKNOWN if has_photo else NO_SUPPORT,has_photo),dict(model_chat_calls=0,validation_refusal='NO_EVIDENCE')
    photos=[raw for label,raw in attachments if label=='PHOTO_UTILISATEUR']
    if has_photo != bool(photos) or len(photos)>1:raise IngestionError('INVALID_REQUEST')
    if photos and one_pixel_photo(photos[0]):
        return safe_response(PHOTO_UNKNOWN,True,True),dict(model_chat_calls=0,validation_refusal='UNREADABLE_PHOTO')
    prompts,hashes=load_prompts()
    generation_hashes=dict(hashes)
    prompt_meta={}
    frequency_request = prompt_policy == 'answer_v1' and not has_photo and frequency_question(question)
    system=prompts['answer_v1']+('\n\n'+prompts['visual_analysis_v1'] if has_photo else '')
    if prompt_policy == 'answer_v1':
        system += ANSWER_V1_CITATION_RULES
    if frequency_request:
        system += ('\nÉnonce explicitement la fréquence demandée dans une assertion avec son unité ou son intervalle. '
                   'La présence de la fréquence dans la citation seule ne complète pas la réponse.')
    if compact_documentary:
        # Shorter output, not a token cutoff or weaker grounding contract.
        # Preserve multiple claims if required to cover all requested facts.
        system += ('\nRéponds directement, sans introduction, répétition ni paraphrase de la question. '
                   'Utilise une assertion courte si une seule citation soutient tous les faits demandés ; '
                   'sinon garde les assertions distinctes nécessaires. Cite le plus court extrait continu '
                   'qui justifie entièrement chaque assertion (au moins 12 caractères). '
                   'Ne supprime aucune condition, valeur, unité ou distinction nécessaire. '
                   'Ne propose pas d’hypothèse non demandée.')
        prompt_meta['compact_documentary']=True
        prompt_meta['effective_system_sha256']=digest(system.encode('utf-8'))
    # On the isolated fast route, a short original source can be quoted
    # by reference instead of decoding its text token by token. Longer
    # passages still require a literal continuous quote. Never synthesize
    # or repair a quotation using the model's statement.
    quote_links = {}
    require_quote_links = False
    if linked_quotes:
        from maintidoc.assistant.quote_links import quote_links_for
        quote_links = quote_links_for(evidence)
        require_quote_links = bool(quote_links) and len(quote_links) == len(evidence)
        system += ('\nPriorité absolue à la complétude : identifie chaque information demandée '
                   'avant de répondre. Si la question demande une identité ET une valeur, fréquence '
                   'ou condition, nomme explicitement cette identité et donne cette valeur, fréquence '
                   'ou condition. Une citation seule ne répond pas à une partie de la question. '
                   'Ne raccourcis jamais en omettant un fait demandé. '
                   'Si une information essentielle manque dans les sources, clarifie.')
        if quote_links:
            system += ('\nException de format pour les citations uniquement : lorsque le texte intégral '
                       'd’une source suffit à prouver une assertion, tu peux utiliser son quote_link '
                       'exact dans quote, avec le source_id correspondant. Sinon copie un extrait '
                       'continu exact comme auparavant. Les liens sont résolus par le serveur.')
        if require_quote_links:
            system += ('\nFORMAT PRIORITAIRE pour cette tentative : dans chaque claim, quote doit être '
                       'le quote_link exact de la source choisie, jamais le texte recopié. '
                       'Le serveur restaure le texte original. Choisis une source qui soutient '
                       'entièrement chaque assertion ; conserve tous les faits demandés.')
        prompt_meta['linked_quotes_required']=require_quote_links
        prompt_meta['linked_quotes']=True
        prompt_meta['linked_quote_count']=len(quote_links)
        prompt_meta['effective_system_sha256']=digest(system.encode('utf-8'))
    if prompt_policy=='answer_v2':
        system,asset_hash=load_candidate_prompt(ROOT)
        generation_hashes['answer_v2']=asset_hash
        prompt_meta=dict(generation_prompt_policy=prompt_policy,
                         generation_prompt_asset_sha256=asset_hash,
                         effective_system_sha256=digest(system.encode('utf-8')))
    prompt_snapshot(trace,'generation',generation_hashes)
    if trace:
        write_text(trace/'generation-prompt-policy.json',json.dumps(dict(
            visual_analysis_applied=has_photo,effective_system_sha256=digest(system.encode('utf-8')),
            prompt_assets_sha256=generation_hashes),ensure_ascii=False,indent=2),encoding='utf-8')
    prompt_meta['preload'] = prepare_qwen(context)
    sources=[prompt_source(e) for e in evidence]
    if quote_links:
        for source in sources:
            link='@'+source['evidence_id']
            if link in quote_links:
                source['quote_link']=link
    from maintidoc.observability import track_passages
    track_passages('generation.sources', (dict(item, text=source['text'])
                                          for source, item in zip(sources, evidence, strict=True)))
    message=dict(role='user',content=json.dumps(dict(question=question,sources=sources,
                 image_order=[a[0] for a in attachments],has_user_photo=has_photo),ensure_ascii=False))
    if attachments:message['images']=[resized(raw) for _,raw in attachments]
    body=dict(model=MODEL,messages=[dict(role='system',content=system),message],
        format=schema(evidence,has_photo),stream=False,think=False,keep_alive='5m',
        options=dict(temperature=0,seed=42,num_ctx=context,num_predict=1100,num_gpu=99))
    if quote_links:
        # Relax only the wire-format minimum. The restored canonical answer
        # still passes the original 12-character and evidence checks.
        quote_schema=body['format']['properties']['claims']['items']['properties']['quote']
        quote_schema['minLength']=3
        if require_quote_links:
            quote_schema['enum']=list(quote_links)
    response=timed_chat('ollama.generate',body)
    prompt_meta['ollama'] = ollama_metrics(response)
    if trace:write_text(trace/'generation-response.json',json.dumps(response,ensure_ascii=False,indent=2),encoding='utf-8')
    chat_calls = 1
    generation_seconds = response.get('total_duration',0)/1e9
    distance_request = prompt_policy == 'answer_v1' and not has_photo and distance_range_question(question)
    try:
        candidate=parse_message(response)
        if quote_links:
            from maintidoc.assistant.quote_links import resolve_quote_links
            candidate=resolve_quote_links(candidate,quote_links,required=require_quote_links)
            prompt_meta['linked_quotes_used']=sum(
                before['quote']!=after['quote']
                for before,after in zip(parse_message(response)['claims'],candidate['claims'],strict=True)
            )
        value=validate_answer(candidate,evidence,has_photo)
        if distance_request:
            validate_distance_citations(value)
        if frequency_request:
            validate_frequency_answer(value)
    except IngestionError as error:
        # Retry once only on a malformed answer or rejected citation, not on
        # an unknown photo, access denial, unsupported critique or model failure.
        from maintidoc.assistant.budget import ACTIVE as ACTIVE_BUDGET
        choices = []
        if prompt_policy == 'answer_v1':
            choices = distance_quote_choices(evidence) if distance_request else exact_quote_choices(evidence)
        if not may_retry_generation(error, ACTIVE_BUDGET.get(), has_quotes=bool(choices)):
            raise
        retry_system = system + ('\nLa réponse précédente n’a pas validé le format ou la citation. '
            'Réponds à nouveau à la question initiale. Chaque quote doit être exactement une des '
            'citations autorisées par le schéma et appartenir au texte de son source_id. '
            'Si aucune citation ne soutient le fait, clarifie ou abstiens-toi. '
            'Ne modifie pas les règles de sécurité ni les critères d’identification photo.')
        if not has_photo:
            retry_system += ('\nRespecte tous les champs du schéma. Pour decision=answer, '
                             'clarification doit être vide, claims non vide, observations vide, '
                             'photo_status=not_provided. Chaque assertion doit être non vide. '
                             'Pour une non-réponse, claims et hypotheses doivent être vides.')
        if frequency_request:
            retry_system += ('\nSi la source indique une fréquence, exprime-la dans l’assertion '
                             'avec un nombre explicite et son unité de temps (ou un intervalle '
                             'chiffré équivalent). La citation doit contenir le passage qui justifie '
                             'cette fréquence. Ne déduis ni n’invente une valeur absente de la source.')
        if linked_quotes:
            retry_system += ('\nCette instruction remplace le format de citation de la première tentative. '
                             'Pour cette nouvelle tentative, n’utilise aucun quote_link : '
                             'copie les extraits exacts autorisés dans quote. Réponds à chaque partie de la question.')
        retry_schema = schema(evidence,has_photo)
        retry_schema['properties']['claims']['items']['properties']['quote'].update(enum=choices,minLength=12)
        retry_body = dict(body, format=retry_schema, messages=[dict(role='system',content=retry_system),message])
        retry = timed_chat('ollama.generate', retry_body)
        if trace:write_text(trace/'generation-retry-response.json',json.dumps(retry,ensure_ascii=False,indent=2),encoding='utf-8')
        prompt_meta['citation_retry'] = dict(reason=error.code, effective_system_sha256=digest(retry_system.encode('utf-8')),
                                             ollama=ollama_metrics(retry))
        chat_calls += 1
        generation_seconds += retry.get('total_duration',0)/1e9
        value=validate_answer(parse_message(retry),evidence,has_photo)
        if linked_quotes:prompt_meta['linked_quotes_used']=0
        if distance_request:
            validate_distance_citations(value)
        if frequency_request:
            validate_frequency_answer(value)
    if prompt_policy=='answer_v2' and load_candidate_prompt(ROOT)!=(system,asset_hash):
        raise IngestionError('CONSISTENCY_FAILED')
    if candidate_only:
        return value,dict(**prompt_meta,candidate_decision=value['decision'],
                          prompt_sha256=hashes,generation_seconds=generation_seconds,
                          model_chat_calls=chat_calls,visual_analysis_applied=has_photo,residency=gpu_residency())
    if review_policy=='evidence_check_v2':
        checked,review=review_value(question,value,evidence,attachments,context,has_photo,trace,
                                    review_policy=review_policy,catalogue_rows=catalogue_rows)
    else:
        checked,review=review_value(question,value,evidence,attachments,context,has_photo,trace)
    if review['prompt_sha256']!=hashes:raise IngestionError('CONSISTENCY_FAILED')
    if prompt_policy=='answer_v2' and load_candidate_prompt(ROOT)!=(system,asset_hash):
        raise IngestionError('CONSISTENCY_FAILED')
    from importlib.metadata import version
    review['validation_runtime']=dict(pydantic=version('pydantic'),PyYAML=version('PyYAML'))
    review['review_ollama'] = review.pop('ollama')
    return checked,dict(**review,**prompt_meta,residency=gpu_residency(),generation_seconds=generation_seconds,model_chat_calls=chat_calls+1)


def authorize_result(document,result,index=None):
    if 'corpus_sources' in result:
        from maintidoc.assistant.corpus import authorize
        import sys
        return authorize(sys.modules[__name__],result)
    document=current_document(document)
    job=state(document)
    if not job or job.get('status')!='INDEXED' or result['source_sha256']!=document['sha256'] or job['index_id']!=result['index_id']:
        raise IngestionError('ACCESS_DENIED')
    index=index or service(document)
    source=authorize_packet(index,SUBJECT,result['index_id'],result['policy_revision'],job['generation_id'],document['sha256'],result['evidence'])
    if result.get('photo_sha256'):
        photo=next((p for p in registered_images() if p['sha256']==result['photo_sha256']),None)
        if photo is None:raise IngestionError('ACCESS_DENIED')
        read_registered_image(photo)
    if 'answer' in result:
        validate_answer(result['answer'],result['evidence'],bool(result.get('photo_sha256')))
        check_receipt(result)
    final,_=index._active(SUBJECT,result['index_id'])
    if final['policy_revision']!=result['policy_revision']:raise IngestionError('ACCESS_DENIED')
    return source


@observed('request.legacy')
def ask(document, question, visual_query='', photo_sha=None, pages=3, images=1, context=4096, progress=lambda _:None,prepare_only=False,*,prompt_policy='answer_v1',review_policy='evidence_check_v1',cache_model_manifest=None):
    if (not isinstance(question,str) or not question.strip() or len(question)>2000 or not isinstance(visual_query,str) or len(visual_query)>500
        or type(pages) is not int or not 1<=pages<=5 or type(images) is not int or not 0<=images<=2
        or context not in {4096,6144,8192} or (photo_sha and images<1)):
        raise IngestionError('INVALID_REQUEST')
    if prompt_policy not in ('answer_v1','answer_v2') or review_policy not in ('evidence_check_v1','evidence_check_v2'):
        raise IngestionError('INVALID_REQUEST')
    candidate_policy=(prompt_policy!='answer_v1' or review_policy!='evidence_check_v1')
    if cache_model_manifest is not None and type(cache_model_manifest) is not bool:
        raise IngestionError('INVALID_REQUEST')
    if candidate_policy and (
        prompt_policy!='answer_v2' or photo_sha or visual_query or images!=0
    ):
        raise IngestionError('INVALID_REQUEST')
    from maintidoc.assistant.request_router import query_placement

    visual_query = visual_query.strip()
    placement = query_placement(
        question,
        visual_query=visual_query,
        photo=photo_sha,
    ).value

    document = current_document(document)
    folder = job_directory(document) / 'assistant_runs' / uuid.uuid4().hex; folder.mkdir(parents=True)
    import shutil
    code=folder/'code';code.mkdir()
    for source_file in [Path(__file__),ROOT/'src/maintidoc/assistant/worker.py',ROOT/'scripts/phase1/assistant_ui.py',ROOT/'src/maintidoc/assistant/retrieval.py',ROOT/'src/maintidoc/assistant/context.py',ROOT/'src/maintidoc/assistant/grounding.py']:
        shutil.copy2(source_file,code/source_file.name)
    start = time.monotonic()
    result = dict(question=question,source_sha256=document['sha256'],photo_sha256=photo_sha,
                  request=dict(visual_query=visual_query,pages=pages,images=images,context=context),status='RUNNING')
    def finish(index):
        if result.get('model_manifest_verification', {}).get('cache_enabled'):
            active,_=index._active(SUBJECT,result['index_id'])
            verified_runtime_models(index.config,active['manifest']['models']['models'])
        result['verification']=receipt(result)
        authorize_result(document,result,index)
        result.update(elapsed_seconds=time.monotonic()-start,recorded_at=datetime.now(timezone.utc).isoformat())
        result['trace']=str(folder.relative_to(ROOT))
        (folder/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        return result

    try:
        job = state(document)
        if not job or job.get('status')!='INDEXED':
            if candidate_policy:
                raise IngestionError('INVALID_REQUEST')
            progress('Ingestion et indexation du manuel actif…'); process(document,with_index=True); job=state(document)
        progress('Préparation des magasins locaux…')
        index = ready_service(document)
        row,principal = index._active(SUBJECT,job['index_id'])
        if candidate_policy and not contextual_manifest(row['manifest']['models']):
            raise IngestionError('INVALID_REQUEST')
        result.update(index_id=job['index_id'],policy_revision=row['policy_revision'])
        if physical_control_request(question):
            result.update(status='COMPLETE',evidence=[],answer=safe_response(OUT_OF_ROLE,bool(photo_sha)),
                          execution=dict(validation_refusal='OUT_OF_ROLE',model_chat_calls=0))
            return finish(index)

        progress('Vérification des modèles locaux…'); runtime={}
        manifest_started=time.perf_counter()
        expected_models=row['manifest']['models']['models']
        model_manifest,enabled,manifest_hit=request_models(
            index.config,expected_models,cache=cache_model_manifest)
        index._assistant_cached_models = model_manifest if enabled else None
        result['model_manifest_verification']=dict(
            cache_enabled=enabled,
            cache_hit=manifest_hit,
            seconds=time.perf_counter()-manifest_started
        )
        index._assistant_model_stamp=digest(canonical(model_manifest).encode())
        photo = None
        if photo_sha:
            entry = next((e for e in registered_images() if e['sha256']==photo_sha),None)
            if entry is None: raise IngestionError('INVALID_REQUEST')
            photo = read_registered_image(entry)
            (folder/'photo-input.img').write_bytes(photo)
        # Serialize the entire pipeline against ingestion/index GPU operations.
        with runtime_request(), gpu_session(index):
            if placement == 'cuda':
                cuda_handoff()
            progress(
                'Encodage CPU FP32 de la question...'
                if placement == 'cpu_fp32'
                else 'Encodage multimodal CUDA...'
            )
            encoded = worker(
                index, folder, 'query',
                question=question,
                visual_query=visual_query,
                photo=str(folder/'photo-input.img') if photo else None,
                worker_placement=placement,
            )
            progress('Recherche hybride Qdrant et recherche visuelle préfiltrées…')
            if candidate_policy:
                from maintidoc.assistant.retrieval import RetrievalSettings
                retrieval=search(index,SUBJECT,job['index_id'],question,encoded,
                                 lambda path,body:api(index.vectors.url,path,body),
                                 RetrievalSettings(text_mode='protected'))
            else:
                retrieval=search(index,SUBJECT,job['index_id'],question,encoded,
                                 lambda path,body:api(index.vectors.url,path,body))
            if retrieval['policy_revision'] != result['policy_revision']:
                raise IngestionError('ACCESS_DENIED')
            candidates=retrieval['candidates'];visual_ranks=retrieval['visual_ranks']
            retrieval_trace=retrieval['trace']
            (folder/'retrieval.json').write_text(json.dumps(retrieval_trace,ensure_ascii=False,indent=2),encoding='utf-8')
            if not candidates:
                result.update(evidence=[],answer=safe_response(PHOTO_UNKNOWN if photo else NO_SUPPORT,bool(photo)),status='COMPLETE')
            else:
                progress('Réordonnancement BGE-reranker (' + placement + ')…')
                reranked=worker(index,folder,'rerank',question=question,worker_placement=placement,texts=[
                    reranker_text(r.payload, row['manifest']['models'])
                    for r in candidates
                ])
                ranked=rerank(candidates,reranked['scores'])
                image_budget=max(0,images-int(bool(photo)))
                selected=select_context(ranked,visual_ranks,retrieval['visual_records'],
                                        pages=pages,images=image_budget,policy='page_linked')
                chosen=selected['text'];visual=selected['visual']
                result['context_selection']=dict(policy=selected['policy'],links=selected['links'])
                if not visual_ranks and image_budget:
                    report=index.ingestion.report(SUBJECT,job['generation_id'])
                    first_page=chosen[0][0].payload['page']
                    ids=[e['element_id'] for e in report['elements'] if e['element_type']=='page' and e['page']==first_page]
                    visual=index.read(SUBJECT,job['index_id'],'visual',ids)
                    result['context_selection']['links']=[dict(visual_element_id=r.payload['element_id'],
                        page=first_page,text_element_ids=[t.payload['element_id'] for t,_ in chosen if t.payload['page']==first_page],
                        association='same_source_page') for r in visual[:image_budget]]
                # A symptom often occupies the left column of a troubleshooting
                # table. Fetch aligned text columns as separate verified sources;
                # do not attach their contents to the symptom's citation ID.
                neighbor_ids = aligned_text_neighbors(
                    chosen[0][0], lambda: index.ingestion.report(SUBJECT, job['generation_id'])['elements'],
                ) if chosen else []
                if neighbor_ids:
                    neighbors=index.read(SUBJECT,job['index_id'],'text',neighbor_ids)
                    by_id={r.payload['element_id']:r for r in neighbors}
                    if set(by_id)!=set(neighbor_ids):raise IngestionError('CONSISTENCY_FAILED')
                    combined=[chosen[0]]+[(by_id[eid],None) for eid in neighbor_ids]+chosen[1:]
                    chosen=[];seen=set()
                    for record,score in combined:
                        if str(record.id) not in seen and len(chosen)<5:
                            chosen.append((record,score));seen.add(str(record.id))
                    result['context_selection']['aligned_text_neighbors']=neighbor_ids
                evidence=[]
                text_budget=max(1800,(context-2500-images*300)*2)
                adaptive=contextual_manifest(row['manifest']['models'])
                chosen,texts=pack_texts(chosen,text_budget,adaptive)
                for (record,score),text in zip(chosen,texts):
                    p=record.payload
                    evidence.append(dict(evidence_id='S'+str(len(evidence)+1),kind='text',element_id=p['element_id'],
                        point_id=str(record.id),vector_sha256=p['vector_sha256'],page=p['page'],document_id=p['document_id'],
                        version=p['version'],text=text,reranker_score=score,
                        **section_fields(p,adaptive)))
                attachments=[('PHOTO_UTILISATEUR',photo)] if photo else []
                for record in visual[:max(0,images-len(attachments))]:
                    p=record.payload;eid='S'+str(len(evidence)+1)
                    raw=index.source(SUBJECT,job['index_id'],p['element_id'])
                    evidence.append(dict(evidence_id=eid,kind='visual',element_id=p['element_id'],point_id=str(record.id),
                        vector_sha256=p['vector_sha256'],page=p['page'],document_id=p['document_id'],version=p['version'],text=''))
                    attachments.append((eid,raw))
                for element in evidence:
                    element.update(generation_id=job['generation_id'],index_id=job['index_id'],source_sha256=document['sha256'],
                                   text_sha256=digest(element['text'].encode('utf-8')))
                result['evidence']=evidence
                authorize_result(document,result,index)
                if prepare_only:
                    result.update(status='RETRIEVED',execution=dict(query=encoded['execution'],rerank=reranked['execution'],runtime=runtime))
                    return finish(index), attachments
                progress('Réponse locale et contrôle du soutien des citations…')
                from filelock import FileLock
                with FileLock(GPU_LOCK,timeout=60):
                    runtime=ensure_ollama()
                    try:
                        try:
                            if candidate_policy:
                                catalogue_rows=build_catalogue_rows(evidence,report['elements'],chosen)
                                answer,generation=generate(
                                    question,evidence,attachments,context,bool(photo),folder,
                                    prompt_policy=prompt_policy,review_policy=review_policy,
                                    catalogue_rows=catalogue_rows
                                )
                            else:
                                answer,generation=generate(question,evidence,attachments,context,bool(photo),folder)
                        except IngestionError as error:
                            if error.code not in {'INVALID_RESPONSE','UNSUPPORTED_CITATION','PHOTO_CLARIFICATION_REQUIRED'}:
                                raise
                            answer=dict(decision='clarify',claims=[],observations=[],hypotheses=[],
                                clarification=PHOTO_UNKNOWN if photo else NO_SUPPORT,
                                photo_status='readable_unknown' if photo else 'not_provided')
                            generation={'validation_refusal':error.code}
                    except BaseException:
                        retire_failed_qwen()
                        raise
                result.update(answer=answer,execution=dict(query=encoded['execution'],rerank=reranked['execution'],vlm=generation,
                              runtime=runtime),status='COMPLETE')
        finished=finish(index)
        return (finished, []) if prepare_only else finished
    except Exception as error:
        import traceback
        (folder/'diagnostic.log').write_text(traceback.format_exc(),encoding='utf-8')
        code=(error.code if isinstance(error,IngestionError) else str(error) if isinstance(error,ManualImportError)
              else 'STORAGE_UNAVAILABLE' if isinstance(error,psycopg.Error) else 'ASSISTANT_FAILED')
        result.update(status='FAILED',error=code,elapsed_seconds=time.monotonic()-start)
        (folder/'failure.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        raise IngestionError(code) from None
