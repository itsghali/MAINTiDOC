"""Verify the configured offline assets before recovery benchmarks."""

from hashlib import sha256
import json
from pathlib import Path
import re
from time import perf_counter

from maintidoc.config import get_runtime_settings
from s3_data import frozen_inputs
from s4_recovery_evidence import archived_index_models
from s4_storage import bounded_reads, digest_read


class AssetMismatch(ValueError):
    """An available asset disagrees with its pinned identity or expected format."""


def checked_file(settings, path, expected=None, *, expected_size=None):
    resolved = settings.validate_model_path(path).resolve(strict=True)
    if not resolved.is_file():
        raise FileNotFoundError(path.name)
    if expected_size is not None and resolved.stat().st_size != expected_size:
        raise AssetMismatch('asset_size_mismatch')
    checksum, read = digest_read(resolved)
    if not read['bytes'] or (expected is not None and not checksum.startswith(expected)):
        raise AssetMismatch('asset_checksum_mismatch')
    return dict(resolved_path=str(resolved), sha256=checksum, expected_sha256=expected,
                expectation='full_sha256' if expected and len(expected) == 64 else
                'runtime_sha256_prefix' if expected else 'observed_only', read=read)


def record_files(asset, directory, expected, settings):
    resolved = settings.validate_model_path(directory).resolve(strict=True)
    asset['resolved_path'] = str(resolved)
    asset['files'] = {}
    for name, checksum in expected.items():
        asset['checking_file'] = name
        asset['files'][name] = checked_file(settings, resolved / name, checksum)
    asset.pop('checking_file', None)
    return resolved


def verify_ollama(asset, settings, model_digest):
    root = settings.model_path('vlm_ollama')
    manifest = settings.model_path('vlm_ollama', 'manifests', 'registry.ollama.ai', 'library',
                                   'qwen3.5', '4b-q8_0')
    asset['resolved_path'] = str(root)
    asset['checking_file'] = 'ollama_manifest'
    resolved = settings.validate_model_path(manifest).resolve(strict=True)
    started = perf_counter()
    with resolved.open('rb') as stream:
        payload = stream.read(1024 * 1024 + 1)
    elapsed = perf_counter() - started
    if not payload or len(payload) > 1024 * 1024 or sha256(payload).hexdigest() != model_digest:
        raise AssetMismatch('ollama_manifest_checksum_or_size_mismatch')
    data = json.loads(payload)
    if not isinstance(data, dict) or not isinstance(data.get('config'), dict) or not isinstance(data.get('layers'), list):
        raise AssetMismatch('invalid_ollama_manifest')
    descriptors = [data['config'], *data['layers']]
    asset['files'] = {'manifest': dict(resolved_path=str(resolved), sha256=model_digest,
                                       expected_sha256=model_digest, expectation='full_sha256',
                                       read=dict(bytes=len(payload), seconds=elapsed,
                                                 mib_per_second=len(payload) / 2**20 / max(elapsed, 1e-9)))}
    known_sizes = {}
    for descriptor in descriptors:
        if not isinstance(descriptor, dict):
            raise AssetMismatch('invalid_ollama_descriptor')
        digest = descriptor.get('digest')
        size = descriptor.get('size')
        if (not isinstance(digest, str) or not re.fullmatch(r'sha256:[0-9a-f]{64}', digest)
                or type(size) is not int or size < 1 or known_sizes.get(digest, size) != size):
            raise AssetMismatch('invalid_ollama_descriptor')
        name = digest.replace(':', '-')
        if digest in known_sizes:
            continue
        known_sizes[digest] = size
        asset['checking_file'] = name
        asset['files'][name] = checked_file(settings, root / 'blobs' / name, digest[7:], expected_size=size)
    asset.pop('checking_file', None)


def complete_inventory(report, app, evidence, *, coexistence_only=False):
    from rt08_oracle import MODEL_DIGEST

    settings = get_runtime_settings()
    indexed = archived_index_models(evidence)
    _, baseline = frozen_inputs()
    if indexed['bge']['files']['model.safetensors'] != baseline['models']['embedding']['sha256']:
        raise AssetMismatch('archived_bge_identity_mismatch')
    for kind in (('bge',) if coexistence_only else ('bge', 'clip')):
        report['preflight']['asset'] = kind
        asset = report['assets'].setdefault(kind, dict(configured_path=app.PATHS[kind], device='cuda'))
        expected = indexed[kind]['files']
        record_files(asset, app.PATHS[kind], expected, settings)

    if coexistence_only:
        report['preflight']['asset'] = 'qwen'
        verify_ollama(report['assets']['qwen'], settings, MODEL_DIGEST)
        return

    report['preflight']['asset'] = 'clip_text'
    text = settings.validate_model_path(app.PATHS['clip_text']).resolve(strict=True)
    asset = report['assets']['clip_text'] = {
        'configured_path': app.PATHS['clip_text'], 'revision': text.name, 'device': 'cuda',
    }
    # Different SentenceTransformer modules keep weights and tokenizers at
    # different depths. Pin content to an HF blob SHA when the cache exposes it.
    inventory = {'modules.json': None}
    for path in sorted(text.rglob('*')):
        if path.is_file() and (path.suffix in {'.safetensors', '.bin', '.json', '.model'}
                               or path.name in {'vocab.txt', 'merges.txt'}):
            target = settings.validate_model_path(path).resolve(strict=True)
            blob = target.name if target.parent.name == 'blobs' else ''
            inventory[path.relative_to(text).as_posix()] = blob if re.fullmatch(r'[0-9a-f]{64}', blob) else None
    if not any(Path(name).suffix in {'.safetensors', '.bin'} for name in inventory):
        raise FileNotFoundError('clip_text_weights')
    record_files(asset, text, inventory, settings)

    report['preflight']['asset'] = 'ocr'
    ocr_root = settings.model_path('ocr', 'doctr')
    asset = report['assets']['ocr'] = {'configured_path': str(ocr_root), 'device': 'cuda', 'runtime': 'docTR 1.1.0'}
    record_files(asset, ocr_root, {'db_resnet50-79bd7d70.pt': '79bd7d70',
                                  'crnn_vgg16_bn-0417f351.pt': '0417f351'}, settings)

    report['preflight']['asset'] = 'qwen'
    verify_ollama(report['assets']['qwen'], settings, MODEL_DIGEST)
    report['preflight']['asset'] = 'storage_read_probe'
    bge = report['assets']['bge']['files']
    report['storage']['read_probe'] = bounded_reads(
        Path(bge['model.safetensors']['resolved_path']),
        [Path(bge[name]['resolved_path']) for name in ('config.json', 'modules.json', 'tokenizer_config.json')],
    )
