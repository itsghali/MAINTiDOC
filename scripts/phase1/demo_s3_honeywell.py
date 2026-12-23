"""Real S3 demonstration: ACL change, retained-generation rollback, source access."""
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
    folder=args.evidence_dir;output=folder/'demonstration.json'
    if output.exists():raise FileExistsError('Preserve existing evidence')
    manifest=json.loads((folder/'initial-index.json').read_text())
    old=json.loads((folder/'resume-text.json').read_text())['index_id']
    env=dict(line.split('=',1) for line in (ROOT/'.env.s1').read_text().splitlines() if '=' in line)
    db=Postgres('host=127.0.0.1 port=55431 dbname=maintidoc user=maintidoc password='+env['POSTGRES_PASSWORD'])
    objects=Objects('127.0.0.1:59001',env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'])
    runtime=json.loads((ROOT/'data/phase1/s1/environment.json').read_text())
    ing=IngestionService(db,objects,{'writer':Principal(frozenset({'honeywell_a','honeywell_b'}),True),'reader':Principal(frozenset({'honeywell_a'})),'other':Principal(frozenset({'honeywell_b'}))},{'honeywell_a','honeywell_b'},{'honeywell_ffm_validation'},Config(max_pages=100,**runtime))
    idx=IndexService(ing,VectorStore(api_key=env.get('QDRANT_API_KEY')));pid=manifest['index_id'];doc=manifest['document_id']
    counts={k:len(idx.read('reader',pid,k)) for k in COLLECTIONS}
    assert counts=={'text':1457,'visual':184}
    try:
        idx.change_access('writer',doc,['honeywell_b'])
        idx.rollback('writer',old)
        denied=[]
        for kind in COLLECTIONS:
            try:idx.read('reader',old,kind)
            except IngestionError as e:assert e.code=='ACCESS_DENIED';denied.append(kind)
            else:raise AssertionError('Revoked group returned')
            assert len(idx.read('other',old,kind))==counts[kind]
        report=ing.report('other',manifest['extraction_generation'])
        page=next(e for e in report['elements'] if e['element_type']=='page' and e['page']==19)
        image=idx.source('other',old,page['element_id'])
        assert hashlib.sha256(image).hexdigest()==page['asset_sha256']
        (folder/'honeywell-page19.png').write_bytes(image)
        source=ing.source('other',manifest['extraction_generation'])
        assert source==(ROOT/'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf').read_bytes()
        result={'status':'PASS','counts':counts,'revoked_channels_denied':denied,'rollback_index':old,'source_sha256':hashlib.sha256(source).hexdigest(),'page19_verified':True,'current_acl_preserved_during_rollback':True,'human_delivery_approval':'PENDING','S4':'NOT_OPEN'}
    finally:
        idx.change_access('writer',doc,['honeywell_a']);idx.rollback('writer',pid)
    output.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result))

if __name__=='__main__':main()
