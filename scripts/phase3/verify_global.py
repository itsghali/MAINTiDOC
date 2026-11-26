"""Real local corpus regression on existing authorized manuals; no phase approval."""
import sys
from pathlib import Path
import json
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase1'))
import manual_processing as data
import assistant_service as app
from maintidoc.assistant import corpus
from maintidoc.assistant.budget import Budget,scope
from maintidoc.assistant.live_workflow import ask_workflow


def main():
    root=app.ROOT/'data/presentation/global_validation'/uuid4().hex;root.mkdir(parents=True)
    sources,status=corpus.open_sources(app)
    documents=data.documents()
    searchline=next(d for d in documents if d['pages']==110)['sha256']
    respirator=next(d for d in documents if d['pages']==76)['sha256']
    checks=[]
    cases=[('installation',"how to fix Installation Failed sur l'interrogateur",searchline),
           ('respirator','Comment nettoyer le masque respiratoire RU6500 ?',respirator),
           ('voltage','Quelle est la plage d’alimentation électrique du Searchline Excel ?',searchline)]
    for name,question,expected in cases:
        folder=root/name;folder.mkdir();budget=Budget()
        result=dict(question=question,source_sha256=corpus.CORPUS_SHA,corpus_sources=corpus.manifest(sources),
                    corpus_status=status,evidence=[],photo_sha256=None,index_id=sources[0]['job']['index_id'],policy_revision=sources[0]['row']['policy_revision'])
        print('REAL RETRIEVAL '+name,flush=True)
        with scope(budget):
            prepared,_=corpus.prepare(app,sources,result,question,'',None,3,0,4096,folder,lambda m:print(m,flush=True))
        corpus.authorize(app,result)
        passed=bool(prepared['evidence']) and prepared['evidence'][0]['source_sha256']==expected
        check=dict(case=name,passed=passed,expected_source=expected,
                   selected=[dict(source=e['source_sha256'],page=e['page'],element=e['element_id']) for e in prepared['evidence']],
                   budget=dict(model=budget.model,mcp=budget.mcp),kind='REAL_RETRIEVAL_ONLY')
        checks.append(check);(root/'summary.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
        print(json.dumps(check),flush=True)
        assert passed,check
    print('REAL UNKNOWN FULL WORKFLOW',flush=True)
    result=ask_workflow(documents[0],'Quelle est la référence exacte de la pièce ZXQ-999999 ?',images=0,
                        documentary_only=True,corpus_mode=True,progress=lambda m:print(m,flush=True))
    app.authorize_result(documents[0],result)
    check=dict(case='unknown',passed=result['answer']['decision'] in {'abstain','clarify'} and not result['answer']['claims'],
               answer=result['answer'],trace=result['trace'],kind='REAL_FULL_WORKFLOW')
    checks.append(check);(root/'summary.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    print(json.dumps(check),flush=True);assert check['passed'],check
    print('FINAL PROOF '+str(root.relative_to(app.ROOT)),flush=True)

if __name__=='__main__':main()
