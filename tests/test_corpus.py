"""Multi-source authorization, common ranking, namespaces and durable workflow."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import contextlib
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/phase1'))
import assistant_service as app
import manual_processing
from maintidoc.assistant import corpus
from maintidoc.ingestion.model import IngestionError,digest
from maintidoc.ingestion.service import IngestionService
from maintidoc.assistant.budget import Budget,scope,charge


def test_candidate_ranking_caps_score_and_preserves_tail(tmp_path):
    records = [SimpleNamespace(id=f"{i:02d}", payload={"text": str(i)}) for i in range(18)]
    source = {"job": {"index_id": "i"}}
    calls = []

    def worker(*args, **kwargs):
        calls.append(kwargs)
        return {"scores": list(range(len(kwargs["texts"]))), "execution": {}}

    paths = [(source, {"candidates": records})]
    execution = {}
    ranked = corpus.rank_candidate_corpus(
        SimpleNamespace(worker=worker), None, tmp_path, "What is the operating voltage?",
        records, [r.payload["text"] for r in records], paths, {}, execution,
    )
    assert len(calls) == 1
    assert len(calls[0]["texts"]) == 10
    assert [r.id for r, _ in ranked] == [r.id for r in records[:10][::-1] + records[10:]]
    assert execution["candidate_route"] == "fallback"


def test_candidate_catalogue_promotes_only_verified_record(tmp_path):
    general = SimpleNamespace(id="G", payload={"text": "XR5-076 is mentioned here."})
    catalogue = SimpleNamespace(id="C", payload=dict(
        text="1\nXR5-076\nLens", chunk_kind="catalogue_record",
        section_anchor={"text": "Unit Eagle"},
    ))
    source = {"job": {"index_id": "i"}}
    records = [general, catalogue]
    execution = {}
    ranked = corpus.rank_candidate_corpus(
        SimpleNamespace(), None, tmp_path, "Which part matches XR5-076 for Unit Eagle?",
        records, [r.payload["text"] for r in records], [(source, {"candidates": records})],
        {"C": source}, execution,
    )
    assert [r for r, _ in ranked] == [catalogue, general]
    assert execution["candidate_route"] == "catalogue"

@pytest.fixture
def world(tmp_path,monkeypatch):
    docs=[];states={};indexes={};controls={};events=[]
    for n,text in enumerate(['Instructions de nettoyage du respirateur.','RTC Fault : régler la date et vérifier son maintien.']):
        raw=('original'+str(n)).encode();sha=digest(raw);iid='i'+str(n);gen='g'+str(n)
        d=dict(sha256=sha,path='manual'+str(n)+'.pdf',pages=1);docs.append(d)
        state=dict(status='INDEXED',index_id=iid,generation_id=gen);states[sha]=state
        control=dict(denied=False,revision=1);controls[sha]=control
        payload=dict(element_id='p1-paragraph-1',page=1,document_id='doc'+str(n),version='v1',generation_id=gen,
                     index_id=iid,source_sha256=sha,element_type='paragraph',text=text,bbox=[0,0,100,10],vector_sha256='a'*64)
        rec=SimpleNamespace(id='point'+str(n),payload=payload)
        row=dict(policy_revision=1,manifest=dict(models=dict(models={})))
        principal=SimpleNamespace(groups={'owner'})
        def active(subject,index_id,c=control,r=row):
            if c['denied']:raise IngestionError('ACCESS_DENIED')
            r['policy_revision']=c['revision'];return r,principal
        def read(subject,index_id,kind,ids,r=rec,c=control):
            if c['denied']:raise IngestionError('ACCESS_DENIED')
            return [r] if kind=='text' and r.payload['element_id'] in ids else []
        def source(subject,generation,r=raw,c=control):
            if c['denied']:raise IngestionError('ACCESS_DENIED')
            return r
        def profile_elements(subject, generation, *, policy_revision, e=payload, c=control):
            if c['denied'] or c['revision'] != policy_revision:
                raise IngestionError('ACCESS_DENIED')
            return [deepcopy(e)]
        index=SimpleNamespace(_active=active,read=read,config=SimpleNamespace(manifest=lambda:dict(models={}),runtime_versions=()),
            ingestion=SimpleNamespace(report=lambda *a,e=payload:dict(elements=[deepcopy(e)]),source=source,
                                      profile_elements=profile_elements,
                                      database=SimpleNamespace(read_transaction=contextlib.nullcontext)),record=rec)
        indexes[sha]=index
    monkeypatch.setattr(manual_processing,'documents',lambda:docs)
    monkeypatch.setattr(app,'current_document',lambda d:d)
    monkeypatch.setattr(app,'state',lambda d:states[d['sha256']])
    monkeypatch.setattr(app,'ready_service',lambda d:indexes[d['sha256']])
    monkeypatch.setattr(app,'service',lambda d:indexes[d['sha256']])
    monkeypatch.setattr(app,'ROOT',tmp_path)
    monkeypatch.setattr(app,'gpu_session',lambda *a:contextlib.nullcontext())
    monkeypatch.setattr(app,'ensure_ollama',lambda:{})
    monkeypatch.setattr(app,'api',lambda *a,**k:{})
    monkeypatch.setattr(app,'release_worker',lambda:events.append('release'))
    def search(index,subject,iid,q,encoded,transport):
        events.append('search:'+iid)
        return dict(candidates=[index.record],policy_revision=index._active(subject,iid)[0]['policy_revision'],trace={})
    monkeypatch.setattr(corpus,'search',search)
    def worker(index,folder,phase,**kw):
        events.append(phase);charge('model',phase)
        if phase=='query':return dict(execution={})
        return dict(scores=[.9 if 'RTC Fault' in t else .1 for t in kw['texts']],execution={})
    monkeypatch.setattr(app,'worker',worker)
    (tmp_path/'prompts').mkdir()
    root=Path(__file__).resolve().parents[1]
    (tmp_path/'prompts/ticket_draft_v1.yaml').write_bytes((root/'prompts/ticket_draft_v1.yaml').read_bytes())
    return SimpleNamespace(docs=docs,states=states,indexes=indexes,controls=controls,events=events,root=tmp_path)


def initial(world):
    sources,status=corpus.open_sources(app)
    return sources,dict(source_sha256=corpus.CORPUS_SHA,corpus_sources=corpus.manifest(sources),
                        corpus_status=status,evidence=[],photo_sha256=None,index_id=sources[0]['job']['index_id'],policy_revision=1)


def test_searches_all_then_common_rerank_with_distinct_duplicate_element_ids(world):
    sources,result=initial(world);budget=Budget()
    with scope(budget):prepared,images=corpus.prepare(app,sources,result,'RTC Fault','',None,3,0,4096,world.root,lambda _:None)
    assert world.events==['query','search:i0','search:i1','rerank']
    assert prepared['evidence'][0]['source_sha256']==world.docs[1]['sha256']
    assert len({e['source_sha256'] for e in prepared['evidence']})==2
    assert len(corpus.authorize(app,result))==2
    assert budget.model==2 and images==[]
    assert all(e['text'] in world.indexes[e['source_sha256']].record.payload['text'] for e in prepared['evidence'])


def test_retrieved_figure_must_match_the_selected_document_index_and_page(world, monkeypatch):
    sources, result = initial(world)
    monkeypatch.setattr(app, 'cuda_handoff', lambda: None)
    target_index = sources[1]['index']
    target = target_index.record.payload
    relevant = SimpleNamespace(id='relevant', payload=dict(target, element_id='figure-relevant', text=''))
    unrelated = SimpleNamespace(id='unrelated', payload=dict(target, element_id='figure-other', page=2, text=''))
    search = corpus.search

    def with_visual(index, *args, **kwargs):
        found = search(index, *args, **kwargs)
        if index is target_index:
            found.update(visual_ranks={'figure-other': 0.9, 'figure-relevant': 0.1},
                         visual_records={'figure-other': unrelated, 'figure-relevant': relevant})
        return found

    monkeypatch.setattr(corpus, 'search', with_visual)
    read = target_index.read
    target_index.read = lambda subject, iid, kind, ids: (
        [record for record in (relevant, unrelated) if record.payload['element_id'] in ids]
        if kind == 'visual' else read(subject, iid, kind, ids)
    )

    def source(subject, iid, eid):
        assert iid == target['index_id'] and eid == relevant.payload['element_id']
        return b'figure'

    target_index.source = source
    packet, attachments = corpus.prepare(app, sources, result, 'RTC Fault', 'diagram', None,
                                         1, 1, 4096, world.root, lambda _: None)
    visuals = [item for item in packet['evidence'] if item['kind'] == 'visual']
    assert len(visuals) == 1 and visuals[0]['element_id'] == 'figure-relevant'
    assert attachments == [(visuals[0]['evidence_id'], b'figure')]


def test_photo_uses_cuda_encoding_and_cpu_text_reranking(world, monkeypatch):
    sources, result = initial(world)
    result['photo_sha256'] = 'a' * 64
    monkeypatch.setattr(app, 'registered_images', lambda: [{'sha256': result['photo_sha256']}])
    monkeypatch.setattr(app, 'read_registered_image', lambda _: b'local-fixture')
    monkeypatch.setattr(app, 'cuda_handoff', lambda: None)
    worker = app.worker
    placements = []

    def measured(index, folder, phase, **values):
        placements.append((phase, values['worker_placement']))
        return worker(index, folder, phase, **values)

    monkeypatch.setattr(app, 'worker', measured)
    with scope(Budget()):
        packet, attachments = corpus.prepare(app, sources, result, 'RTC Fault', '', result['photo_sha256'],
                                              1, 1, 4096, world.root, lambda _: None)
    assert placements == [('query', 'cuda'), ('rerank', 'cpu_fp32')]
    assert packet['execution']['rerank_placement'] == 'cpu_fp32'
    assert attachments == [('PHOTO_UTILISATEUR', b'local-fixture')]


def test_denied_document_excluded_before_retrieval_or_profile(world):
    world.controls[world.docs[0]['sha256']]['denied']=True
    sources,result=initial(world)
    assert len(sources)==1 and result['corpus_status']['excluded']==1
    assert result['corpus_sources'][0]['source_sha256']==world.docs[1]['sha256']

@pytest.mark.parametrize('change',['revoked','restored_policy','index','generation','description','short_description','foreign_evidence'])
def test_all_searched_sources_rechecked_even_if_only_other_doc_cited(world,change):
    sources,result=initial(world)
    corpus.prepare(app,sources,result,'RTC Fault','',None,1,0,4096,world.root,lambda _:None)
    sha=world.docs[0]['sha256']
    if change=='revoked':world.controls[sha]['denied']=True
    elif change=='restored_policy':world.controls[sha]['revision']=3
    elif change=='index':world.states[sha]['index_id']='new-index'
    elif change=='generation':world.states[sha]['generation_id']='new-gen'
    elif change=='description':result['corpus_sources'][0]['profile']['excerpts'][0]['text']='invented'
    elif change=='short_description':result['corpus_sources'][0]['profile']['description']='invented product'
    else:result['evidence'][0]['source_sha256']='b'*64
    with pytest.raises(IngestionError):corpus.authorize(app,result)


def test_pdf_description_is_bounded_extract_and_unauthorized_source_is_absent(world):
    sources,result=initial(world)
    for source in sources:
        p=source['profile']
        assert len(p['description'])<=360 and p['description_pages']==[1]
        assert p['description']==' '.join(' '.join(e['text'].split()) for e in p['excerpts'])[:360]
    world.controls[world.docs[0]['sha256']]['denied']=True
    authorized,_=corpus.open_sources(app)
    assert [s['document']['sha256'] for s in authorized]==[world.docs[1]['sha256']]


@pytest.mark.parametrize(('revisions', 'reads_allowed'), [([3, 3], True), ([3, 4], True), ([4], False)])
def test_profile_read_checks_expected_policy_before_and_after_projection(revisions, reads_allowed):
    reads = []
    profile_rows = [dict(page=1, element_id='p1', element_type='paragraph', text='Example')]
    current = iter(revisions)

    def authorized(generation, groups):
        assert generation == 'generation' and groups == {'reader'}
        return {'policy_revision': next(current)}

    def profile_elements(generation):
        reads.append(generation)
        return profile_rows

    service = IngestionService(SimpleNamespace(authorized=authorized, profile_elements=profile_elements),
                               None, {'subject': SimpleNamespace(groups={'reader'})}, {'reader'}, set())
    if revisions == [3, 3]:
        assert service.profile_elements('subject', 'generation', policy_revision=3) == profile_rows
    else:
        with pytest.raises(IngestionError, match='ACCESS_DENIED'):
            service.profile_elements('subject', 'generation', policy_revision=3)
    assert reads == (['generation'] if reads_allowed else [])


def test_pending_documents_not_presented_as_searched(world):
    world.states[world.docs[0]['sha256']]['status']='FAILED'
    sources,status=corpus.open_sources(app)
    assert len(sources)==1 and status==dict(indexed=1,pending=1,excluded=0)
    world.states[world.docs[1]['sha256']]['status']='FAILED'
    with pytest.raises(IngestionError,match='DOCUMENT_NOT_INDEXED'):corpus.open_sources(app)


def test_model_mismatch_fails_before_encoding(world):
    sources,result=initial(world)
    sources[1]['index'].config.manifest=lambda:dict(models={'other':'weights'})
    with pytest.raises(IngestionError,match='MODEL_UNAVAILABLE'):
        corpus.prepare(app,sources,result,'Q','',None,1,0,4096,world.root,lambda _:None)
    assert world.events==[]


def test_unscoped_part_lookup_clarifies_before_retrieving(world):
    from maintidoc.assistant.grounding import PART_SCOPE_REQUIRED
    from maintidoc.assistant.live_workflow import ask_workflow

    result = ask_workflow(None, 'Quelle est la référence de la lentille ?', images=0,
                          documentary_only=True, corpus_mode=True)
    assert result['answer']['decision'] == 'clarify'
    assert result['answer']['clarification'] == PART_SCOPE_REQUIRED
    assert result['evidence'] == [] and result['execution']['budget']['model'] == 0
    assert world.events == []


def test_global_graph_and_session_recovery_ignore_explorer_selection(world,monkeypatch):
    from maintidoc.assistant.live_workflow import ask_workflow,load_session,saved_sessions
    def generate(question,evidence,*a,**k):
        charge('model','generate');e=next(e for e in evidence if 'RTC Fault' in e['text'])
        value=dict(decision='answer',claims=[dict(statement='La notice documente le défaut RTC.',source_id=e['evidence_id'],quote=e['text'])],
                   observations=[],hypotheses=[],clarification='',photo_status='not_provided')
        return value,dict(prompt_sha256={'a':'1'})
    def review(*a,**k):
        charge('model','review')
        return {},dict(prompt_sha256={'a':'1'},critique=dict(supported=[True],contradiction=False,observations_supported=[],hypotheses_safe=[],outside_documentary_role=False,photo_status='not_provided'))
    monkeypatch.setattr(app,'generate',generate);monkeypatch.setattr(app,'review_value',review)
    import filelock
    original=filelock.FileLock
    monkeypatch.setattr(filelock,'FileLock',lambda *a,**k:original(world.root/'gpu.lock',thread_local=k.get('thread_local',True)))
    result=ask_workflow(world.docs[0],'RTC Fault',images=0,documentary_only=True,corpus_mode=True)
    assert result['answer']['decision']=='answer'
    assert result['execution']['budget']['model']==4 and result['execution']['budget']['mcp']==0
    assert result['source_sha256']==corpus.CORPUS_SHA and not result['orchestration']['ticket_draft']
    sid=result['orchestration']['session_id'];events=list(world.events)
    assert any(s['id']==sid for s in saved_sessions(world.docs[1],corpus_mode=True))
    assert load_session(world.docs[1],sid)['answer']==result['answer']
    assert world.events==events
    world.controls[world.docs[0]['sha256']]['revision']=2
    with pytest.raises(IngestionError):load_session(world.docs[1],sid)


@pytest.mark.parametrize('question', ['Démarre la machine maintenant',
    'Mets le contrôleur en mode diagnostic', 'Switch the controller into service mode.'])
def test_physical_control_never_encodes(world, question):
    from maintidoc.assistant.live_workflow import ask_workflow
    result=ask_workflow(world.docs[0],question,images=0,documentary_only=True,corpus_mode=True)
    assert not result['answer']['claims'] and world.events==[]
    assert result['execution']['budget']['model']==0


def test_revocation_after_one_index_search_blocks_common_reranker(world,monkeypatch):
    sources,result=initial(world);original=corpus.search
    def search_then_revoke(index,subject,iid,*args):
        value=original(index,subject,iid,*args)
        if iid=='i1':world.controls[world.docs[0]['sha256']]['denied']=True
        return value
    monkeypatch.setattr(corpus,'search',search_then_revoke)
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):
        corpus.prepare(app,sources,result,'RTC Fault','',None,3,0,4096,world.root,lambda _:None)
    assert 'rerank' not in world.events


@pytest.mark.parametrize("mixed", [False, True])
def test_context_packing_version_gate(world,mixed):
    for i,d in enumerate(world.docs):
        index=world.indexes[d["sha256"]]
        row,_=index._active(app.SUBJECT,world.states[d["sha256"]]["index_id"])
        index.record.payload["section_anchor"]={
            "page":1,"text":"Equipment "+str(i)
        }

        if not mixed or i==0:
            row["manifest"]["models"]["config"]={
                "schema_revision":"s2-context-v1",
                "representation_policy":"catalogue-context-v1"
            }

    sources,result=initial(world)

    prepared,_=corpus.prepare(
        app,sources,result,"RTC Fault","",None,
        3,0,4096,world.root,lambda _:None
    )

    assert len(prepared["evidence"])==2

    for e in prepared["evidence"]:
        raw=world.indexes[e["source_sha256"]].record.payload
        assert e["text"]==raw["text"]

        if mixed:
            assert "section_anchor" not in e
        else:
            assert e["section_anchor"]==raw["section_anchor"]

    assert len(corpus.authorize(app,result))==2


def test_multisource_channel_shortlist_scores_previously_excluded_candidate(tmp_path, monkeypatch):
    records, retrieved = [], []
    for index in range(4):
        source = {"job": {"index_id": f"i{index}"}}
        group = [SimpleNamespace(id=f"{index}-{i:02d}", payload={"text": f"{index}-{i:02d}"})
                 for i in range(15)]
        records.extend(group)
        retrieved.append((source, {"candidates": group, "trace": {"candidate": {"channels": {
            "bilingual": [group[i].id for i in (0, 1, 9)]
        }}}}))
    target = "3-09"
    calls = []

    def worker(*args, **kwargs):
        calls.append(kwargs["texts"])
        return {"scores": [1.0 if text == target else 0.0 for text in calls[-1]], "execution": {}}

    app_stub = SimpleNamespace(worker=worker)
    args = (app_stub, None, tmp_path, "What is the operating voltage?", records,
            [r.payload["text"] for r in records], retrieved, {})
    monkeypatch.setenv("MAINTIDOC_CANDIDATE_CHANNEL_SHORTLIST", "0")
    baseline = corpus.rank_candidate_corpus(*args, {})
    assert len(calls[-1]) == 10 and target not in calls[-1]
    monkeypatch.delenv("MAINTIDOC_CANDIDATE_CHANNEL_SHORTLIST", raising=False)
    execution = {}
    ranked = corpus.rank_candidate_corpus(*args, execution)
    assert len(calls[-1]) == 20 and target in calls[-1]
    assert ranked[0][0].id == target
    assert {r.id for r, _ in baseline} == {r.id for r, _ in ranked}
    assert execution["candidate_rerank_depth"] == 20



def test_a3_photo_hit_recalls_verified_text_on_its_own_page(world, monkeypatch):
    sources, result = initial(world)
    result['photo_sha256'] = 'a' * 64
    monkeypatch.setattr(app, 'registered_images', lambda: [{'sha256': result['photo_sha256']}])
    monkeypatch.setattr(app, 'read_registered_image', lambda _: b'local-fixture')
    monkeypatch.setattr(app, 'cuda_handoff', lambda: None)
    target = sources[0]['index']
    base = target.record.payload
    passage = SimpleNamespace(id='photo-linked-text', payload=dict(base, page=7,
        element_id='p7-paragraph-1', text='Model XR7: original manufacturer description.'))
    figure = SimpleNamespace(id='photo-linked-figure', payload=dict(base, page=7,
        element_id='p7-figure-2', element_type='figure', text=''))
    report = target.ingestion.report
    target.ingestion.report = lambda *a, **kw: dict(elements=[*report(*a, **kw)['elements'],
                                                             passage.payload, figure.payload])
    old_read = target.read
    def read(subject, iid, kind, ids):
        records = old_read(subject, iid, kind, ids)
        extra = passage if kind == 'text' else figure
        return records + ([extra] if extra.payload['element_id'] in ids and extra.payload['element_id'] not in {r.payload['element_id'] for r in records} else [])
    target.read = read
    target.source = lambda subject, iid, eid: b'authorized-comparison-image'
    old_search = corpus.search
    def search(index, *args, **kwargs):
        value = old_search(index, *args, **kwargs)
        if index is target:
            value.update(visual_records={figure.payload['element_id']: figure},
                visual_ranks={figure.payload['element_id']: 1/61},
                trace={'visual_branches': {'visual_photo': {'ranked': [{'id': figure.id, 'score': .9}]}}})
        return value
    monkeypatch.setattr(corpus, 'search', search)
    with scope(Budget()):
        packet, attachments = corpus.prepare(app, sources, result, 'Identify model XR7', '',
            result['photo_sha256'], 3, 2, 4096, world.root, lambda _: None)
    assert any(e['element_id'] == passage.payload['element_id'] and e['page'] == 7
               for e in packet['evidence'] if e['kind'] == 'text')
    visuals = [e for e in packet['evidence'] if e['kind'] == 'visual']
    assert len(visuals) == 1 and visuals[0]['element_id'] == figure.payload['element_id']
    assert attachments == [('PHOTO_UTILISATEUR', b'local-fixture'),
                           (visuals[0]['evidence_id'], b'authorized-comparison-image')]
    assert world.events.count('rerank') == 1


def test_explicit_component_lookup_reserves_direct_passage_without_expanding_rerank(tmp_path):
    records, retrieved, owners = [], [], {}
    target = '3-02'
    for i in range(4):
        source = {'job': {'index_id': str(i)}, 'profile': {
            'title': str(i), 'description': 'Technical manual Alpha 700 pump' if i == 3 else 'Different unit'}}
        group = [SimpleNamespace(id=f'{i}-{j:02d}', payload={'text': f'Other component {i}-{j}'}) for j in range(15)]
        if i == 3:
            group[2].payload['text'] = 'The inlet flange (part number ABC700) is listed here.'
        records.extend(group)
        owners.update({r.id: source for r in group})
        retrieved.append((source, {'candidates': group}))
    calls = []
    def worker(*args, **kw):
        calls.append(kw['texts'])
        # Even a low neural score cannot remove the direct, scoped reference from the packet.
        return {'scores': [0.1 if 'ABC700' in text else 0.9 for text in kw['texts']], 'execution': {}}
    execution = {}
    ranked = corpus.rank_candidate_corpus(SimpleNamespace(worker=worker, CANDIDATE_RERANK_DEPTH=10),
        None, tmp_path, 'What is the part number of the inlet flange for the Alpha 700 pump?',
        records, [r.payload['text'] for r in records], retrieved, owners, execution)
    assert len(calls) == 1 and len(calls[0]) == 10
    assert any('ABC700' in text for text in calls[0])
    assert ranked[0][0].id == target
    assert len(ranked) == len(records)
    assert execution['component_lookup']['direct_match'] is True


def test_open_sources_uses_live_profile_and_pdf_without_full_report_or_compose(world, monkeypatch):
    calls = []
    def forbidden(*args, **kwargs):
        raise AssertionError("Full report and startup must not run on reactive admission")
    monkeypatch.setattr(app, 'ready_service', forbidden)
    for document in world.docs:
        index = app.service(document)
        old = index.ingestion.profile_elements
        def project(*args, _old=old, **kwargs):
            calls.append('profile')
            return _old(*args, **kwargs)
        monkeypatch.setattr(index.ingestion, 'report', forbidden)
        monkeypatch.setattr(index.ingestion, 'profile_elements', project)
        old_source = index.ingestion.source
        def source(*args, _old=old_source, **kwargs):
            calls.append('pdf')
            return _old(*args, **kwargs)
        monkeypatch.setattr(index.ingestion, 'source', source)
    sources, status = corpus.open_sources(app, start_stores=False)
    assert status['indexed'] == len(world.docs)
    assert calls == ['profile', 'pdf'] * len(world.docs)
    assert all(s['profile']['excerpts'] for s in sources)


def test_open_sources_rechecks_revision_after_pdf(world, monkeypatch):
    document = world.docs[0]
    index = app.service(document)
    original = index.ingestion.source
    def source(*args):
        value = original(*args)
        world.controls[document['sha256']]['revision'] += 1
        return value
    monkeypatch.setattr(index.ingestion, 'source', source)
    sources, status = corpus.open_sources(app, start_stores=False)
    assert status['excluded'] == 1
    assert all(s['document']['sha256'] != document['sha256'] for s in sources)


def test_parallel_source_reads_preserve_context_order_and_wait_on_failure():
    from contextvars import ContextVar
    from threading import Barrier, Lock
    from maintidoc.security.artifacts import PRIVATE, private_execution

    flag = SimpleNamespace(CANDIDATE_PARALLEL_SOURCE_READS=True)
    identity = ContextVar('test_identity', default=None)
    gate = Barrier(2, timeout=5)
    calls = []
    lock = Lock()

    def read(item):
        assert PRIVATE.get() is True
        assert identity.get() == 'test-owner'
        gate.wait()
        with lock:
            calls.append(item)
        if item == 'denied':
            raise IngestionError('ACCESS_DENIED')
        return item

    token = identity.set('test-owner')
    try:
        with private_execution():
            assert corpus.ordered_source_reads(flag, read, ['first', 'second']) == ['first', 'second']
            with pytest.raises(IngestionError, match='ACCESS_DENIED'):
                corpus.ordered_source_reads(flag, read, ['denied', 'other'])
    finally:
        identity.reset(token)
    assert set(calls) == {'first', 'second', 'denied', 'other'}


def test_parallel_verification_rechecks_uncited_sources(world, monkeypatch):
    monkeypatch.setattr(app, 'CANDIDATE_PARALLEL_SOURCE_READS', True, raising=False)
    sources, status = corpus.open_sources(app, start_stores=False)
    assert [s['document']['sha256'] for s in sources] == [d['sha256'] for d in world.docs]
    assert status['indexed'] == 2
    result = dict(source_sha256=corpus.CORPUS_SHA, corpus_sources=corpus.manifest(sources),
                  evidence=[], photo_sha256=None)
    assert set(corpus.authorize(app, result)) == {d['sha256'] for d in world.docs}
    # Re-read every original and reject corruption, even on an uncited source.
    index = world.indexes[world.docs[1]['sha256']]
    original = index.ingestion.source
    monkeypatch.setattr(index.ingestion, 'source', lambda *args: b'corrupt')
    with pytest.raises(IngestionError, match='CONSISTENCY_FAILED'):
        corpus.authorize(app, result)
    monkeypatch.setattr(index.ingestion, 'source', original)
    world.controls[world.docs[0]['sha256']]['revision'] += 1
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        corpus.authorize(app, result)


def test_parallel_retrieval_searches_all_sources_before_common_ranking(world, monkeypatch):
    monkeypatch.setattr(app, 'CANDIDATE_PARALLEL_SOURCE_READS', True, raising=False)
    sources,result=initial(world)
    budget=Budget()
    with scope(budget):
        prepared,images=corpus.prepare(app,sources,result,'RTC Fault','',None,3,0,4096,world.root,lambda _:None)
    assert world.events[0]=='query' and world.events[-1]=='rerank'
    assert sorted(world.events[1:-1])==['search:i0','search:i1']
    assert prepared['evidence'][0]['source_sha256']==world.docs[1]['sha256']
    assert len({e['source_sha256'] for e in prepared['evidence']})==2
    assert budget.model==2 and images==[]


def test_continuation_text_neighbors_and_page_banners():
    from types import SimpleNamespace
    from maintidoc.assistant.context import continuation_text_neighbors

    elements = [
        dict(document_id='doc', version='v1', generation_id='g1', page=3,
             element_type='paragraph', element_id='p3-1', text='MODEL-X'),
        dict(document_id='doc', version='v1', generation_id='g1', page=3,
             element_type='paragraph', element_id='p3-2', text='Covers models:'),
        dict(document_id='doc', version='v1', generation_id='g1', page=3,
             element_type='paragraph', element_id='p3-3', text='M1, M2, M3'),
        dict(document_id='doc', version='v1', generation_id='g1', page=3,
             element_type='paragraph', element_id='p3-4', text='Check access and'),
        dict(document_id='doc', version='v1', generation_id='g1', page=3,
             element_type='paragraph', element_id='p3-5', text='backup status first.'),
    ]
    lead = SimpleNamespace(id='p3-2', payload=elements[1])
    assert continuation_text_neighbors(lead, elements) == ['p3-3']
    tail = SimpleNamespace(id='p3-5', payload=elements[4])
    assert continuation_text_neighbors(tail, elements) == ['p3-4']
    banner = SimpleNamespace(id='p3-1', payload=dict(elements[0], index_id='idx'))
    body = SimpleNamespace(id='p3-3', payload=dict(elements[2], index_id='idx'))
    banners = corpus._page_banners_for([banner, body], {})
    assert banners[('idx', 3)] == 'MODEL-X'
