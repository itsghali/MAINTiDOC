import json
import math
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from maintidoc.observability import Config, Observer, span, use_observer, worker_environment


def events(folder):
    return [json.loads(line) for p in folder.glob('*.jsonl') for line in p.read_text().splitlines()]


def test_off_ignores_inherited_key_and_enabled_tracing(tmp_path, monkeypatch):
    monkeypatch.setenv('LANGSMITH_TRACING', 'true')
    monkeypatch.setenv('LANGSMITH_API_KEY', 'CANARY_SECRET')
    value = Observer(Config(directory=tmp_path), lambda _: pytest.fail('client forbidden'))
    with use_observer(value), span('request.documentary'):
        with span('retrieval.hybrid'): pass
    assert not list(tmp_path.iterdir())
    assert value.accepted == 0


def test_local_has_hierarchy_no_content_and_preserves_error(tmp_path):
    value = Observer(Config(mode='local', directory=tmp_path))
    with use_observer(value), pytest.raises(ValueError, match='CANARY'):
        with span('request.documentary') as root:
            with span('retrieval.hybrid') as child:
                child.count(candidate_count=3, question='CANARY', document_id=42, rrf_k=60)
                raise ValueError('CANARY_SECRET_EXCEPTION')
    result = events(tmp_path)
    assert len(result) == 2
    assert result[0]['parent_run_id'] == result[1]['run_id']
    assert {r['trace_id'] for r in result} == {root.trace_id}
    assert result[0]['metadata']['candidate_count'] == 3
    assert result[0]['metadata']['rrf_k'] == 60
    assert 'question' not in result[0]['metadata'] and 'document_id' not in result[0]['metadata']
    assert all(r['status'] == 'error' and r['duration_ms'] >= 0 for r in result)
    assert 'CANARY' not in json.dumps(result)


def test_concurrent_roots_do_not_mix_and_context_reaches_workers(tmp_path):
    value = Observer(Config(mode='local', directory=tmp_path))
    barrier = threading.Barrier(2)
    def request(_):
        with use_observer(value), span('request.documentary'):
            barrier.wait()
            with span('retrieval.hybrid'): pass
    with ThreadPoolExecutor(2) as pool: list(pool.map(request, range(2)))
    rows=events(tmp_path)
    assert len({r['trace_id'] for r in rows}) == 2
    for trace in {r['trace_id'] for r in rows}:
        group=[r for r in rows if r['trace_id']==trace]
        assert len(group)==2
        assert len({r['correlation_id'] for r in group})==1


def test_sampling_zero_applies_to_all_children(tmp_path):
    value=Observer(Config(mode='local',directory=tmp_path,sample_rate=0))
    with use_observer(value), span('request.documentary'):
        with span('retrieval.hybrid'): pass
    assert events(tmp_path)==[]


def test_quota_and_local_storage_limit(tmp_path):
    value=Observer(Config(mode='local',directory=tmp_path,max_events=1))
    with use_observer(value):
        with span('request.documentary'): pass
        with span('request.documentary'): pass
    assert len(events(tmp_path))==1 and value.dropped==1
    small=Observer(Config(mode='local',directory=tmp_path,max_bytes=1))
    with use_observer(small), span('request.documentary'): pass
    assert small.dropped==1


@pytest.mark.parametrize('kwargs', [dict(mode='bad'), dict(sample_rate=math.nan),
    dict(max_events=0), dict(mode='langsmith'),
    dict(mode='langsmith', endpoint='https://user:password@example.com',api_key='x',project='x')])
def test_invalid_config_has_no_secret_in_error(kwargs):
    with pytest.raises(ValueError,match='OBSERVABILITY_'): Config(**kwargs)


def test_remote_queue_is_bounded_and_business_does_not_wait():
    gate=threading.Event(); started=threading.Event(); sent=[]
    class Client:
        def create_run(self,**data):
            started.set();gate.wait(2);sent.append(data)
        def close(self,**kwargs): pass
    observer=Observer(Config(mode='langsmith',endpoint='https://example.com',project='test',
                             api_key='CANARY',queue_size=1),lambda _:Client())
    begin=time.monotonic()
    try:
        with use_observer(observer):
            with span('request.documentary'): pass
            assert started.wait(1)
            for _ in range(8):
                with span('retrieval.hybrid'): pass
        assert time.monotonic()-begin < 1.5
        assert observer.dropped>=6
    finally:
        gate.set();observer.close(timeout=1)
    assert sent and all(s['inputs']==s['outputs']=={} for s in sent)
    assert 'CANARY' not in repr(sent)


def test_export_failure_never_changes_operation():
    class Client:
        def create_run(self, **kwargs): raise RuntimeError('CANARY')
        def close(self, **kwargs): pass
    value=Observer(Config(mode='langsmith',endpoint='https://example.com',project='test',api_key='x'),lambda _:Client())
    with use_observer(value), span('request.documentary'): answer=42
    value.close(timeout=1)
    assert answer==42 and value.failed==1


def test_worker_environment_strips_credentials_and_disables_export():
    result=worker_environment({'PATH':'safe','LANGSMITH_API_KEY':'CANARY',
                               'LANGCHAIN_API_KEY':'CANARY','LANGSMITH_ENDPOINT':'https://example.com'})
    assert result['PATH']=='safe' and result['MAINTIDOC_OBSERVABILITY_MODE']=='off'
    assert 'CANARY' not in repr(result)


def test_automatic_langchain_tracing_suppressed_even_when_enabled(tmp_path, monkeypatch):
    from langchain_core.runnables import RunnableLambda
    from langsmith import Client
    monkeypatch.setenv('LANGSMITH_TRACING','true')
    monkeypatch.setenv('LANGCHAIN_TRACING_V2','true')
    monkeypatch.setattr(Client,'create_run',lambda *a,**k:pytest.fail('raw callback forbidden'))
    value=Observer(Config(mode='local',directory=tmp_path))
    with use_observer(value), span('request.documentary'):
        assert RunnableLambda(lambda x:x).invoke('CANARY_RAW')=='CANARY_RAW'
    assert 'CANARY' not in json.dumps(events(tmp_path))



def test_real_sdk_serialization_uses_only_safe_envelope(monkeypatch):
    import requests
    from maintidoc.observability import _client
    captured=[]
    def request(self, method, url, **kwargs):
        captured.append((url,kwargs.get('data')))
        response=requests.Response();response.status_code=200
        response._content=b'{}';response.url=url
        return response
    monkeypatch.setattr(requests.Session,'request',request)
    monkeypatch.setenv('LANGCHAIN_REVISION_ID','CANARY_REVISION')
    value=Observer(Config(mode='langsmith',endpoint='https://example.com',project='synthetic-test',api_key='CANARY_KEY'),_client)
    with use_observer(value), span('request.documentary') as current:
        current.count(question='CANARY_QUESTION',candidate_count=7)
    value.close(timeout=1)
    assert value.failed==0
    payloads=[json.loads(data) for url,data in captured if url.endswith('/runs')]
    assert len(payloads)==1
    payload=payloads[0]
    assert payload['inputs']==payload['outputs']=={}
    assert payload['extra']['metadata']['candidate_count']==7
    assert 'CANARY' not in json.dumps(payload)
    assert 'runtime' not in payload['extra']


def test_session_ref_is_stable_only_with_same_secret(tmp_path):
    value=Observer(Config(mode='local',directory=tmp_path,hmac_key='CANARY_SECRET'))
    with use_observer(value):
        for name in ['request.documentary','session.load']:
            with span(name) as current:current.session('CANARY_SESSION')
    rows=events(tmp_path)
    assert rows[0]['metadata']['session_ref']==rows[1]['metadata']['session_ref']
    assert 'CANARY' not in json.dumps(rows)


def test_disk_failure_does_not_replace_business_result(tmp_path):
    bad=tmp_path/'file';bad.write_text('file')
    value=Observer(Config(mode='local',directory=bad))
    with use_observer(value), span('request.documentary'): answer=123
    assert answer==123 and value.failed==1



@pytest.mark.parametrize('http_status',[401,429,500])
def test_real_sdk_http_failure_is_isolated(monkeypatch,http_status):
    import requests
    from maintidoc.observability import _client
    calls=[]
    def request(self,method,url,**kwargs):
        calls.append(url)
        response=requests.Response();response.status_code=http_status
        response._content=b'{"detail":"synthetic failure"}';response.url=url
        response.headers['Retry-After']='0'
        return response
    monkeypatch.setattr(requests.Session,'request',request)
    value=Observer(Config(mode='langsmith',endpoint='https://example.com',project='test',api_key='synthetic'),_client)
    with use_observer(value),span('request.documentary'): result='ok'
    value.close(timeout=2)
    assert result=='ok' and value.failed==1
    assert len(calls)==1


def test_extraction_worker_is_measured_and_receives_no_tracing_key(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from maintidoc.ingestion.service import IngestionService
    from maintidoc.ingestion.model import Config as IngestionConfig
    import subprocess
    captured=[]
    def run(command,**kwargs):
        captured.append(kwargs['env'])
        from pathlib import Path
        Path(command[-1]).write_text('{"elements":[],"pages":[]}')
        return SimpleNamespace(returncode=0)
    monkeypatch.setenv('LANGSMITH_API_KEY','CANARY_KEY')
    monkeypatch.setattr(subprocess,'run',run)
    service=object.__new__(IngestionService);service.config=IngestionConfig()
    observer=Observer(Config(mode='local',directory=tmp_path))
    with use_observer(observer),span('ingestion.process'):
        assert service._extract(b'CANARY_PDF')['elements']==[]
    assert 'LANGSMITH_API_KEY' not in captured[0]
    assert any(row['name']=='ingestion.extract' for row in events(tmp_path))
    assert 'CANARY' not in json.dumps(events(tmp_path))



def test_native_pdf_extraction_real_subprocess_has_content_free_trace(tmp_path):
    import pymupdf
    from maintidoc.ingestion.service import IngestionService
    from maintidoc.ingestion.model import Config as IngestionConfig
    pdf=pymupdf.open();page=pdf.new_page()
    page.insert_text((72,72),'CANARY SYNTHETIC MANUAL. Nominal voltage is 24 volts.')
    raw=pdf.tobytes();pdf.close()
    service=object.__new__(IngestionService);service.config=IngestionConfig()
    value=Observer(Config(mode='local',directory=tmp_path))
    with use_observer(value),span('ingestion.process'):
        result=service._extract(raw)
    assert 'error' not in result
    assert any('CANARY' in e['text'] for e in result['elements'])
    assert 'CANARY' not in json.dumps(events(tmp_path))


@pytest.mark.parametrize('mode', ['off', 'local'])
def test_visual_citation_integrity_span_registered(tmp_path, mode):
    value = Observer(Config(mode=mode, directory=tmp_path))
    with use_observer(value), span('request.corpus_reauthorization'):
        with span('request.integrity_visual_citation'):
            checked = True
    assert checked
    if mode == 'local':
        assert any(row['name'] == 'request.integrity_visual_citation' for row in events(tmp_path))
    else:
        assert not events(tmp_path)
    with pytest.raises(ValueError, match='OBSERVABILITY_UNKNOWN_SPAN'):
        with span('unregistered.test.span'):
            pass


def test_literal_application_spans_registered():
    """Catch unregistered literal spans before any model execution."""
    import ast
    from pathlib import Path
    from maintidoc.observability import NAMES
    root = Path(__file__).resolve().parents[1]
    paths = list((root / 'src' / 'maintidoc').rglob('*.py'))
    paths += list((root / 'scripts' / 'phase1').glob('*.py'))
    missing = []
    for path in paths:
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in ('span', 'observed') and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value not in NAMES):
                missing.append((str(path.relative_to(root)), node.lineno, node.args[0].value))
    assert not missing, missing
