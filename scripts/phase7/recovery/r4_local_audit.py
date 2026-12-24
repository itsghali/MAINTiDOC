"""Read-only R4 hardware, asset and historical residency evidence; no inference/download."""
import argparse
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import time

from maintidoc.assistant.memory_admission import read_system_memory, read_process_memory
from maintidoc.config import get_runtime_settings, subprocess_configuration

ROOT = Path(__file__).resolve().parents[3]
RECOVERY = ROOT / 'data/phase7/s2/recovery'
ARCHIVE = ROOT / 'data/phase6/s4/rt08-asset-recovery-20261213T190105925130Z.json'
PATHS = {
    'bge': 'embeddings/bge-m3',
    'clip': 'visual_encoders/clip-vit-base-patch32',
    'reranker': 'huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e',
    'clip_text': 'huggingface/hub/models--sentence-transformers--clip-ViT-B-32-multilingual-v1/snapshots/58edf8cada9e398793dca955574a48cbb7f18be2',
    'qwen': 'vlm_ollama', 'ocr': 'ocr/doctr', 'locks': 'locks',
}
RUNS = ('r1b-live-20261220T121545Z', 'r1b-live2-20261220T130020Z',
        'r2-selected-web-20261221T001652Z', 'r3-r3-matched-20261221T013800Z')


def scope_file(root, path):
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise ValueError('INVALID_ASSET_REFERENCE')
    return resolved


def read_hash(path):
    start = time.perf_counter()
    digest = sha256()
    size = 0
    with path.open('rb') as source:
        while chunk := source.read(1024 * 1024):
            size += len(chunk)
            digest.update(chunk)
    elapsed = time.perf_counter() - start
    return dict(bytes=size, sha256=digest.hexdigest(), seconds=elapsed,
                mib_per_second=size / 2**20 / max(elapsed, 1e-9))


def error_label(error):
    return 'ACCESS_DENIED' if isinstance(error, PermissionError) else type(error).__name__


def inventory(root, historical):
    result = {}
    for name, relative in PATHS.items():
        directory = root / relative
        past = historical.get(name, {})
        files = past.get('files', {})
        item = dict(configured_path=str(directory), historical_revision=past.get('revision'),
                    historical_required_bytes=sum(f.get('read', {}).get('bytes', 0) for f in files.values()),
                    historical_required_file_count=len(files), files={})
        result[name] = item
        try:
            start = time.perf_counter()
            # Inspect only the exact selected directory/snapshot, never other HF revisions.
            resolved = directory.resolve(strict=True)
            if not resolved.is_relative_to(root):
                raise ValueError('INVALID_ASSET_REFERENCE')
            entries = list(resolved.iterdir())
            item.update(status='DIRECTORY_READABLE', entry_count=len(entries),
                        metadata_seconds=time.perf_counter()-start, resolved_path=str(resolved))
        except (OSError, ValueError) as error:
            item['status'] = error_label(error)
            continue
        for filename, reference in files.items():
            path = directory / filename
            if name == 'qwen':
                path = (directory / 'manifests/registry.ollama.ai/library/qwen3.5/4b-q8_0'
                        if filename == 'manifest' else directory / 'blobs' / filename)
            receipt = dict(expected_sha256=reference.get('expected_sha256'), expectation=reference.get('expectation'))
            item['files'][filename] = receipt
            try:
                target = scope_file(root, path)
                receipt.update(resolved_path=str(target), reference_valid=True, read=read_hash(target))
                expected = receipt['expected_sha256']
                expected_bytes = reference.get('read', {}).get('bytes')
                size_matches = expected_bytes is None or receipt['read']['bytes'] == expected_bytes
                receipt['status'] = ('MISMATCH' if not size_matches else 'OBSERVED_ONLY' if not expected
                                     else 'MATCH' if receipt['read']['sha256'].startswith(expected) else 'MISMATCH')
                if name == 'bge' and filename == 'model.safetensors':
                    # First read cache state is unknown; no disruptive cache flush.
                    receipt['repeat_read'] = read_hash(target)
                    if receipt['repeat_read']['sha256'] != receipt['read']['sha256']:
                        receipt['status'] = 'MISMATCH'
            except (OSError, ValueError) as error:
                receipt['status'] = error_label(error)
        if files:
            states = {r['status'] for r in item['files'].values()}
            item['status'] = ('CHECKED_WITH_OBSERVED_ONLY' if states <= {'MATCH','OBSERVED_ONLY'} and 'OBSERVED_ONLY' in states
                              else 'MATCH' if states == {'MATCH'} else 'INCOMPLETE_OR_MISMATCH')
        else:
            item['status'] = 'METADATA_ONLY'
    return result


def historical_traces():
    report = {}
    for run in RUNS:
        collections = Counter()
        replies = []
        for file in (RECOVERY / run / 'traces').glob('*.jsonl'):
            with file.open(encoding='utf-8') as handle:
                for line in handle:
                    entry = json.loads(line)
                    fields = entry.get('metadata', {})
                    if entry.get('name') == 'runtime.cpu_worker':
                        collections[str(fields.get('worker_reused'))] += 1
                    if entry.get('name') == 'runtime.worker_reply':
                        replies.append({k: fields[k] for k in ('torch_import_seconds','model_loading_seconds',
                            'inference_api_seconds','worker_startup_seconds','cache_hits','cache_misses','asset_identity_seconds') if k in fields})
        report[run] = dict(cpu_worker_reuse=dict(collections), worker_replies=replies)
    return report


def hardware():
    cpu_name = None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
            cpu_name = winreg.QueryValueEx(key, 'ProcessorNameString')[0]
    except (OSError, ImportError): pass
    memory = read_system_memory()
    try:
        gpu = subprocess.run(['nvidia-smi','--query-gpu=name,memory.total,memory.used,utilization.gpu','--format=csv,noheader'],
                             capture_output=True, text=True, timeout=5, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError): gpu = None
    return dict(cpu_name=cpu_name, logical_cpus=os.cpu_count(), gpu=gpu,
                memory=asdict(memory) | {'available_commit_bytes': memory.available_commit_bytes} if memory else None,
                audit_process_memory=read_process_memory())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raw = ARCHIVE.read_bytes()
    prior = json.loads(raw)
    root = get_runtime_settings().model_root
    if root != MODEL_ROOT.resolve():
        raise SystemExit(f'R4 audit requires the authorized model root {MODEL_ROOT}')
    result = dict(captured_at=datetime.now(timezone.utc).isoformat(), hardware=hardware(),
                  configuration=subprocess_configuration(), historical_asset_source=str(ARCHIVE.relative_to(ROOT)),
                  historical_asset_source_sha256=sha256(raw).hexdigest(),
                  assets=inventory(root, prior['assets']), historical_storage=prior.get('storage', {}).get('read_probe'),
                  historical_residency=historical_traces())
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps({name: item['status'] for name, item in result['assets'].items()}))


if __name__ == '__main__': main()
