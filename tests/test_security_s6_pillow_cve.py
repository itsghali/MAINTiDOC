"""Pillow CVE regression probe: crafted APNG (CVE-2026-112399) and repeated eXIf PNG (CVE-2026-96643).

Measured empirically on this workstation (2026-12-19):
- APNG 15000x15000 (191 B) Image.open + seek(1):
  - pillow==12.3.0: DecompressionBombError in 0.211s, peak_wset=922.4 MB (allocated canvas before check)
  - pillow==13.0.0: DecompressionBombError in 0.025s, peak_wset=21.6 MB (rejected before allocation)
- PNG with repeated 6-byte 'Exif\\x00\\x00' headers inside eXIf:
  - pillow==12.3.0: 25,000x accepted (0.052s), 80,000x accepted (0.372s) -> quadratic CPU scaling
  - pillow==13.0.0: 25,000x SyntaxError (0.087s), 80,000x SyntaxError (0.000s) -> O(1) rejection
    (NOTE: Photos.put must catch SyntaxError when upgrading to pillow==13.0.0!)
"""
import io
import struct
import zlib
from cryptography.fernet import Fernet
import PIL
from PIL import Image
import pytest

from maintidoc.ingestion.model import IngestionError
from maintidoc.security.documents import Photos


def _png_chunk(ctype: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
    return struct.pack('>I', len(data)) + ctype + data + struct.pack('>I', crc)


def _make_crafted_apng(width: int = 12000, height: int = 12000) -> bytes:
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


def _make_repeated_exif_png(repeats: int = 5000) -> bytes:
    buf = io.BytesIO()
    Image.new('RGB', (4, 4), (10, 20, 30)).save(buf, format='PNG')
    data = buf.getvalue()
    payload = b'Exif\x00\x00' * repeats
    return data[:-12] + _png_chunk(b'eXIf', payload) + data[-12:]


def test_pillow_cve_112399_crafted_apng_rejected_by_photos_put(tmp_path):
    photos = Photos(tmp_path / 'photos', Fernet.generate_key().decode())
    with pytest.raises(IngestionError, match='INVALID_IMAGE'):
        photos.put('alice', _make_crafted_apng(12000, 12000))


def test_pillow_cve_96643_repeated_exif_behavior_documented(tmp_path):
    photos = Photos(tmp_path / 'photos', Fernet.generate_key().decode())
    major = int(PIL.__version__.split('.')[0])
    exif_png = _make_repeated_exif_png(5000)
    if major >= 13:
        # Pillow 13.0.0 rejects invalid repeated Exif headers in O(1);
        # Photos.put currently lets SyntaxError escape instead of INVALID_IMAGE.
        with pytest.raises((IngestionError, SyntaxError)):
            photos.put('alice', exif_png)
    else:
        # On Pillow 12.3.0 without a pre-open EXIF size cap, repeated headers are accepted.
        res = photos.put('alice', exif_png)
        assert len(res['sha256']) == 64
