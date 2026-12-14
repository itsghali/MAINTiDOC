"""Compare the existing CPU and CUDA cache builder on a bounded RT08 sample."""

from contextlib import closing
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sqlite3
import struct
import subprocess
from time import perf_counter

from filelock import FileLock
from maintidoc.observability import worker_environment
from s4_recovery_evidence import MAPPING


def matrix(path, identities):
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as connection:
        rows = connection.execute('SELECT id, vector, checksum FROM vectors').fetchall()
    vectors = {}
    for identity, data, checksum in rows:
        if identity in identities:
            if sha256(data).hexdigest() != checksum:
                raise ValueError('Comparison vector checksum mismatch')
            vectors[identity] = struct.unpack('<1024f', data)
    if vectors.keys() != identities:
        raise ValueError('Incomplete comparison cache')
    return vectors


def dot(left, right):
    return math.fsum(a * b for a, b in zip(left, right, strict=True))


def compare(cpu, cuda, passages, targets):
    identities = cpu.keys()
    if identities != cuda.keys() or not identities or not targets:
        raise ValueError('Comparison vectors differ in coverage')
    minimum_cosine = min(dot(cpu[key], cuda[key]) / math.sqrt(dot(cpu[key], cpu[key]) * dot(cuda[key], cuda[key]))
                         for key in identities)
    max_error = max(abs(a - b) for key in identities for a, b in zip(cpu[key], cuda[key], strict=True))
    counts = {'queries': len(targets), 'passages': len(passages), 'top_5_set_agreement': 0,
              'cpu_hit_at_5': 0, 'cuda_hit_at_5': 0, 'cpu_hit_at_20': 0, 'cuda_hit_at_20': 0}
    for target in targets.values():
        positive = set(target['positive_vectors'])
        rankings = {}
        for device, values in (('cpu', cpu), ('cuda', cuda)):
            vector = values[target['vector']]
            order = sorted(passages, key=lambda key: (-dot(vector, values[key]), key))
            counts[device + '_hit_at_5'] += bool(positive.intersection(order[:5]))
            counts[device + '_hit_at_20'] += bool(positive.intersection(order[:20]))
            rankings[device] = set(order[:5])
        counts['top_5_set_agreement'] += rankings['cpu'] == rankings['cuda']
    return dict(counts, minimum_cosine=minimum_cosine, maximum_absolute_error=max_error,
                scope='Sampled dense ranking using the same representations. Active Qdrant is outside this comparison.')


def run(app, profile, evidence):
    comparison = dict(status='FAILED', sample_count=24, devices={})
    script = Path(__file__).with_name('rt08_index_cache.py')
    stamp = sha256(script.read_bytes()).hexdigest()[:16]
    python, pythonpath, versions = profile[:3]
    libraries = app.worker_paths(pythonpath, versions)
    env = worker_environment(dict(os.environ, PYTHONPATH=os.pathsep.join(
        (str(script.resolve().parents[2] / 'src'), *libraries))))
    paths = {device: evidence / f'rt08-cache-final-{stamp}-{device}.sqlite3' for device in ('cpu', 'cuda')}
    with FileLock(str(evidence / (f'rt08-cache-final-{stamp}.lock')), timeout=5):
        for device, path in paths.items():
            print(f'[P6-S4] Bounded indexing comparison: {device}', flush=True)
            started = perf_counter()
            try:
                execution = subprocess.run(
                    [python, '-B', '-X', 'utf8', str(script), str(evidence / MAPPING), str(path),
                     '--device', device, '--sample-count', str(comparison['sample_count'])],
                    env=env, capture_output=True, timeout=900, text=True, encoding='utf-8',
                )
            except (OSError, subprocess.SubprocessError) as error:
                comparison['devices'][device] = {'status': 'FAILED', 'exception_class': type(error).__name__}
                return comparison
            if execution.returncode or not execution.stdout.strip():
                comparison['devices'][device] = {'status': 'FAILED', 'exit_code': execution.returncode}
                return comparison
            metrics = json.loads(execution.stdout.splitlines()[-1])
            metrics.update(wall_seconds=perf_counter() - started, cache_path=str(path))
            comparison['devices'][device] = metrics
        cpu, cuda = (comparison['devices'][device] for device in ('cpu', 'cuda'))
        if cpu['query_targets'] != cuda['query_targets'] or cpu['passage_vectors'] != cuda['passage_vectors']:
            raise ValueError('Comparison sample changed between devices')
        targets = cpu['query_targets']
        passages = cpu['passage_vectors']
        identities = set(passages) | {q['vector'] for q in targets.values()}
        comparison['parity'] = compare(*(matrix(paths[device], identities) for device in ('cpu', 'cuda')),
                                       passages, targets)
    comparison['status'] = 'COMPLETE'
    return comparison
