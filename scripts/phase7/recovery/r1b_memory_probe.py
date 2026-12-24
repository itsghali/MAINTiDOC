"""R1-B Mission A: staged, isolated memory measurement of the CPU worker models.

Parent mode (default) spawns one child per variant with the exact worker
runtime (same interpreter, dependency paths, thread settings and loader code
as ``maintidoc.assistant.cpu_worker``) and records:

* system commit (Windows ``GetPerformanceInfo``) before spawn / after exit,
* per-stage child private bytes, peak commit (``PeakPagefileUsage``),
  working set and peak working set,
* resident Ollama/llama-server private bytes (Qwen residency) and GPU memory.

Child mode measures itself; it never sends document content anywhere and uses
only fixed synthetic strings. No model weights are modified or downloaded.
"""

import argparse
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
import ctypes
import gc
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

QUESTION = "Quelle est la plage d'alimentation electrique du Searchline Excel ?"
PASSAGE = ("La tension d'alimentation nominale est de 24 V CC, la plage admissible "
           "s'etendant de 18 a 32 V CC mesuree aux bornes du detecteur. ") * 3


class PMC(ctypes.Structure):
    _fields_ = [
        ('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
        ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
        ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
        ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
        ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t),
        ('PrivateUsage', ctypes.c_size_t),
    ]


def process_memory(pid=None):
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    handle = k32.OpenProcess(0x0410, False, pid or os.getpid())
    if not handle:
        return None
    try:
        pmc = PMC()
        pmc.cb = ctypes.sizeof(pmc)
        if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
            return None
        mib = 1048576
        return dict(private_mib=round(pmc.PrivateUsage / mib, 1),
                    peak_commit_mib=round(pmc.PeakPagefileUsage / mib, 1),
                    working_set_mib=round(pmc.WorkingSetSize / mib, 1),
                    peak_working_set_mib=round(pmc.PeakWorkingSetSize / mib, 1))
    finally:
        k32.CloseHandle(handle)


def system_memory():
    sys.path.insert(0, str(ROOT / 'src'))
    from maintidoc.assistant.memory_admission import read_system_memory
    snap = read_system_memory()
    if snap is None:
        return None
    mib = 1048576
    return dict(commit_available_mib=round(snap.available_commit_bytes / mib, 1),
                commit_total_mib=round(snap.commit_total_bytes / mib, 1),
                commit_limit_mib=round(snap.commit_limit_bytes / mib, 1),
                physical_available_mib=round(snap.physical_available_bytes / mib, 1)
                if snap.physical_available_bytes is not None else None)


def emit(stage, **extra):
    record = dict(stage=stage, t=round(time.time(), 3), system=system_memory(), process=process_memory())
    record.update(extra)
    print('R1B_STAGE ' + json.dumps(record), flush=True)


def heapmin():
    """Ask the C runtime heap to return free pages (numerics untouched)."""
    try:
        return ctypes.cdll.ucrtbase._heapmin() == 0
    except (OSError, AttributeError):
        return None


def child(args):
    paths = json.loads(os.environ['R1B_MODEL_PATHS'])
    os.environ['CUDA_VISIBLE_DEVICES'] = '-1'
    emit('1_before_torch')
    started = time.perf_counter()
    import torch
    from maintidoc.config import get_cpu_settings
    settings = get_cpu_settings()
    torch.set_num_threads(settings.threads)
    torch.set_num_interop_threads(settings.interop_threads)
    emit('2_after_torch_init', seconds=round(time.perf_counter() - started, 3),
         threads=settings.threads, cuda_available=torch.cuda.is_available())
    from maintidoc.assistant import worker, cpu_worker
    measurements = dict(model_loading_seconds=0.0, processor_loading_seconds=0.0,
                        cache_hits=[], cache_misses=[])
    order = args.models.split(',')
    for kind in order:
        started = time.perf_counter()
        model = worker.asset(kind, paths, measurements)
        params = sum(p.numel() * p.element_size() for p in getattr(model, 'model', model).parameters())
        emit(f'3_after_{kind}_load', seconds=round(time.perf_counter() - started, 2),
             parameter_mib=round(params / 1048576, 1))
        if args.heapmin:
            gc.collect()
            emit(f'3b_after_{kind}_load_heapmin', heapmin=heapmin())
        started = time.perf_counter()
        with torch.inference_mode():
            if kind == 'bge':
                model.encode(QUESTION, normalize_embeddings=True)
            elif kind == 'clip_text':
                model.encode('equipment diagram voyant orange', normalize_embeddings=True)
            else:
                texts = [PASSAGE[: 120 + 7 * i] for i in range(25)]
                cpu_worker.predict_rerank_scores(model, QUESTION, texts, batch_size=4)
        gc.collect()
        emit(f'4_after_{kind}_infer', seconds=round(time.perf_counter() - started, 3))
        del model
    if args.repeat:
        for round_index in range(args.repeat):
            with torch.inference_mode():
                for kind in order:
                    model = worker.CACHE[kind]
                    if kind == 'reranker':
                        cpu_worker.predict_rerank_scores(model, QUESTION, [PASSAGE] * 25, batch_size=4)
                    else:
                        model.encode(QUESTION, normalize_embeddings=True)
                    del model
            gc.collect()
        emit('5_after_repeated_requests', rounds=args.repeat)
    for kind in reversed(order):
        del worker.CACHE[kind]
        gc.collect()
        emit(f'6_after_evict_{kind}')
    emit('7_after_heapmin', heapmin=heapmin())


def worker_environment():
    sys.path.insert(0, str(ROOT / 'src'))
    sys.path.insert(0, str(ROOT / 'scripts' / 'phase1'))
    from maintidoc.config import get_runtime_settings, subprocess_configuration
    audit = json.loads(Path(get_runtime_settings().runtime_audit).read_text(encoding='utf-8'))
    env = dict(os.environ, **subprocess_configuration())
    env['PYTHONPATH'] = os.pathsep.join([str(ROOT / 'src'), *audit['paths']])
    env['CUDA_VISIBLE_DEVICES'] = '-1'
    env['PYTHONIOENCODING'] = 'utf-8'
    paths = {
        'bge': str(MODEL_ROOT / "embeddings/bge-m3"),
        'clip_text': str(MODEL_ROOT / "huggingface/hub/models--sentence-transformers--clip-ViT-B-32-multilingual-v1/snapshots/58edf8cada9e398793dca955574a48cbb7f18be2"),
        'reranker': str(MODEL_ROOT / "huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"),
    }
    env['R1B_MODEL_PATHS'] = json.dumps(paths)
    return env


def external_residency():
    result = {}
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command',
                              "Get-Process llama-server,ollama -ErrorAction SilentlyContinue | "
                              "Select-Object Id,ProcessName,PrivateMemorySize64,WorkingSet64 | ConvertTo-Json"],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        data = json.loads(out) if out else []
        data = data if isinstance(data, list) else [data]
        result['processes'] = [dict(name=d['ProcessName'], private_mib=round(d['PrivateMemorySize64'] / 1048576, 1),
                                    working_set_mib=round(d['WorkingSet64'] / 1048576, 1)) for d in data]
    except (OSError, ValueError, subprocess.SubprocessError):
        result['processes'] = None
    try:
        gpu = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        used, total = (int(x) for x in gpu.split(','))
        result['gpu'] = dict(used_mib=used, total_mib=total)
    except (OSError, ValueError, subprocess.SubprocessError):
        result['gpu'] = None
    return result


def parent(args):
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    env = worker_environment()
    # Same interpreter as the application model workers (ingestion config).
    python = json.loads((ROOT / 'data/phase1/s1/environment.json').read_text(encoding='utf-8'))['worker_python']
    variants = [v.split(':') for v in args.variants.split(';')]
    for name, models, *flags in variants:
        record = dict(variant=name, models=models, flags=flags, before=system_memory(),
                      external_before=external_residency(), stages=[])
        command = [python, '-B', '-u', str(Path(__file__).resolve()), '--child', '--models', models]
        if 'heapmin' in flags:
            command.append('--heapmin')
        for flag in flags:
            if flag.startswith('repeat='):
                command += ['--repeat', flag.split('=')[1]]
        started = time.perf_counter()
        # stderr goes to a file: an unread pipe would deadlock the child (attempt 2 evidence).
        stderr_path = out / f'probe-{name}.stderr.log'
        stderr_file = open(stderr_path, 'w', encoding='utf-8')
        proc = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=stderr_file, text=True,
                                encoding='utf-8', cwd=str(ROOT))
        peak_private = 0.0
        for line in proc.stdout:
            if line.startswith('R1B_STAGE '):
                stage = json.loads(line[len('R1B_STAGE '):])
                record['stages'].append(stage)
                peak_private = max(peak_private, (stage.get('process') or {}).get('peak_commit_mib') or 0)
                print(name, stage['stage'], stage.get('process'), (stage.get('system') or {}).get('commit_available_mib'),
                      flush=True)
                (out / f'probe-{name}.partial.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
        proc.wait()
        stderr_file.close()
        stderr = stderr_path.read_text(encoding='utf-8', errors='replace')
        record['returncode'] = proc.wait()
        record['seconds'] = round(time.perf_counter() - started, 2)
        time.sleep(2)
        record['after_exit'] = system_memory()
        record['external_after'] = external_residency()
        record['child_peak_commit_mib'] = peak_private
        record['stderr_tail'] = [l for l in stderr.splitlines() if 'Error' in l or 'error' in l][-5:]
        (out / f'probe-{name}.json').write_text(json.dumps(record, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--child', action='store_true')
    parser.add_argument('--models', default='bge,reranker,clip_text')
    parser.add_argument('--heapmin', action='store_true')
    parser.add_argument('--repeat', type=int, default=0)
    parser.add_argument('--output', default='')
    parser.add_argument('--variants', default='full:bge,reranker,clip_text:repeat=3')
    parsed = parser.parse_args()
    if parsed.child:
        child(parsed)
    else:
        parent(parsed)
