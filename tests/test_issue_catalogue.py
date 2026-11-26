from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import sys

import pymupdf
import pytest

from maintidoc.assistant import issue_catalogue as listing
from maintidoc.assistant.grounding import validate_answer, validate_packet, receipt
from maintidoc.ingestion.model import IngestionError, digest


def layout():
    doc=pymupdf.open()
    p=doc.new_page()
    p.insert_text((50,100),'Error/problem',fontsize=11)
    p.insert_text((190,100),'Causes',fontsize=11)
    p.insert_text((320,100),'Solution',fontsize=11)
    p.insert_text((50,130),'No output signal',fontsize=11)
    p.insert_text((190,130),'Cable disconnected',fontsize=11)
    p.insert_text((320,130),'Consult the manual',fontsize=11)
    p.insert_text((190,160),'Misalignment',fontsize=11)
    raw=doc.tobytes()
    elements=[dict(element_id='e1',page=1,element_type='paragraph',bbox=[50,118,420,134],
                   text='No output signal\nCable disconnected\nConsult the manual'),
              dict(element_id='e2',page=1,element_type='paragraph',bbox=[190,148,280,164],text='Misalignment')]
    doc.close()
    return raw,elements


def test_geometry_reads_problem_column_never_cause_column():
    raw,elements=layout()
    rows,pages,truncated=listing.scan(raw,elements)
    assert [r['label'] for r in rows]==['No output signal']
    assert pages==[1] and not truncated


def test_no_table_cannot_be_called_complete():
    raw,elements=layout()
    assert listing.scan(raw,[dict(elements[0],bbox=[190,118,420,134])])[0]==[]


def catalogue_world():
    raw,elements=layout()
    sha=digest(raw)
    payload=dict(element_id='e1',page=1,document_id='d',version='v1',text=elements[0]['text'],vector_sha256='a'*64)
    index=SimpleNamespace(ingestion=SimpleNamespace(report=lambda *a:dict(elements=elements),source=lambda *a:raw),
                          read=lambda *a:[SimpleNamespace(id='point',payload=payload)])
    source=dict(index=index,job=dict(index_id='i',generation_id='g'),document=dict(sha256=sha),
                profile=dict(title='SensorAlpha manual',excerpts=[]))
    return SimpleNamespace(SUBJECT='owner'),source


@pytest.mark.parametrize('question',['list all problems SensorAlpha','listes de problemes ??'])
def test_exact_extractive_answer_and_additional_packet_are_validated(question):
    app,s=catalogue_world()
    value=listing.plan(app,[s],question)
    listing.validate(value)
    validate_answer(listing.answer(value),value['evidence'])
    assert value['items'][0]['label']=='No output signal'
    assert value['evidence'][0]['reranker_score'] is None
    changed=deepcopy(value)
    changed['items'][0]['label']='Invented failure'
    with pytest.raises(IngestionError):listing.validate(changed)


def test_unknown_equipment_is_not_silently_replaced_by_other_manual():
    app,s=catalogue_world()
    value=listing.plan(app,[s],'list all problems ZXQ9999')
    assert value['reason']==listing.NO_TABLE and value['evidence']==[]


def test_even_explicit_equipment_scope_scans_all_authorized_sources(monkeypatch):
    app,s=catalogue_world()
    other=deepcopy(s)
    other['profile']['title']='OtherProduct manual'
    other_raw=s['index'].ingestion.source(None,None)+b'\n'
    other['document']['sha256']=digest(other_raw)
    other['index'].ingestion.source=lambda *a:other_raw
    scanned=[]
    original=listing.scan
    def scan(raw,elements):
        scanned.append(raw)
        return original(raw,elements)
    monkeypatch.setattr(listing,'scan',scan)
    value=listing.plan(app,[s,other],'list all problems SensorAlpha')
    assert len(scanned)==2 and value['title']=='SensorAlpha manual'


def test_multiple_matching_sources_require_question_clarification():
    app,s=catalogue_world()
    value=listing.plan(app,[s,deepcopy(s)],'list all problems')
    assert value['reason']==listing.SCOPE and not value['items']


def test_denied_source_is_not_rendered_or_replaced():
    app,s=catalogue_world()
    def denied(*a):raise IngestionError('ACCESS_DENIED')
    s['index'].read=denied
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):
        listing.plan(app,[s],'list all problems')


def test_listing_is_bound_to_response_receipt():
    app,s=catalogue_world()
    value=listing.plan(app,[s],'list all problems')
    result=dict(listing=value)
    before=receipt(result)
    result['listing']['items'][0]['label']='different'
    assert receipt(result)!=before


def test_normal_packet_bound_is_preserved():
    with pytest.raises(IngestionError):validate_packet([{}]*8)


@pytest.mark.parametrize('query',['liste tous les problemes ??','list all problems','liste les défauts Searchline',
                                   'liste des probleme detecteur gaz ??'])
def test_list_intent(query):assert listing.requested(query)


@pytest.mark.parametrize('query',['Quelle tension ?','RTC Fault','how to fix Installation Failed'])
def test_specific_questions_keep_existing_rag(query):assert not listing.requested(query)


from test_corpus import world, initial


def catalogue_for(world):
    source=world.docs[1]['sha256']
    p=world.indexes[source].record.payload
    evidence=dict(evidence_id='S1',kind='text',element_id=p['element_id'],point_id='point1',
        vector_sha256=p['vector_sha256'],page=1,document_id=p['document_id'],version=p['version'],
        text=p['text'],reranker_score=None,source_sha256=source,generation_id='g1',index_id='i1',
        text_sha256=digest(p['text'].encode()))
    return dict(mode='extractive_issue_catalogue_v1',title='manual1.pdf',source_sha256=source,
                items=[dict(label='RTC Fault',source_id='S1',page=1,element_id=p['element_id'])],
                evidence=[evidence],pages=[1],truncated=False,coverage='identified_first_column_rows',reason='',options=[])


def test_list_searches_every_index_before_extraction_and_reloads(world,monkeypatch):
    from maintidoc.assistant.live_workflow import ask_workflow, load_session
    import assistant_service as app
    value=catalogue_for(world)
    from maintidoc.assistant import corpus
    def plan(*args):
        assert world.events[:4]==['query','search:i0','search:i1','rerank']
        return deepcopy(value)
    monkeypatch.setattr(listing,'plan',plan)
    monkeypatch.setattr(app,'ensure_ollama',lambda:pytest.fail('Listing must run with Ollama offline'))
    monkeypatch.setattr(corpus,'choose_text',lambda *a:pytest.fail('No unused generation packet'))
    monkeypatch.setattr(app,'generate',lambda *a,**k:pytest.fail('No VLM for extractive list'))
    monkeypatch.setattr(app,'review_value',lambda *a,**k:pytest.fail('Not a model critique'))
    result=ask_workflow(None,'liste des probleme detecteur gaz ??',documentary_only=True,corpus_mode=True)
    assert result['listing']==value and result['answer']['decision']=='answer'
    assert result['execution']['budget']['model']==2
    assert world.events[:4]==['query','search:i0','search:i1','rerank']
    assert result['context_selection']['searched_index_count']==2
    assert result['execution']['review']['mode']=='deterministic_extract_validation'
    assert load_session(world.docs[0],result['orchestration']['session_id'])['listing']==value
    world.controls[world.docs[1]['sha256']]['denied']=True
    with pytest.raises(IngestionError):load_session(world.docs[0],result['orchestration']['session_id'])


def test_list_scope_ambiguity_clarifies_after_global_retrieval(world,monkeypatch):
    from maintidoc.assistant.live_workflow import ask_workflow
    monkeypatch.setattr(listing,'plan',lambda *a:dict(reason=listing.SCOPE,options=['A','B'],items=[],evidence=[]))
    result=ask_workflow(world.docs[0],'list all problems',images=0,documentary_only=True,corpus_mode=True)
    assert result['answer']['decision']=='clarify' and not result['answer']['claims']
    assert result['answer']['clarification']==listing.SCOPE
    assert result['execution']['budget']['model']==2
    assert world.events[:4]==['query','search:i0','search:i1','rerank']


def test_navigation_and_repeated_text_do_not_fill_factual_context():
    from maintidoc.assistant.corpus import choose_text
    def record(eid,text,page):
        return SimpleNamespace(id=eid,payload=dict(document_id='d',version='v',generation_id='g',page=page,text=text))
    ranked=[(record('a','5. Résolution des problèmes',1),.9),
            (record('b','Erreur/problème Causes Solution',2),.8),
            (record('c','RTC Fault : vérifier la date.',3),.7),
            (record('d','RTC Fault : vérifier la date.',4),.6)]
    assert [r.id for r,_ in choose_text(ranked,3)]==['c']


def test_all_list_sources_beyond_three_summary_claims_are_authorized(world):
    from maintidoc.assistant import corpus
    sources,result=initial(world)
    value=catalogue_for(world)
    first=deepcopy(value['evidence'][0])
    records={}
    value['items']=[];value['evidence']=[]
    for n in range(8):
        text='Documented problem number '+str(n)
        eid='row'+str(n)
        e=dict(first,evidence_id='S'+str(n+1),element_id=eid,point_id='point-'+eid,
               text=text,text_sha256=digest(text.encode()))
        value['evidence'].append(e)
        value['items'].append(dict(label=text,source_id=e['evidence_id'],page=1,element_id=eid))
        records[eid]=SimpleNamespace(id=e['point_id'],payload=dict(
            world.indexes[world.docs[1]['sha256']].record.payload,element_id=eid,text=text))
    batches=[]
    def read(subject,iid,kind,ids):
        batches.append(ids)
        return [records[eid] for eid in ids]
    world.indexes[world.docs[1]['sha256']].read=read
    result.update(evidence=value['evidence'][:3],listing=value)
    corpus.authorize(__import__('assistant_service'),result)
    assert len(batches)==1 and set(batches[0])==set(records)
    # An uncited summary row still belongs to the authorized list packet.
    result['listing']['evidence'][-1]['source_sha256']='f'*64
    with pytest.raises(IngestionError):corpus.authorize(__import__('assistant_service'),result)

