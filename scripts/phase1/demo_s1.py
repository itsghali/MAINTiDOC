"""Reproducible local S1 demo. Run from root with PYTHONPATH=src.

Only synthetic fixtures. No Qdrant, retrieval, VLM, or phase progression.
"""
from pathlib import Path
import json
from maintidoc.ingestion import Config, Principal, Request, IngestionError, IngestionService
from maintidoc.ingestion.storage import Postgres, Objects

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'data/phase1/s1'


def main():
    env=dict(line.split('=',1) for line in (ROOT/'.env.s1').read_text().splitlines() if '=' in line)
    db=Postgres('host=127.0.0.1 port=55431 dbname=maintidoc user=maintidoc password='+env['POSTGRES_PASSWORD'])
    objects=Objects('127.0.0.1:59001',env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'])
    runtime=json.loads((DATA/'environment.json').read_text())
    service=IngestionService(db,objects,{'writer':Principal(frozenset({'fixture_a'}),True),
        'reader':Principal(frozenset({'fixture_a'})),'other':Principal(frozenset({'fixture_b'}))},
        {'fixture_a','fixture_b'},{'fixture_pompe'},Config(**runtime))
    service.initialize();results=[]
    for name in ['native.pdf','scan.pdf','mixed.pdf']:
        source=(DATA/'fixtures'/name).read_bytes()
        request=Request('demo-s1-'+name,'v1','fixture_pompe',('fixture_a',),'Synthetic in-project S1 demo fixture')
        report=service.ingest('writer',request,source)
        assert service.source('reader',report['generation_id'])==source
        denied=False
        try:service.source('other',report['generation_id'])
        except IngestionError as e:denied=e.code=='ACCESS_DENIED'
        assert denied
        result={'fixture':name,'generation_id':report['generation_id'],'status':report['status'],
                'pages':report['manifest']['pages'],'elements':report['manifest']['elements'],
                'ocr_pages':[x['page'] for x in report['manifest']['extraction']['ocr']],
                'original_unchanged':True,'unauthorized_read_denied':denied}
        results.append(result);print(json.dumps(result),flush=True)
        (DATA/('demo-'+name+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    (DATA/'demo-summary.json').write_text(json.dumps(results,indent=2))
    print('S1 technical demo completed. Human delivery approval still required; S2 not started.')


if __name__=='__main__':main()
