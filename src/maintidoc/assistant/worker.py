"""Offline CUDA helper. Only immutable model assets persist across calls."""

import base64
import errno as errno_codes
from contextlib import contextmanager, redirect_stdout
import gc
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import re
import stat
import sys
from time import perf_counter


from maintidoc.config import get_runtime_settings
from maintidoc.ingestion.model import IngestionError

MODEL_ROOT = get_runtime_settings().model_root
GPU_LOCK = get_runtime_settings().gpu_lock
CACHE = {}
STAMP = None
# Set only by the persistent text worker (cpu_worker); the CUDA photo worker
# keeps its own move-to-GPU-per-call reranker and never uses fp16 residency.
TEXT_WORKER = False
ERROR_CODES = frozenset({'MODEL_UNAVAILABLE', 'INVALID_REQUEST', 'ENCODING_FAILED', 'RESOURCE_LIMIT'})
EXCEPTION_CLASSES = frozenset({
    'AttributeError', 'KeyError', 'TypeError', 'ValueError', 'RuntimeError', 'OSError',
    'FileNotFoundError', 'PermissionError', 'ImportError', 'ModuleNotFoundError', 'MemoryError',
    'PackageNotFoundError', 'Timeout', 'TimeoutExpired', 'OutOfMemoryError',
    'NotImplementedError', 'UnidentifiedImageError', 'JSONDecodeError',
    'UnicodeDecodeError', 'BrokenPipeError', 'AssertionError', 'Empty', 'IngestionError',
})
OPERATIONS = frozenset({
    'worker_setup', 'runtime_versions', 'model_identity', 'gpu_lock', 'cuda_setup',
    'asset_load', 'asset_preflight', 'library_import',
    'model_to_cuda', 'model_to_cpu', 'cuda_cleanup', 'clip_image',
    'bge_encode', 'clip_text_encode', 'reranker_predict', 'runtime_configuration',
    'process_start', 'read_reply', 'reply_timeout', 'decode_reply', 'correlate_reply',
    'validate_reply', 'write_request', 'sentence_tokenize', 'sentence_forward', 'sentence_truncate_dim',
    'input_to_cuda', 'cuda_compute', 'output_to_cpu',
})


def diagnostic(operation, error, code, *, winerror=None, errno=None, asset=None, loader_step=None,
               loader_function=None, winerror_source=None, process_returncode=None, admission=None):
    result = dict(operation=operation if isinstance(operation, str) and operation in OPERATIONS else 'worker_setup',
                exception_class=error if isinstance(error, str) and error in EXCEPTION_CLASSES else 'OtherError',
                code=code if isinstance(code, str) and code in ERROR_CODES else 'ENCODING_FAILED')
    # Only a bounded numeric exit status from the helper transport is allowed.
    # Do not capture stderr, command lines, document content or traceback text.
    if (operation == 'read_reply' and type(process_returncode) is int
            and -(2**31) <= process_returncode <= 2**32 - 1):
        result['process_returncode'] = process_returncode
    if isinstance(asset, str) and asset in {'bge', 'clip', 'clip_text', 'clip_processor', 'reranker'}:
        result['asset'] = asset
    if isinstance(loader_step, str) and loader_step in {
        'model_configuration', 'weight_deserialization', 'local_asset_resolution',
        'tokenizer_initialization', 'model_initialization',
    }:
        result['loader_step'] = loader_step
        if isinstance(loader_function, str):
            from maintidoc.assistant.asset_diagnostics import LOADER_FUNCTIONS

            if loader_function in LOADER_FUNCTIONS:
                result['loader_function'] = loader_function
    for key, value in (('winerror', winerror), ('errno', errno)):
        if type(value) is int and 0 < value <= 65535:
            result[key] = value
    if 'winerror' in result and winerror_source == 'native_loader_marker':
        result['winerror_source'] = winerror_source
    if winerror == 1455:
        result['category'] = 'commit_limit'
    elif winerror in (8, 14) or errno == errno_codes.ENOMEM or error in ('MemoryError', 'OutOfMemoryError'):
        result['category'] = 'allocation_failure'
    elif winerror in (32, 33):
        result['category'] = 'file_sharing_conflict'
    elif winerror in (2, 3) or errno == errno_codes.ENOENT or error == 'FileNotFoundError':
        result['category'] = 'missing_file'
    elif winerror == 5 or errno in (errno_codes.EACCES, errno_codes.EPERM) or error == 'PermissionError':
        result['category'] = 'access_denied'
    elif error in ('OSError', 'BrokenPipeError'):
        result['category'] = 'os_io_failure'
    if admission is True:
        # R1-B: refused BEFORE allocating; Windows commit headroom preserved.
        result['category'] = 'commit_admission'
    return result


def exception_diagnostic(name, error, code):
    # Some model libraries wrap a native OSError. Keep structured numbers and names only.
    seen = set()
    current = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, OSError):
            step = None
            function = None
            winerror = getattr(current, 'winerror', None)
            source = None
            if name == 'asset_load':
                from maintidoc.assistant.asset_diagnostics import loader_step

                frame = current.__traceback__
                while frame is not None:
                    if candidate := loader_step(frame.tb_frame):
                        step = candidate
                        function = frame.tb_frame.f_code.co_name
                    frame = frame.tb_next
                # Rust-backed loaders can put a Windows code in an OSError with no numeric fields.
                if (sys.platform == 'win32' and step == 'weight_deserialization' and winerror is None
                        and len(current.args) == 1 and type(current.args[0]) is str):
                    match = re.search(r'\(os error ([1-9][0-9]{0,4})\)\s*\Z', current.args[0][-96:])
                    if match:
                        winerror = int(match[1])
                        source = 'native_loader_marker'
            return diagnostic(name, type(error).__name__, code,
                              winerror=winerror, errno=current.errno, loader_step=step,
                              loader_function=function, winerror_source=source)
        current = current.__cause__ or (None if current.__suppress_context__ else current.__context__)
    return diagnostic(name, type(error).__name__, code)


class WorkerFailure(Exception):
    def __init__(self, detail):
        self.detail = detail
        super().__init__(detail['code'])


class RerankerMemoryLimit(IngestionError):
    def __init__(self):
        super().__init__('RESOURCE_LIMIT')


def asset_memory_limit(detail, asset):
    if not isinstance(detail, dict) or detail.get('asset') != asset:
        return False
    if detail.get('category') == 'commit_admission':
        # Admission refusals happen before any allocation, at load or inference.
        return detail.get('operation') in {'asset_load', 'reranker_predict', 'clip_text_encode'}
    return (detail.get('operation') == 'asset_load'
            and detail.get('category') in {'commit_limit', 'allocation_failure'})


class AdmissionRefused(Exception):
    """Raised inside a worker when measured commit headroom refuses an allocation."""

    def __init__(self, operation, asset, decision):
        self.detail = diagnostic(operation, 'MemoryError', 'RESOURCE_LIMIT', asset=asset, admission=True)
        self.decision = decision.public()
        self.detail['admission'] = self.decision
        super().__init__('RESOURCE_LIMIT')


def require_admission(asset, phase, operation):
    """Recheck system commit right before an expensive allocation (no allocation here)."""
    from maintidoc.assistant.memory_admission import ALLOCATION_GATE, admit, read_system_memory
    with ALLOCATION_GATE:
        decision = admit(asset, phase, read_system_memory())
    if not decision.admitted:
        raise WorkerFailure(AdmissionRefused(operation, asset, decision).detail)
    return decision


def release_heap():
    """Return freed C-runtime heap pages to Windows after an eviction."""
    if sys.platform != 'win32':
        return None
    try:
        import ctypes
        return ctypes.cdll.ucrtbase._heapmin() == 0
    except (OSError, AttributeError):
        return None


def reranker_memory_limit(detail):
    return asset_memory_limit(detail, 'reranker')


def recoverable_cpu_allocation(detail):
    if (isinstance(detail, dict) and detail.get('category') == 'commit_admission'
            and detail.get('operation') != 'asset_load'):
        # Inference refused before allocating: resident models are intact.
        return True
    return reranker_memory_limit(detail) or asset_memory_limit(detail, 'clip_text')


@contextmanager
def operation(name, default='ENCODING_FAILED'):
    try:
        yield
    except WorkerFailure:
        raise
    except Exception as error:
        # Only explicit sentinel codes survive. Never stringify backend errors.
        code = default
        if (type(error) is ValueError and len(error.args) == 1 and isinstance(error.args[0], str)
                and error.args[0] in {'MODEL_UNAVAILABLE', 'INVALID_REQUEST'}):
            code = error.args[0]
        raise WorkerFailure(exception_diagnostic(name, error, code)) from None


def model_identity(payload):
    """Detect a manifest, runtime, snapshot path or local asset change."""
    assets = []
    allowed = MODEL_ROOT.resolve()
    for kind, path in sorted(payload['paths'].items()):
        root = Path(path).resolve()
        if not root.is_relative_to(allowed) or not root.is_dir():
            raise ValueError('MODEL_UNAVAILABLE')
        assets.append((kind, root, model_files(root, allowed)))
    return payload['model_stamp'], tuple(sorted(payload['versions'].items())), tuple(assets)


def model_files(root, allowed):
    """Rescan inventory live. Resolve link targets and reject escaped assets."""
    files = []
    pending = [root]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                path = Path(entry.path)
                info = path.lstat()
                is_link = (stat.S_ISLNK(info.st_mode)
                           or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
                if is_link:
                    target = path.resolve(strict=True)
                    if not target.is_relative_to(allowed):
                        raise ValueError('MODEL_UNAVAILABLE')
                    info = target.stat()
                elif stat.S_ISDIR(info.st_mode):
                    pending.append(path)
                    continue
                elif not stat.S_ISREG(info.st_mode):
                    continue
                else:
                    target = path
                files.append((path.relative_to(root), target, info.st_size, info.st_mtime_ns,
                              info.st_ino, info.st_ctime_ns))
    return tuple(sorted(files))


def load_asset(kind, paths):
    if kind in {'bge', 'clip_text'}:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(
            paths[kind],
            device='cpu',
            local_files_only=True,
            model_kwargs={'low_cpu_mem_usage': True},
        )
        if kind == 'bge':
            model.max_seq_length = 1024
        gc.collect()
        return model.eval()
    if kind == 'reranker':
        from sentence_transformers import CrossEncoder
        global PLANNED_RERANK_DEVICE
        device = PLANNED_RERANK_DEVICE or reranker_cuda_device()
        PLANNED_RERANK_DEVICE = None
        if device == 'cuda':
            # R9: fp16 on CUDA keeps the fp32 CPU ranking (top-1 17/17) at x21-35 speed.
            # R9-B lean path: fp16 weights straight to CUDA, no CPU fp32 copy.
            return LeanCudaReranker(Path(paths[kind]))
        model = CrossEncoder(
            paths[kind],
            device='cpu',
            local_files_only=True,
            max_length=1024,
            automodel_args={'low_cpu_mem_usage': True},
        )
        gc.collect()
        return model
    if kind == 'clip':
        from transformers import CLIPModel
        model = CLIPModel.from_pretrained(paths[kind], local_files_only=True, low_cpu_mem_usage=True).eval()
        gc.collect()
        return model
    from transformers import CLIPProcessor
    return CLIPProcessor.from_pretrained(paths['clip'], local_files_only=True)


PLANNED_RERANK_DEVICE = None


class LeanCudaReranker:
    """bge-reranker-v2-m3 resident on CUDA in fp16 (R9-B loader, in memory only).

    ``predict`` mirrors ``CrossEncoder.predict`` for a single-logit model: one
    sigmoid score per (question, passage) pair, in input order.
    """

    def __init__(self, path):
        import torch
        from safetensors import safe_open
        from transformers import AutoConfig, AutoModelForSequenceClassification, AutoTokenizer
        torch.backends.cudnn.enabled = False  # encoder-only transformer; avoids cuDNN host commit
        weights = path / 'model.safetensors'
        if not weights.is_file():
            raise ValueError('MODEL_UNAVAILABLE')
        config = AutoConfig.from_pretrained(path, local_files_only=True)
        if getattr(config, 'num_labels', 1) != 1:
            raise ValueError('MODEL_UNAVAILABLE')
        with torch.device('meta'):
            network = AutoModelForSequenceClassification.from_config(config)
        state = {}
        with safe_open(str(weights), framework='pt', device='cpu') as handle:
            for key in handle.keys():
                state[key] = handle.get_tensor(key).to('cuda', dtype=torch.float16)
        network.load_state_dict(state, strict=True, assign=True)
        del state
        for name, buffer in list(network.named_buffers()):
            if buffer.is_meta:  # non-persistent buffers are absent from the checkpoint
                owner, attr = name.rsplit('.', 1)
                if attr == 'position_ids':
                    value = torch.arange(config.max_position_embeddings, device='cuda').expand((1, -1))
                elif attr == 'token_type_ids':
                    value = torch.zeros((1, config.max_position_embeddings), dtype=torch.long, device='cuda')
                else:
                    raise ValueError('MODEL_UNAVAILABLE')
                network.get_submodule(owner).register_buffer(attr, value, persistent=False)
        self.model = network.eval()
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self._torch = torch
        gc.collect()
        torch.cuda.empty_cache()

    def predict(self, pairs, batch_size=4):
        torch = self._torch
        scores = []
        with torch.inference_mode():
            for start in range(0, len(pairs), batch_size):
                batch = pairs[start:start + batch_size]
                encoded = self.tokenizer([q for q, _ in batch], [t for _, t in batch], padding=True,
                                         truncation=True, max_length=1024, return_tensors='pt').to('cuda')
                scores.extend(torch.sigmoid(self.model(**encoded).logits.view(-1).float()).tolist())
        return scores


def reranker_network(model):
    network = getattr(model, 'model', None)
    return network if network is not None else model


def reranker_cuda_device():
    """Return 'cuda' when the fp16 GPU reranker is configured and fits, else 'cpu'.

    The query encoder never leaves the CPU. If VRAM is short (photo turn, other
    GPU tenant) the reranker loads as the validated CPU FP32 copy instead of
    failing the request; the caller records the fallback.
    """
    from maintidoc.config import RERANK_CUDA_MIN_FREE_BYTES, get_rerank_device
    if not TEXT_WORKER or get_rerank_device() != 'cuda_fp16':
        return 'cpu'
    try:
        import torch
        if not torch.cuda.is_available():
            return 'cpu'
        free, _total = torch.cuda.mem_get_info()
    except (RuntimeError, OSError, AttributeError):
        return 'cpu'
    if free < RERANK_CUDA_MIN_FREE_BYTES:
        return 'cpu'
    # WDDM backs VRAM with system commit: the GPU copy must also pass admission.
    try:
        from maintidoc.assistant.memory_admission import ALLOCATION_GATE, admit, read_system_memory
        with ALLOCATION_GATE:
            decision = admit('reranker_cuda', 'load', read_system_memory())
    except (ValueError, OSError, ImportError):
        return 'cpu'
    return 'cuda' if decision.admitted else 'cpu'


def reranker_placement(model):
    """Observed placement of a loaded reranker: 'cuda_fp16' or 'cpu_fp32'."""
    if isinstance(model, LeanCudaReranker):
        return 'cuda_fp16'
    parameters = getattr(reranker_network(model), 'parameters', None)
    for parameter in (parameters() if callable(parameters) else ()):
        return 'cuda_fp16' if parameter.device.type == 'cuda' else 'cpu_fp32'
    return 'cpu_fp32'


def asset(kind, paths, measurements):
    if kind in CACHE:
        measurements['cache_hits'].append(kind)
    else:
        started = perf_counter()
        key = 'processor_loading_seconds' if kind == 'clip_processor' else 'model_loading_seconds'
        try:
            with operation('asset_load'):
                CACHE[kind] = load_asset(kind, paths)
        except WorkerFailure as failure:
            failure.detail['asset'] = kind
            raise
        finally:
            measurements[key] += perf_counter() - started
        measurements['cache_misses'].append(kind)
    return CACHE[kind]


@contextmanager
def timed_cuda(torch, measurements, field):
    """Synchronized wall time includes host launch/copy overhead."""
    started = perf_counter()
    yield
    torch.cuda.synchronize()
    measurements[field] += perf_counter() - started


@contextmanager
def active_model(kind, paths, torch, measurements):
    model = asset(kind, paths, measurements)
    network = model.model if kind == 'reranker' else model
    failed = False
    try:
        with operation('model_to_cuda'), timed_cuda(torch, measurements, 'h2d_seconds'):
            model.to('cuda')
            if next(network.parameters()).device.type != 'cuda':
                raise ValueError('MODEL_UNAVAILABLE')
        yield model
    except Exception:
        failed = True
        raise
    finally:
        try:
            with operation('model_to_cpu'):
                with timed_cuda(torch, measurements, 'd2h_seconds'):
                    model.to('cpu')
                for tensors in (network.parameters(), network.buffers()):
                    if any(tensor.device.type != 'cpu' for tensor in tensors):
                        raise ValueError('ENCODING_FAILED')
                torch.cuda.empty_cache()
        except WorkerFailure:
            if not failed:
                raise


def encode_photo(torch, model, processor, payload):
    from PIL import Image
    raw = payload.get('photo_base64')
    if raw and (not isinstance(raw, str) or len(raw) > 12_000_000):
        raise ValueError('INVALID_REQUEST')
    with Image.open(BytesIO(base64.b64decode(raw, validate=True)) if raw else payload['photo']) as image:
        inputs = {key: value.to('cuda') for key, value in
                  processor(images=image.convert('RGB'), return_tensors='pt').items()}
    with torch.inference_mode():
        features = model.get_image_features(**inputs)
        if not isinstance(features, torch.Tensor):
            features = features.pooler_output
        return torch.nn.functional.normalize(features, dim=-1)[0].float().cpu().tolist()


def infer(payload, torch, measurements):
    phase = payload['phase']
    paths = payload['paths']
    if phase == 'rerank':
        with active_model('reranker', paths, torch, measurements) as model:
            with operation('reranker_predict'), timed_cuda(torch, measurements, 'inference_api_seconds'):
                pairs = [(payload['question'], text) for text in payload['texts']]
                return {'scores': [float(score) for score in model.predict(pairs, batch_size=4)]}
    if phase != 'query':
        with operation('worker_setup'):
            raise ValueError('INVALID_REQUEST')
    with active_model('bge', paths, torch, measurements) as model:
        with operation('bge_encode'), timed_cuda(torch, measurements, 'inference_api_seconds'):
            result = {'text': model.encode(payload['question'], normalize_embeddings=True).tolist()}
    if payload.get('visual_query'):
        with active_model('clip_text', paths, torch, measurements) as model:
            with operation('clip_text_encode'), timed_cuda(torch, measurements, 'inference_api_seconds'):
                result['visual_text'] = model.encode(payload['visual_query'], normalize_embeddings=True).tolist()
    if payload.get('photo') or payload.get('photo_base64'):
        processor = asset('clip_processor', paths, measurements)
        with active_model('clip', paths, torch, measurements) as model:
            with operation('clip_image'), timed_cuda(torch, measurements, 'inference_api_seconds'):
                result['visual_photo'] = encode_photo(torch, model, processor, payload)
    return result


def safe_error(error):
    detail = error.detail if isinstance(error, WorkerFailure) else exception_diagnostic(
        'worker_setup', error, 'ENCODING_FAILED')
    return {'error': detail['code'], 'diagnostic': detail}


def guarded_infer(payload, torch, measurements):
    try:
        return infer(payload, torch, measurements)
    except Exception as error:
        # Return no traceback or request content through a shared diagnostic channel.
        return safe_error(error)


def run(payload):
    global STAMP
    started = perf_counter()
    with operation('runtime_versions', 'MODEL_UNAVAILABLE'):
        if any(version(name) != value for name, value in payload['versions'].items()):
            raise ValueError('MODEL_UNAVAILABLE')
    with operation('model_identity', 'MODEL_UNAVAILABLE'):
        identity = model_identity(payload)
    invalidated = STAMP is not None and STAMP != identity
    if STAMP != identity:
        CACHE.clear()
        gc.collect()
        STAMP = identity

    import torch
    from filelock import FileLock

    measurements = dict(model_loading_seconds=0.0, processor_loading_seconds=0.0,
                        h2d_seconds=0.0, d2h_seconds=0.0, inference_api_seconds=0.0,
                        cache_hits=[], cache_misses=[], cache_invalidated=invalidated)
    lock_started = perf_counter()
    with operation('gpu_lock'), FileLock(str(GPU_LOCK), timeout=60):
        locked = perf_counter()
        with operation('cuda_setup'):
            if not torch.cuda.is_available():
                raise ValueError('MODEL_UNAVAILABLE')
            torch.manual_seed(42)
            torch.cuda.reset_peak_memory_stats()
        result = guarded_infer(payload, torch, measurements)
        if 'error' in result:
            CACHE.clear()
            STAMP = None
            gc.collect()
        if 'error' not in result:
            with operation('cuda_cleanup'):
                torch.cuda.synchronize()
                torch.cuda.empty_cache()
            result['execution'] = dict(
                **measurements, device=torch.cuda.get_device_name(0), placement='cuda', cpu_fallback=False,
                seconds=perf_counter() - locked, worker_seconds=perf_counter() - started,
                gpu_lock_wait_seconds=locked - lock_started,
                peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                idle_allocated_bytes=torch.cuda.memory_allocated(),
                idle_reserved_bytes=torch.cuda.memory_reserved(),
            )
    return result


def guarded(payload):
    try:
        return run(payload)
    except Exception as error:
        return safe_error(error)


def serve(stdin, protocol, *, measure_protocol=False, keep_cpu_allocation_failure=False):
    while line := stdin.readline():
        decoding = perf_counter()
        try:
            envelope = json.loads(line)
            request_id, payload = envelope['request_id'], envelope['payload']
        except (ValueError, KeyError, TypeError):
            # No valid request identifier to correlate. Parent observes EOF.
            return
        decoded = perf_counter()
        with redirect_stdout(sys.stderr):
            result = guarded(payload)
        reply = dict(request_id=request_id, result=result)
        if measure_protocol:
            encoding = perf_counter()
            wire = json.dumps(reply)
            encoded = perf_counter()
            timings = dict(request_decode_seconds=decoded - decoding,
                           reply_encode_seconds=encoded - encoding,
                           child_reply_encoded_at=encoded)
            protocol.write(wire[:-1] + ', "protocol": ' + json.dumps(timings) + '}\n')
        else:
            protocol.write(json.dumps(reply) + '\n')
        protocol.flush()
        if 'error' in result and not (keep_cpu_allocation_failure and
                                      recoverable_cpu_allocation(result.get('diagnostic'))):
            return
        # Do not keep the previous payload or response alive while awaiting stdin.
        del line, envelope, payload, result


if __name__ == '__main__':
    from maintidoc.observability import worker_environment
    from maintidoc.security.outbound import helper_offline

    os.environ.update(worker_environment(os.environ))
    helper_offline()
    if sys.argv[1] == '--serve':
        serve(sys.stdin, sys.stdout)
    else:
        value = guarded(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
        Path(sys.argv[2]).write_text(json.dumps(value), encoding='utf-8')
