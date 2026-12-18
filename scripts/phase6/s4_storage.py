"""Read-only Windows storage discovery and bounded post-preflight read probes."""

from hashlib import file_digest
import json
from pathlib import Path
from statistics import median
import subprocess
from time import perf_counter

from maintidoc.assistant import worker


def snapshot(model_root):
    root = Path(model_root)
    result = {'mount': root.anchor, 'model_root': str(root)}
    for key, path in (('mount_access', Path(root.anchor)), ('model_root_access', root)):
        try:
            path.stat()
        except OSError as error:
            result[key] = worker.exception_diagnostic('asset_preflight', error, 'MODEL_UNAVAILABLE')
        else:
            result[key] = {'category': 'accessible'}
    if len(root.drive) == 2 and root.drive[1] == ':':
        script = Path(__file__).with_name('Get-P6S4Storage.ps1')
        try:
            output = subprocess.run(
                ['powershell.exe', '-NoProfile', '-NonInteractive', '-File', str(script), '-Drive', root.drive[0]],
                capture_output=True, check=True, timeout=45,
            )
            result['windows'] = json.loads(output.stdout)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            result['windows_probe_failure'] = worker.exception_diagnostic('asset_preflight', error, 'MODEL_UNAVAILABLE')
    result['status'] = storage_status(result)
    return result


def storage_status(result):
    mount = result['mount_access']['category']
    if mount != 'accessible':
        return {'missing_file': 'DRIVE_UNAVAILABLE', 'access_denied': 'DRIVE_ACCESS_DENIED'}.get(mount, 'DRIVE_IO_ERROR')
    model_root = result['model_root_access']['category']
    if model_root != 'accessible':
        return {'missing_file': 'MODEL_ROOT_MISSING', 'access_denied': 'MODEL_ROOT_ACCESS_DENIED'}.get(
            model_root, 'MODEL_ROOT_IO_ERROR')
    windows = result.get('windows', {})
    volume = windows.get('volume')
    disk = windows.get('disk') or {}
    reliability = windows.get('reliability') or {}
    if disk.get('offline') is True or disk.get('health') in {'Warning', 'Unhealthy'}:
        return 'PHYSICAL_STORAGE_WARNING'
    if any((reliability.get(key) or 0) > 0 for key in ('ReadErrorsUncorrected', 'WriteErrorsUncorrected')):
        return 'UNCORRECTED_MEDIA_ERRORS_REVIEW_REQUIRED'
    if windows.get('dirty_bit') is True:
        return 'FILESYSTEM_DIRTY'
    if not volume:
        return 'VOLUME_HEALTH_UNAVAILABLE'
    if volume.get('health') != 'Healthy' or set(volume.get('operational', [])) != {'OK'}:
        return 'VOLUME_REVIEW_REQUIRED'
    if windows.get('dirty_bit') is not False:
        return 'VOLUME_DIRTY_STATE_UNAVAILABLE'
    return 'READY'


def digest_read(path):
    size = path.stat().st_size
    start = perf_counter()
    with path.open('rb') as stream:
        checksum = file_digest(stream, 'sha256').hexdigest()
    elapsed = perf_counter() - start
    return checksum, {'bytes': size, 'seconds': elapsed, 'mib_per_second': size / 2**20 / max(elapsed, 1e-9)}


def bounded_reads(weight, small_files):
    sequential_bytes = 0
    with weight.open('rb', buffering=0) as stream:
        size = weight.stat().st_size
        started = perf_counter()
        for _ in range(32):
            sequential_bytes += len(stream.read(2**20))
        sequential_elapsed = perf_counter() - started
        random = []
        for i in range(32):
            start = perf_counter()
            stream.seek(((max(size - 4096, 0) * ((17 * i) % 32)) // 32) & ~4095)
            stream.read(4096)
            random.append(perf_counter() - start)
    metadata = []
    for path in small_files:
        start = perf_counter()
        with path.open('rb') as stream:
            stream.read(4096)
        metadata.append(perf_counter() - start)
    return dict(sequential_bytes=sequential_bytes, sequential_seconds=sequential_elapsed,
                sequential_mib_per_second=sequential_bytes / 2**20 / max(sequential_elapsed, 1e-9),
                random_samples=len(random), random_p50_ms=median(random) * 1000, random_max_ms=max(random) * 1000,
                small_file_samples=len(metadata), small_file_p50_ms=median(metadata) * 1000,
                cache_scope='Normal Windows cache. Weight verification can already have warmed it.')
