import json
from test_live_workflow import runtime, history
from maintidoc.assistant.live_workflow import ask_workflow, load_session
from maintidoc.observability import Config, Observer, use_observer


def test_actual_graph_matches_off_and_local_without_raw_callbacks(runtime,tmp_path,monkeypatch):
    off=Observer(Config())
    with use_observer(off):
        baseline=ask_workflow(runtime,'CANARY question',equipment_id='TEST-E1',history_provider=history,history_mode='TEST_ONLY')
    local=Observer(Config(mode='local',directory=tmp_path/'safe-traces',hmac_key='synthetic-key'))
    monkeypatch.setenv('LANGSMITH_TRACING','true')
    monkeypatch.setenv('LANGCHAIN_TRACING_V2','true')
    with use_observer(local):
        observed=ask_workflow(runtime,'CANARY question',equipment_id='TEST-E1',history_provider=history,history_mode='TEST_ONLY')
    for key in ['answer','evidence','execution']:
        assert observed[key]==baseline[key]
    assert {k:v for k,v in observed['orchestration'].items() if k!='session_id'} == {k:v for k,v in baseline['orchestration'].items() if k!='session_id'}
    rows=[json.loads(line) for p in (tmp_path/'safe-traces').glob('*.jsonl') for line in p.read_text().splitlines()]
    names={row['name'] for row in rows}
    assert {'graph.verifier_acces','graph.recherche_rag','graph.verification_references'}<=names
    assert len({row['trace_id'] for row in rows})==1
    root=next(row for row in rows if row['parent_run_id'] is None)
    assert observed['correlation_id']==root['correlation_id']
    assert 'CANARY' not in json.dumps(rows)
    assert '18 et 32' not in json.dumps(rows)
    # Session model calls were counted exactly as before instrumentation.
    assert observed['execution']['budget']['model']==5
