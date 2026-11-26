"""Finish a frozen S4 real run at its human pause; never rewrite the old report.

Requires restored stores/models and unchanged source/code. Uses production session
guards, not a replay bypass. All AppTest ticket gestures remain TEST_ONLY.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts/phase1')]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run-dir',type=Path,required=True)
    args=parser.parse_args();folder=args.run_dir.resolve()
    original=folder/'summary.json';original_bytes=original.read_bytes()
    old=json.loads(original_bytes)
    report=dict(status='RUNNING',stage='validation',date='2026-11-16',
                original_summary_sha256=hashlib.sha256(original_bytes).hexdigest(),
                approval_gestures='APPTEST_TEST_ONLY',new_model_calls=0,
                started_at=datetime.now(timezone.utc).isoformat())
    destination=folder/datetime.now(timezone.utc).strftime('completion-%Y%m%dT%H%M%S%fZ.json')
    def save():
        destination.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(report['stage'],report['status'],flush=True)
    save()
    try:
        assert old.get('session_id') and old.get('answer',{}).get('claims'),'NO_NEURAL_PAUSE_TO_RECOVER'
        assert old.get('mcp_injection')=='ISOLATED_AS_LITERAL_DATA','MISSING_INJECTION_EVIDENCE'
        code=json.loads((folder/'application-code.json').read_text(encoding='utf-8'))
        assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in code.items()),'CODE_CHANGED'
        assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in old['source_hashes'].items()),'SOURCE_CHANGED'
        os.environ['MAINTIDOC_MCP_DATABASE']=str(folder/'fictional-maintenance.sqlite3')
        os.environ['MAINTIDOC_OBSERVABILITY_MODE']='off'
        os.environ['LANGSMITH_TRACING']='false';os.environ['LANGCHAIN_TRACING_V2']='false'
        from maintidoc.assistant.live_workflow import load_session
        from maintidoc.maintenance.workflow import application
        from verify_s4 import count
        from streamlit.testing.v1 import AppTest
        sid=old['session_id']
        result=load_session(None,sid)
        assert result['answer']==old['answer'] and result['execution']['budget']['mcp']==2,'PAUSE_CHANGED'
        assert count(folder/'fictional-maintenance.sqlite3')==0,'PRIOR_EFFECT_PRESENT_REQUIRES_REVIEW'
        view=application().view(sid)
        assert view['mcp_calls']==2 and not view['uncertain'] and view['receipt'] is None,'PRIOR_ATTEMPT_PRESENT'
        report['stage']='test_only_exact_human_click';save()
        at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=300)
        at.session_state['assistant_result']=result
        at.run(timeout=300)
        assert not at.exception,'UI_LOAD_FAILED'
        assert any('contenu exact' in t.value for t in at.markdown),'PREVIEW_NOT_RENDERED'
        next(b for b in at.button if b.label=='Approuver et créer ce ticket fictif').click().run(timeout=300)
        report['creation_ui_errors']=[x.value for x in at.error]
        assert not at.exception and count(folder/'fictional-maintenance.sqlite3')==1,'CREATE_FAILED'
        assert any('Ticket fictif créé' in x.value for x in at.success),'RECEIPT_NOT_RENDERED'
        report['stage']='fresh_process_recovery';save()
        child_output=destination.with_suffix('.child.json')
        child=subprocess.run([sys.executable,str(ROOT/'scripts/phase4/verify_s3.py'),'--resume',sid,
            '--database',str(folder/'fictional-maintenance.sqlite3'),'--output',str(child_output)],
            capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90)
        destination.with_suffix('.stdout.log').write_text(child.stdout,encoding='utf-8')
        destination.with_suffix('.stderr.log').write_text(child.stderr,encoding='utf-8')
        assert child.returncode==0 and count(folder/'fictional-maintenance.sqlite3')==1,'RECOVERY_FAILED'
        assert original.read_bytes()==original_bytes,'ORIGINAL_REPORT_CHANGED'
        assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in code.items()),'CODE_CHANGED'
        report.update(status='PASS',stage='complete',mcp_total_calls=3,created_fictional_tickets=1,
                      created_real_tickets=0,source_reauthorized=True,code_unchanged=True,
                      child_report=str(child_output.relative_to(ROOT)),
                      limitations=['Prior frozen neural response reused only after current production session/source guards',
                                   'AppTest gestures simulated, not owner ticket approval'])
    except Exception as error:
        report.update(status='FAILED',error_type=type(error).__name__)
        if isinstance(error,AssertionError):report['check']=str(error)
        from maintidoc.ingestion.model import IngestionError
        if isinstance(error,IngestionError):report['error_code']=error.code
    finally:
        report['finished_at']=datetime.now(timezone.utc).isoformat();save()
    return 0 if report['status']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())
