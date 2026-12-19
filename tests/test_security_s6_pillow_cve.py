"""Pillow CVE regression tests: CVE-2026-112399 (APNG) and CVE-2026-96643 (repeated eXIf).

Both tests MUST FAIL on pillow==12.3.0 and PASS on pillow==13.0.0:
- APNG 15000x15000 (191 B) Image.open + seek(1):
  - pillow==12.3.0 allocates ~900 MB C-heap canvas BEFORE raising DecompressionBombError.
  - pillow==13.0.0 checks decompression bomb BEFORE allocation (bounded peak RSS delta & time).
- PNG with repeated 6-byte 'Exif\\x00\\x00' headers inside eXIf passed to Photos.put:
  - pillow==12.3.0 accepts it (quadratic CPU DoS).
  - pillow==13.0.0 raises SyntaxError in O(1), which Photos.put maps to INVALID_IMAGE.
"""
import io
import struct
import subprocess
import sys
import time
import zlib
from cryptography.fernet import Fernet
from PIL import Image
import pytest

from maintidoc.ingestion.model import IngestionError
from maintidoc.security.documents import Photos


def _png_chunk(ctype: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
    return struct.pack('>I', len(data)) + ctype + data + struct.pack('>I', crc)


def _make_crafted_apng(width: int = 15000, height: int = 15000) -> bytes:
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    actl = struct.pack('>II', 2, 0)
    raw = zlib.compress(b'\x00\x00\x00\x00\x00')
    fctl0 = struct.pack('>IIIIIHHBB', 0, 1, 1, 0, 0, 1, 10, 1, 0)
    fctl1 = struct.pack('>IIIIIHHBB', 1, 1, 1, 0, 0, 1, 10, 1, 0)
    return (
        sig
        + _png_chunk(b'IHDR', ihdr)
        + _png_chunk(b'acTL', actl)
        + _png_chunk(b'fcTL', fctl0)
        + _png_chunk(b'IDAT', raw)
        + _png_chunk(b'fcTL', fctl1)
        + _png_chunk(b'fdAT', struct.pack('>I', 2) + raw)
        + _png_chunk(b'IEND', b'')
    )


def _make_repeated_exif_png(repeats: int = 25000) -> bytes:
    buf = io.BytesIO()
    Image.new('RGB', (4, 4), (10, 20, 30)).save(buf, format='PNG')
    data = buf.getvalue()
    payload = b'Exif\x00\x00' * repeats
    return data[:-12] + _png_chunk(b'eXIf', payload) + data[-12:]


def test_pillow_cve_112399_apng_rejects_with_bounded_memory_and_time():
    """Run in a fresh subprocess so peak memory measures only this open+seek call."""
    apng = _make_crafted_apng(15000, 15000)
    code = (
        "import io, sys, time, psutil; "
        "from PIL import Image; "
        "raw = sys.stdin.buffer.read(); "
        "p = psutil.Process(); "
        "base = p.memory_info().rss; "
        "t0 = time.perf_counter(); "
        "raised = False\n"
        "try:\n"
        "    with Image.open(io.BytesIO(raw), formats=('JPEG','PNG','WEBP')) as im:\n"
        "        im.seek(1)\n"
        "except Image.DecompressionBombError:\n"
        "    raised = True\n"
        "dt = time.perf_counter() - t0; "
        "mi = p.memory_info(); "
        "peak = getattr(mi, 'peak_wset', None)\n"
        "if peak is None:\n"
        "    import resource; peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024\n"
        "print(f'{raised}|{dt:.4f}|{(peak - base)/1e6:.2f}')"
    )
    proc = subprocess.run([sys.executable, '-c', code], input=apng, capture_output=True, timeout=30)
    assert proc.returncode == 0, proc.stderr.decode(errors='replace')
    raised_s, dt_s, delta_mb_s = proc.stdout.decode().strip().split('|')
    assert raised_s == 'True', f'Expected DecompressionBombError, got {proc.stdout!r}'
    assert float(delta_mb_s) < 150.0, f'Unbounded APNG allocation before check: +{delta_mb_s} MB'
    assert float(dt_s) < 0.15, f'Slow APNG rejection: {dt_s}s'


def test_pillow_cve_112399_crafted_apng_rejected_by_photos_put(tmp_path):
    photos = Photos(tmp_path / 'photos', Fernet.generate_key().decode())
    with pytest.raises(IngestionError, match='INVALID_IMAGE'):
        photos.put('alice', _make_crafted_apng(15000, 15000))


def test_pillow_cve_96643_repeated_exif_rejected_as_invalid_image_in_bounded_time(tmp_path):
    photos = Photos(tmp_path / 'photos', Fernet.generate_key().decode())
    exif_png = _make_repeated_exif_png(25000)
    t0 = time.perf_counter()
    with pytest.raises(IngestionError, match='INVALID_IMAGE'):
        photos.put('alice', exif_png)
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.25, f'Repeated eXIf rejection took {elapsed:.3f}s'


def test_photos_put_maps_syntax_error_to_invalid_image(tmp_path, monkeypatch):
    photos = Photos(tmp_path / 'photos', Fernet.generate_key().decode())

    def raise_syntax(*args, **kwargs):
        raise SyntaxError('not a TIFF file')

    monkeypatch.setattr(Image, 'open', raise_syntax)
    with pytest.raises(IngestionError, match='INVALID_IMAGE'):
        photos.put('alice', b'\x89PNG\r\n\x1a\nfake')
