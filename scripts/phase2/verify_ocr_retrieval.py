"""Real S2 OCR and FR→English retrieval on a traceable S4 mixed view.

Dedicated stores only. Native page19 + raster page1 of the real Honeywell PDF;
no invented manual, neural output, or changes to historical/UI indexes.
"""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import sys
import traceback
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/phase1'));sys.path.insert(0,str(ROOT/'scripts/phase2'))
import assistant_service as assistant
from s2_runtime import ready,SUBJECT,GROUP
from maintidoc.ingestion import Request
from maintidoc.ingestion.model import IngestionError,canonical,digest
from maintidoc.assistant.retrieval import search,rerank
from maintidoc.assistant.context import select_context


def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    folder=ROOT/'data/phase2/s2'/('ocr-'+uuid.uuid4().hex);folder.mkdir(parents=True)
    mixed=ROOT/'data/phase1/s4/final02/honeywell-mixed.pdf'
    parent=ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'
    provenance=json.loads((ROOT/'data/phase1/s4/final02/derived-view-provenance.json').read_text(encoding='utf-8'))['mixed']
    assert sha(mixed)==provenance['derived_sha256'] and sha(parent)==provenance['parent_sha256']
    report=dict(status='RUNNING',view_provenance=provenance,source_sha256=sha(mixed),cases=[],human_closure='PENDING')
    files=sorted((ROOT/'src/maintidoc/assistant').glob('*.py'))+[Path(__file__),ROOT/'scripts/phase1/assistant_service.py',ROOT/'scripts/phase2/s2_runtime.py']
    report['code_sha256']={str(p.relative_to(ROOT)):sha(p) for p in files}
    for p in files:
        target=folder/'code'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    write(folder/'summary.json',report);print('EVIDENCE '+str(folder.relative_to(ROOT)),flush=True)
    try:
        index=ready()
        request=Request('p2-s2-honeywell-mixed','real-view-v1','honeywell_ffm_validation',(GROUP,),
                        'Owner-authorized real Honeywell view; S4 provenance preserved; S2 isolated retrieval validation')
        print('REAL OCR INGESTION',flush=True)
        extracted=index.ingestion.ingest(SUBJECT,request,mixed.read_bytes())
        assert extracted['manifest']['extraction']['ocr']
        assert any(e['element_type']=='ocr_text' for e in extracted['elements'])
        assert index.ingestion.source(SUBJECT,extracted['generation_id'])==mixed.read_bytes()
        assert report['code_sha256']=={str(p.relative_to(ROOT)):sha(p) for p in files}
        write(folder/'extraction.json',extracted)
        print('REAL CUDA INDEX BUILD',flush=True)
        manifest=index.build(SUBJECT,extracted['generation_id']);write(folder/'index.json',manifest)
        index_id=manifest['index_id'];records=index.read(SUBJECT,index_id,'text')
        models=index.config.manifest()['models'];index._assistant_model_stamp=digest(canonical(models).encode())
        # Original view consists exclusively of English pages. Queries use French
        # descriptions without the target part numbers or an English noun hint.
        cases=[('fr_to_english_valve','Quelle est la référence de la soupape d’inhalation du masque 7600 ?',
                '770017',None),
               ('ocr_cover','Quels modèles de masques complets sont indiqués sur la couverture ?',
                '5400','page-image')]
        with assistant.gpu_session(index):
            for name,question,anchor,photo in cases:
                output=folder/name;output.mkdir()
                positives=[r for r in records if anchor in r.payload['text'] and
                           (r.payload['element_type']=='ocr_text' if name=='ocr_cover' else r.payload['page']==1)]
                assert positives,'Required source anchor not recovered; investigate OCR/extraction'
                photo_path=None
                if photo:
                    image=next(e for e in extracted['elements'] if e['element_type']=='page' and e['page']==2)
                    raw=index.source(SUBJECT,index_id,image['element_id'])
                    photo_path=output/'real-source-page.png';photo_path.write_bytes(raw)
                encoded=assistant.worker(index,output,'query',question=question,visual_query='',
                                         photo=str(photo_path) if photo_path else None)
                result=search(index,SUBJECT,index_id,question,encoded,
                              lambda path,body:assistant.api(index.vectors.url,path,body))
                scored=assistant.worker(index,output,'rerank',question=question,
                                        texts=[r.payload['text'] for r in result['candidates']])
                ranked=rerank(result['candidates'],scored['scores'])
                targets={r.payload['element_id'] for r in positives}
                hit=any(r.payload['element_id'] in targets for r,s in ranked[:5])
                assert hit,(name,'Known anchor missing from reranked top5')
                ctx=select_context(ranked,result['visual_ranks'],result['visual_records'],pages=3,images=1)
                if photo:assert result['visual_records'],'Real image query branch empty'
                row,_=index._active(SUBJECT,index_id)
                before=row['policy_revision'];calls=[]
                def forbidden(*args):calls.append(args);raise AssertionError('Blocked search reached transport')
                index.change_access(SUBJECT,request.document_id,[])
                try:
                    try:search(index,SUBJECT,index_id,question,encoded,forbidden)
                    except IngestionError as error:assert error.code=='ACCESS_DENIED'
                    else:raise AssertionError('Revoked source accepted')
                    assert not calls
                finally:index.change_access(SUBJECT,request.document_id,[GROUP])
                after,_=index._active(SUBJECT,index_id);assert after['policy_revision']>before
                result_case=dict(name=name,question=question,top5_anchor_hit=hit,
                    top5=[dict(id=str(r.id),page=r.payload['page'],element_type=r.payload['element_type'],score=s)
                          for r,s in ranked[:5]],trace=result['trace'],links=ctx['links'],
                    real_revoke_restore_verified=True,old_policy_revision=before,new_policy_revision=after['policy_revision'],
                    execution=dict(query=encoded['execution'],rerank=scored['execution']),
                    image_input='Exact existing page image identity smoke; not field-photo generalization' if photo else None)
                report['cases'].append(result_case);write(folder/'summary.json',report)
                print('PASS '+name,flush=True)
        assert sha(mixed)==report['source_sha256'] and sha(parent)==provenance['parent_sha256']
        assert index.ingestion.source(SUBJECT,extracted['generation_id'])==mixed.read_bytes()
        report.update(status='PASS',index_id=index_id,ocr_execution=extracted['manifest']['extraction']['ocr'],
                      full_phase_validated=False,finished_at=datetime.now(timezone.utc).isoformat())
    except Exception:
        report.update(status='FAILED',diagnostic=traceback.format_exc());raise
    finally:
        assistant.release_worker();write(folder/'summary.json',report)


if __name__=='__main__':main()
