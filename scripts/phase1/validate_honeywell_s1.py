"""Owner-requested S1 ingestion test of the existing Honeywell manual.

No retrieval/VLM, no source edits, no change to application defaults.
"""
import argparse
from collections import Counter
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re
import time
import pymupdf
from maintidoc.ingestion import Config, Principal, Request, IngestionError, IngestionService
from maintidoc.ingestion.storage import Postgres, Objects

ROOT=Path(__file__).resolve().parents[2]


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);args=ap.parse_args()
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=False)
    pdf=ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'
    source=pdf.read_bytes();sha=hashlib.sha256(source).hexdigest()
    assert sha=='eddfe61d1c4bfc03846deac336da1b653e8d8e5af2c7f510b39e8dba5c3c6391'
    manifest={'source':str(pdf.relative_to(ROOT)),'source_sha256':sha,'bytes':len(source),
              'status':'IN_PROGRESS','application_defaults_changed':False,
              'source_usage':'Owner-requested local evaluation of existing benchmark document; no redistribution or production rights asserted'}
    def save(name,value):
        (out/name).write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding='utf-8')
    save('result.json',manifest)
    try:
        env=dict(line.split('=',1) for line in (ROOT/'.env.s1').read_text().splitlines() if '=' in line)
        db=Postgres('host=127.0.0.1 port=55431 dbname=maintidoc user=maintidoc password='+env['POSTGRES_PASSWORD'])
        objects=Objects('127.0.0.1:59001',env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'])
        runtime=json.loads((ROOT/'data/phase1/s1/environment.json').read_text())
        principals={'writer':Principal(frozenset({'honeywell_validation'}),True),
                    'reader':Principal(frozenset({'honeywell_validation'})),
                    'other':Principal(frozenset({'other_validation'}))}
        def service(config):
            return IngestionService(db,objects,principals,{'honeywell_validation','other_validation'},
                                    {'validation_honeywell_ffm'},config)
        default=service(Config(**runtime));default.initialize()
        request=Request('honeywell-132074-rev-a-s1','rev-a','validation_honeywell_ffm',
                        ('honeywell_validation',),manifest['source_usage'])
        try:default.ingest('writer',request,source)
        except IngestionError as e:
            assert e.code=='RESOURCE_LIMIT';manifest['default_50_page_limit']='PASS_REFUSED'
        else:raise AssertionError('Default page limit was not enforced')
        save('result.json',manifest);print('Default 50-page limit correctly refused 76-page PDF',flush=True)
        config=replace(default.config,max_pages=100)
        svc=service(config);start=time.monotonic()
        report=svc.ingest('writer',request,source)
        manifest['seconds']=time.monotonic()-start
        save('ingestion.json',report)
        assert report['status']=='EXTRACTED'
        assert svc.source('reader',report['generation_id'])==source
        try:svc.source('other',report['generation_id'])
        except IngestionError as e:assert e.code=='ACCESS_DENIED'
        else:raise AssertionError('Unauthorized original read succeeded')
        elements=report['elements'];pages=[];types=Counter(e['element_type'] for e in elements)
        with pymupdf.open(pdf) as doc:
            assert len(doc)==76 and report['manifest']['pages']==76
            for n,page in enumerate(doc,1):
                found=[e for e in elements if e['page']==n]
                assert any(e['element_type']=='page' for e in found)
                paragraphs=[e['text'] for e in found if e['element_type']=='paragraph']
                expected=Counter(''.join(page.get_text().split()))
                actual=Counter(''.join(''.join(paragraphs).split()))
                missing=expected-actual
                assert not missing,(n,dict(missing))
                for e in found:
                    assert e['document_id']==request.document_id and e['version']=='rev-a'
                    assert e['equipment_type']=='validation_honeywell_ffm'
                    assert e['authorized_groups']==['honeywell_validation']
                    assert len(e['bbox'])==4
                    assert e['source_sha256']==sha
                pages.append({'page':n,'elements':len(found),'native_character_coverage':True})
            anchors={}
            for n in [1,8,10,18,19,52,56,76]:
                page_element=next(e for e in elements if e['page']==n and e['element_type']=='page')
                image=svc.source('reader',report['generation_id'],page_element['element_id'])
                assert hashlib.sha256(image).hexdigest()==page_element['asset_sha256']
                anchors[n]={'page_asset_verified':True,'element_id':page_element['element_id']}
            for n,token in [(1,'RU6500'),(18,'54005'),(52,'80862'),(56,'80863')]:
                texts=' '.join(e['text'] for e in elements if e['page']==n)
                assert token in doc[n-1].get_text() and token in texts,(n,token)
        assert len({e['element_id'] for e in elements})==len(elements)
        assert hashlib.sha256(pdf.read_bytes()).hexdigest()==sha
        save('page-audit.json',pages)
        manifest.update(status='PASS',pages=76,elements=len(elements),types=dict(types),
                        generation_id=report['generation_id'],ocr_pages=[x['page'] for x in report['manifest']['extraction']['ocr']],
                        original_unchanged=True,unauthorized_original_denied=True,
                        all_pages_native_character_coverage=True,sampled_source_assets=anchors,
                        dedicated_max_pages=100,warnings=report['manifest']['warnings'],
                        limits='Character coverage/provenance and sampled source assets, not expert validation of every table/figure association; no scanned Honeywell variant tested')
        save('result.json',manifest);print(json.dumps({k:manifest[k] for k in ['status','pages','elements','types','seconds','ocr_pages','warnings']}),flush=True)
    except Exception as e:
        manifest.update(status='FAIL',error_code=e.code if isinstance(e,IngestionError) else type(e).__name__)
        save('result.json',manifest)
        raise


if __name__=='__main__':main()
