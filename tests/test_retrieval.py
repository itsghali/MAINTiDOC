"""Retrieval safety boundaries with a controlled authority and transport.

Real Qdrant/CUDA integration is exercised separately by verify_retrieval.py.
"""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from maintidoc.assistant.retrieval import RetrievalSettings, rerank, search
from maintidoc.ingestion.model import IngestionError


@pytest.fixture
def engine():
    row = dict(document_id='manual', version='v1', extraction_generation='g1',
               policy_revision=1, authorized_groups=['owner'], manifest={'source_sha256': 'a'*64})
    principal = SimpleNamespace(groups=frozenset({'owner'}))
    records = {}
    for kind in ('text', 'visual'):
        records[kind] = [SimpleNamespace(id=kind+'-id', payload=dict(
            element_id=kind+'-element', document_id='manual', version='v1',
            generation_id='g1', index_id='i1', authorized_groups=['owner'],
            vector_sha256='b'*64, page=24, text='18 à 32 V' if kind=='text' else ''))]
    calls = []
    def active(*args):
        return row, principal
    def read(subject, index_id, kind, ids):
        assert subject == getattr(principal,'subject','user') and index_id == 'i1'
        return [r for r in records[kind] if r.payload['element_id'] in ids]
    def query(path, body):
        calls.append((path, deepcopy(body)))
        kind = 'text' if 'text_chunks' in path else 'visual'
        return {'result': {'points': [dict(id=r.id, payload=deepcopy(r.payload), score=.5) for r in records[kind]]}}
    index = SimpleNamespace(_active=active, read=read)
    return SimpleNamespace(index=index, row=row, principal=principal, records=records,
                           calls=calls, query=query, encoded={'text':[1.0]+[0.0]*1023,
                           'visual_text':[1.0]+[0.0]*511, 'visual_photo':[1.0]+[0.0]*511})


def run(e, query=None, **kw):
    return search(e.index, 'user', 'i1', 'Quelle tension ?', e.encoded, query or e.query, **kw)


def test_candidate_multilingual_branches_keep_authority(engine):
    reads = []
    read = engine.index.read

    def counted(*args):
        reads.append(args)
        return read(*args)

    engine.index.read = counted
    result = search(engine.index, 'user', 'i1', 'Où est le joint torique ?',
                    {'text': engine.encoded['text']}, engine.query,
                    RetrievalSettings(text_mode='candidate'))
    assert len(engine.calls) == 5
    assert result['candidates'] == engine.records['text']
    filt = result['trace']['filter']
    assert all(body['filter'] == filt for _, body in engine.calls)
    assert 'o-ring' in engine.calls[-1][1]['query']['text']['query']
    assert result['trace']['candidate']['candidate_count'] == 1
    assert len(reads) == 1


def test_focused_channel_uses_current_authority_and_verified_records(engine):
    result = search(engine.index, 'user', 'i1', 'Quelle référence de la lentille du masque 5400 ?',
                    {'text': engine.encoded['text']}, engine.query, RetrievalSettings(text_mode='candidate'))
    assert result['candidates'] == engine.records['text']
    assert result['trace']['candidate']['channels']['focus'] == ['text-id']
    assert engine.calls[-1][1]['query']['text']['query'] == 'lens'
    assert all(body['filter'] == result['trace']['filter'] for _, body in engine.calls)


def test_candidate_verifies_all_hits_even_when_the_same_record_reappears(engine):
    def wrong_payload(path, body):
        response = engine.query(path, body)
        if len(engine.calls) == 2:
            response['result']['points'][0]['payload']['text'] = 'unverified'
        return response

    with pytest.raises(IngestionError, match='CONSISTENCY_FAILED'):
        search(engine.index, 'user', 'i1', 'Où est le joint torique ?',
               {'text': engine.encoded['text']}, wrong_payload,
               RetrievalSettings(text_mode='candidate'))


def test_candidate_stops_on_revocation_during_expansion(engine):
    def revoked(path, body):
        reply = engine.query(path, body)
        if len(engine.calls) == 5:
            engine.row['policy_revision'] += 1
        return reply

    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        search(engine.index, 'user', 'i1', 'Où est le joint torique ?',
               {'text': engine.encoded['text']}, revoked,
               RetrievalSettings(text_mode='candidate'))


def test_each_branch_prefilters_exact_scope_and_keeps_score_spaces_separate(engine):
    result = run(engine)
    assert len(engine.calls) == 3
    filt = result['trace']['filter']
    scope = {c['key']: c['match'] for c in filt['must']}
    assert scope == dict(index_id={'value':'i1'}, document_id={'value':'manual'},
                         version={'value':'v1'}, generation_id={'value':'g1'},
                         authorized_groups={'any':['owner']})
    for _, body in engine.calls:
        assert body['filter'] == filt
    text = engine.calls[0][1]
    assert all(p['filter'] == filt for p in text['prefetch'])
    assert text['prefetch'][0]['params'] == {'exact':True}
    assert all(body['params']['exact'] for _,body in engine.calls[1:])
    assert result['candidates'] == engine.records['text']
    assert result['visual_ranks'] == {'visual-element': 2/61}
    assert len(result['visual_records']) == 1


def test_unauthorized_subject_never_calls_transport(engine):
    def deny(*args):
        raise IngestionError('ACCESS_DENIED')
    engine.index._active=deny
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        run(engine)
    assert not engine.calls


@pytest.mark.parametrize('change', ['revision','groups','generation','manifest','revoke'])
def test_authority_change_during_search_refuses_before_next_branch(engine, change):
    def query(path, body):
        response=engine.query(path,body)
        if change=='revision':engine.row['policy_revision']+=1
        elif change=='groups':engine.principal.groups=frozenset({'other'})
        elif change=='generation':engine.row['extraction_generation']='g2'
        elif change=='manifest':engine.row['manifest']['source_sha256']='c'*64
        else:
            def deny(*args):raise IngestionError('ACCESS_DENIED')
            engine.index._active=deny
        return response
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        run(engine,query)
    assert len(engine.calls)==1


@pytest.mark.parametrize('kind', ['text','visual'])
@pytest.mark.parametrize('fault', ['missing','duplicate','foreign','wrong_element','nan','text_changed','bad_response'])
def test_search_corruption_never_reaches_reranker(engine, kind, fault):
    def query(path, body):
        response=engine.query(path,body)
        if (kind=='text') != ('text_chunks' in path):return response
        points=response['result']['points']
        if fault=='missing':points[0]['id']='missing'
        elif fault=='duplicate':points.append(deepcopy(points[0]))
        elif fault=='foreign':points[0]['payload']['document_id']='secret'
        elif fault=='wrong_element':points[0]['payload']['element_id']='wrong'
        elif fault=='nan':points[0]['score']=float('nan')
        elif fault=='text_changed':points[0]['payload']['text']='invented'
        elif fault=='bad_response':return {'result':None}
        return response
    with pytest.raises(IngestionError, match='CONSISTENCY_FAILED'):
        run(engine,query)


def test_denied_record_read_stops_pipeline(engine):
    def denied(*args):raise IngestionError('ACCESS_DENIED')
    engine.index.read=denied
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):run(engine)
    assert len(engine.calls)==1


def test_empty_search_has_no_unfiltered_read(engine):
    def no_read(*args):raise AssertionError('Empty ids must not request all records')
    engine.index.read=no_read
    result=run(engine,lambda *args: {'result': {'points':[]}})
    assert result['candidates']==[] and result['visual_records']=={}


@pytest.mark.parametrize('vector', [[0.0], [float('nan')]*1024, [True]*1024, None])
def test_invalid_vector_is_refused_without_query(engine, vector):
    engine.encoded['text']=vector
    with pytest.raises(IngestionError):run(engine)
    assert not engine.calls


@pytest.mark.parametrize('settings', [dict(depth=True),dict(depth=0),dict(depth=101),dict(rrf_k=0),dict(text_mode=[]),dict(text_mode='unknown')])
def test_invalid_settings_rejected(settings):
    with pytest.raises(IngestionError, match='INVALID_CONFIG'):RetrievalSettings(**settings)


@pytest.mark.parametrize('scores', [[1], [float('nan'),1], [True,1], [float('inf'),1], None])
def test_invalid_reranking_is_refused(scores):
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):rerank(['a','b'],scores)


def test_reranking_orders_scores_and_preserves_ties():
    assert rerank(['a','b','c'],[-2,1,1])==[('b',1),('c',1),('a',-2)]


@pytest.mark.parametrize('mode',['dense','lexical'])
def test_comparison_modes_keep_identical_authorized_scope(engine,mode):
    result=run(engine,settings=RetrievalSettings(text_mode=mode))
    query=engine.calls[0][1]
    assert 'prefetch' not in query and query['filter']==result['trace']['filter']
    assert result['trace']['settings']['text_mode']==mode
    if mode=='dense':assert query['params']=={'exact':True}
    else:assert query['using']=='text' and query['query']=={'text':{'query':'Quelle tension ?'}}


@pytest.mark.parametrize('stale', [False, True])
def test_assistant_entrypoint_uses_authorized_engine_before_vlm(engine, tmp_path, monkeypatch, stale):
    """Exercise ask(), not just a UI mock that substitutes the whole assistant."""
    import contextlib
    import shutil
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/phase1'))
    import assistant_service as app
    engine.row['manifest']['models']={'models':{}}
    engine.index.config=SimpleNamespace(manifest=lambda:{'models':{}})
    engine.index.ingestion=SimpleNamespace(report=lambda *a:dict(elements=[]))
    engine.index.vectors=SimpleNamespace(url='http://test-local')
    monkeypatch.setattr(app,'ROOT',tmp_path)
    monkeypatch.setattr(app,'current_document',lambda d:d)
    monkeypatch.setattr(app,'job_directory',lambda d:tmp_path/'job')
    monkeypatch.setattr(app,'state',lambda d:dict(status='INDEXED',index_id='i1',generation_id='g1'))
    monkeypatch.setattr(app,'ready_service',lambda d:engine.index)
    monkeypatch.setattr(app,'ensure_ollama',lambda:{'model':'test'})
    monkeypatch.setattr(app,'gpu_session',lambda i:contextlib.nullcontext())
    monkeypatch.setattr(app,'authorize_result',lambda *args:b'original')
    monkeypatch.setattr(shutil,'copy2',lambda *args:None)
    calls=[]
    def encode(*args,**kwargs):
        if stale:engine.row['policy_revision']+=1
        return engine.encoded
    def api(base,path,body=None,*args,**kwargs):
        if path.endswith('/points/query'):
            calls.append(body)
            return {'result':{'points':[]}}
        assert path=='/api/generate' and body['keep_alive']==0
        return {}
    def forbidden(*args,**kwargs):raise AssertionError('No VLM without text evidence')
    monkeypatch.setattr(app,'worker',encode)
    monkeypatch.setattr(app,'api',api)
    monkeypatch.setattr(app,'generate',forbidden)
    if stale:
        with pytest.raises(IngestionError,match='ACCESS_DENIED'):
            app.ask({'sha256':'a'*64},'Quelle tension ?')
        assert list(tmp_path.glob('job/assistant_runs/*/failure.json'))
    else:
        result=app.ask({'sha256':'a'*64},'Quelle tension ?')
        assert result['status']=='COMPLETE' and result['answer']['decision']=='abstain'
        assert result['evidence']==[] and len(calls)==3
        assert calls[0]['prefetch'][0]['params']['exact']


@pytest.mark.parametrize('photo',[False,True])
def test_assistant_positive_path_uses_page_links_and_reserves_photo_budget(engine,tmp_path,monkeypatch,photo):
    import contextlib
    import shutil
    import filelock
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/phase1'))
    import assistant_service as app
    engine.principal.subject='local_owner'
    engine.row['manifest']['models']={'models':{}}
    engine.index.config=SimpleNamespace(manifest=lambda:{'models':{}})
    engine.index.ingestion=SimpleNamespace(report=lambda *a:dict(elements=[]))
    engine.index.vectors=SimpleNamespace(url='http://test-local')
    linked=engine.records['visual'][0]
    foreign=deepcopy(linked);foreign.id='unrelated';foreign.payload['element_id']='unrelated';foreign.payload['page']=8
    engine.records['visual']=[foreign,linked]
    for name,value in dict(ROOT=tmp_path,current_document=lambda d:d,job_directory=lambda d:tmp_path/'job',
          state=lambda d:dict(status='INDEXED',index_id='i1',generation_id='g1'),ready_service=lambda d:engine.index,
          ensure_ollama=lambda:{'model':'test'},gpu_session=lambda i:contextlib.nullcontext(),
          authorize_result=lambda *args:b'original',registered_images=lambda:[dict(sha256='p')],
          read_registered_image=lambda p:b'user-photo').items():monkeypatch.setattr(app,name,value)
    monkeypatch.setattr(shutil,'copy2',lambda *args:None)
    monkeypatch.setattr(filelock,'FileLock',lambda *args,**kwargs:contextlib.nullcontext())
    def worker(index,folder,phase,**kwargs):
        return dict(text=engine.encoded['text'],visual_text=engine.encoded['visual_text'],execution={}) if phase=='query' else dict(scores=[.5],execution={})
    monkeypatch.setattr(app,'worker',worker)
    def api(base,path,body=None,**kwargs):
        return engine.query(path,body) if path.endswith('/points/query') else {}
    monkeypatch.setattr(app,'api',api)
    source_calls=[]
    def source(*args):source_calls.append(args);return b'verified-manual-page'
    engine.index.source=source
    captured=[]
    def generate(question,evidence,attachments,*args):
        captured.append((evidence,attachments))
        return dict(decision='abstain',claims=[],observations=[],hypotheses=[],clarification='',photo_status='readable_unknown' if photo else 'not_provided'),{}
    monkeypatch.setattr(app,'generate',generate)
    result=app.ask(dict(sha256='a'*64),'Quelle tension ?',photo_sha='p' if photo else None,images=1)
    assert result['status']=='COMPLETE' and result['context_selection']['policy']=='page_linked'
    evidence,attachments=captured[0]
    assert len(attachments)==1
    if photo:
        assert attachments==[('PHOTO_UTILISATEUR',b'user-photo')] and not source_calls
        assert all(e['kind']=='text' for e in evidence)
    else:
        assert source_calls==[('local_owner','i1',linked.payload['element_id'])]
        assert evidence[-1]['page']==24 and evidence[-1]['kind']=='visual'


def protected_fixture(engine):
    engine.encoded = {"text": engine.encoded["text"]}

    original = engine.records["text"][0]
    records = []

    for i in range(25):
        r = deepcopy(original)
        r.id = "point-" + str(i)
        r.payload["element_id"] = "element-" + str(i)
        records.append(r)

    engine.records["text"] = records

    def transport(path, body):
        engine.calls.append((path, deepcopy(body)))

        selected = (
            records[20:25] + records[:15]
            if "prefetch" in body
            else records[:20]
        )

        return {
            "result": {
                "points": [
                    dict(
                        id=r.id,
                        payload=deepcopy(r.payload),
                        score=0.5
                    )
                    for r in selected
                ]
            }
        }

    return records, transport


def test_protected_preserves_dense_candidates(engine):
    records, transport = protected_fixture(engine)

    result = run(
        engine,
        query=transport,
        settings=RetrievalSettings(
            depth=20, text_mode="protected"
        )
    )

    assert result["candidates"] == (
        records[20:25] + records[:20]
    )
    assert len(result["candidates"]) == 25
    assert len(engine.calls) == 2

    hybrid = engine.calls[0][1]
    dense = engine.calls[1][1]

    assert hybrid["filter"] == dense["filter"]
    assert dense["params"] == {"exact": True}

    assert result["trace"]["protected"]["dense_count"] == 20


def test_protected_deduplicates(engine):
    records, transport = protected_fixture(engine)

    def query(path, body):
        response = transport(path, body)

        if "prefetch" in body:
            response["result"]["points"] = [
                dict(
                    id=r.id,
                    payload=deepcopy(r.payload),
                    score=0.5
                )
                for r in records[:20]
            ]

        return response

    result = run(
        engine,
        query=query,
        settings=RetrievalSettings(
            text_mode="protected"
        )
    )

    assert result["candidates"] == records[:20]


def test_protected_authority_change_refused(engine):
    _, transport = protected_fixture(engine)

    def query(path, body):
        response = transport(path, body)

        if "prefetch" not in body:
            engine.row["policy_revision"] += 1

        return response

    with pytest.raises(IngestionError, match="ACCESS_DENIED"):
        run(
            engine,
            query=query,
            settings=RetrievalSettings(
                text_mode="protected"
            )
        )


def test_protected_corrupt_dense_payload_refused(engine):
    _, transport = protected_fixture(engine)

    def query(path, body):
        response = transport(path, body)

        if "prefetch" not in body:
            response["result"]["points"][0]["payload"]["text"] = "changed"

        return response

    with pytest.raises(IngestionError, match="CONSISTENCY_FAILED"):
        run(
            engine,
            query=query,
            settings=RetrievalSettings(
                text_mode="protected"
            )
        )


def test_protected_depth_limit(engine):
    with pytest.raises(IngestionError, match="INVALID_CONFIG"):
        run(
            engine,
            settings=RetrievalSettings(
                depth=21, text_mode="protected"
            )
        )

    assert not engine.calls
