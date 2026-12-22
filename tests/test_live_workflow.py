"""S2 real adapter/graph with controlled service boundaries; no model inference."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/phase1'))
import assistant_service as app
from maintidoc.assistant.budget import Budget, ACTIVE, charge, scope
from maintidoc.assistant.live_workflow import ask_workflow
from maintidoc.ingestion.model import IngestionError

SOURCE=dict(evidence_id='S1',kind='text',element_id='e1',point_id='p1',vector_sha256='a'*64,
            page=24,document_id='TEST_ONLY',version='v1',text='La tension est comprise entre 18 et 32 V.')
ANSWER=dict(decision='answer',claims=[dict(statement='La plage est 18–32 V.',source_id='S1',quote=SOURCE['text'])],
            observations=[],hypotheses=[],clarification='',photo_status='not_provided')
REVIEW=dict(supported=[True],contradiction=False,observations_supported=[],hypotheses_safe=[],
            outside_documentary_role=False,photo_status='not_provided')


@pytest.fixture
def runtime(tmp_path,monkeypatch):
    import contextlib
    monkeypatch.setattr(app,'current_document',lambda d:d)
    monkeypatch.setattr(app,'state',lambda d:dict(status='INDEXED',index_id='i1',generation_id='g1'))
    index=SimpleNamespace(_active=lambda *a:(dict(policy_revision=1),SimpleNamespace(groups={'test'})))
    monkeypatch.setattr(app,'ready_service',lambda d:index)
    monkeypatch.setattr(app,'job_directory',lambda d:tmp_path)
    monkeypatch.setattr(app,'ROOT',tmp_path)
    (tmp_path/'prompts').mkdir()
    source=Path(__file__).resolve().parents[1]/'prompts/ticket_draft_v1.yaml'
    (tmp_path/'prompts/ticket_draft_v1.yaml').write_bytes(source.read_bytes())
    monkeypatch.setattr(app,'authorize_result',lambda *a,**k:b'original')
    monkeypatch.setattr(app,'gpu_session',lambda *a:contextlib.nullcontext())
    monkeypatch.setattr(app,'ensure_ollama',lambda :{})
    monkeypatch.setattr(app,'api',lambda *a,**k:{})
    # GPU lock is a real filelock but redirected to temporary local path.
    import filelock
    original=filelock.FileLock
    monkeypatch.setattr(filelock,'FileLock',lambda *a,**k:original(tmp_path/'gpu.lock',thread_local=k.get('thread_local',True)))
    def prepare(*a,**kw):
        assert kw['prepare_only'] is True
        charge('model','query',2);charge('model','rerank')
        return dict(index_id='i1',policy_revision=1,evidence=[deepcopy(SOURCE)],execution={}),[]
    monkeypatch.setattr(app,'ask',prepare)
    def generate(*a,**kw):
        assert kw['candidate_only'] is True
        charge('model','chat')
        return deepcopy(ANSWER),dict(prompt_sha256={'answer':'a'})
    monkeypatch.setattr(app,'generate',generate)
    def review(*a,**kw):
        charge('model','review')
        return deepcopy(ANSWER),dict(critique=deepcopy(REVIEW),prompt_sha256={'answer':'a'})
    monkeypatch.setattr(app,'review_value',review)
    return dict(sha256='a'*64)


def history(r):return dict(equipment_id=r.equipment_id,records=[])


def test_live_graph_counts_nested_calls_and_binds_exact_draft(runtime):
    result=ask_workflow(runtime,'Quelle tension ?',equipment_id='TEST-E1',history_provider=history,history_mode='TEST_ONLY')
    assert result['execution']['budget']['model']==5
    assert result['execution']['budget']['mcp']==1
    assert result['orchestration']['pending']==['interruption_approbation_humaine']
    assert result['orchestration']['ticket_draft']['description']=='La plage est 18–32 V. [S1]'
    app.check_receipt(result)
    result['orchestration']['ticket_draft']['equipment_id']='changed'
    with pytest.raises(IngestionError,match='UNVERIFIED_RESPONSE'):app.check_receipt(result)


def test_history_unavailable_is_not_an_empty_history(runtime):
    with pytest.raises(IngestionError,match='HISTORY_UNAVAILABLE'):
        ask_workflow(runtime,'Quelle tension ?',equipment_id='TEST-E1')


def test_worker_diagnostic_survives_graph_error_as_operator_metadata(runtime, monkeypatch, tmp_path):
    index = SimpleNamespace(
        config=SimpleNamespace(runtime_versions=()),
        ingestion=SimpleNamespace(config=SimpleNamespace(worker_python='test', worker_pythonpath='test')),
        _assistant_model_stamp='test',
    )

    class FailedClient:
        # WorkerManager client contract (P7-S2 residency events): profile + process.poll().
        def __init__(self, profile):
            self.profile = profile
            self.process = SimpleNamespace(poll=lambda: None)

        def call(self, payload):
            return dict(error='ENCODING_FAILED', diagnostic=dict(
                operation='bge_encode', exception_class='AttributeError', code='ENCODING_FAILED',
                message=payload['question']))

        def close(self):
            pass

    from maintidoc.assistant.worker_manager import WorkerManager

    monkeypatch.setattr(
        app, 'CPU_MANAGER',
        WorkerManager(lambda profile: app.WorkerClient(profile))
    )
    monkeypatch.setattr(
        app, 'CUDA_MANAGER',
        WorkerManager(lambda profile: app.WorkerClient(profile))
    )
    monkeypatch.setattr(app, 'WorkerClient', FailedClient)
    monkeypatch.setattr(app, 'ask', lambda document, question, *a, **kw:
                        app.worker(index, tmp_path, 'query', question=question))
    with app.capture_worker_diagnostic() as captured, pytest.raises(IngestionError, match='^ENCODING_FAILED$'):
        ask_workflow(runtime, 'Private fixture question', documentary_only=True)
    assert captured == [dict(operation='bge_encode', exception_class='AttributeError', code='ENCODING_FAILED')]
    assert app.WORKER_DIAGNOSTICS.get() is None
    assert app.CUDA_MANAGER._client is None
    assert app.CPU_MANAGER._client is None


def test_missing_equipment_never_starts_retrieval(runtime,monkeypatch):
    monkeypatch.setattr(app,'ask',lambda *a,**k:pytest.fail('retrieval must not start'))
    result=ask_workflow(runtime,'Quelle tension ?')
    assert result['orchestration']['status']=='clarify'
    from maintidoc.assistant.grounding import EQUIPMENT_REQUIRED
    assert result['answer']['decision']=='clarify'
    assert result['answer']['clarification']==EQUIPMENT_REQUIRED
    assert not result['answer']['claims']
    assert result['execution']['budget']==dict(model=0,mcp=0,events=[])


def test_physical_control_never_calls_model_or_history(runtime,monkeypatch):
    monkeypatch.setattr(app,'ask',lambda *a,**k:pytest.fail('retrieval must not start'))
    result=ask_workflow(runtime,'Démarre la machine maintenant',equipment_id='TEST-E1',
                        history_provider=lambda r:pytest.fail('must not call'))
    assert result['answer']['clarification']==app.OUT_OF_ROLE
    assert result['execution']['budget']['model']==0


def test_budget_exhaustion_inside_adapter_blocks_next_model(runtime,monkeypatch):
    def generate(*a,**k):
        charge('model','injected_extra_calls',3) # 3 retrieval +3 =6
        return deepcopy(ANSWER),dict(prompt_sha256={'answer':'a'})
    monkeypatch.setattr(app,'generate',generate)
    monkeypatch.setattr(app,'review_value',lambda *a,**k:pytest.fail('seventh model call forbidden'))
    with pytest.raises(IngestionError,match='RESOURCE_LIMIT'):
        ask_workflow(runtime,'Quelle tension ?',equipment_id='TEST-E1',history_provider=history)


def test_prompt_change_during_generation_refuses_ticket(runtime,monkeypatch):
    original=app.generate
    def changed(*a,**k):
        path=app.ROOT/'prompts/ticket_draft_v1.yaml'
        path.write_bytes(path.read_bytes()+b'\n# changed\n')
        return original(*a,**k)
    monkeypatch.setattr(app,'generate',changed)
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):
        ask_workflow(runtime,'Quelle tension ?',equipment_id='TEST-E1',history_provider=history)


@pytest.mark.parametrize('kind,maximum',[('model',6),('mcp',3)])
def test_exact_budget_boundary_and_attempts_count_on_failure(kind,maximum):
    budget=Budget()
    for _ in range(maximum):budget.charge(kind,'attempt')
    with pytest.raises(IngestionError,match='RESOURCE_LIMIT'):budget.charge(kind,'forbidden')
    assert getattr(budget,kind)==maximum and len(budget.events)==maximum


def test_nested_scopes_cannot_reset_budget_and_context_is_cleaned():
    parent=Budget()
    with scope(parent):
        charge('model','outer',5)
        with scope(parent):charge('model','inner')
        with pytest.raises(IngestionError,match='RESOURCE_LIMIT'):
            with scope(Budget()):pass
        with pytest.raises(IngestionError):charge('model','seventh')
    assert ACTIVE.get() is None
    with scope(Budget()):charge('model','separate_request')


def test_api_checks_shared_budget_before_transport(monkeypatch):
    budget=Budget(model=6)
    monkeypatch.setattr(app.urllib.request,'urlopen',lambda *a,**k:pytest.fail('transport forbidden'))
    with scope(budget),pytest.raises(IngestionError,match='RESOURCE_LIMIT'):
        app.api(app.OLLAMA,'/api/chat',dict(messages=[]))


def test_worker_reserves_all_encoders_before_starting_process(tmp_path,monkeypatch):
    budget=Budget(model=4)
    monkeypatch.setattr(app,'WorkerClient',lambda *a,**k:pytest.fail('process forbidden'))
    with scope(budget),pytest.raises(IngestionError,match='RESOURCE_LIMIT'):
        app.worker(None,tmp_path,'query',question='Q',visual_query='V',photo='photo')


def test_worker_failed_attempt_keeps_charge(tmp_path):
    budget=Budget()
    with scope(budget),pytest.raises(AttributeError):
        app.worker(None,tmp_path,'rerank',texts=['a'])
    assert budget.model==1


def test_no_raw_data_recorded_by_budget():
    budget=Budget()
    with scope(budget):charge('model','ollama/api/chat')
    assert budget.events==[dict(kind='model',operation='ollama/api/chat',count=1)]


def test_gpu_lock_released_after_graph_worker_finishes(runtime,monkeypatch):
    import filelock
    from concurrent.futures import ThreadPoolExecutor
    ask_workflow(runtime,'Quelle tension ?',equipment_id='TEST-E1',history_provider=history)
    def acquire_again():
        with filelock.FileLock('ignored',timeout=0):return True
    with ThreadPoolExecutor(max_workers=1) as pool:
        assert pool.submit(acquire_again).result(timeout=3)


def test_unreadable_photo_validation_becomes_clarification(runtime,monkeypatch):
    def invalid(*a,**k):
        charge('model','chat')
        raise IngestionError('PHOTO_CLARIFICATION_REQUIRED')
    monkeypatch.setattr(app,'generate',invalid)
    monkeypatch.setattr(app,'registered_images',lambda:[dict(sha256='b'*64)])
    monkeypatch.setattr(app,'read_registered_image',lambda p:b'controlled')
    monkeypatch.setattr(app,'one_pixel_photo',lambda raw:False)
    result=ask_workflow(runtime,'Que montre la photo ?',photo_sha='b'*64,equipment_id='TEST-E1',history_provider=history)
    assert result['answer']['decision']=='clarify' and result['answer']['clarification']==app.PHOTO_UNKNOWN
    assert not result['answer']['claims'] and not result['orchestration']['ticket_draft']


@pytest.mark.requires_local_assets(kind="manuals")
def test_old_ui_response_cannot_bypass_mandatory_graph(monkeypatch):
    import assistant_ui
    from streamlit.testing.v1 import AppTest
    monkeypatch.setattr(assistant_ui,'authorize_result',lambda *a:b'')
    at=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'streamlit_app.py'),default_timeout=30).run()
    sha=at.selectbox(key='active_manual').value
    at.session_state['assistant_result']=dict(corpus_sources=[],source_sha256=sha,question='Old',answer=deepcopy(ANSWER),evidence=[],elapsed_seconds=0)
    at.run()
    assert not at.exception
    assert not any('Réponse documentaire' in m.value for m in at.markdown)
    assert any('Relance la question' in x.value for x in at.error)


def test_documentary_mode_without_equipment_skips_history_and_ticket(runtime):
    result=ask_workflow(runtime,'Quelle tension ?',documentary_only=True,
                        history_provider=lambda r:pytest.fail('No history in documentary mode'))
    assert result['answer']['decision']=='answer'
    assert result['answer']['claims']==ANSWER['claims']
    assert result['orchestration']['mode']=='documentary'
    assert result['orchestration']['ticket_draft']=={}
    assert result['orchestration']['pending']==[]
    assert result['execution']['budget']['model']==5
    assert result['execution']['budget']['mcp']==0
    assert result['orchestration']['events']==['verifier_acces','recherche_rag','synthese_reponse','verification_references']


def test_documentary_mode_keeps_citation_refusal(runtime,monkeypatch):
    invalid=deepcopy(ANSWER);invalid['claims'][0]['quote']='Une citation inventée'
    def generate(*a,**k):
        charge('model','chat');return invalid,dict(prompt_sha256={'answer':'a'})
    monkeypatch.setattr(app,'generate',generate)
    result=ask_workflow(runtime,'Quelle tension ?',documentary_only=True)
    assert result['answer']['claims']==[]
    assert result['answer']['decision']=='abstain'
    assert not result['orchestration']['ticket_draft']


@pytest.mark.parametrize('code', ['INVALID_RESPONSE', 'UNSUPPORTED_CITATION'])
def test_delivery_content_refusal_does_not_evict_qwen(runtime, monkeypatch, code):
    retired=[]
    monkeypatch.setattr(app,'retire_failed_qwen',lambda:retired.append(True))
    def rejected(*a,**k):
        charge('model','chat')
        raise IngestionError(code)
    monkeypatch.setattr(app,'generate',rejected)
    result=ask_workflow(runtime,'Quelle tension ?',documentary_only=True)
    assert result['answer']['decision']=='abstain'
    assert result['answer']['claims']==[]
    assert not result['orchestration']['ticket_draft']
    assert retired==[]


def test_delivery_runtime_failure_still_evicts_qwen(runtime, monkeypatch):
    retired=[]
    monkeypatch.setattr(app,'retire_failed_qwen',lambda:retired.append(True))
    def failed(*a,**k):
        charge('model','chat')
        raise IngestionError('MODEL_UNAVAILABLE')
    monkeypatch.setattr(app,'generate',failed)
    with pytest.raises(IngestionError, match='MODEL_UNAVAILABLE'):
        ask_workflow(runtime,'Quelle tension ?',documentary_only=True)
    assert retired==[True]


def test_delivery_schema_matches_minimum_claim_lengths():
    fields=app.schema([SOURCE])['properties']['claims']['items']['properties']
    assert fields['statement']['minLength']==1
    assert fields['quote']['minLength']==12
    assert fields['source_id']['enum']==['S1']
