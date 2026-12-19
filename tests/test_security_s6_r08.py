"""R-08 regression tests: Photos.put format whitelist + DecompressionBombWarning error, and ingestion is_repaired check."""
import io
import warnings
from cryptography.fernet import Fernet
from PIL import Image
import pytest

from maintidoc.ingestion import worker as ing_worker
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.documents import Photos


@pytest.mark.parametrize('fmt', ['TIFF', 'GIF', 'BMP'])
def test_r08_photos_put_rejects_disallowed_image_formats(tmp_path, fmt):
    photos = Photos(tmp_path / 'photos', Fernet.generate_key().decode())
    buf = io.BytesIO()
    Image.new('RGB', (16, 16), (10, 20, 30)).save(buf, format=fmt)
    with pytest.raises(IngestionError, match='INVALID_IMAGE'):
        photos.put('alice', buf.getvalue())


@pytest.mark.parametrize('fmt', ['JPEG', 'PNG', 'WEBP'])
def test_r08_photos_put_accepts_allowed_formats(tmp_path, fmt):
    photos = Photos(tmp_path / 'photos', Fernet.generate_key().decode())
    buf = io.BytesIO()
    Image.new('RGB', (16, 16), (10, 20, 30)).save(buf, format=fmt)
    entry = photos.put('alice', buf.getvalue())
    assert len(entry['sha256']) == 64


def test_r08_photos_put_treats_decompression_bomb_warning_as_error(tmp_path, monkeypatch):
    photos = Photos(tmp_path / 'photos', Fernet.generate_key().decode())
    buf = io.BytesIO()
    Image.new('RGB', (8, 8), (1, 2, 3)).save(buf, format='PNG')
    real_open = Image.open

    def warning_open(*args, **kwargs):
        warnings.warn('bomb warning', Image.DecompressionBombWarning)
        return real_open(*args, **kwargs)

    monkeypatch.setattr(Image, 'open', warning_open)
    with pytest.raises(IngestionError, match='INVALID_IMAGE'):
        photos.put('alice', buf.getvalue())


def test_r08_ingestion_extract_rejects_repaired_pdf(tmp_path):
    # Minimal malformed PDF that PyMuPDF repairs on open (missing/broken xref).
    broken = tmp_path / 'repaired.pdf'
    broken.write_bytes(
        b'%PDF-1.4\n'
        b'1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n'
        b'2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n'
        b'3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] >> endobj\n'
        b'trailer << /Root 1 0 R >>\n%%EOF\n'
    )
    import pymupdf
    with pymupdf.open(broken) as d:
        assert d.is_repaired is True
    with pytest.raises(IngestionError, match='INVALID_PDF'):
        ing_worker.extract(broken, {})
