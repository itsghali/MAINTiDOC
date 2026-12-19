"""R-07 regression tests: non-root OCR Dockerfiles, pinned uv, non-root MinIO compose, prod overlay, safe migration script."""
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
OCR_DOCKERFILES = [
    ROOT / 'docker/doctr/Dockerfile',
    ROOT / 'docker/easyocr/Dockerfile',
    ROOT / 'docker/ppocrv6/Dockerfile',
    ROOT / 'docker/ppocrv6_gpu/Dockerfile',
    ROOT / 'docker/tesseract/Dockerfile',
]


@pytest.mark.parametrize('path', OCR_DOCKERFILES, ids=lambda p: p.parent.name)
def test_r07_ocr_dockerfiles_non_root_and_pinned_uv(path):
    text = path.read_text(encoding='utf-8')
    assert 'uv:latest' not in text
    assert 'ghcr.io/astral-sh/uv:0.12.23' in text
    assert 'USER 1000:1000' in text


def test_r07_ppocrv6_gpu_python_dir_accessible_non_root():
    text = (ROOT / 'docker/ppocrv6_gpu/Dockerfile').read_text(encoding='utf-8')
    assert 'UV_PYTHON_INSTALL_DIR=/opt/uv-python' in text


@pytest.mark.parametrize('compose_rel', ['docker/s1/compose.yaml', 'docker/s4.yaml'])
def test_r07_compose_minio_non_root_and_hardened(compose_rel):
    text = (ROOT / compose_rel).read_text(encoding='utf-8')
    assert 'user: "0:0"' not in text
    assert 'user: "1000:1000"' in text
    assert 'no-new-privileges:true' in text
    assert 'cap_drop:' in text


def test_r07_production_overlay_exists_with_keycloak_and_qdrant_hardening():
    overlay = ROOT / 'docker/production.override.yaml'
    assert overlay.is_file()
    text = overlay.read_text(encoding='utf-8')
    assert 'QDRANT__SERVICE__API_KEY' in text
    assert 'start-dev' not in text
    assert '--hostname-strict=true' in text
    assert 'KC_HTTPS_CERTIFICATE_FILE' in text


def test_r07_migration_script_defaults_to_dry_run_and_requires_backup_confirmation():
    script = ROOT / 'scripts/phase5/migrate_minio_volume_uid.ps1'
    assert script.is_file()
    text = script.read_text(encoding='utf-8')
    assert '[switch]$Execute' in text
    assert '[switch]$BackupConfirmed' in text
    assert 'BackupConfirmed' in text
    assert ':ro' in text
