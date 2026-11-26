"""Download official Ollama manifests/blobs with verified TLS and SHA-256.

Workaround for this host's Go/R2 certificate failure; no TLS bypass.
Only writes the explicitly supplied isolated model store.
"""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

store = Path(sys.argv[1]).resolve()
models = sys.argv[2:]
store.mkdir(parents=True, exist_ok=True)
(store / 'blobs').mkdir(exist_ok=True)
manifests = {}
jobs = {}
for name in models:
    family, tag = name.split(':', 1)
    url = f'https://registry.ollama.ai/v2/library/{family}/manifests/{tag}'
    raw = urllib.request.urlopen(url, timeout=30).read()
    manifest = json.loads(raw)
    manifests[name] = raw
    for layer in [manifest['config'], *manifest['layers']]:
        jobs[layer['digest']] = (family, layer)

def fetch(job):
    digest, (family, layer) = job
    target = store / 'blobs' / digest.replace(':', '-')
    if target.exists() and target.stat().st_size == layer['size']:
        with target.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() == digest.split(':')[1]:
                return
    partial = target.with_suffix('.verified-download')
    url = f'https://registry.ollama.ai/v2/library/{family}/blobs/{digest}'
    h = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=180) as response, partial.open('wb') as f:
        while chunk := response.read(4 * 1024 * 1024):
            f.write(chunk)
            h.update(chunk)
    assert partial.stat().st_size == layer['size'], digest
    assert h.hexdigest() == digest.split(':')[1], digest
    partial.replace(target)
    print('verified', digest, layer['size'], flush=True)

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(fetch, jobs.items()))
for name, raw in manifests.items():
    family, tag = name.split(':', 1)
    target = store / 'manifests' / 'registry.ollama.ai' / 'library' / family / tag
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    print('installed', name, hashlib.sha256(raw).hexdigest(), flush=True)
