"""P7-S4 upload limits, content sniffing and malware scan. EICAR is the harmless industry test string."""
import io
import json
import os
import subprocess
from types import SimpleNamespace

from cryptography.fernet import Fernet
from PIL import Image
import pymupdf
import pytest

import malware_scan
import manual_import as imports
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.documents import Photos
from maintidoc.security.http import PHOTO_BYTES
from test_p7s3_ticket_http import bearer, env  # noqa: F401
from test_security_identity import error, identity  # noqa: F401

EICAR = 'X5O!P%@AP[4\\PZX54(P^)7CC)7}$' + 'EICAR-STANDARD-ANTIVIRUS-TEST-FILE' + '!$H+H*'


def pdf(attachment=None):
    with pymupdf.open() as document:
        document.new_page().insert_text((72, 72), 'TEST_ONLY')
        if attachment:
            document.embfile_add('note.txt', attachment)
        return document.tobytes()


def image(fmt='PNG', size=(32, 32)):
    output = io.BytesIO()
    Image.new('RGB', size, 'white').save(output, format=fmt)
    return output.getvalue()


def nothing_written(root):
    return not list(root.rglob('*.pdf')) and not list(root.rglob('catalogue.json'))


# --- sizes and content ---------------------------------------------------------------

def test_approved_sizes():
    assert imports.MAX_BYTES == 50_000_000 and PHOTO_BYTES == 10_000_000


def test_photo_size_boundary_over_http(env):
    def post(raw):
        return env.client.post('/api/v1/photos', headers=bearer(env), content=raw)
    # Trailing bytes after a valid image are dropped by the re-encoding; only the size matters here.
    padded = image() + b'\0' * (PHOTO_BYTES - len(image()))
    accepted = post(padded)
    assert accepted.status_code == 200, accepted.text
    assert len(env.photos.read('alice', accepted.json()['sha256'])) < 10_000
    error(post(padded + b'\0'), 413, 'BODY_TOO_LARGE')


@pytest.mark.parametrize('raw', [pdf(), b'MZ' + b'\0' * 64, b'<svg xmlns="http://www.w3.org/2000/svg"/>',
                                 b'GIF89a' + b'\0' * 32, b'\x89PNG\r\n\x1a\n' + b'\0' * 32],
                         ids=['pdf', 'exe', 'svg', 'gif', 'png-magic-only'])
def test_photo_type_comes_from_the_bytes_not_from_the_declared_type(env, raw):
    response = env.client.post('/api/v1/photos', headers=bearer(env) | {'Content-Type': 'image/png'}, content=raw)
    assert response.status_code == 503 and response.json()['error']['code'] == 'INVALID_IMAGE'
    assert env.photos.entries('alice') == []


def test_photo_pixel_limit_is_checked_before_decoding(tmp_path, monkeypatch):
    raw = image(size=(5001, 4000))  # A few KB of PNG for 20,004,000 pixels.
    assert len(raw) < 200_000
    monkeypatch.setattr(Image.Image, 'convert', lambda *a, **k: pytest.fail('decoded an oversized photo'))
    with pytest.raises(IngestionError, match='RESOURCE_LIMIT'):
        Photos(tmp_path, Fernet.generate_key().decode()).put('alice', raw)


@pytest.mark.parametrize('raw', [image(), b'MZ' + b'\0' * 64, b'PK\x03\x04' + b'\0' * 64, b' ' + pdf()],
                         ids=['png', 'exe', 'zip', 'shifted-magic'])
def test_pdf_type_comes_from_the_magic_bytes(tmp_path, raw):
    with pytest.raises(imports.ManualImportError, match='INVALID_PDF'):
        imports.register_pdf(raw, 'manual.pdf', True, tmp_path)
    assert nothing_written(tmp_path)


# --- malware scan --------------------------------------------------------------------

def result(code, out):
    return lambda *args, **kwargs: SimpleNamespace(returncode=code, stdout=out)


def raising(exc):
    def run(*args, **kwargs):
        raise exc
    return run


def test_scan_is_off_by_default_and_never_starts_docker(tmp_path, monkeypatch):
    monkeypatch.delenv('MAINTIDOC_MALWARE_SCAN', raising=False)
    monkeypatch.setattr(malware_scan, 'scan', lambda raw: pytest.fail('scan started'))
    assert imports.register_pdf(pdf(), 'manual.pdf', True, tmp_path)['created'] is True


def test_clean_verdict_registers_the_scanned_bytes(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setenv('MAINTIDOC_MALWARE_SCAN', '1')
    monkeypatch.setattr(malware_scan, 'scan', seen.append)
    raw = pdf()
    document = imports.register_pdf(raw, 'manual.pdf', True, tmp_path)['document']
    assert seen == [raw] and (tmp_path / document['path']).read_bytes() == raw


@pytest.mark.parametrize('run,code', [
    (result(1, b'stdin: Eicar-Test-Signature FOUND\n'), 'MALWARE_DETECTED'),
    (result(1, b''), 'MALWARE_SCAN_UNAVAILABLE'),                      # Docker itself failed.
    (result(2, b''), 'MALWARE_SCAN_UNAVAILABLE'),                      # No signature database.
    (result(0, b''), 'MALWARE_SCAN_UNAVAILABLE'),                      # No verdict at all.
    (result(0, b'stdin: OK\nstdin: X FOUND\n'), 'MALWARE_SCAN_UNAVAILABLE'),
    (raising(FileNotFoundError()), 'MALWARE_SCAN_UNAVAILABLE'),
    (raising(subprocess.TimeoutExpired('docker', 1)), 'MALWARE_SCAN_UNAVAILABLE'),
])
def test_enabled_scan_fails_closed(tmp_path, monkeypatch, run, code):
    monkeypatch.setenv('MAINTIDOC_MALWARE_SCAN', '1')
    original = malware_scan.scan
    monkeypatch.setattr(malware_scan, 'scan', lambda raw: original(raw, run=run))
    with pytest.raises(imports.ManualImportError, match=f'^{code}$'):
        imports.register_pdf(pdf(), 'manual.pdf', True, tmp_path)
    assert nothing_written(tmp_path)


def test_the_scan_runs_before_the_pdf_parser(tmp_path, monkeypatch):
    def infected(raw):
        raise malware_scan.MalwareRefusal('MALWARE_DETECTED')
    monkeypatch.setenv('MAINTIDOC_MALWARE_SCAN', '1')
    monkeypatch.setattr(malware_scan, 'scan', infected)
    raw = pdf()
    monkeypatch.setattr('pymupdf.open', lambda *a, **k: pytest.fail('parsed before the scan'))
    with pytest.raises(imports.ManualImportError, match='^MALWARE_DETECTED$'):
        imports.register_pdf(raw, 'manual.pdf', True, tmp_path)


def test_unknown_setting_is_refused_not_ignored(tmp_path, monkeypatch):
    monkeypatch.setenv('MAINTIDOC_MALWARE_SCAN', 'yes')
    with pytest.raises(imports.ManualImportError, match='MALWARE_SCAN_UNAVAILABLE'):
        imports.register_pdf(pdf(), 'manual.pdf', True, tmp_path)


def test_scan_container_has_no_network_and_no_project_mount():
    import yaml
    service = yaml.safe_load(malware_scan.COMPOSE.read_text(encoding='utf-8'))['services']['scan']
    assert service['network_mode'] == 'none' and service['read_only'] is True and service['cap_drop'] == ['ALL']
    assert service['volumes'] == ['signatures:/var/lib/clamav:ro'] and 'ports' not in service
    assert '@sha256:' in service['image'] and '--alert-exceeds-max=yes' in service['entrypoint']


@pytest.mark.skipif(os.getenv('MAINTIDOC_MALWARE_LIVE') != '1', reason='needs Docker and downloaded signatures')
def test_real_scanner_accepts_clean_and_refuses_eicar(tmp_path, monkeypatch):
    monkeypatch.setenv('MAINTIDOC_MALWARE_SCAN', '1')
    assert imports.register_pdf(pdf(), 'clean.pdf', True, tmp_path / 'clean')['created'] is True
    with pytest.raises(imports.ManualImportError, match='MALWARE_DETECTED'):
        imports.register_pdf(pdf(EICAR.encode()), 'attached.pdf', True, tmp_path / 'bad')
    assert nothing_written(tmp_path / 'bad')
    monkeypatch.setattr(malware_scan, 'COMMAND', (*malware_scan.COMMAND[:3], str(tmp_path / 'absent.yaml'), *malware_scan.COMMAND[4:]))
    with pytest.raises(imports.ManualImportError, match='MALWARE_SCAN_UNAVAILABLE'):
        imports.register_pdf(pdf(), 'clean.pdf', True, tmp_path / 'down')
