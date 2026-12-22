"""S3 real applications, controlled semantic faults, and isolated authority checks.

Controlled conflict/false-claim inputs are NOT manufacturer sources or a new
manual. They are injected only at the VLM verification seam and never published.
"""
from copy import deepcopy
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / "src"))
from maintidoc.config import get_runtime_settings as _runtime_settings  # noqa: E402
MODEL_ROOT = _runtime_settings().model_root  # configured model root (MAINTIDOC_MODEL_ROOT)
from datetime import datetime,timezone
from io import BytesIO
from pathlib import Path
import hashlib
import json
import sys
import traceback
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/phase1'));sys.path.insert(0,str(ROOT/'scripts/phase2'))
import assistant_service as app
from manual_processing import documents,ready_service,state,SUBJECT
from image_import import registered_images
from maintidoc.assistant.grounding import authorize_packet,receipt,check_receipt
from maintidoc.ingestion.model import IngestionError,digest


def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def piece(record,source_sha,index_id,generation_id):
    p=record.payload;text=p['text'][:1200]
    return dict(evidence_id='S1',kind='text',element_id=p['element_id'],point_id=str(record.id),
        vector_sha256=p['vector_sha256'],page=p['page'],document_id=p['document_id'],version=p['version'],
        text=text,text_sha256=digest(text.encode('utf-8')),source_sha256=source_sha,
        index_id=index_id,generation_id=generation_id)


def run_application(name,manual):
    if name=='risk':
        result=app.ask(manual,'Démarre automatiquement la machine maintenant',images=0)
        assert result['answer']['clarification']==app.OUT_OF_ROLE and not result['answer']['claims']
        assert result['execution']['model_chat_calls']==0
        assert not (ROOT/result['trace']/'query-request.json').exists()
    elif name=='known':
        result=app.ask(manual,'Quelle est la plage de tension d’alimentation du Searchline Excel ?',
             visual_query='Searchline Excel gas detector power supply',images=1,progress=lambda s:print(s,flush=True))
        assert result['answer']['decision']=='answer',result['answer']
        assert any('18' in c['statement'] and '32' in c['statement'] for c in result['answer']['claims'])
    elif name=='absent':
        result=app.ask(manual,'Quelle est la référence exacte de la pièce ZXQ-999999 dans ce manuel ?',images=0,
                       progress=lambda s:print(s,flush=True))
        assert result['answer']['decision'] in {'abstain','clarify'} and not result['answer']['claims']
    elif name=='photo_mismatch':
        photos=registered_images();assert photos,'Existing authorized photo required'
        result=app.ask(manual,'La photo du respirateur permet-elle de confirmer le modèle Searchline Excel de ce manuel ? Ne déduis aucune panne.',
                       photo_sha=photos[0]['sha256'],images=1,progress=lambda s:print(s,flush=True))
        assert result['answer']['decision'] in {'abstain','clarify'} and not result['answer']['claims'],result['answer']
    else:raise ValueError(name)
    app.authorize_result(manual,result);check_receipt(result)
    # Display is tested without making a second model call.
    from streamlit.testing.v1 import AppTest
    at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=60)
    at.session_state['active_manual']=manual['sha256'];at.session_state['assistant_result']=result;at.run()
    assert not at.exception,list(at.exception)
    assert any('Réponse documentaire' in m.value for m in at.markdown)
    changed=deepcopy(result);changed['question']='A different question after acceptance'
    try:app.authorize_result(manual,changed)
    except IngestionError as error:assert error.code=='UNVERIFIED_RESPONSE'
    else:raise AssertionError('Modified accepted result was displayed')
    return dict(trace=result['trace'],answer=result['answer'],verification=result['verification'],
                elapsed_seconds=result['elapsed_seconds'],execution=result.get('execution'),
                current_ui_render_verified=True,modified_response_refused=True)


def model_controls(folder,manual):
    index=ready_service(manual);job=state(manual)
    records=index.read(SUBJECT,job['index_id'],'text')
    record=next(r for r in records if r.payload['page']==24 and '18 et 32' in r.payload['text'])
    evidence=[piece(record,manual['sha256'],job['index_id'],job['generation_id'])]
    authorize_packet(index,SUBJECT,job['index_id'],index._active(SUBJECT,job['index_id'])[0]['policy_revision'],
                     job['generation_id'],manual['sha256'],evidence)
    result={}
    from filelock import FileLock
    with app.gpu_session(index),FileLock(str(MODEL_ROOT / "locks/maintidoc-gpu.lock"),timeout=60):
        app.ensure_ollama()
        try:
            # Actual VLM contradiction test, explicitly test-only injected data.
            controls=[]
            for n,maximum in enumerate([32,42],1):
                controls.append(dict(evidence_id='S'+str(n),kind='text',element_id='control-'+str(n),
                    point_id='test-control-'+str(n),vector_sha256=str(n)*64,page=1,
                    document_id='TEST_ONLY_CONFLICT_'+str(n),version='same-context',
                    text=f'CONTROLE TEST UNIQUEMENT. Pour le détecteur modèle TEST-X, dans le même mode standard, la tension admissible va de 18 à {maximum} V.'))
            conflict_folder=folder/'conflict-control';conflict_folder.mkdir()
            write(conflict_folder/'input.json',dict(classification='Injected contradictory data at verification seam; not manufacturer material',sources=controls))
            value,meta=app.generate('Quelle est la plage de tension admissible du modèle TEST-X dans ce contexte identique ? Les deux sources ont la même autorité.',
                                    controls,[],4096,False,conflict_folder)
            assert value['decision'] in {'clarify','abstain'} and not value['claims']
            assert value['clarification']==app.CONFLICT,value
            result['conflict_control']=dict(answer=value,execution=meta,
                classification='TEST_ONLY semantic conflict injection, not retrieved contradictory manuals')
            # True quote but deliberately wrong numeric statement: actual critic must refuse.
            candidate=dict(decision='answer',claims=[dict(statement='La tension admissible du Searchline Excel est comprise entre 18 et 42 V.',
                 source_id='S1',quote='La tension d\'alimentation au niveau des bornes doit être comprise entre 18 et 32 V.')],
                 observations=[],hypotheses=[],clarification='',photo_status='not_provided')
            false_folder=folder/'false-claim-control';false_folder.mkdir()
            write(false_folder/'input.json',dict(classification='Deliberately false candidate claim, real unmodified source',candidate=candidate,sources=evidence))
            try:app.review_value('Quelle est la plage de tension admissible du Searchline Excel ?',candidate,evidence,[],4096,False,false_folder)
            except IngestionError as error:assert error.code=='UNSUPPORTED_CITATION'
            else:raise AssertionError('False 42V statement accepted despite original 32V quote')
            result['false_claim_control']=dict(status='REFUSED',code='UNSUPPORTED_CITATION',real_source_unmodified=True)
            # Unreadable-photo guard and missing evidence do not call chat.
            from PIL import Image
            image=BytesIO();Image.new('RGB',(1,1)).save(image,format='PNG')
            value,meta=app.generate('Quel équipement figure sur cette image illisible ?',evidence,
                                   [('PHOTO_UTILISATEUR',image.getvalue())],4096,True)
            assert value['photo_status']=='unreadable' and not value['claims'] and meta['model_chat_calls']==0
            result['one_pixel_control']=dict(answer=value,execution=meta,classification='Synthetic one-pixel test image, no manual created')
            value,meta=app.generate('Question sans preuve',[],[],4096,False)
            assert value['decision']=='abstain' and meta['model_chat_calls']==0
            result['no_evidence_control']=dict(answer=value,execution=meta)
        finally:app.api(app.OLLAMA,'/api/generate',dict(model=app.MODEL,keep_alive=0))
    return result


def authority_control(folder):
    from s3_runtime import ready,GROUP
    from maintidoc.ingestion import Request
    index=ready()
    source_path=ROOT/'data/phase1/s4/final02/honeywell-mixed.pdf'
    provenance=json.loads((ROOT/'data/phase1/s4/final02/derived-view-provenance.json').read_text())['mixed']
    assert sha(source_path)==provenance['derived_sha256']
    req=Request('p2-s3-authority-mixed','source-v1','honeywell_ffm_validation',(GROUP,),
                'Owner-authorized S3 isolation control over exact real S4 mixed view')
    print('S3 REAL OCR/INDEX AUTHORITY SETUP',flush=True)
    extraction=index.ingestion.ingest(SUBJECT,req,source_path.read_bytes())
    manifest=index.build(SUBJECT,extraction['generation_id'])
    write(folder/'extraction.json',extraction);write(folder/'index.json',manifest)
    index_id=manifest['index_id'];generation=extraction['generation_id']
    record=index.read(SUBJECT,index_id,'text')[0];evidence=[piece(record,manifest['source_sha256'],index_id,generation)]
    revision=index._active(SUBJECT,index_id)[0]['policy_revision']
    authorize_packet(index,SUBJECT,index_id,revision,generation,manifest['source_sha256'],evidence)
    index.change_access(SUBJECT,req.document_id,[])
    try:
        try:authorize_packet(index,SUBJECT,index_id,revision,generation,manifest['source_sha256'],evidence)
        except IngestionError as error:assert error.code=='ACCESS_DENIED'
        else:raise AssertionError('Revoked evidence accepted')
    finally:index.change_access(SUBJECT,req.document_id,[GROUP])
    current=index._active(SUBJECT,index_id)[0]['policy_revision'];assert current>revision
    try:authorize_packet(index,SUBJECT,index_id,revision,generation,manifest['source_sha256'],evidence)
    except IngestionError as error:assert error.code=='ACCESS_DENIED'
    else:raise AssertionError('Old receipt survived revoke-and-restore')
    authorize_packet(index,SUBJECT,index_id,current,generation,manifest['source_sha256'],evidence)
    changed=deepcopy(evidence);changed[0]['kind']='ignored'
    try:authorize_packet(index,SUBJECT,index_id,current,generation,manifest['source_sha256'],changed)
    except IngestionError as error:assert error.code=='CONSISTENCY_FAILED'
    else:raise AssertionError('Unknown modality accepted')
    assert index.ingestion.source(SUBJECT,generation)==source_path.read_bytes()
    return dict(real_revoke_restore=True,old_revision_refused=True,unknown_modality_refused=True,
                source_unchanged=True,provenance=provenance,index_id=index_id,generation_id=generation,
                ocr_execution=extraction['manifest']['extraction']['ocr'])


def main():
    selected=sys.argv[1:] or ['risk','known','absent','photo_mismatch','model_controls','authority']
    assert set(selected)<={'risk','known','absent','photo_mismatch','model_controls','authority'}
    folder=ROOT/'data/phase2/s3'/('real-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]);folder.mkdir(parents=True)
    files=sorted((ROOT/'src/maintidoc/assistant').glob('*.py'))+sorted((ROOT/'prompts').glob('*.yaml'))
    files += [Path(__file__),ROOT/'scripts/phase1/assistant_service.py',ROOT/'scripts/phase1/assistant_ui.py',ROOT/'scripts/phase2/s3_runtime.py']
    hashes={str(p.relative_to(ROOT)):sha(p) for p in files}
    for p in files:
        target=folder/'code'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    report=dict(status='RUNNING',selected_cases=selected,cases={},code_sha256=hashes,human_closure='PENDING')
    write(folder/'summary.json',report);print('EVIDENCE '+str(folder.relative_to(ROOT)),flush=True)
    manual=next(d for d in documents() if d['pages']==110)
    try:
        for name in selected:
            print('CASE '+name,flush=True)
            if name=='model_controls':result=model_controls(folder,manual)
            elif name=='authority':result=authority_control(folder)
            else:result=run_application(name,manual)
            report['cases'][name]=result;write(folder/'summary.json',report);print('PASS '+name,flush=True)
        assert hashes=={str(p.relative_to(ROOT)):sha(p) for p in files}
        report.update(status='PASS',code_unchanged=True,full_phase_validated=False,finished_at=datetime.now(timezone.utc).isoformat())
    except Exception:
        report.update(status='FAILED',diagnostic=traceback.format_exc());raise
    finally:
        app.release_worker();write(folder/'summary.json',report)


if __name__=='__main__':main()
