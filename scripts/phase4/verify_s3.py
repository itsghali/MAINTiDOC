"""Real documentary/model/MCP/UI demonstration, fictional ticket clicks TEST_ONLY."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from contextlib import closing
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts/phase1')]


def count(database):
    with closing(sqlite3.connect(database)) as db:
        return db.execute("SELECT COUNT(*) FROM tickets WHERE ticket_id LIKE 'DEMO-C-%'").fetchone()[0]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--resume')
    parser.add_argument('--database',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    os.environ['LANGSMITH_TRACING']='false';os.environ['LANGCHAIN_TRACING_V2']='false'
    os.environ['MAINTIDOC_OBSERVABILITY_MODE']='off'
    if args.resume:
        os.environ['MAINTIDOC_MCP_DATABASE']=str(args.database.resolve())
        from maintidoc.maintenance.workflow import application
        view=application().view(args.resume)
        assert view['receipt'] and view['mcp_calls']==3
        args.output.write_text(json.dumps(dict(status='PASS',receipt=view['receipt'],mcp_calls=view['mcp_calls']),ensure_ascii=False,indent=2),encoding='utf-8')
        return 0
    folder=ROOT/'data/phase4/s3'/datetime.now(timezone.utc).strftime('real-%Y%m%dT%H%M%S%fZ')
    folder.mkdir(parents=True,exist_ok=False)
    report=dict(status='RUNNING',stage='setup',approval_gestures='TEST_ONLY_APPTEST',started_at=datetime.now(timezone.utc).isoformat())
    def save():
        (folder/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(report['stage'],report['status'],flush=True)
    save()
    try:
        from maintidoc.maintenance.workflow import initialize_workflow_demo,application
        database=folder/'fictional-maintenance.sqlite3';initialize_workflow_demo(database)
        os.environ['MAINTIDOC_MCP_DATABASE']=str(database)
        import assistant_service as app
        from manual_processing import documents
        from maintidoc.assistant.live_workflow import load_session
        from streamlit.testing.v1 import AppTest
        originals={d['path']:hashlib.sha256((ROOT/d['path']).read_bytes()).hexdigest() for d in documents()}
        at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=900).run()
        assert not at.exception,'UI_INIT_FAILED'
        at.checkbox(key='mcp_maintenance_enabled').check().run()
        at.text_input(key='mcp_equipment').set_value('DEMO-E1')
        at.checkbox(key='mcp_equipment_confirmed').check()
        at.checkbox(key='mcp_ticket_requested').check()
        at.text_area(key='assistant_question_text').set_value('Quelle est la plage d’alimentation électrique du Searchline Excel ?')
        report['stage']='real_documentary_models_and_mcp';save()
        next(b for b in at.button if b.label=='Poser la question').click().run(timeout=900)
        assert not at.exception,'UI_QUESTION_FAILED'
        assert 'assistant_result' in at.session_state,'NO_RESULT'
        result=at.session_state['assistant_result']
        app.authorize_result(None,result);app.check_receipt(result)
        assert result['answer']['decision']=='answer' and result['answer']['claims'],'NO_VERIFIED_ANSWER'
        assert result['execution']['budget']['mcp']==2,'READ_BUDGET_INVALID'
        assert len(result['corpus_sources'])>=2,'NOT_GLOBAL_RETRIEVAL'
        assert any(e['page']==66 and 'Searchline' in next(s['profile']['title'] for s in result['corpus_sources'] if s['source_sha256']==e['source_sha256']) for e in result['evidence']),'EXPECTED_SOURCE_MISSING'
        assert any('Réponse documentaire' in x.value for x in at.markdown),'ANSWER_NOT_RENDERED'
        sid=result['orchestration']['session_id']
        assert result['orchestration']['status']=='awaiting_approval' and count(database)==0,'NO_HUMAN_PAUSE'
        report.update(application_trace=result['trace'],session_id=sid,budget_before_creation=result['execution']['budget'],
                      answer=result['answer'],searched_sources=len(result['corpus_sources']))
        report['stage']='test_only_human_edit_and_exact_approval';save()
        next(x for x in at.text_input if x.label=='Titre du ticket').set_value('TEST_ONLY — revue documentaire fictive Searchline')
        next(b for b in at.button if b.label=='Approuver et créer ce ticket fictif').click().run()
        assert not at.exception and count(database)==0,'EDIT_CREATED_WITHOUT_REVIEW'
        assert application().view(sid)['preview']['revision']==1,'EDIT_NOT_SAVED'
        next(b for b in at.button if b.label=='Approuver et créer ce ticket fictif').click().run()
        assert not at.exception and count(database)==1,'CREATE_FAILED'
        assert any('Ticket fictif créé' in x.value for x in at.success),'RECEIPT_NOT_RENDERED'
        at.run();assert count(database)==1 and not at.exception,'RERUN_DUPLICATE'
        restored=load_session(None,sid)
        assert restored['answer']==result['answer'],'DOCUMENTARY_RESPONSE_CHANGED'
        report['stage']='fresh_process_recovery';save()
        child=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--resume',sid,'--database',str(database),
                              '--output',str(folder/'recovery.json')],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90)
        (folder/'recovery-stdout.log').write_text(child.stdout,encoding='utf-8')
        (folder/'recovery-stderr.log').write_text(child.stderr,encoding='utf-8')
        assert child.returncode==0,'RECOVERY_FAILED'
        assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in originals.items()),'SOURCE_CHANGED'
        report.update(status='PASS',stage='complete',created_fictional_tickets=1,created_real_tickets=0,
                      source_hashes=originals,mcp_total_calls=3,recovery='PASS',edit_requires_second_gesture=True,
                      limitations=['AppTest gestures simulated, not owner ticket approval','Trusted local launch identity, not HTTP IAM',
                                   'One known nominal neural case, not global quality/p95 or multimodal certification'])
    except Exception as error:
        report.update(status='FAILED',error_type=type(error).__name__)
        if isinstance(error,AssertionError):report['check']=str(error)
        from maintidoc.ingestion.model import IngestionError
        if isinstance(error,IngestionError):report['error_code']=error.code
    finally:
        report['finished_at']=datetime.now(timezone.utc).isoformat();save()
    return 0 if report['status']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())
