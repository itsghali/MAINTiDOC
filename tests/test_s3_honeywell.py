"""S3 fault tests over the real Honeywell PDF and real stores/CUDA."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import copy
import hashlib
import threading
import time
import uuid

import pytest
from maintidoc.ingestion import IngestionError
from maintidoc.indexing import service as module
from maintidoc.indexing.service import IndexService
from maintidoc.indexing.model import IndexConfig
from maintidoc.indexing.vectors import COLLECTIONS
from test_s2_honeywell import context,baseline,error,PDF,OUT,SHA

pytestmark = [pytest.mark.requires_local_assets(kind="live_stack", services=("postgres", "minio", "qdrant")), pytest.mark.live_stack]


@pytest.fixture(scope='session',autouse=True)
def real_encoding_replay():
    # Storage fault scenarios reuse identical REAL model output, never invented vectors.
    # Key every semantic model parameter plus exact text/image bytes. Schema revision
    # only names a storage generation and cannot change encoding semantics.
    patch=pytest.MonkeyPatch();original=module.encode;cache={};calls=[]
    def encode(config,ingestion,texts,images):
        semantic=dict(config);semantic.pop('schema_revision',None)
        key=hashlib.sha256(json.dumps([semantic,texts,[hashlib.sha256(x).hexdigest() for x in images]],sort_keys=True).encode()).hexdigest()
        if key not in cache:
            cache[key]=original(config,ingestion,texts,images);calls.append({'key':key,'real_gpu_execution':True})
            return copy.deepcopy(cache[key])
        result=copy.deepcopy(cache[key]);result['execution']['storage_fault_test_replay_of_real_gpu_output']=key
        calls.append({'key':key,'real_gpu_execution':False});return result
    patch.setattr(module,'encode',encode)
    yield
    patch.undo();save('encoding-provenance',calls)


def save(name,value):
    (OUT/(name+'.json')).write_text(json.dumps(value,indent=2),encoding='utf-8')


@pytest.mark.parametrize('boundary',['object','metadata'])
def test_extraction_interrupted_same_run(context,boundary,monkeypatch):
    ing=context['ing'];req=replace(context['request'],document_id='s3-ing-'+uuid.uuid4().hex[:10])
    target=ing.objects if boundary=='object' else ing.database
    attr='put' if boundary=='object' else 'finish';original=getattr(target,attr)
    def interrupt(*a,**k):
        original(*a,**k)
        raise IngestionError('STORAGE_UNAVAILABLE')
    with monkeypatch.context() as patch:
        patch.setattr(target,attr,interrupt)
        error('STORAGE_UNAVAILABLE',lambda:ing.ingest('writer',req,PDF.read_bytes()))
    with ing.database.connection() as c:
        before=c.execute('SELECT * FROM s1_generations WHERE document_id=%s',(req.document_id,)).fetchone()
    if boundary=='object':error('ACCESS_DENIED',lambda:ing.source('reader',before['generation_id']))
    result=ing.ingest('writer',req,PDF.read_bytes())
    assert result['generation_id']==before['generation_id'] and result['manifest']['pages']==76
    assert ing.source('reader',result['generation_id'])==PDF.read_bytes()
    save('resume-'+boundary,{'generation':result['generation_id'],'before':before['status'],'after':result['status']})


@pytest.mark.parametrize('boundary',['partial_text','text','visual','before_activation','after_activation'])
def test_index_interrupted_same_run(context,baseline,boundary,monkeypatch):
    ing=context['ing'];idx=IndexService(ing,context['index'].vectors,replace(IndexConfig(),schema_revision='s3-fault-'+boundary))
    old=baseline['index_id'];generation=baseline['extraction_generation']
    idx.rollback('writer',old)
    write=idx.vectors.write;activate=idx.database.activate;upsert=idx.vectors.client.upsert
    def interrupted_batch(*a,**k):
        result=upsert(*a,**k)
        if boundary=='partial_text':raise IngestionError('STORAGE_UNAVAILABLE')
        return result
    def interrupted_write(kind,*a,**k):
        write(kind,*a,**k)
        if boundary==kind:raise IngestionError('STORAGE_UNAVAILABLE')
    def interrupted_activate(*a,**k):
        if boundary=='before_activation':raise IngestionError('STORAGE_UNAVAILABLE')
        activate(*a,**k)
        if boundary=='after_activation':raise IngestionError('STORAGE_UNAVAILABLE')
    with monkeypatch.context() as patch:
        patch.setattr(idx.vectors,'write',interrupted_write);patch.setattr(idx.database,'activate',interrupted_activate)
        patch.setattr(idx.vectors.client,'upsert',interrupted_batch)
        error('STORAGE_UNAVAILABLE',lambda:idx.build('writer',generation))
    with ing.database.connection() as c:
        row=c.execute("SELECT * FROM s2_index_runs WHERE extraction_generation=%s AND manifest->'models'->'config'->>'schema_revision'=%s",(generation,'s3-fault-'+boundary)).fetchone()
    if boundary!='after_activation':
        assert idx.read('reader',old,'visual')
        error('ACCESS_DENIED',lambda:idx.read('reader',row['index_id'],'text'))
    recovered=idx.build('writer',generation)
    assert recovered['index_id']==row['index_id'] and recovered['counts']==baseline['counts']
    counts={k:len(idx.read('reader',recovered['index_id'],k)) for k in COLLECTIONS}
    assert counts==baseline['counts']
    assert idx.build('writer',generation)==recovered
    save('resume-'+boundary,{'index_id':recovered['index_id'],'before':row['status'],'counts':counts})
    idx.rollback('writer',old)


def test_concurrent_same_document(context,baseline,monkeypatch):
    idx=context['index'];idx.rollback('writer',baseline['index_id'])
    calls=[];original=module.encode
    def tracked(*a,**k):calls.append(time.monotonic());return original(*a,**k)
    config=replace(IndexConfig(),schema_revision='s3-concurrent')
    services=[IndexService(context['ing'],idx.vectors,config) for _ in range(2)]
    with monkeypatch.context() as patch:
        patch.setattr(module,'encode',tracked)
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda s:s.build('writer',baseline['extraction_generation']),services))
    assert results[0]==results[1] and len(calls)==1
    for kind in COLLECTIONS:assert len(idx.read('reader',results[0]['index_id'],kind))==baseline['counts'][kind]
    save('concurrent-build',{'ids':[r['index_id'] for r in results],'encoder_requests':len(calls)})
    idx.rollback('writer',baseline['index_id'])


def test_gpu_lock_serializes_sessions_and_releases_on_crash(context):
    db=context['ing'].database;entered=threading.Event()
    def contender():
        with db.lock('gpu'):entered.set()
    with ThreadPoolExecutor(1) as pool:
        with db.lock('gpu'):
            f=pool.submit(contender)
            assert not entered.wait(.3)
        f.result(timeout=5)
    assert entered.is_set()
    c=db.connection();c.autocommit=True
    c.execute("SELECT pg_advisory_lock(hashtextextended('gpu',0))");c.close()
    with db.lock('gpu',timeout=2):pass
    save('gpu-lock',{'blocked_while_held':True,'acquired_after_release':True,'released_on_connection_close':True})


def test_acl_stale_projection_and_failed_sync(context,baseline,monkeypatch):
    idx=context['index'];doc=baseline['document_id'];idx.rollback('writer',baseline['index_id'])
    original=idx.vectors.client.set_payload
    with monkeypatch.context() as patch:
        patch.setattr(idx.vectors.client,'set_payload',lambda *a,**k:(_ for _ in ()).throw(RuntimeError()))
        error('STORAGE_UNAVAILABLE',lambda:idx.change_access('writer',doc,['honeywell_b']))
    # Old Qdrant payload remains A; durable authority denies every source/read path.
    for subject in ['reader','other','writer']:
        for kind in COLLECTIONS:error('ACCESS_DENIED',lambda:idx.read(subject,baseline['index_id'],kind))
        error('ACCESS_DENIED',lambda:context['ing'].source(subject,baseline['extraction_generation']))
    idx.change_access('writer',doc,['honeywell_b'])
    for kind in COLLECTIONS:
        error('ACCESS_DENIED',lambda:idx.read('reader',baseline['index_id'],kind))
        assert len(idx.read('other',baseline['index_id'],kind))==baseline['counts'][kind]
    save('revocation',{'stale_payload_denied':True,'failed_sync_blocked':True,'new_group_verified':True})
    idx.change_access('writer',doc,['honeywell_a'])


@pytest.mark.parametrize('path',['read','index_source','ingestion_source'])
def test_access_change_during_retrieval(context,baseline,path,monkeypatch):
    idx=context['index'];doc=baseline['document_id'];triggered=[]
    e=next(e for e in context['extraction']['elements'] if e['element_type']=='page')
    def change():
        if not triggered:
            triggered.append(True);idx.change_access('writer',doc,['honeywell_b'])
    target=idx.vectors if path=='read' else context['ing'].objects
    attr='read' if path=='read' else 'get';original=getattr(target,attr)
    def retrieve(*a,**k):
        result=original(*a,**k);change();return result
    try:
        with monkeypatch.context() as patch:
            patch.setattr(target,attr,retrieve)
            if path=='read':call=lambda:idx.read('reader',baseline['index_id'],'text')
            elif path=='index_source':call=lambda:idx.source('reader',baseline['index_id'],e['element_id'])
            else:call=lambda:context['ing'].source('reader',baseline['extraction_generation'])
            error('ACCESS_DENIED',call)
        assert triggered
        save('stale-'+path,{'changed_during_retrieval':True,'return_denied':True})
    finally:idx.change_access('writer',doc,['honeywell_a'])


def test_rollback_keeps_current_acl_and_refuses_bad_source(context,baseline,monkeypatch):
    idx=context['index'];doc=baseline['document_id']
    new=IndexService(context['ing'],idx.vectors,replace(IndexConfig(),schema_revision='s3-concurrent')).build('writer',baseline['extraction_generation'])
    idx.change_access('writer',doc,['honeywell_b'])
    idx.rollback('writer',baseline['index_id'])
    error('ACCESS_DENIED',lambda:idx.read('reader',baseline['index_id'],'text'))
    assert idx.read('other',baseline['index_id'],'visual')
    idx.rollback('writer',new['index_id'])
    with monkeypatch.context() as patch:
        patch.setattr(context['ing'].objects,'get',lambda *a,**k:(_ for _ in ()).throw(IngestionError('CONSISTENCY_FAILED')))
        error('CONSISTENCY_FAILED',lambda:idx.rollback('writer',baseline['index_id']))
    assert idx.read('other',new['index_id'],'text')
    idx.change_access('writer',doc,[])
    error('ACCESS_DENIED',lambda:idx.rollback('writer',baseline['index_id']))
    idx.change_access('writer',doc,['honeywell_b'])
    idx.rollback('writer',baseline['index_id'])
    assert idx.read('other',baseline['index_id'],'text')
    save('rollback',{'current_acl_preserved':True,'corrupt_source_refused':True,'revoked_rollback_denied':True})
    idx.change_access('writer',doc,['honeywell_a'])


def test_acl_admin_authorization(context,baseline):
    idx=context['index']
    for subject in ['reader','missing','other']:
        error('ACCESS_DENIED',lambda:idx.change_access(subject,baseline['document_id'],['honeywell_b']))
    error('ACCESS_DENIED',lambda:idx.change_access('writer',baseline['document_id'],['unknown']))
    assert idx.read('reader',baseline['index_id'],'visual')


def test_acl_aba_context_rejected(context,baseline,monkeypatch):
    idx=context['index'];original=idx.vectors.read;changed=[]
    def retrieve(*a,**k):
        records=original(*a,**k)
        if not changed:
            changed.append(True)
            idx.change_access('writer',baseline['document_id'],['honeywell_b'])
            idx.change_access('writer',baseline['document_id'],['honeywell_a'])
        return records
    with monkeypatch.context() as patch:
        patch.setattr(idx.vectors,'read',retrieve)
        error('ACCESS_DENIED',lambda:idx.read('reader',baseline['index_id'],'text'))
    assert idx.read('reader',baseline['index_id'],'text')
    save('acl-aba',{'same_final_acl':True,'stale_revision_denied':True})
