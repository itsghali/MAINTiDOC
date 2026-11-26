"""One full real assistant/UI regression after S2 context integration.

Includes actual unchanged VLM inference; this is not a product latency sample
large enough for a percentile or global semantic quality certification.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import sys
import traceback
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/phase1'))
import assistant_service as assistant
from manual_processing import documents


def main():
    folder=ROOT/'data/phase2/s2'/('application-'+uuid.uuid4().hex);folder.mkdir(parents=True)
    files=sorted((ROOT/'src/maintidoc/assistant').glob('*.py'))+[Path(__file__),ROOT/'scripts/phase1/assistant_service.py']
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    report=dict(status='RUNNING',code_sha256=hashes,human_closure='PENDING')
    print('EVIDENCE '+str(folder.relative_to(ROOT)),flush=True)
    try:
        manual=next(d for d in documents() if d['pages']==110)
        result=assistant.ask(manual,'Quelle est la plage de tension d’alimentation du Searchline Excel ?',
                visual_query='Searchline Excel gas detector power supply',images=1,
                progress=lambda s:print(s,flush=True))
        assistant.authorize_result(manual,result)
        assert result['answer']['decision']=='answer',result['answer']
        assert any('18' in c['statement'] and '32' in c['statement'] for c in result['answer']['claims'])
        assert result['context_selection']['policy']=='page_linked'
        assert any(link['text_element_ids'] for link in result['context_selection']['links'])
        assert result['execution']['query']['cpu_fallback'] is False
        assert result['execution']['rerank']['cpu_fallback'] is False
        from streamlit.testing.v1 import AppTest
        at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=60)
        at.session_state['active_manual']=manual['sha256'];at.session_state['assistant_result']=result;at.run()
        assert not at.exception,list(at.exception)
        assert any('Réponse documentaire' in m.value for m in at.markdown)
        assert hashes=={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
        report.update(status='PASS',trace=result['trace'],answer=result['answer'],
            context_selection=result['context_selection'],elapsed_seconds=result['elapsed_seconds'],
            current_authority_verified=True,current_ui_render_verified=True,code_unchanged=True,
            execution=result['execution'],finished_at=datetime.now(timezone.utc).isoformat(),full_phase_validated=False)
        print('FULL APPLICATION PASS',flush=True)
    except Exception:
        report.update(status='FAILED',diagnostic=traceback.format_exc());raise
    finally:
        (folder/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':main()
