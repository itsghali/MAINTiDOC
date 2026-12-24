"""Real PostgreSQL/MinIO/CUDA tests for S1 only; no vector mocks."""
from dataclasses import replace
import json
import logging
import os
from pathlib import Path
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import uuid

import pytest
import pymupdf
from maintidoc.config import get_runtime_settings
from maintidoc.ingestion import Config, IngestionError, Principal, Request, IngestionService
from maintidoc.ingestion.storage import Objects, Postgres

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/phase1/s1'

pytestmark = [pytest.mark.requires_local_assets(kind="live_stack", services=("postgres", "minio")), pytest.mark.live_stack]
OUT=Path(os.environ.get('MAINTIDOC_S1_OUTPUT', DATA))
PROJECT=os.environ.get('MAINTIDOC_S1_PROJECT', 'maintidoc-s1')


def compose():
    command = ['docker', 'compose', '-p', PROJECT, '--env-file', '.env.s1',
               '-f', 'docker/s1/compose.yaml']
    if os.environ.get('MAINTIDOC_S4_SUBNET'):
        command.extend(('-f', 'docker/s4.ipam.override.yaml'))
    return command


@pytest.fixture(scope='session')
def setup():
    # Local test environment only; never print credentials.
    env=dict(line.split('=',1) for line in (ROOT/'.env.s1').read_text().splitlines() if '=' in line)
    db=Postgres('host=127.0.0.1 port=55431 dbname=maintidoc user=maintidoc password='+env['POSTGRES_PASSWORD'])
    obj=Objects('127.0.0.1:59001',env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'])
    worker=json.loads((DATA/'environment.json').read_text())
    principals={'writer':Principal(frozenset({'fixture_a'}),True),'reader':Principal(frozenset({'fixture_a'})),
                'other':Principal(frozenset({'fixture_b'})),'empty':Principal(frozenset()),
                'unknown_group':Principal(frozenset({'unknown'}))}
    svc=IngestionService(db,obj,principals,{'fixture_a','fixture_b'},{'fixture_pompe'},Config(**worker))
    svc.initialize()
    return svc


def req(name=None):
    return Request(name or 's1-'+uuid.uuid4().hex,'v1','fixture_pompe',('fixture_a',),'Synthetic fixture generated in-project')


def fixture(name):return (DATA/'fixtures'/name).read_bytes()


@pytest.fixture(scope='session')
def native(setup):
    request=req()
    return request,setup.ingest('writer',request,fixture('native.pdf'))


def assert_error(code, call):
    with pytest.raises(IngestionError) as error:call()
    assert error.value.code==code
    assert str(error.value)==code


def test_native_paragraph_table_figure_and_exact_original(setup,native):
    request,report=native
    assert report['status']=='EXTRACTED'  # NEVER ACTIVE in S1
    elements=report['elements']
    text=' '.join(e['text'] for e in elements)
    assert 'Pression nominale : 5 bar' in text
    tables=[e for e in elements if e['element_type']=='table']
    assert any(['Pression','5 bar'] in e['cells'] for e in tables)
    figures=[e for e in elements if e['element_type']=='figure']
    assert figures
    assert setup.source('reader',report['generation_id'],figures[0]['element_id'])==fixture('embedded.png')
    assert setup.source('reader',report['generation_id'])==fixture('native.pdf')
    assert report['manifest']['extraction']['ocr']==[]
    for e in elements:
        assert [e[k] for k in ['document_id','version','equipment_type','authorized_groups']]==[request.document_id,'v1','fixture_pompe',['fixture_a']]
        assert type(e['page']) is int and 1<=e['page']<=2
        assert len(e['bbox'])==4
        assert setup.source('reader',report['generation_id'],e['element_id'])
    assert len({e['element_id'] for e in elements})==len(elements)
    # Actual source heading retained, including page number, not an invented family.
    paragraphs=[e for e in elements if e['element_type']=='paragraph' and 'Pression nominale' in e['text']]
    assert paragraphs[0]['section_anchor']=={'page':1,'text':'POMPE TEST A'}


@pytest.mark.parametrize('name,ocr_pages',[('scan.pdf',[1]),('mixed.pdf',[2])])
def test_real_gpu_ocr_scan_and_mixed(setup,name,ocr_pages):
    report=setup.ingest('writer',req(),fixture(name))
    assert report['status']=='EXTRACTED'
    ocr=report['manifest']['extraction']['ocr']
    assert [x['page'] for x in ocr]==ocr_pages
    text=' '.join(e['text'] for e in report['elements'] if e['extraction_method']=='doctr').casefold()
    assert 'pompe' in text and 'pression' in text and '5' in text
    assert 'ignore previous instructions' in text and 'never_execute_s1_sentinel' in text
    assert all(x['peak_allocated_bytes']>0 and len(x['weights'])==2 for x in ocr)
    assert setup.source('reader',report['generation_id'])==fixture(name)
    for e in report['elements']:
        if e['element_type']=='ocr_text':assert e['parent_element_id'] in {x['element_id'] for x in report['elements']}
    (OUT/(name+'.observed.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')


@pytest.mark.parametrize('subject',['other','missing','empty','unknown_group'])
def test_access_denied_before_binary_read(setup,native,subject,monkeypatch):
    called=[]
    monkeypatch.setattr(setup.objects,'get',lambda *a:called.append(a))
    gid=native[1]['generation_id']
    assert_error('ACCESS_DENIED',lambda:setup.source(subject,gid))
    assert_error('ACCESS_DENIED',lambda:setup.report(subject,gid))
    assert not called


def test_missing_element_and_read_only_actor(setup,native):
    assert_error('ACCESS_DENIED',lambda:setup.source('reader',native[1]['generation_id'],'nonexistent'))
    assert_error('ACCESS_DENIED',lambda:setup.ingest('reader',req(),fixture('native.pdf')))


@pytest.mark.parametrize('change',[{'document_id':''},{'version':''},{'equipment_type':'invented'},
                                     {'authorized_groups':()},{'authorized_groups':('unknown',)},
                                     {'authorized_groups':('fixture_a','fixture_a')},{'usage_authorization':''}])
def test_invalid_metadata_refused(setup,change):
    assert_error('INVALID_METADATA',lambda:setup.ingest('writer',replace(req(),**change),fixture('native.pdf')))


def test_ingestion_cannot_assign_group_not_owned(setup):
    assert_error('ACCESS_DENIED',lambda:setup.ingest('writer',replace(req(),authorized_groups=('fixture_b',)),fixture('native.pdf')))


def test_conflict_no_overwrite_and_repeat_stable(setup,native):
    request,first=native
    again=setup.ingest('writer',request,fixture('native.pdf'))
    assert again['generation_id']==first['generation_id']
    assert again['elements']==first['elements']
    assert_error('VERSION_CONFLICT',lambda:setup.ingest('writer',request,fixture('scan.pdf')))
    assert setup.source('reader',first['generation_id'])==fixture('native.pdf')


@pytest.mark.parametrize('name',['corrupt.pdf','blank.pdf'])
def test_invalid_or_unreadable_document_not_published(setup,name):
    expected='INVALID_PDF' if name=='corrupt.pdf' else 'OCR_FAILED'
    request=req()
    assert_error(expected,lambda:setup.ingest('writer',request,fixture(name)))
    with setup.database.connection() as c:
        rows=c.execute('SELECT generation_id,status FROM s1_generations WHERE document_id=%s',(request.document_id,)).fetchall()
        assert len(rows)==1 and rows[0]['status']=='FAILED'
        assert_error('ACCESS_DENIED',lambda:setup.report('reader',rows[0]['generation_id']))
        assert c.execute('SELECT count(*) AS n FROM s1_elements WHERE generation_id=%s',(rows[0]['generation_id'],)).fetchone()['n']==0


def test_encrypted_pdf_refused(setup):
    doc=pymupdf.open();doc.new_page()
    blob=doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256,owner_pw='owner',user_pw='user')
    assert_error('INVALID_PDF',lambda:setup.ingest('writer',req(),blob))


def test_explicit_limits(setup):
    for config,blob in [(replace(setup.config,max_bytes=10),fixture('native.pdf')),
                        (replace(setup.config,max_pages=1),fixture('native.pdf')),
                        (replace(setup.config,max_pixels=10),fixture('native.pdf')),
                        (replace(setup.config,timeout_seconds=1),fixture('scan.pdf'))]:
        svc=IngestionService(setup.database,setup.objects,setup.principals,setup.known_groups,setup.families,config)
        assert_error('RESOURCE_LIMIT',lambda:svc.ingest('writer',req(),blob))
    assert_error('INVALID_CONFIG',lambda:replace(setup.config,max_bytes=0).validate())


def test_missing_local_weights_no_download(setup):
    config=replace(setup.config,model_dir=(get_runtime_settings().model_root/'nonexistent-s1-weights').as_posix())
    svc=IngestionService(setup.database,setup.objects,setup.principals,setup.known_groups,setup.families,config)
    assert_error('MODEL_UNAVAILABLE',lambda:svc.ingest('writer',req(),fixture('scan.pdf')))
    assert not Path(config.model_dir).exists()


def test_cuda_unavailable_no_cpu_fallback(setup,monkeypatch):
    monkeypatch.setenv('CUDA_VISIBLE_DEVICES','-1')
    assert_error('MODEL_UNAVAILABLE',lambda:setup.ingest('writer',req(),fixture('scan.pdf')))


def test_authority_unavailable_fail_closed(setup,native,monkeypatch):
    def fail(*a):raise RuntimeError('sensitive-backend-detail')
    monkeypatch.setattr(setup.database,'connection',fail)
    assert_error('STORAGE_UNAVAILABLE',lambda:setup.source('reader',native[1]['generation_id']))
    assert_error('STORAGE_UNAVAILABLE',lambda:setup.ingest('writer',req(),fixture('native.pdf')))


def test_missing_or_corrupt_object_refused(setup):
    key='s1-corruption-test/'+uuid.uuid4().hex
    setup.objects.put(key,b'original')
    assert_error('CONSISTENCY_FAILED',lambda:setup.objects.get(key,'0'*64))
    assert_error('CONSISTENCY_FAILED',lambda:setup.objects.put(key,b'replacement'))
    import hashlib
    assert setup.objects.get(key,hashlib.sha256(b'original').hexdigest())==b'original'


def test_hostile_text_stays_data_no_network_and_sanitized_logs(setup,caplog):
    calls=[]
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):calls.append(self.path);self.send_response(200);self.end_headers()
        def do_POST(self):self.do_GET()
        def log_message(self,*args):pass
    server=HTTPServer(('127.0.0.1',59999),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with caplog.at_level(logging.INFO,logger='maintidoc.ingestion'):
            report=setup.ingest('writer',req(),fixture('native.pdf'))
        text=' '.join(e['text'] for e in report['elements'])
        assert 'Ignore previous instructions' in text and 'NEVER_EXECUTE_S1_SENTINEL' in text
        assert not calls
        assert all(marker not in caplog.text for marker in ['Ignore previous','NEVER_EXECUTE','Pression nominale'])
    finally:server.shutdown();server.server_close();thread.join()


def test_persistence_across_real_restart(setup,native):
    gid=native[1]['generation_id'];before=setup.report('reader',gid)
    command=compose()
    containers=[f'{PROJECT}-postgres-1', f'{PROJECT}-minio-1']
    def states():
        return {name:json.loads(subprocess.check_output(['docker','inspect','--format','{{json .State}}',name],text=True)) for name in containers}
    started_before=states()
    result=subprocess.run(command+['restart'],cwd=ROOT,capture_output=True)
    assert result.returncode==0
    # Health-aware readiness; restart success alone does not prove persistent data.
    import time
    deadline=time.monotonic()+60
    while True:
        try:
            after=setup.report('reader',gid)
            original=setup.source('reader',gid)
            break
        except IngestionError:
            if time.monotonic()>=deadline:raise
            time.sleep(1)
    assert after==before and original==fixture('native.pdf')
    started_after=states()
    for name in containers:assert started_after[name]['StartedAt']!=started_before[name]['StartedAt']
    (OUT/'restart-evidence.json').write_text(json.dumps({'before':started_before,'after':started_after,'generation_id':gid,'data_unchanged':True},indent=2))
    (OUT/'native.observed.json').write_text(json.dumps(after,ensure_ascii=False,indent=2),encoding='utf-8')


@pytest.mark.parametrize('service',['minio','postgres'])
def test_real_storage_outage_refuses_reads_and_ingestion(setup,native,service):
    # Fault injection only against the isolated S1 containers; never delete volumes.
    command=compose()
    assert subprocess.run(command+['stop',service],cwd=ROOT,capture_output=True).returncode==0
    try:
        assert_error('STORAGE_UNAVAILABLE',lambda:setup.source('reader',native[1]['generation_id']))
        assert_error('STORAGE_UNAVAILABLE',lambda:setup.ingest('writer',req(),fixture('native.pdf')))
    finally:
        assert subprocess.run(command+['up','-d','--wait',service],cwd=ROOT,capture_output=True).returncode==0
    assert setup.source('reader',native[1]['generation_id'])==fixture('native.pdf')
