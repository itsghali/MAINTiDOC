"""Provenance-aware context selection independent of model scores."""
from pathlib import Path
from types import SimpleNamespace
import sys
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from maintidoc.assistant.context import select_context
from maintidoc.ingestion.model import IngestionError


def record(eid,page,kind='text',document='manual',generation='g1'):
    return SimpleNamespace(id=eid,payload=dict(element_id=eid,page=page,document_id=document,
        version='v1',generation_id=generation,element_type='paragraph' if kind=='text' else 'page'))


def test_linked_images_match_text_provenance_before_unrelated_high_visual_rank():
    t=record('t',24);v={k:record(k,p,'visual') for k,p in [('unrelated',8),('linked',24)]}
    result=select_context([(t,3)],{'unrelated':.9,'linked':.1},v,pages=1,images=1,policy='page_linked')
    assert result['visual']==[v['linked']]
    assert result['text']==[(t,3)]
    assert result['links'][0]['text_element_ids']==['t']


def test_independent_comparator_preserves_visual_order_and_caps():
    t=record('t',24);v={k:record(k,p,'visual') for k,p in [('a',8),('b',24)]}
    result=select_context([(t,3)],{'a':.9,'b':.1},v,pages=1,images=1,policy='independent')
    assert result['visual']==[v['a']]


def test_page_budget_and_deduplication_do_not_confuse_units_or_discard_text_rank():
    ranked=[(record('t1',24),5),(record('t2',24),4),(record('t3',25),3),(record('t4',26),2)]
    v={k:record(k,p,'visual') for k,p in [('v1',24),('v2',24),('v3',25)]}
    result=select_context(ranked,dict(v1=.9,v2=.8,v3=.7),v,pages=2,images=2,policy='page_linked')
    assert [r.id for r,_ in result['text']]==['t1','t3','t2']
    assert [r.id for r in result['visual']]==['v1','v3']


@pytest.mark.parametrize('change',['document','generation'])
def test_foreign_visual_provenance_is_refused(change):
    t=record('t',24);v=record('v',24,'visual',document='other' if change=='document' else 'manual',
                           generation='g2' if change=='generation' else 'g1')
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):
        select_context([(t,3)],{'v':1},{'v':v},pages=1,images=1)


def test_zero_images_and_missing_hits_do_not_create_evidence():
    t=record('t',24)
    assert select_context([(t,3)],{}, {},pages=1,images=0)['visual']==[]
    assert select_context([],{}, {},pages=1,images=1)['text']==[]
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):
        select_context([(t,3)],{'missing':1},{},pages=1,images=1)


@pytest.mark.parametrize('kw',[dict(pages=True),dict(pages=6),dict(images=3),dict(policy='sum_scores')])
def test_invalid_budgets_and_policy_are_refused(kw):
    with pytest.raises(IngestionError):select_context([],{}, {},**kw)


def test_column_context_preserves_separate_sources_and_excludes_other_rows():
    from maintidoc.assistant.context import aligned_text_neighbors
    anchor=record('symptom',63);anchor.payload.update(bbox=[50,474,135,554],text='Symptom')
    def cell(eid,box,**kw):
        e=dict(anchor.payload,element_id=eid,bbox=box,text='Verified column text '*4);e.update(kw);return e
    cause=cell('cause',[146,474,223,565]);solution=cell('solution',[247,474,545,730])
    other=cell('other-row',[247,100,545,200])
    foreign=cell('foreign',[247,474,545,730],generation_id='other')
    assert aligned_text_neighbors(anchor,[solution,foreign,other,cause])==['cause','solution']
    assert aligned_text_neighbors(anchor,[solution,other])==[]
    assert aligned_text_neighbors(anchor,[cell('next-line',[247,478,545,730]),cause])==[]


def test_continuation_text_neighbors_steps_vs_multiline_tables():
    from maintidoc.assistant.context import continuation_text_neighbors

    step3 = record('s3', 10)
    step3.payload['element_type'] = 'paragraph'
    step3.payload['text'] = '3.'
    step4 = record('s4', 10)
    step4.payload['element_type'] = 'paragraph'
    step4.payload['text'] = 'Check fuse resistance before restart.'
    table = record('tbl', 10)
    table.payload['element_type'] = 'table'
    table.payload['text'] = 'Part\n770018\nKit\n80871A'
    next_el = record('after', 10)
    next_el.payload['element_type'] = 'paragraph'
    next_el.payload['text'] = 'Additional accessories listed below.'

    elems = [step3.payload, step4.payload, table.payload, next_el.payload]
    assert continuation_text_neighbors(step3, elems) == ['s4']
    assert continuation_text_neighbors(table, elems) == []
