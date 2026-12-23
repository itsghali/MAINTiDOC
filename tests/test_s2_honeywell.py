"""Real Honeywell-only S2 tests: no synthetic manuals, no fake vectors."""
from collections import Counter
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

import pymupdf
import pytest
from qdrant_client import models
from maintidoc.config import get_runtime_settings
from maintidoc.ingestion import Config,Request,Principal,IngestionError,IngestionService
from maintidoc.ingestion.storage import Postgres,Objects
from maintidoc.indexing.service import IndexService
from maintidoc.indexing.model import IndexConfig,vector_hash,modality
from maintidoc.indexing.vectors import VectorStore,COLLECTIONS,point_id

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('MAINTIDOC_S2_OUTPUT',str(ROOT/'data/phase1/s2')))

pytestmark = [pytest.mark.requires_local_assets(kind="live_stack", services=("postgres", "minio", "qdrant")), pytest.mark.live_stack]
PDF=ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'
SHA='eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391'
PROJECT=os.environ.get('MAINTIDOC_PHASE1_PROJECT','maintidoc-s1')
COMPOSE=json.loads(os.environ['MAINTIDOC_PHASE1_COMPOSE']) if 'MAINTIDOC_PHASE1_COMPOSE' in os.environ else ['docker','compose','-p',PROJECT,'--env-file','.env.s1','-f','docker/s1/compose.yaml','-f','docker/s2.yaml']


def error(code,call):
    with pytest.raises(IngestionError) as e:call()
    assert e.value.code==code


def read_when_ready(index,subject,index_id,kind,timeout=60):
    # Only transient storage/transport availability is retried.
    # Access denial and integrity errors stay immediate failures.
    deadline=time.monotonic()+timeout
    while True:
        try:return index.read(subject,index_id,kind)
        except IngestionError as e:
            if e.code!='STORAGE_UNAVAILABLE' or time.monotonic()>=deadline:raise
            time.sleep(.5)


@pytest.fixture(scope='session')
def context():
    OUT.mkdir(parents=True,exist_ok=True)
    assert hashlib.sha256(PDF.read_bytes()).hexdigest()==SHA
    env=dict(x.split('=',1) for x in (ROOT/'.env.s1').read_text().splitlines() if '=' in x)
    db=Postgres('host=127.0.0.1 port='+os.environ.get('MAINTIDOC_PHASE1_PG_PORT','55431')+' dbname=maintidoc user=maintidoc password='+env['POSTGRES_PASSWORD'])
    objects=Objects(os.environ.get('MAINTIDOC_PHASE1_MINIO','127.0.0.1:59001'),env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'],bucket=os.environ.get('MAINTIDOC_PHASE1_BUCKET','maintidoc-s1'))
    runtime=json.loads((ROOT/'data/phase1/s1/environment.json').read_text())
    principals={'writer':Principal(frozenset({'honeywell_a','honeywell_b'}),True),
        'reader':Principal(frozenset({'honeywell_a'})),'other':Principal(frozenset({'honeywell_b'})),
        'empty':Principal(frozenset()),'unknown_group':Principal(frozenset({'unknown'}))}
    ing=IngestionService(db,objects,principals,{'honeywell_a','honeywell_b'},
        {'honeywell_ffm_validation'},Config(max_pages=100,**runtime))
    ing.initialize();index=IndexService(ing,VectorStore(os.environ.get('MAINTIDOC_PHASE1_QDRANT','http://127.0.0.1:6337'),api_key=env.get('QDRANT_API_KEY')));index.initialize()
    run=uuid.uuid4().hex[:10]
    request=Request('honeywell-s2-'+run,'rev-a-registration-1','honeywell_ffm_validation',
                    ('honeywell_a',),'Owner-requested local evaluation of existing Honeywell manual; no redistribution rights asserted')
    extraction=ing.ingest('writer',request,PDF.read_bytes())
    return dict(ing=ing,index=index,request=request,extraction=extraction,run=run)


@pytest.fixture(scope='session')
def baseline(context):
    manifest=context['index'].build('writer',context['extraction']['generation_id'])
    (OUT/'initial-index.json').write_text(json.dumps(manifest,indent=2))
    return manifest


def test_collections_and_native_bm25_index(context):
    index=context['index']
    assert index.vectors.client.info().version=='1.20.0'
    for kind,(name,dim) in COLLECTIONS.items():
        info=index.vectors.client.get_collection(name)
        assert info.config.params.vectors.size==dim
        assert info.config.params.vectors.distance==models.Distance.COSINE
        assert info.config.params.shard_number==1 and info.config.params.replication_factor==1
        assert info.config.strict_mode_config.enabled
        assert info.config.strict_mode_config.unindexed_filtering_retrieve is False
        if kind=='text':assert info.payload_schema['text'].params.scoring is not None
    with pytest.raises(Exception):
        index.vectors.client.scroll(COLLECTIONS['text'][0],scroll_filter=models.Filter(must=[
            models.FieldCondition(key='not_an_indexed_field',match=models.MatchValue(value='x'))]))


def test_real_gpu_index_and_full_provenance(context,baseline):
    assert baseline['counts']=={'text':1457,'visual':184}
    assert baseline['execution']['runtime_versions']==baseline['models']['config']['runtime_versions']
    assert 'tokenizer_config.json' in baseline['models']['models']['bge']['files']
    assert baseline['execution']['cpu_fallback'] is False and baseline['execution']['peak_allocated_bytes']>0
    index=context['index'];extraction=context['extraction'];pid=baseline['index_id']
    for kind,(name,dim) in COLLECTIONS.items():
        points=index.read('reader',pid,kind)
        expected={e['element_id']:e for e in extraction['elements'] if modality(e)==kind}
        assert len(points)==len(expected)
        for p in points:
            e=expected[p.payload['element_id']]
            assert p.id==point_id(kind,pid,e['element_id'])
            expected_payload=dict(e,index_id=pid,vector_sha256=vector_hash(p.vector,dim))
            assert p.payload['bbox']==pytest.approx(expected_payload.pop('bbox'),rel=0,abs=1e-9)
            actual=dict(p.payload);actual.pop('bbox')
            assert actual==expected_payload
            assert all(k in p.payload for k in ['document_id','version','page','element_id','equipment_type','authorized_groups'])
            assert 'base64' not in p.payload and 'image_bytes' not in p.payload
    (OUT/'observed-index.json').write_text(json.dumps(baseline,indent=2))


def test_s1_regression_on_actual_manual(context):
    ing=context['ing'];report=context['extraction'];generation=report['generation_id']
    assert report['status']=='EXTRACTED' and report['manifest']['pages']==76
    assert report['manifest']['extraction']['ocr']==[]
    assert ing.source('reader',generation)==PDF.read_bytes()
    with pymupdf.open(PDF) as doc:
        for n,page in enumerate(doc,1):
            text=''.join(e['text'] for e in report['elements'] if e['page']==n and e['element_type']=='paragraph')
            assert not Counter(''.join(page.get_text().split()))-Counter(''.join(text.split()))
    error('VERSION_CONFLICT',lambda:ing.ingest('writer',context['request'],PDF.read_bytes()+b'\n'))
    for n in [1,8,10,18,19,52,56,76]:
        e=next(e for e in report['elements'] if e['page']==n and e['element_type']=='page')
        assert hashlib.sha256(ing.source('reader',generation,e['element_id'])).hexdigest()==e['asset_sha256']
    assert hashlib.sha256(PDF.read_bytes()).hexdigest()==SHA


@pytest.mark.parametrize('subject',['other','missing','empty','unknown_group'])
def test_no_unauthorized_query_before_filter(context,baseline,subject,monkeypatch):
    called=[]
    monkeypatch.setattr(context['index'].vectors,'read',lambda *a,**k:called.append(True))
    for kind in COLLECTIONS:
        error('ACCESS_DENIED',lambda:context['index'].read(subject,baseline['index_id'],kind))
    assert not called
    e=context['extraction']['elements'][0]
    error('ACCESS_DENIED',lambda:context['index'].source(subject,baseline['index_id'],e['element_id']))


def test_prefilter_applies_all_pairs_and_acl(context,baseline):
    client=context['index'].vectors.client
    for kind in COLLECTIONS:
        fields=[]
        original=client.scroll
        def capture(*a,**k):
            fields.extend(condition.key for condition in k['scroll_filter'].must)
            return original(*a,**k)
        client.scroll=capture
        try:context['index'].read('reader',baseline['index_id'],kind)
        finally:client.scroll=original
        assert set(fields)>={'index_id','document_id','version','generation_id','authorized_groups'}


def test_idempotent_reingestion_no_growth(context,baseline):
    idx=context['index'];before={kind:idx.vectors.client.count(name,exact=True).count for kind,(name,_) in COLLECTIONS.items()}
    extraction=context['ing'].ingest('writer',context['request'],PDF.read_bytes())
    assert extraction['generation_id']==context['extraction']['generation_id']
    again=idx.build('writer',extraction['generation_id'])
    assert again==baseline
    after={kind:idx.vectors.client.count(name,exact=True).count for kind,(name,_) in COLLECTIONS.items()}
    assert after==before
    (OUT/'idempotence.json').write_text(json.dumps({'before':before,'after':after,'index_id':baseline['index_id']}))


def test_source_open_requires_current_index_and_valid_payload(context,baseline):
    index=context['index'];pid=baseline['index_id']
    e=next(e for e in context['extraction']['elements'] if e['element_type']=='page' and e['page']==19)
    blob=index.source('reader',pid,e['element_id'])
    assert hashlib.sha256(blob).hexdigest()==e['asset_sha256']
    kind='visual';name=COLLECTIONS[kind][0];id_=point_id(kind,pid,e['element_id'])
    # Fault injection changes only a control field on an isolated validation point;
    # no synthetic document text is introduced. Always restore the actual payload.
    index.vectors.client.set_payload(name,payload={'version':'rev-a-registration-2'},points=[id_],wait=True)
    try:error('CONSISTENCY_FAILED',lambda:index.read('reader',pid,kind,[e['element_id']]))
    finally:index.vectors.client.set_payload(name,payload={'version':e['version']},points=[id_],wait=True)
    assert index.source('reader',pid,e['element_id'])==blob


def test_missing_model_preserves_old_active(context,baseline):
    index=IndexService(context['ing'],context['index'].vectors,replace(IndexConfig(),bge_path=(get_runtime_settings().model_root/'s2-absent').as_posix()))
    error('MODEL_UNAVAILABLE',lambda:index.build('writer',context['extraction']['generation_id']))
    assert context['index'].read('reader',baseline['index_id'],'text',[next(e['element_id'] for e in context['extraction']['elements'] if modality(e)=='text')])


def test_cuda_unavailable_preserves_old_active(context,baseline,monkeypatch):
    index=IndexService(context['ing'],context['index'].vectors,replace(IndexConfig(),schema_revision='s2-cuda-unavailable-check'))
    monkeypatch.setenv('CUDA_VISIBLE_DEVICES','-1')
    error('MODEL_UNAVAILABLE',lambda:index.build('writer',context['extraction']['generation_id']))
    assert context['index'].read('reader',baseline['index_id'],'visual')


def test_failed_incomplete_generation_not_served(context,baseline,monkeypatch):
    index=IndexService(context['ing'],context['index'].vectors,replace(IndexConfig(),schema_revision='s2-incomplete-check'))
    original=index.vectors.write
    def fail_visual(kind,*args,**kwargs):
        if kind=='visual':raise IngestionError('STORAGE_UNAVAILABLE')
        return original(kind,*args,**kwargs)
    monkeypatch.setattr(index.vectors,'write',fail_visual)
    error('STORAGE_UNAVAILABLE',lambda:index.build('writer',context['extraction']['generation_id']))
    assert context['index'].read('reader',baseline['index_id'],'visual')
    with context['ing'].database.connection() as c:
        row=c.execute("SELECT index_id FROM s2_index_runs WHERE extraction_generation=%s AND status='FAILED' AND manifest->'models'->'config'->>'schema_revision'='s2-incomplete-check'",(context['extraction']['generation_id'],)).fetchone()
        assert row
        error('ACCESS_DENIED',lambda:context['index'].read('reader',row['index_id'],'text'))


def test_new_technical_version_activates_after_verify(context,baseline):
    request=replace(context['request'],version='rev-a-registration-2')
    extraction=context['ing'].ingest('writer',request,PDF.read_bytes())
    new=context['index'].build('writer',extraction['generation_id'])
    assert new['index_id']!=baseline['index_id'] and new['counts']==baseline['counts']
    assert new['source_sha256']==baseline['source_sha256']==SHA
    error('ACCESS_DENIED',lambda:context['index'].read('reader',baseline['index_id'],'text'))
    for kind in COLLECTIONS:
        records=context['index'].read('reader',new['index_id'],kind)
        assert len(records)==new['counts'][kind]
        assert all(p.payload['version']=='rev-a-registration-2' for p in records)
    context['latest']=new
    (OUT/'new-version.json').write_text(json.dumps(new,indent=2))


def test_configuration_change_creates_new_index_not_mixed(context):
    current=context['latest']
    index=IndexService(context['ing'],context['index'].vectors,replace(IndexConfig(),schema_revision='s2-reindex-config-check'))
    new=index.build('writer',current['extraction_generation'])
    assert new['index_id']!=current['index_id'] and new['counts']==current['counts']
    error('ACCESS_DENIED',lambda:context['index'].read('reader',current['index_id'],'visual'))
    assert len(index.read('reader',new['index_id'],'text'))==new['counts']['text']
    context['latest']=new
    (OUT/'new-config.json').write_text(json.dumps(new,indent=2))


def test_restart_all_three_stores_and_recover_identical_indexes(context):
    latest=context['latest'];idx=context['index'];pid=latest['index_id']
    before={kind:{str(p.id):p.payload['vector_sha256'] for p in idx.read('reader',pid,kind)} for kind in COLLECTIONS}
    names=[PROJECT+'-'+name+'-1' for name in ['postgres','minio','qdrant']]
    def states():return {n:json.loads(subprocess.check_output(['docker','inspect','--format','{{json .State}}',n],text=True)) for n in names}
    previous=states()
    assert subprocess.run(COMPOSE+['restart'],cwd=ROOT,capture_output=True).returncode==0
    deadline=time.monotonic()+60
    while True:
        try:
            after={kind:{str(p.id):p.payload['vector_sha256'] for p in idx.read('reader',pid,kind)} for kind in COLLECTIONS}
            e=next(e for e in context['extraction']['elements'] if e['element_type']=='page')
            assert idx.source('reader',pid,e['element_id'])
            break
        except IngestionError:
            if time.monotonic()>deadline:raise
            time.sleep(1)
    current=states()
    assert before==after and all(previous[n]['StartedAt']!=current[n]['StartedAt'] for n in names)
    (OUT/'restart.json').write_text(json.dumps({'before':previous,'after':current,'same_points_and_vector_hashes':before==after,'index_id':pid},indent=2))


def test_real_qdrant_outage_fails_closed(context):
    latest=context['latest'];index=context['index']
    assert subprocess.run(COMPOSE+['stop','qdrant'],cwd=ROOT,capture_output=True).returncode==0
    try:
        for kind in COLLECTIONS:error('STORAGE_UNAVAILABLE',lambda:index.read('reader',latest['index_id'],kind))
        other=IndexService(context['ing'],index.vectors,replace(IndexConfig(),schema_revision='s2-reindex-config-check'))
        error('STORAGE_UNAVAILABLE',lambda:other.build('writer',latest['extraction_generation']))
    finally:assert subprocess.run(COMPOSE+['up','-d','--wait','qdrant'],cwd=ROOT,capture_output=True).returncode==0
    assert read_when_ready(index,'reader',latest['index_id'],'visual')



def test_real_postgres_outage_denies_before_vector_read(context,monkeypatch):
    latest=context['latest'];index=context['index'];called=[]
    assert subprocess.run(COMPOSE+['stop','postgres'],cwd=ROOT,capture_output=True).returncode==0
    try:
        with monkeypatch.context() as patch:
            patch.setattr(index.vectors,'read',lambda *a,**kw:called.append(True))
            for kind in COLLECTIONS:error('STORAGE_UNAVAILABLE',lambda:index.read('reader',latest['index_id'],kind))
            assert not called
    finally:assert subprocess.run(COMPOSE+['up','-d','--wait','postgres'],cwd=ROOT,capture_output=True).returncode==0
    assert index.read('reader',latest['index_id'],'text')


def test_real_minio_outage_refuses_source_display(context):
    latest=context['latest'];index=context['index']
    page=next(e for e in context['extraction']['elements'] if e['element_type']=='page')
    before=index.source('reader',latest['index_id'],page['element_id'])
    assert subprocess.run(COMPOSE+['stop','minio'],cwd=ROOT,capture_output=True).returncode==0
    try:error('STORAGE_UNAVAILABLE',lambda:index.source('reader',latest['index_id'],page['element_id']))
    finally:assert subprocess.run(COMPOSE+['up','-d','--wait','minio'],cwd=ROOT,capture_output=True).returncode==0
    assert index.source('reader',latest['index_id'],page['element_id'])==before



def test_runtime_revision_mismatch_rejected_no_fallback(context):
    latest=context['latest']
    versions=tuple((name,'not-the-recorded-runtime' if name=='torch' else ver) for name,ver in IndexConfig().runtime_versions)
    index=IndexService(context['ing'],context['index'].vectors,replace(IndexConfig(),runtime_versions=versions))
    error('MODEL_UNAVAILABLE',lambda:index.build('writer',latest['extraction_generation']))
    assert context['index'].read('reader',latest['index_id'],'visual')
