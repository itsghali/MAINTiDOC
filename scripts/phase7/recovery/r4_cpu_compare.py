"""R4 isolated CPU comparison: fixed synthetic inputs, approved weights, bounded arms.

Requires authorized model-root access (maintidoc.config) and an idle MAINTiDOC host. No downloads,
model changes, Qwen calls, document access, or global settings changes.
"""
import argparse
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[3] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from statistics import median
from time import perf_counter
from types import SimpleNamespace

from maintidoc.assistant.memory_admission import plan_residency, read_system_memory, headroom_bytes
from maintidoc.assistant.runtime_selector import select_runtime
from maintidoc.assistant.worker_manager import worker_profile
from maintidoc.config import get_runtime_settings, subprocess_configuration_stamp
from maintidoc.indexing.model import IndexConfig
from r4_local_audit import ARCHIVE, ROOT, PATHS, read_hash, scope_file

ARMS = ((8, 4), (4, 4), (8, 2), (8, 8))
QUESTIONS = (
    'Quelle est la tension nominale du module ?',
    ('Décrire les conditions de fonctionnement, les vérifications et les limites indiquées dans '
     'la documentation avant la maintenance du module de commande. ' * 5).strip(),
    'Quelle valeur correspond au courant maximum dans le tableau ?',
    'What does the amber status indicator mean? Indiquez la condition de défaut.',
)
TEXTS = (
    'Alimentation nominale : 24 VDC ; courant maximum : 2 A.',
    'Status indicator: amber means attention is required.',
    'Inspection visuelle du boîtier avant toute opération.',
    'Tableau des caractéristiques | tension | courant | température.',
    'Le module est configurable uniquement après vérification documentaire.',
    'Aucune valeur de courant ne figure dans cette section.',
    'Vérifier la documentation correspondant à la référence du module.',
    'Electrical characteristics must be checked against the approved manual.',
    'Consulter les limites environnementales et les conditions de stockage.',
    'Les informations du tableau ne s’appliquent pas à une autre référence.',
    'Maintenance requires an authorized technician and documented procedures.',
    'Le voyant vert indique le fonctionnement normal dans cet exemple.',
)


def compare(a, b):
    if not a or len(a) != len(b) or not all(math.isfinite(x) for x in (*a, *b)):
        raise ValueError('INVALID_NUMERICAL_OUTPUT')
    delta = max(abs(x-y) for x, y in zip(a, b))
    norm = math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
    cosine = sum(x*y for x, y in zip(a, b)) / norm if norm else None
    return dict(max_abs_difference=delta, cosine=cosine,
                same_order=sorted(range(len(a)), key=lambda i: (-a[i], i)) == sorted(range(len(b)), key=lambda i: (-b[i], i)))


def approved_assets(root):
    source = json.loads(ARCHIVE.read_bytes())['assets']
    paths = {}
    hashes = {}
    for name in ('bge', 'reranker'):
        directory = root / PATHS[name]
        paths[name] = str(directory)
        for filename, info in source[name]['files'].items():
            target = scope_file(root, directory / filename)
            measured = read_hash(target)
            expected = info.get('expected_sha256')
            if measured['bytes'] != info.get('read', {}).get('bytes'):
                raise ValueError('ASSET_SIZE_MISMATCH')
            if expected and not measured['sha256'].startswith(expected):
                raise ValueError('ASSET_DIGEST_MISMATCH')
            if filename == 'model.safetensors' and (not expected or len(expected) != 64):
                raise ValueError('UNTRUSTED_WEIGHTS')
            hashes[f'{name}/{filename}'] = measured['sha256']
    return paths, hashes


def check_headroom():
    snapshot = read_system_memory()
    if snapshot is None or snapshot.available_commit_bytes < headroom_bytes():
        raise RuntimeError('COMMIT_HEADROOM_UNAVAILABLE')


def run_arm(threads, batch, paths, stamp, config):
    from assistant_service import WorkerClient
    os.environ.update(MAINTIDOC_CPU_THREADS=str(threads), MAINTIDOC_CPU_INTEROP_THREADS='1',
                      MAINTIDOC_RERANK_BATCH_SIZE=str(batch))
    snapshot = read_system_memory()
    if snapshot is None or plan_residency(snapshot, ('torch_runtime','bge','reranker')).mode != 'full':
        raise RuntimeError('COMMIT_PLAN_NOT_FULL')
    python, pythonpath = select_runtime(config, mode='optimized')
    profile = worker_profile(python, pythonpath, IndexConfig().runtime_versions, True,
                             'cpu_fp32', subprocess_configuration_stamp())
    client = WorkerClient(profile)
    timings, outputs = [], []
    deadline = perf_counter() + 600
    try:
        for repeat in range(3):
            for q in QUESTIONS:
                for phase in ('query', 'rerank'):
                    check_headroom()
                    payload = dict(phase=phase, paths=paths, model_stamp=stamp,
                                   versions=dict(profile[2]), question=q)
                    if phase == 'rerank':
                        payload['texts'] = list(TEXTS)
                    start = perf_counter()
                    remaining = deadline - perf_counter()
                    if remaining <= 0:
                        raise RuntimeError('ARM_TIME_LIMIT')
                    result = client.call(payload, timeout=min(300, remaining), wait_check=check_headroom)
                    elapsed = perf_counter()-start
                    if 'error' in result:
                        raise RuntimeError('WORKER_FAILURE')
                    execution = result['execution']
                    if repeat and execution.get('cache_misses'):
                        raise RuntimeError('UNEXPECTED_WARM_LOAD')
                    timings.append(dict(repeat=repeat, phase=phase, seconds=elapsed, execution=execution))
                    outputs.append(result['text' if phase == 'query' else 'scores'])
    finally:
        client.close()
    warm = [t for t in timings if t['repeat']]
    return dict(threads=threads, batch=batch, timings=timings,
                warm_query_median=median(t['seconds'] for t in warm if t['phase']=='query'),
                warm_rerank_median=median(t['seconds'] for t in warm if t['phase']=='rerank'),
                warm_rerank_pairs_per_second=len(TEXTS)/median(t['seconds'] for t in warm if t['phase']=='rerank')), outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    # Reserve the new report path before touching the runtime. Never overwrite evidence.
    with args.output.open('x', encoding='utf-8') as report:
        result = dict(status='BLOCKED', arms=[])
        try:
            root = get_runtime_settings().model_root
            if root != MODEL_ROOT.resolve():
                raise ValueError('INVALID_MODEL_ROOT')
            paths, hashes = approved_assets(root)
            result['assets'] = hashes
            stamp = sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
            config = SimpleNamespace(**json.loads((ROOT/'data/phase1/s1/environment.json').read_bytes()))
            reference = None
            for threads, batch in ARMS:
                arm, outputs = run_arm(threads, batch, paths, stamp, config)
                result['arms'].append(arm)
                if reference is None:
                    reference = outputs
                else:
                    arm['numerical_comparison'] = [compare(a,b) for a,b in zip(reference, outputs)]
                print(f'R4 CPU arm {threads} threads, batch {batch}: complete', flush=True)
            result['status'] = 'COMPARISON_COMPLETE_REVIEW_REQUIRED'
        except Exception as error:
            result['error_type'] = type(error).__name__
            print(f'R4 CPU comparison blocked: {type(error).__name__}', flush=True)
        finally:
            json.dump(result, report, indent=2)
    return 0 if result['status'].startswith('COMPARISON_COMPLETE') else 2


if __name__ == '__main__':
    raise SystemExit(main())
