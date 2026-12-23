"""P7-S4 Qdrant API key and client timeouts, without any store. Keys are fictional."""
import json
from pathlib import Path
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

import httpx
import pytest
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse
import yaml

from maintidoc.indexing.vectors import COLLECTIONS, VectorStore
from maintidoc.recovery.service import Recovery
from test_index_access_projection_timeout import Client, Database, timeout

ROOT = Path(__file__).resolve().parents[1]
KEY = 'fictional-qdrant-key'


def store(client):
    value = VectorStore.__new__(VectorStore)
    value.client = client
    return value


# --- read ----------------------------------------------------------------------------

class Pages:
    """Two pages; ``failures`` are raised by successive calls."""

    def __init__(self, failures):
        self.failures, self.offsets = list(failures), []

    def scroll(self, name, *, offset, **_):
        self.offsets.append(offset)
        failure = self.failures.pop(0) if self.failures else None
        if failure is not None:
            raise failure
        return (['a'], 'next') if offset is None else (['b'], None)


@pytest.mark.parametrize('failure', [timeout(), httpx.ReadTimeout('direct'), ConnectionResetError()])
def test_read_repeats_the_failed_page_once(failure):
    client = Pages([None, failure])
    assert store(client).read('text', None) == ['a', 'b']
    assert client.offsets == [None, 'next', 'next']


def test_second_read_timeout_is_raised_unchanged():
    second = timeout()
    with pytest.raises(ResponseHandlingException) as raised:
        store(Pages([timeout(), second])).read('text', None)
    assert raised.value is second


@pytest.mark.parametrize('failure', [RuntimeError(), ResponseHandlingException(ValueError('bad body')),
                                     UnexpectedResponse(401, 'Unauthorized', b'', httpx.Headers())])
def test_other_read_errors_are_not_repeated(failure):
    client = Pages([failure])
    with pytest.raises(type(failure)):
        store(client).read('text', None)
    assert client.offsets == [None]


# --- restore ------------------------------------------------------------------------

class RestoreDatabase(Database):
    def execute(self, sql, params=()):
        self.statements = getattr(self, 'statements', []) + [(sql, params)]
        return super().execute(sql, params)


def restore_access(failures):
    """The payload step of ``Recovery._authority`` for one FAILED run (no records to re-read)."""
    database = RestoreDatabase()
    principal = SimpleNamespace(groups=frozenset({'group_a', 'group_b'}))
    client = Client(failures)
    ingestion = SimpleNamespace(database=database, principal=lambda *a, **k: principal, known_groups={'group_a', 'group_b'})
    recovery = Recovery(SimpleNamespace(ingestion=ingestion, vectors=store(client)))
    document = dict(document_id='doc-1', version='v1', source_sha256='0' * 64, authorized_groups=['group_a'])
    live = dict(s1_documents=[dict(document, authorized_groups=['group_b'])], s3_document_policy=[])
    source = SimpleNamespace(ingestion=SimpleNamespace(database=None), _operator=lambda *a: None, _unblocked=lambda: None)
    data = dict(s1_documents=[document], s2_index_runs=[dict(database.run, status='FAILED')])
    return recovery, client, database, live, source, data


def run_restore(monkeypatch, failures):
    recovery, client, database, live, source, data = restore_access(failures)
    monkeypatch.setattr('maintidoc.recovery.service.rows', lambda _: live)
    return client, database, lambda: recovery._authority('writer', data, source, True)


def test_restore_resends_the_current_acl_once_after_a_timeout(monkeypatch):
    client, database, go = run_restore(monkeypatch, [timeout()])
    assert go() == set()
    text, visual = COLLECTIONS['text'][0], COLLECTIONS['visual'][0]
    assert client.calls == [(text, ['group_b'])] * 2 + [(visual, ['group_b'])]


@pytest.mark.parametrize('failures,calls', [([timeout(), timeout()], 2), ([RuntimeError()], 1)])
def test_restore_still_stops_on_a_real_failure(monkeypatch, failures, calls):
    client, database, go = run_restore(monkeypatch, failures)
    with pytest.raises((ResponseHandlingException, RuntimeError)):
        go()
    assert len(client.calls) == calls
    # Neither the run status nor the document policy was published.
    assert not any('s2_index_runs SET' in s or 's3_document_policy SET' in s for s, _ in database.statements)


# --- API key ------------------------------------------------------------------------

@pytest.fixture
def server(monkeypatch):
    """Loopback HTTP peer that only accepts KEY and records what it received."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers.get('api-key'))
            allowed = seen[-1] == KEY
            body = json.dumps({'title': 'qdrant', 'version': '1.20.0'} if allowed else {}).encode()
            self.send_response(200 if allowed else 401)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass
    http = HTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    monkeypatch.setenv('MAINTIDOC_ALLOWED_PORTS', str(http.server_port))
    yield SimpleNamespace(url=f'http://127.0.0.1:{http.server_port}', seen=seen)
    http.shutdown()
    http.server_close()


@pytest.mark.filterwarnings('ignore:Failed to obtain server version')
def test_key_is_sent_by_the_client_and_available_to_the_snapshot_download(server):
    value = VectorStore(server.url, api_key=KEY)
    assert value.client.info().version == '1.20.0'
    assert set(server.seen) == {KEY} and value.headers == {'api-key': KEY}
    without = VectorStore(server.url)
    assert without.headers == {}
    with pytest.raises(UnexpectedResponse):
        without.client.info()


def test_backup_download_uses_the_store_headers():
    source = (ROOT / 'src/maintidoc/recovery/service.py').read_text(encoding='utf-8')
    assert source.count('httpx.stream(') == 1 and 'headers=self.index.vectors.headers' in source


@pytest.mark.parametrize('path', ['docker/s2.yaml', 'docker/s4.yaml', 'docker/production.override.yaml'])
def test_compose_refuses_to_start_qdrant_without_a_key(path):
    service = yaml.safe_load((ROOT / path).read_text(encoding='utf-8'))['services']['qdrant']
    assert service['environment']['QDRANT__SERVICE__API_KEY'] == '${QDRANT_API_KEY:?required}'


def test_secrets_exist_only_as_placeholders_in_tracked_files():
    template = (ROOT / 'docker/s1/.env.template').read_text(encoding='utf-8')
    values = dict(line.split('=', 1) for line in template.splitlines() if '=' in line)
    assert set(values) == {'POSTGRES_PASSWORD', 'MINIO_ROOT_USER', 'MINIO_ROOT_PASSWORD', 'QDRANT_API_KEY'}
    assert all(v.startswith('replace-with-') for k, v in values.items() if k != 'MINIO_ROOT_USER')
    ignored = (ROOT / '.gitignore').read_text(encoding='utf-8').splitlines()
    assert '.env.*' in ignored and '!.env.template' in ignored
