"""Real source/UI regression for the bounded extractive issue-list path."""
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts/phase1')]
from streamlit.testing.v1 import AppTest
from manual_processing import documents
from maintidoc.assistant.live_workflow import ask_workflow
import assistant_service as app


def main():
    folder=ROOT/'data/observability'/('issue-list-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    folder.mkdir(parents=True)
    at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=900)
    manual=next(d for d in documents() if d['pages']==76)
    at.session_state['active_manual']=manual['sha256']
    at.run()
    assert not at.exception and at.selectbox(key='active_manual').value is None
    at.text_area(key='assistant_question_text').set_value('liste tous les problemes ??')
    next(b for b in at.button if b.label=='Poser la question').click()
    at.run(timeout=900)
    assert not at.exception and len(at.dataframe[0].value)==17
    result=at.session_state['assistant_result']
    assert result['answer']['decision']=='answer'
    assert result['listing']['pages']==[61,62,63,64,65]
    assert result['listing']['source_sha256'] != manual['sha256']
    assert result['execution']['budget']['model']==2 and result['execution']['budget']['mcp']==0
    assert result['context_selection']['searched_index_count']==len(result['corpus_sources'])
    retrieval=json.loads((ROOT/result['trace']/'corpus-retrieval.json').read_text(encoding='utf-8'))
    assert {s['index_id'] for s in result['corpus_sources']}=={r['index_id'] for r in retrieval}
    assert not any(i['label'] in {'Blocage du faisceau','Émetteur ou récepteur mal aligné'} for i in result['listing']['items'])
    at.selectbox(key='listing_source_'+result['orchestration']['session_id']).select('S17')
    at.run(timeout=180)
    assert not at.exception and at.session_state['assistant_result']['listing']==result['listing']
    report=dict(status='PASS',question=result['question'],trace=result['trace'],
        rows=len(result['listing']['items']),pages=result['listing']['pages'],
        budget=result['execution']['budget'],automatic_document_selection=True,
        rendered_and_reloaded=True,last_source_preview=True,no_preselected_document=True,
        searched_index_ids=sorted({r['index_id'] for r in retrieval}),
        candidate_count=result['context_selection']['candidate_count'])
    (folder/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True),flush=True)


if __name__=='__main__':main()
