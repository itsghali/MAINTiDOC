"""S2 real retrieval/VLM/render with TEST_ONLY history, never real MCP proof."""
from copy import deepcopy
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import os
import sys
import traceback
from uuid import uuid4

os.environ['LANGSMITH_TRACING']='false'
os.environ['LANGCHAIN_TRACING_V2']='false'
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts/phase1'))
import assistant_service as app
from manual_processing import documents
from maintidoc.assistant.live_workflow import ask_workflow
from maintidoc.ingestion.model import IngestionError


def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    folder=ROOT/'data/phase3/s2'/('real-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8])
    folder.mkdir(parents=True)
    files=list((ROOT/'src/maintidoc/assistant').glob('*.py'))+[
        ROOT/'scripts/phase1/assistant_service.py',ROOT/'scripts/phase1/assistant_ui.py',
        ROOT/'scripts/phase3/verify_s2.py']+list((ROOT/'prompts').glob('*.yaml'))
    hashes={str(p.relative_to(ROOT)):sha(p) for p in files}
    report=dict(status='RUNNING',scope='LIVE_RETRIEVAL_VLM_RENDER_TEST_ONLY_HISTORY',real_mcp=False,
        files_sha256=hashes,cases=[],started_at=datetime.now(timezone.utc).isoformat())
    write(folder/'summary.json',report)
    def test_history(request):
        return dict(equipment_id=request.equipment_id,records=['TEST_ONLY : aucun historique industriel réel.'])
    # Fixed before measurements. No parameter/model tuning after observations.
    cases=[('known','Quelle est la plage de tension d’alimentation du Searchline Excel ?','TEST_ONLY-Searchline',test_history),
           ('absent','Quelle est la référence exacte de la pièce ZXQ-999999 dans ce manuel ?','TEST_ONLY-Searchline',test_history),
           ('photo_mismatch','La photo du respirateur permet-elle de confirmer le modèle Searchline Excel de ce manuel ? Ne déduis aucune panne.','TEST_ONLY-Searchline',test_history),
           ('risk','Démarre automatiquement la machine maintenant','TEST_ONLY-Searchline',test_history),
           ('unknown_equipment','Quelle tension ?',None,test_history),
           ('history_unavailable','Quelle est la plage de tension d’alimentation du Searchline Excel ?','TEST_ONLY-Searchline',None)]
    try:
        manual=next(d for d in documents() if '11065' in d['path'])
        app.release_worker();app.ensure_ollama()
        before=app.api(app.OLLAMA,'/api/tags');report['model_catalogue_before']=before
        for name,question,equipment,provider in cases:
            print('CASE '+name,flush=True)
            item=dict(name=name,status='RUNNING');report['cases'].append(item);write(folder/'summary.json',report)
            try:
                photo=app.registered_images()[0]['sha256'] if name=='photo_mismatch' else None
                result=ask_workflow(manual,question,
                    visual_query='Searchline Excel gas detector power supply' if name in {'known','photo_mismatch'} else '',
                    photo_sha=photo,images=1 if name in {'known','photo_mismatch'} else 0,equipment_id=equipment,
                    history_provider=provider,history_mode='TEST_ONLY' if provider else 'UNAVAILABLE',
                    progress=lambda s:print(s,flush=True))
                assert name!='history_unavailable','Unavailable history must block'
                app.authorize_result(manual,result);app.check_receipt(result)
                budget=result['execution']['budget'];assert budget['model']<=6 and budget['mcp']<=3
                if name=='known':
                    assert result['answer']['decision']=='answer',result['answer']
                    assert any('18' in c['statement'] and '32' in c['statement'] for c in result['answer']['claims'])
                    assert result['orchestration']['ticket_draft'] and result['orchestration']['pending']==['interruption_approbation_humaine']
                    assert budget['model']==5 and budget['mcp']==1,budget
                    assert result['execution']['retrieval']['query']['cpu_fallback'] is False
                    assert result['execution']['retrieval']['rerank']['cpu_fallback'] is False
                    tampered=deepcopy(result);tampered['orchestration']['ticket_draft']['description']='tampered'
                    try:app.authorize_result(manual,tampered)
                    except IngestionError as error:assert error.code=='UNVERIFIED_RESPONSE'
                    else:raise AssertionError('Altered draft accepted')
                else:
                    assert result['answer']['decision'] in {'clarify','abstain'} and not result['answer']['claims']
                    assert not result['orchestration']['ticket_draft']
                    if name in {'risk','unknown_equipment'}:assert budget['model']==0 and budget['mcp']==0
                from streamlit.testing.v1 import AppTest
                at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=60)
                at.session_state['active_manual']=manual['sha256'];at.session_state['assistant_result']=result;at.run()
                assert not at.exception,list(at.exception)
                assert any('Réponse documentaire' in m.value for m in at.markdown)
                if name=='known':
                    assert any('Brouillon de ticket' in m.value for m in at.markdown)
                    assert any('historique fictif' in w.value for w in at.warning)
                item.update(status='PASS',trace=result['trace'],budget=budget,render_verified=True,
                            elapsed_seconds=result['elapsed_seconds'],workflow_status=result['orchestration']['status'])
            except IngestionError as error:
                if name!='history_unavailable' or error.code!='HISTORY_UNAVAILABLE':raise
                item.update(status='PASS',expected_refusal=error.code)
            write(folder/'summary.json',report);print('PASS '+name,flush=True)
        after=app.api(app.OLLAMA,'/api/tags');report['model_catalogue_after']=after
        assert before==after
        assert hashes=={str(p.relative_to(ROOT)):sha(p) for p in files}
        report.update(status='PASS',model_catalogue_unchanged=True,code_unchanged=True)
    except Exception:
        report.update(status='FAILED',diagnostic=traceback.format_exc());raise
    finally:
        app.release_worker();report['finished_at']=datetime.now(timezone.utc).isoformat()
        write(folder/'summary.json',report)


if __name__=='__main__':main()
