"""Supplementary S4 contracts on the same real, isolated Honeywell namespace."""
from dataclasses import replace
import json
import logging
import os
from pathlib import Path
import sys
import uuid

import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/phase1'))

pytestmark = pytest.mark.requires_local_assets(kind="live_stack")
from s4_runtime import service,start
from maintidoc.ingestion import IngestionError,Principal
from maintidoc.indexing.vectors import COLLECTIONS

OUT=Path(os.environ['MAINTIDOC_S4_OUTPUT'])
PDF=ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'


def error(code,call):
    with pytest.raises(IngestionError) as e:call()
    assert str(e.value)==e.value.code==code


@pytest.fixture(scope='session')
def contracts():
    from maintidoc.ingestion import Request
    start(0);start(1)
    source=service(0);restored=service(1)
    manifest=json.loads((OUT/'initial-index.json').read_text(encoding='utf-8'))
    req=Request('honeywell-s4-contract-'+uuid.uuid4().hex[:10],'rev-a-registration','honeywell_ffm_validation',('honeywell_a',),'Owner-authorized local validation on actual Honeywell; control faults separately labelled')
    return source,restored,manifest,req


@pytest.mark.parametrize('field,value',[
    ('document_id',None),('version',''),('equipment_type','unknown'),('usage_authorization',''),
    ('authorized_groups',()),('authorized_groups',('unknown',)),('authorized_groups',('honeywell_a','honeywell_a'))])
def test_invalid_request_metadata_denied_before_storage(contracts,field,value,monkeypatch):
    source,_,_,req=contracts;called=[]
    with monkeypatch.context() as patch:
        patch.setattr(source.ingestion.database,'reserve',lambda *a,**k:called.append(True))
        error('INVALID_METADATA',lambda:source.ingestion.ingest('writer',replace(req,**{field:value}),PDF.read_bytes()))
    assert not called


def test_writer_cannot_assign_groups_not_owned(contracts,monkeypatch):
    source,_,_,req=contracts
    with monkeypatch.context() as patch:
        patch.setitem(source.ingestion.principals,'limited',Principal(frozenset({'honeywell_a'}),True))
        error('ACCESS_DENIED',lambda:source.ingestion.ingest('limited',replace(req,authorized_groups=('honeywell_b',)),PDF.read_bytes()))


@pytest.mark.parametrize('field',['document_id','version','page','element_id','equipment_type','authorized_groups'])
def test_missing_point_metadata_is_never_returned(contracts,field):
    _,idx,m,_=contracts;pid=next(iter(m['vectors']['text']));name=COLLECTIONS['text'][0]
    before=idx.vectors.client.retrieve(name,ids=[pid],with_payload=True,with_vectors=True)[0]
    try:
        idx.vectors.client.delete_payload(name,keys=[field],points=[pid],wait=True)
        error('CONSISTENCY_FAILED',lambda:idx.read('reader',m['index_id'],'text',[before.payload['element_id']]))
    finally:idx.vectors.client.set_payload(name,{field:before.payload[field]},points=[pid],wait=True)
    after=idx.vectors.client.retrieve(name,ids=[pid],with_payload=True,with_vectors=True)[0]
    assert after.payload==before.payload and after.vector==before.vector


def test_unknown_source_element_denied_before_object_access(contracts,monkeypatch):
    _,idx,m,_=contracts;called=[]
    with monkeypatch.context() as patch:
        patch.setattr(idx.ingestion.objects,'get',lambda *a,**k:called.append(True))
        error('ACCESS_DENIED',lambda:idx.source('reader',m['index_id'],'s4-absent-element'))
    assert not called


def test_byte_budget_denied_before_reservation(contracts,monkeypatch):
    source,_,_,req=contracts;called=[]
    with monkeypatch.context() as patch:
        patch.setattr(source.ingestion,'config',replace(source.ingestion.config,max_bytes=1))
        patch.setattr(source.ingestion.database,'reserve',lambda *a,**k:called.append(True))
        error('RESOURCE_LIMIT',lambda:source.ingestion.ingest('writer',req,PDF.read_bytes()))
    assert not called


def test_real_worker_timeout_never_activates(contracts,monkeypatch):
    source,_,_,req=contracts;req=replace(req,document_id=req.document_id+'-timeout')
    with monkeypatch.context() as patch:
        patch.setattr(source.ingestion,'config',replace(source.ingestion.config,timeout_seconds=1))
        error('RESOURCE_LIMIT',lambda:source.ingestion.ingest('writer',req,PDF.read_bytes()))
    with source.ingestion.database.connection() as c:
        row=c.execute('SELECT status FROM s1_generations WHERE document_id=%s',(req.document_id,)).fetchone()
        assert row and row['status']=='FAILED'
        assert not c.execute('SELECT * FROM s2_active_indexes WHERE document_id=%s',(req.document_id,)).fetchone()


def test_backend_details_do_not_escape_public_errors_or_logs(contracts,monkeypatch,caplog):
    _,idx,m,_=contracts
    report=idx.ingestion.report('reader',m['extraction_generation'])
    e=next(e for e in report['elements'] if e['element_type']=='page')
    def unavailable(*a,**k):raise RuntimeError('S4_TEST_ONLY_SECRET_MARKER')
    with caplog.at_level(logging.INFO),monkeypatch.context() as patch:
        patch.setattr(idx.ingestion.objects,'get',unavailable)
        error('STORAGE_UNAVAILABLE',lambda:idx.source('reader',m['index_id'],e['element_id']))
    assert 'S4_TEST_ONLY_SECRET_MARKER' not in caplog.text
