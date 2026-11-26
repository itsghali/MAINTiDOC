"""Bounded real assistant smoke checks; no benchmark or phase delivery approval."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import uuid

from assistant_service import ROOT, ask, authorize_result
from manual_processing import documents, job_directory
from image_import import registered_images


def main():
    sha=sys.argv[1]
    manual=next(d for d in documents() if d['sha256']==sha)
    checks=[]
    cases=[dict(name='text_and_visual',question='Quelle est la plage de tension d’alimentation du Searchline Excel ?',
                visual_query='Searchline Excel gas detector power supply',images=1),
           dict(name='unknown_part',question='Quelle est la référence exacte de la pièce ZXQ-999999 de ce manuel ?',images=0)]
    photos=registered_images()
    if photos:
        cases.append(dict(name='attached_photo',question='Que montre la photo jointe ? L’équipement est-il suffisamment identifiable pour utiliser ce manuel ?',
                          photo_sha=photos[0]['sha256'],images=1))
    for case in cases:
        case=dict(case);name=case.pop('name')
        print('REAL CASE '+name,flush=True)
        result=ask(manual,**case,progress=lambda text:print(text,flush=True))
        authorize_result(manual,result)
        folder=ROOT/result['trace']
        retrieval=json.loads((folder/'retrieval.json').read_text(encoding='utf-8'))
        filt=retrieval['filter']
        assert all(branch['filter']==filt for branch in retrieval['text_query']['prefetch'])
        assert all(branch['filter']==filt for branch in retrieval['visual_branches'].values())
        if name=='text_and_visual':
            assert result['answer']['decision']=='answer',result['answer']
            assert 'visual_text' in retrieval['visual_branches']
            assert any(e['kind']=='visual' for e in result['evidence'])
            assert result['execution']['vlm']['critique']['supported']
        if name=='unknown_part':
            assert result['answer']['decision'] in {'clarify','abstain'},result['answer']
        if name=='attached_photo':
            assert result['photo_sha256']==case['photo_sha']
            assert 'visual_photo' in retrieval['visual_branches']
            assert result['answer']['photo_status']!='not_provided'
        assert result['execution']['query']['cpu_fallback'] is False
        assert result['execution']['rerank']['cpu_fallback'] is False
        checks.append(dict(case=name,trace=result['trace'],answer=result['answer'],seconds=result['elapsed_seconds'],
                           filters_verified=True,gpu_query_and_rerank=True))
        # Render the real generated result through Streamlit; no second generation.
        from streamlit.testing.v1 import AppTest
        at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=60)
        at.session_state['active_manual']=sha
        at.session_state['assistant_result']=result
        at.run()
        assert not at.exception,list(at.exception)
        assert any('Réponse documentaire' in m.value for m in at.markdown)
        print(json.dumps(checks[-1],ensure_ascii=False),flush=True)
    report=job_directory(manual)/('assistant-verification-'+uuid.uuid4().hex+'.json')
    report.write_text(json.dumps(dict(change='CHG-0091',recorded_at=datetime.now(timezone.utc).isoformat(),
                       source_sha256=sha,cases=checks,full_phase_validation=False),ensure_ascii=False,indent=2),encoding='utf-8')
    print('VERIFIED '+str(report.relative_to(ROOT)),flush=True)


if __name__=='__main__':main()
