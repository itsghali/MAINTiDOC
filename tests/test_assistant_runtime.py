"""Library selection must preserve pinned versions and configured precedence."""
import os
from pathlib import Path
import sys
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/phase1'))
import assistant_service as app
from maintidoc.ingestion.model import IngestionError


def distribution(root, name, version):
    folder = root / (name.replace('-', '_') + '-' + version + '.dist-info')
    folder.mkdir(parents=True)
    (folder / 'METADATA').write_text('Name: ' + name + '\nVersion: ' + version + '\n', encoding='utf-8')
    return str(root)


def test_selects_required_library_but_excludes_unrelated_app_packages(tmp_path):
    library = distribution(tmp_path / 'required', 'torchvision', '1.0')
    unrelated = distribution(tmp_path / 'unrelated', 'other', '1.0')
    assert app.worker_paths(os.pathsep.join([unrelated, library, library]), [('torchvision', '1.0')]) == [library]


def test_refuses_mismatched_first_distribution_instead_of_switching_versions(tmp_path):
    old = distribution(tmp_path / 'old', 'torchvision', '0.9')
    new = distribution(tmp_path / 'new', 'torchvision', '1.0')
    with pytest.raises(IngestionError, match='MODEL_UNAVAILABLE'):
        app.worker_paths(os.pathsep.join([old, new]), [('torchvision', '1.0')])


def test_missing_required_library_fails_closed(tmp_path):
    with pytest.raises(IngestionError, match='MODEL_UNAVAILABLE'):
        app.worker_paths(str(tmp_path), [('torchvision', '1.0')])


def test_hyphenated_distribution_name_and_configured_order_are_preserved(tmp_path):
    one = distribution(tmp_path / 'one', 'sentence-transformers', '1.0')
    two = distribution(tmp_path / 'two', 'pillow', '2.0')
    assert app.worker_paths(os.pathsep.join([two, one]), [('sentence-transformers', '1.0'), ('pillow', '2.0')]) == [two, one]


def gpu_fixture(monkeypatch, failures):
    attempts = []
    cleanup = []

    @contextmanager
    def lock(*args, **kwargs):
        attempts.append('entry')
        if failures:
            raise failures.pop(0)
        yield
        attempts.append('exit')

    monkeypatch.setattr(app, 'release_worker', lambda: cleanup.append('released'))
    monkeypatch.setattr(app.time, 'sleep', lambda _: None)
    return SimpleNamespace(ingestion=SimpleNamespace(database=SimpleNamespace(lock=lock))), attempts, cleanup


def test_gpu_connection_timeout_retries_before_body_only(monkeypatch):
    index, attempts, cleanup = gpu_fixture(monkeypatch, [app.psycopg.errors.ConnectionTimeout('temporary')])
    body = []
    with app.gpu_session(index):
        body.append('once')
    assert attempts == ['entry', 'entry', 'exit'] and body == ['once'] and cleanup == ['released']


def test_gpu_connection_timeout_stops_after_three_attempts(monkeypatch):
    index, attempts, cleanup = gpu_fixture(monkeypatch, [app.psycopg.errors.ConnectionTimeout('temporary') for _ in range(3)])
    with pytest.raises(app.psycopg.errors.ConnectionTimeout):
        with app.gpu_session(index):
            pytest.fail('No body may run without a lock')
    assert attempts == ['entry'] * 3 and cleanup == []


def test_gpu_access_denial_never_retried(monkeypatch):
    index, attempts, _ = gpu_fixture(monkeypatch, [IngestionError('ACCESS_DENIED')])
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        with app.gpu_session(index):
            pytest.fail('Denied access')
    assert attempts == ['entry']


def test_gpu_body_connection_error_never_replays_work(monkeypatch):
    index, attempts, cleanup = gpu_fixture(monkeypatch, [])
    with pytest.raises(app.psycopg.errors.ConnectionTimeout):
        with app.gpu_session(index):
            raise app.psycopg.errors.ConnectionTimeout('after entry')
    assert attempts == ['entry'] and cleanup == ['released']
