"""Read-only demonstration of the tested active Honeywell S2 index."""
import argparse
import hashlib
import json
from pathlib import Path
from maintidoc.ingestion import Config,Principal,IngestionError,IngestionService
from maintidoc.ingestion.storage import Postgres,Objects
from maintidoc.indexing.service import IndexService
from maintidoc.indexing.vectors import COLLECTIONS,VectorStore

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--evidence-dir',type=Path,required=True);args=parser.parse_args()
    evidence=args.evidence_dir.resolve();output=evidence/'demonstration.json'
    if output.exists():raise FileExistsError('Preserve the existing demonstration evidence')
    manifest=json.loads((evidence/'new-config.json').read_text())
    env=dict(line.split('=',1) for line in (ROOT/'.env.s1').read_text().splitlines() if '=' in line)
    db=Postgres('host=127.0.0.1 port=55431 dbname=maintidoc user=maintidoc password='+env['POSTGRES_PASSWORD'])
    objects=Objects('127.0.0.1:59001',env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'])
    runtime=json.loads((ROOT/'data/phase1/s1/environment.json').read_text())
    ing=IngestionService(db,objects,{'reader':Principal(frozenset({'honeywell_a'})),
        'other':Principal(frozenset({'honeywell_b'}))},{'honeywell_a','honeywell_b'},
        {'honeywell_ffm_validation'},Config(max_pages=100,**runtime))
    index=IndexService(ing,VectorStore(api_key=env.get('QDRANT_API_KEY')));index_id=manifest['index_id']
    counts={kind:len(index.read('reader',index_id,kind)) for kind in COLLECTIONS}
    assert counts==manifest['counts']
    denied=[]
    for kind in COLLECTIONS:
        try:index.read('other',index_id,kind)
        except IngestionError as e:
            assert e.code=='ACCESS_DENIED';denied.append(kind)
        else:raise AssertionError('Unauthorized read was not denied')
    report=ing.report('reader',manifest['extraction_generation'])
    element=next(e for e in report['elements'] if e['element_type']=='page' and e['page']==19)
    image=index.source('reader',index_id,element['element_id'])
    assert hashlib.sha256(image).hexdigest()==element['asset_sha256']
    (evidence/'honeywell-page19.png').write_bytes(image)
    pdf=ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'
    source=ing.source('reader',manifest['extraction_generation'])
    assert source==pdf.read_bytes()
    result={'status':'PASS','source_sha256':hashlib.sha256(source).hexdigest(),
            'source_pages':76,'index_id':index_id,'technical_registration_version':manifest['version'],
            'counts':counts,'unauthorized_channels_denied':denied,'original_unchanged':True,
            'page19_verified':True,'gpu_execution':manifest['execution'],
            'scope':'Real Honeywell only; identity-based retrieval and source access, no RAG/VLM',
            'human_delivery_approval':'PENDING','next_sprint':'NOT_OPEN'}
    output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result),flush=True)


if __name__=='__main__':main()
